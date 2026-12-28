"""Rural Employment and Skill Development Resource Finder - Flask Application.

Coordinates all 18 web pages, RESTful JSON APIs for Trie autocomplete and ADS
telemetry, role-based authentication, MySQL persistence, and live index rebuilds.
"""

import os
import secrets
from datetime import datetime
from flask import (
    Flask,
    abort,
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from mysql.connector import Error as MySQLError, IntegrityError

from backend.admin import (
    ALLOWED_APP_STATUSES,
    ALLOWED_EMPLOYMENT_TYPES,
    ALLOWED_TRAINING_MODES,
    parse_and_validate_job_form,
    parse_and_validate_scheme_form,
    parse_and_validate_training_form,
)
from backend.auth import (
    admin_required,
    authenticate_user,
    change_user_password,
    clear_session,
    establish_session,
    get_current_user,
    login_required,
    register_user,
    update_user_profile,
    user_required,
)
from backend.resource_manager import ResourceManager
from backend.search_engine import RuralSearchEngine
from config import Config, get_config
from database.database import DatabaseManager


def create_app(config_class=None):
    """Application factory creating and wiring the Flask app, DB, and ADS engine."""
    app = Flask(__name__)
    cfg = config_class or get_config()
    app.config.from_object(cfg)

    db_manager = DatabaseManager(cfg)
    resource_manager = ResourceManager(db_manager)
    search_engine = RuralSearchEngine(resource_manager)

    app.extensions["db"] = db_manager
    app.extensions["resources"] = resource_manager
    app.extensions["search_engine"] = search_engine

    # Build ADS indexes once on startup if MySQL is ready
    def safe_rebuild_indexes():
        try:
            search_engine.rebuild_indexes()
            return True
        except Exception as exc:
            app.logger.warning("Index rebuild deferred: %s", exc)
            return False

    safe_rebuild_indexes()

    def ensure_indexes_ready():
        if search_engine.last_rebuilt_at is None:
            safe_rebuild_indexes()

    # ------------------------------------------------- SECURITY: CSRF TOKEN
    def generate_csrf_token():
        if "_csrf_token" not in session:
            session["_csrf_token"] = secrets.token_hex(24)
        return session["_csrf_token"]

    @app.before_request
    def protect_csrf():
        if request.method == "POST" and not app.config.get("TESTING", False):
            sent_token = request.form.get("csrf_token") or request.headers.get("X-CSRF-Token")
            stored_token = session.get("_csrf_token")
            if not stored_token or not sent_token or not secrets.compare_digest(sent_token, stored_token):
                flash("Your session form token expired. Please try again.", "warning")
                return redirect(request.referrer or url_for("index"))

    @app.context_processor
    def inject_globals():
        return {
            "csrf_token": generate_csrf_token,
            "current_year": datetime.now().year,
            "is_logged_in": bool(session.get("user_id")),
            "is_admin": session.get("role") == "admin",
            "nav_user_name": session.get("full_name", ""),
            "nav_username": session.get("username", ""),
            "nav_role": session.get("role", ""),
        }

    # ------------------------------------------------------ JINJA FILTERS
    @app.template_filter("inr")
    def format_inr(value):
        try:
            amount = int(round(float(value)))
            return f"₹{amount:,}"
        except (TypeError, ValueError):
            return "₹0"

    @app.template_filter("status_badge")
    def status_badge_class(status):
        mapping = {
            "Pending": "badge-status-pending",
            "Under Review": "badge-status-review",
            "Approved": "badge-status-approved",
            "Rejected": "badge-status-rejected",
        }
        return mapping.get(status, "bg-secondary text-white")

    # ========================================================== 1. HOME PAGE
    @app.route("/")
    def index():
        ensure_indexes_ready()
        counts = {"total_jobs": 0, "total_trainings": 0, "total_schemes": 0, "total_users": 0, "verified_schemes": 0}
        top_jobs = []
        featured_trainings = []
        featured_schemes = []
        db_ok = True
        try:
            counts = resource_manager.get_dashboard_counts()
            top_jobs = search_engine.get_top_ranked_jobs(limit=6)
            featured_trainings = resource_manager.get_all_trainings(active_only=True)[:4]
            featured_schemes = resource_manager.get_all_schemes(active_only=True)[:4]
        except MySQLError as exc:
            db_ok = False
            app.logger.error("Home page DB error: %s", exc)
        ads_stats = search_engine.get_system_stats()
        return render_template(
            "index.html",
            counts=counts,
            top_jobs=top_jobs,
            featured_trainings=featured_trainings,
            featured_schemes=featured_schemes,
            ads_stats=ads_stats,
            db_ok=db_ok,
        )

    # =================================================== 2. USER REGISTRATION
    @app.route("/register", methods=["GET", "POST"])
    def register():
        if session.get("user_id"):
            return redirect(url_for("admin_dashboard" if session.get("role") == "admin" else "user_dashboard"))

        form_data = {}
        if request.method == "POST":
            form_data = dict(request.form)
            ok, messages, _ = register_user(
                full_name=request.form.get("full_name", ""),
                email=request.form.get("email", ""),
                phone=request.form.get("phone", ""),
                username=request.form.get("username", ""),
                password=request.form.get("password", ""),
                confirm_password=request.form.get("confirm_password", ""),
                location=request.form.get("location", ""),
                qualification=request.form.get("qualification", ""),
                skills=request.form.get("skills", ""),
                db=db_manager,
            )
            if ok:
                flash(messages[0], "success")
                return redirect(url_for("login"))
            for msg in messages:
                flash(msg, "danger")
        return render_template("register.html", form_data=form_data)

    # ======================================================== 3. USER LOGIN
    @app.route("/login", methods=["GET", "POST"])
    def login():
        if session.get("user_id"):
            return redirect(url_for("admin_dashboard" if session.get("role") == "admin" else "user_dashboard"))

        if request.method == "POST":
            identifier = request.form.get("identifier", "")
            password = request.form.get("password", "")
            user, error = authenticate_user(identifier, password, required_role="user", db=db_manager)
            if user:
                establish_session(user)
                flash(f"Welcome back, {user['full_name']}!", "success")
                return redirect(url_for("user_dashboard"))
            flash(error, "danger")
        return render_template("login.html")

    @app.route("/logout")
    def logout():
        clear_session()
        flash("You have been logged out securely.", "info")
        return redirect(url_for("index"))

    # ===================================================== 4. USER DASHBOARD
    @app.route("/dashboard")
    @user_required
    def user_dashboard():
        ensure_indexes_ready()
        user = get_current_user(db_manager)
        applications = resource_manager.get_user_applications(user["user_id"])
        status_counts = {"Pending": 0, "Under Review": 0, "Approved": 0, "Rejected": 0}
        for app_row in applications:
            status_counts[app_row["status"]] = status_counts.get(app_row["status"], 0) + 1

        # Personalized recommendations using user skills via Inverted Index + Max Heap
        rec_query = user.get("skills") or ""
        if rec_query:
            recommended_jobs, _ = search_engine.search_jobs(query=rec_query.replace(",", " "))
            recommended_jobs = recommended_jobs[:4]
        else:
            recommended_jobs = search_engine.get_top_ranked_jobs(limit=4)

        trainings = resource_manager.get_all_trainings(active_only=True)[:3]
        counts = resource_manager.get_dashboard_counts()
        return render_template(
            "user_dashboard.html",
            user=user,
            applications=applications[:5],
            total_my_apps=len(applications),
            status_counts=status_counts,
            recommended_jobs=recommended_jobs,
            trainings=trainings,
            counts=counts,
        )

    # ======================================================= 5. USER PROFILE
    @app.route("/profile", methods=["GET", "POST"])
    @login_required
    def profile():
        user = get_current_user(db_manager)
        if request.method == "POST":
            action = request.form.get("action", "profile")
            if action == "password":
                ok, msgs = change_user_password(
                    user["user_id"],
                    request.form.get("current_password", ""),
                    request.form.get("new_password", ""),
                    request.form.get("confirm_password", ""),
                    db=db_manager,
                )
            else:
                ok, msgs = update_user_profile(
                    user["user_id"],
                    request.form.get("full_name", ""),
                    request.form.get("phone", ""),
                    request.form.get("location", ""),
                    request.form.get("qualification", ""),
                    request.form.get("skills", ""),
                    db=db_manager,
                )
            for msg in msgs:
                flash(msg, "success" if ok else "danger")
            return redirect(url_for("profile"))
        return render_template("profile.html", user=user)

    # ========================================================= 6. JOB FINDER
    @app.route("/jobs")
    def jobs():
        ensure_indexes_ready()
        query = request.args.get("q", "").strip()
        location = request.args.get("location", "").strip()
        category = request.args.get("category", "").strip()
        salary_min_raw = request.args.get("salary_min", "").strip()
        salary_max_raw = request.args.get("salary_max", "").strip()

        min_salary = float(salary_min_raw) if salary_min_raw.replace(".", "", 1).isdigit() else None
        max_salary = float(salary_max_raw) if salary_max_raw.replace(".", "", 1).isdigit() else None

        results, trace = search_engine.search_jobs(
            query=query,
            location=location,
            category=category,
            min_salary=min_salary,
            max_salary=max_salary,
        )
        filters = resource_manager.get_job_filters()
        applied_ids = set()
        if session.get("user_id") and session.get("role") == "user":
            applied_ids = {a["job_id"] for a in resource_manager.get_user_applications(session["user_id"])}

        return render_template(
            "jobs.html",
            jobs=results,
            trace=trace,
            filters=filters,
            query=query,
            selected_location=location,
            selected_category=category,
            salary_min=salary_min_raw,
            salary_max=salary_max_raw,
            applied_ids=applied_ids,
        )

    # ======================================================== 7. JOB DETAILS
    @app.route("/jobs/<int:job_id>")
    def job_details(job_id):
        ensure_indexes_ready()
        # Demonstrate Hash Table O(1) lookup first, falling back to MySQL if needed
        job = search_engine.get_job_fast(job_id)
        lookup_source = "Custom Hash Table (O(1) average)"
        if not job:
            job = resource_manager.get_job_by_id(job_id)
            lookup_source = "MySQL Database Direct Lookup"
        if not job or (not job.get("is_active") and session.get("role") != "admin"):
            abort(404)

        has_applied = False
        user_profile = None
        if session.get("user_id") and session.get("role") == "user":
            has_applied = resource_manager.has_user_applied(session["user_id"], job_id)
            user_profile = get_current_user(db_manager)

        related_jobs, _ = search_engine.search_jobs(query=job.get("category", ""))
        related_jobs = [j for j in related_jobs if j["job_id"] != job_id][:3]
        return render_template(
            "job_details.html",
            job=job,
            lookup_source=lookup_source,
            has_applied=has_applied,
            user_profile=user_profile,
            related_jobs=related_jobs,
        )

    @app.route("/jobs/<int:job_id>/apply", methods=["POST"])
    @user_required
    def apply_job(job_id):
        qualification_summary = request.form.get("qualification_summary", "").strip()
        cover_note = request.form.get("cover_note", "").strip()
        ok, message = resource_manager.submit_application(
            user_id=session["user_id"],
            job_id=job_id,
            qualification_summary=qualification_summary,
            cover_note=cover_note,
        )
        flash(message, "success" if ok else "warning")
        return redirect(url_for("job_details", job_id=job_id))

    # =========================================== 8. SKILL DEVELOPMENT FINDER
    @app.route("/training")
    def training():
        ensure_indexes_ready()
        query = request.args.get("q", "").strip()
        location = request.args.get("location", "").strip()
        centre = request.args.get("centre", "").strip()

        results, trace = search_engine.search_trainings(query=query, location=location, centre=centre)
        filters = resource_manager.get_training_filters()
        return render_template(
            "training.html",
            programs=results,
            trace=trace,
            filters=filters,
            query=query,
            selected_location=location,
            selected_centre=centre,
        )

    # ==================================================== 9. TRAINING DETAILS
    @app.route("/training/<int:program_id>")
    def training_details(program_id):
        ensure_indexes_ready()
        program = search_engine.get_training_fast(program_id)
        lookup_source = "Custom Hash Table (O(1) average)"
        if not program:
            program = resource_manager.get_training_by_id(program_id)
            lookup_source = "MySQL Database Direct Lookup"
        if not program or (not program.get("is_active") and session.get("role") != "admin"):
            abort(404)

        related_jobs, _ = search_engine.search_jobs(query=program.get("skill_name", ""))
        related_jobs = related_jobs[:3]
        return render_template(
            "training_details.html",
            program=program,
            lookup_source=lookup_source,
            related_jobs=related_jobs,
        )

    # ================================================= 10. GOVERNMENT SCHEMES
    @app.route("/schemes")
    def schemes():
        ensure_indexes_ready()
        query = request.args.get("q", "").strip()
        category = request.args.get("category", "").strip()
        verified_filter = request.args.get("source", "all").strip()

        results, trace = search_engine.search_schemes(
            query=query, category=category, verified_filter=verified_filter
        )
        categories = resource_manager.get_scheme_categories()
        verified_count = sum(1 for s in resource_manager.get_all_schemes(active_only=True) if s.get("is_verified"))
        sample_count = sum(1 for s in resource_manager.get_all_schemes(active_only=True) if not s.get("is_verified"))
        return render_template(
            "schemes.html",
            schemes=results,
            trace=trace,
            categories=categories,
            query=query,
            selected_category=category,
            selected_source=verified_filter,
            verified_count=verified_count,
            sample_count=sample_count,
        )

    # ================================================ 11. APPLICATION HISTORY
    @app.route("/applications")
    @user_required
    def applications():
        status_filter = request.args.get("status", "").strip()
        all_apps = resource_manager.get_user_applications(session["user_id"])
        if status_filter in ALLOWED_APP_STATUSES:
            filtered = [a for a in all_apps if a["status"] == status_filter]
        else:
            filtered = all_apps
            status_filter = ""
        return render_template(
            "applications.html",
            applications=filtered,
            selected_status=status_filter,
            statuses=sorted(ALLOWED_APP_STATUSES),
            total_count=len(all_apps),
        )

    # ================================================= 18. SEARCH RESULTS PAGE
    @app.route("/search")
    def search():
        ensure_indexes_ready()
        query = request.args.get("q", "").strip()
        resource_type = request.args.get("type", "all").strip().lower()
        output = search_engine.global_search(query=query, resource_type=resource_type)
        ads_stats = search_engine.get_system_stats()
        return render_template(
            "search_results.html",
            query=query,
            resource_type=resource_type,
            jobs=output["jobs"],
            trainings=output["trainings"],
            schemes=output["schemes"],
            suggestions=output["suggestions"],
            trace=output["trace"],
            ads_stats=ads_stats,
        )

    # ================================================= JSON API: AUTOCOMPLETE
    @app.route("/api/autocomplete")
    def api_autocomplete():
        ensure_indexes_ready()
        prefix = request.args.get("q", "").strip()
        scope = request.args.get("scope", "all").strip().lower()
        if not prefix:
            return jsonify({"prefix": "", "scope": scope, "suggestions": []})
        suggestions = search_engine.autocomplete(
            prefix,
            scope=scope,
            limit=app.config.get("MAX_AUTOCOMPLETE_SUGGESTIONS", 8),
        )
        return jsonify(
            {
                "prefix": prefix,
                "scope": scope,
                "count": len(suggestions),
                "data_structure": "Manual Trie (Prefix Tree)",
                "suggestions": suggestions,
            }
        )

    @app.route("/api/ads-stats")
    def api_ads_stats():
        ensure_indexes_ready()
        return jsonify(search_engine.get_system_stats())

    # ======================================================= 12. ADMIN LOGIN
    @app.route("/admin/login", methods=["GET", "POST"])
    def admin_login():
        if session.get("user_id") and session.get("role") == "admin":
            return redirect(url_for("admin_dashboard"))

        if request.method == "POST":
            identifier = request.form.get("identifier", "")
            password = request.form.get("password", "")
            user, error = authenticate_user(identifier, password, required_role="admin", db=db_manager)
            if user:
                establish_session(user)
                flash(f"Administrator signed in: {user['full_name']}", "success")
                return redirect(url_for("admin_dashboard"))
            flash(error, "danger")
        return render_template("admin/login.html")

    # =================================================== 13. ADMIN DASHBOARD
    @app.route("/admin/dashboard")
    @admin_required
    def admin_dashboard():
        ensure_indexes_ready()
        counts = resource_manager.get_dashboard_counts()
        recent_apps = resource_manager.get_all_applications()[:6]
        user_search = request.args.get("user_q", "").strip()
        users_list = resource_manager.get_all_users(search_term=user_search)
        ads_stats = search_engine.get_system_stats()
        return render_template(
            "admin/dashboard.html",
            counts=counts,
            recent_apps=recent_apps,
            users_list=users_list,
            user_search=user_search,
            ads_stats=ads_stats,
        )

    @app.route("/admin/rebuild-index", methods=["POST"])
    @admin_required
    def admin_rebuild_index():
        stats = search_engine.rebuild_indexes()
        flash(
            f"All ADS search indexes rebuilt successfully "
            f"({stats['inverted_index']['total_documents']} resources, "
            f"{stats['inverted_index']['unique_terms']} unique terms).",
            "success",
        )
        return redirect(request.referrer or url_for("admin_dashboard"))

    # ======================================================= 14. MANAGE JOBS
    @app.route("/admin/jobs", methods=["GET", "POST"])
    @admin_required
    def admin_jobs():
        if request.method == "POST":
            action = request.form.get("action", "create")
            if action == "delete":
                job_id = request.form.get("job_id", type=int)
                if job_id:
                    resource_manager.delete_job(job_id)
                    search_engine.rebuild_indexes()
                    flash("Job deleted and all ADS search indexes rebuilt.", "success")
                return redirect(url_for("admin_jobs"))

            errors, cleaned = parse_and_validate_job_form(request.form, posted_by=session.get("user_id"))
            if errors:
                for err in errors:
                    flash(err, "danger")
            else:
                if action == "update":
                    job_id = request.form.get("job_id", type=int)
                    resource_manager.update_job(job_id, cleaned)
                    flash("Job updated and ADS indexes rebuilt.", "success")
                else:
                    resource_manager.create_job(cleaned)
                    flash("New job opportunity added and ADS indexes rebuilt.", "success")
                search_engine.rebuild_indexes()
                return redirect(url_for("admin_jobs"))

        search_q = request.args.get("q", "").strip()
        jobs_list = resource_manager.get_all_jobs(active_only=False)
        if search_q:
            sl = search_q.lower()
            jobs_list = [
                j for j in jobs_list
                if sl in j["title"].lower() or sl in j["company"].lower() or sl in j["location"].lower() or sl in j["category"].lower()
            ]
        edit_id = request.args.get("edit", type=int)
        edit_job = resource_manager.get_job_by_id(edit_id) if edit_id else None
        return render_template(
            "admin/manage_jobs.html",
            jobs=jobs_list,
            edit_job=edit_job,
            search_q=search_q,
            employment_types=sorted(ALLOWED_EMPLOYMENT_TYPES),
        )

    # ======================================== 15. MANAGE TRAINING PROGRAMMES
    @app.route("/admin/training", methods=["GET", "POST"])
    @admin_required
    def admin_training():
        if request.method == "POST":
            action = request.form.get("action", "create")
            if action == "delete":
                program_id = request.form.get("program_id", type=int)
                if program_id:
                    resource_manager.delete_training(program_id)
                    search_engine.rebuild_indexes()
                    flash("Training programme deleted and ADS indexes rebuilt.", "success")
                return redirect(url_for("admin_training"))

            errors, cleaned = parse_and_validate_training_form(request.form, created_by=session.get("user_id"))
            if errors:
                for err in errors:
                    flash(err, "danger")
            else:
                if action == "update":
                    program_id = request.form.get("program_id", type=int)
                    resource_manager.update_training(program_id, cleaned)
                    flash("Training programme updated and ADS indexes rebuilt.", "success")
                else:
                    resource_manager.create_training(cleaned)
                    flash("Training programme added and ADS indexes rebuilt.", "success")
                search_engine.rebuild_indexes()
                return redirect(url_for("admin_training"))

        search_q = request.args.get("q", "").strip()
        programs = resource_manager.get_all_trainings(active_only=False)
        if search_q:
            sl = search_q.lower()
            programs = [
                p for p in programs
                if sl in p["title"].lower() or sl in p["skill_name"].lower() or sl in p["training_centre"].lower() or sl in p["location"].lower()
            ]
        edit_id = request.args.get("edit", type=int)
        edit_program = resource_manager.get_training_by_id(edit_id) if edit_id else None
        return render_template(
            "admin/manage_training.html",
            programs=programs,
            edit_program=edit_program,
            search_q=search_q,
            modes=sorted(ALLOWED_TRAINING_MODES),
        )

    # ========================================= 16. MANAGE GOVERNMENT SCHEMES
    @app.route("/admin/schemes", methods=["GET", "POST"])
    @admin_required
    def admin_schemes():
        if request.method == "POST":
            action = request.form.get("action", "create")
            if action == "delete":
                scheme_id = request.form.get("scheme_id", type=int)
                if scheme_id:
                    resource_manager.delete_scheme(scheme_id)
                    search_engine.rebuild_indexes()
                    flash("Government scheme deleted and ADS indexes rebuilt.", "success")
                return redirect(url_for("admin_schemes"))

            errors, cleaned = parse_and_validate_scheme_form(request.form)
            if errors:
                for err in errors:
                    flash(err, "danger")
            else:
                try:
                    if action == "update":
                        scheme_id = request.form.get("scheme_id", type=int)
                        resource_manager.update_scheme(scheme_id, cleaned)
                        flash("Government scheme updated and ADS indexes rebuilt.", "success")
                    else:
                        resource_manager.create_scheme(cleaned)
                        flash("Government scheme added and ADS indexes rebuilt.", "success")
                    search_engine.rebuild_indexes()
                    return redirect(url_for("admin_schemes"))
                except IntegrityError:
                    flash("A scheme with that short code already exists.", "danger")

        search_q = request.args.get("q", "").strip()
        schemes_list = resource_manager.get_all_schemes(active_only=False)
        if search_q:
            sl = search_q.lower()
            schemes_list = [
                s for s in schemes_list
                if sl in s["name"].lower() or sl in s["short_code"].lower() or sl in s["category"].lower() or sl in s["ministry"].lower()
            ]
        edit_id = request.args.get("edit", type=int)
        edit_scheme = resource_manager.get_scheme_by_id(edit_id) if edit_id else None
        return render_template(
            "admin/manage_schemes.html",
            schemes=schemes_list,
            edit_scheme=edit_scheme,
            search_q=search_q,
        )

    # =============================================== 17. MANAGE APPLICATIONS
    @app.route("/admin/applications", methods=["GET", "POST"])
    @admin_required
    def admin_applications():
        if request.method == "POST":
            application_id = request.form.get("application_id", type=int)
            new_status = request.form.get("status", "")
            remarks = request.form.get("admin_remarks", "")
            ok, msg = resource_manager.update_application_status(application_id, new_status, remarks)
            flash(msg, "success" if ok else "danger")
            return redirect(url_for("admin_applications"))

        status_filter = request.args.get("status", "").strip()
        search_q = request.args.get("q", "").strip()
        applications_list = resource_manager.get_all_applications(
            status_filter=status_filter if status_filter in ALLOWED_APP_STATUSES else "",
            search_term=search_q,
        )
        return render_template(
            "admin/manage_applications.html",
            applications=applications_list,
            statuses=["Pending", "Under Review", "Approved", "Rejected"],
            selected_status=status_filter,
            search_q=search_q,
        )

    # ======================================================== ERROR HANDLERS
    @app.errorhandler(404)
    def page_not_found(_err):
        return render_template("error.html", code=404, title="Page Not Found",
                               message="The resource or page you requested could not be located."), 404

    @app.errorhandler(500)
    def internal_server_error(_err):
        return render_template("error.html", code=500, title="Internal Server Error",
                               message="An unexpected server error occurred. Please try again shortly."), 500

    return app


app = create_app()

if __name__ == "__main__":
    port = int(os.environ.get("PORT", "5000"))
    app.run(host="0.0.0.0", port=port, debug=Config.DEBUG)
