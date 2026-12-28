"""Parameterized MySQL data-access layer for jobs, training, schemes, and applications."""

from mysql.connector import IntegrityError
from database.database import get_db


class ResourceManager:
    """Provides CRUD and filter operations over MySQL tables."""

    def __init__(self, db=None):
        self.db = db or get_db()

    # ------------------------------------------------------------------ JOBS
    def get_all_jobs(self, active_only=True):
        query = "SELECT * FROM jobs"
        params = ()
        if active_only:
            query += " WHERE is_active = 1"
        query += " ORDER BY priority_score DESC, created_at DESC"
        return self.db.execute_query(query, params, fetch_all=True) or []

    def get_job_by_id(self, job_id):
        return self.db.execute_query(
            "SELECT * FROM jobs WHERE job_id = %s",
            (job_id,),
            fetch_one=True,
        )

    def get_job_filters(self):
        categories = self.db.execute_query(
            "SELECT DISTINCT category FROM jobs WHERE is_active = 1 ORDER BY category",
            fetch_all=True,
        ) or []
        locations = self.db.execute_query(
            "SELECT DISTINCT location FROM jobs WHERE is_active = 1 ORDER BY location",
            fetch_all=True,
        ) or []
        return {
            "categories": [r["category"] for r in categories],
            "locations": [r["location"] for r in locations],
        }

    def create_job(self, data):
        return self.db.execute_query(
            """
            INSERT INTO jobs
                (title, company, category, location, salary_min, salary_max,
                 employment_type, description, eligibility, skills_required,
                 vacancies, deadline, priority_score, is_verified, data_source,
                 is_active, posted_by)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (
                data["title"],
                data["company"],
                data["category"],
                data["location"],
                data["salary_min"],
                data["salary_max"],
                data["employment_type"],
                data["description"],
                data["eligibility"],
                data["skills_required"],
                data["vacancies"],
                data["deadline"],
                data["priority_score"],
                data["is_verified"],
                data["data_source"],
                data.get("is_active", 1),
                data.get("posted_by"),
            ),
            commit=True,
        )

    def update_job(self, job_id, data):
        return self.db.execute_query(
            """
            UPDATE jobs
            SET title = %s, company = %s, category = %s, location = %s,
                salary_min = %s, salary_max = %s, employment_type = %s,
                description = %s, eligibility = %s, skills_required = %s,
                vacancies = %s, deadline = %s, priority_score = %s,
                is_verified = %s, data_source = %s, is_active = %s
            WHERE job_id = %s
            """,
            (
                data["title"],
                data["company"],
                data["category"],
                data["location"],
                data["salary_min"],
                data["salary_max"],
                data["employment_type"],
                data["description"],
                data["eligibility"],
                data["skills_required"],
                data["vacancies"],
                data["deadline"],
                data["priority_score"],
                data["is_verified"],
                data["data_source"],
                data.get("is_active", 1),
                job_id,
            ),
            commit=True,
        )

    def delete_job(self, job_id):
        return self.db.execute_query(
            "DELETE FROM jobs WHERE job_id = %s",
            (job_id,),
            commit=True,
        )

    # ----------------------------------------------------- TRAINING PROGRAMS
    def get_all_trainings(self, active_only=True):
        query = "SELECT * FROM training_programs"
        if active_only:
            query += " WHERE is_active = 1"
        query += " ORDER BY created_at DESC, program_id DESC"
        return self.db.execute_query(query, fetch_all=True) or []

    def get_training_by_id(self, program_id):
        return self.db.execute_query(
            "SELECT * FROM training_programs WHERE program_id = %s",
            (program_id,),
            fetch_one=True,
        )

    def get_training_filters(self):
        locations = self.db.execute_query(
            "SELECT DISTINCT location FROM training_programs WHERE is_active = 1 ORDER BY location",
            fetch_all=True,
        ) or []
        centres = self.db.execute_query(
            "SELECT DISTINCT training_centre FROM training_programs WHERE is_active = 1 ORDER BY training_centre",
            fetch_all=True,
        ) or []
        skills = self.db.execute_query(
            "SELECT DISTINCT skill_name FROM training_programs WHERE is_active = 1 ORDER BY skill_name",
            fetch_all=True,
        ) or []
        return {
            "locations": [r["location"] for r in locations],
            "centres": [r["training_centre"] for r in centres],
            "skills": [r["skill_name"] for r in skills],
        }

    def create_training(self, data):
        return self.db.execute_query(
            """
            INSERT INTO training_programs
                (title, skill_name, training_centre, location, duration, mode, fees,
                 description, eligibility, certification, official_link, start_date,
                 is_verified, data_source, is_active, created_by)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (
                data["title"],
                data["skill_name"],
                data["training_centre"],
                data["location"],
                data["duration"],
                data["mode"],
                data["fees"],
                data["description"],
                data["eligibility"],
                data["certification"],
                data["official_link"],
                data["start_date"] or None,
                data["is_verified"],
                data["data_source"],
                data.get("is_active", 1),
                data.get("created_by"),
            ),
            commit=True,
        )

    def update_training(self, program_id, data):
        return self.db.execute_query(
            """
            UPDATE training_programs
            SET title = %s, skill_name = %s, training_centre = %s, location = %s,
                duration = %s, mode = %s, fees = %s, description = %s,
                eligibility = %s, certification = %s, official_link = %s,
                start_date = %s, is_verified = %s, data_source = %s, is_active = %s
            WHERE program_id = %s
            """,
            (
                data["title"],
                data["skill_name"],
                data["training_centre"],
                data["location"],
                data["duration"],
                data["mode"],
                data["fees"],
                data["description"],
                data["eligibility"],
                data["certification"],
                data["official_link"],
                data["start_date"] or None,
                data["is_verified"],
                data["data_source"],
                data.get("is_active", 1),
                program_id,
            ),
            commit=True,
        )

    def delete_training(self, program_id):
        return self.db.execute_query(
            "DELETE FROM training_programs WHERE program_id = %s",
            (program_id,),
            commit=True,
        )

    # ---------------------------------------------------- GOVERNMENT SCHEMES
    def get_all_schemes(self, active_only=True):
        query = "SELECT * FROM government_schemes"
        if active_only:
            query += " WHERE is_active = 1"
        query += " ORDER BY is_verified DESC, name ASC"
        return self.db.execute_query(query, fetch_all=True) or []

    def get_scheme_by_id(self, scheme_id):
        return self.db.execute_query(
            "SELECT * FROM government_schemes WHERE scheme_id = %s",
            (scheme_id,),
            fetch_one=True,
        )

    def get_scheme_categories(self):
        rows = self.db.execute_query(
            "SELECT DISTINCT category FROM government_schemes WHERE is_active = 1 ORDER BY category",
            fetch_all=True,
        ) or []
        return [r["category"] for r in rows]

    def create_scheme(self, data):
        return self.db.execute_query(
            """
            INSERT INTO government_schemes
                (name, short_code, ministry, category, description, eligibility,
                 benefits, how_to_apply, official_url, is_verified, data_source,
                 last_verified_date, is_active)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (
                data["name"],
                data["short_code"],
                data["ministry"],
                data["category"],
                data["description"],
                data["eligibility"],
                data["benefits"],
                data["how_to_apply"],
                data["official_url"],
                data["is_verified"],
                data["data_source"],
                data["last_verified_date"] or None,
                data.get("is_active", 1),
            ),
            commit=True,
        )

    def update_scheme(self, scheme_id, data):
        return self.db.execute_query(
            """
            UPDATE government_schemes
            SET name = %s, short_code = %s, ministry = %s, category = %s,
                description = %s, eligibility = %s, benefits = %s,
                how_to_apply = %s, official_url = %s, is_verified = %s,
                data_source = %s, last_verified_date = %s, is_active = %s
            WHERE scheme_id = %s
            """,
            (
                data["name"],
                data["short_code"],
                data["ministry"],
                data["category"],
                data["description"],
                data["eligibility"],
                data["benefits"],
                data["how_to_apply"],
                data["official_url"],
                data["is_verified"],
                data["data_source"],
                data["last_verified_date"] or None,
                data.get("is_active", 1),
                scheme_id,
            ),
            commit=True,
        )

    def delete_scheme(self, scheme_id):
        return self.db.execute_query(
            "DELETE FROM government_schemes WHERE scheme_id = %s",
            (scheme_id,),
            commit=True,
        )

    # ---------------------------------------------------------- APPLICATIONS
    def has_user_applied(self, user_id, job_id):
        row = self.db.execute_query(
            "SELECT application_id FROM applications WHERE user_id = %s AND job_id = %s",
            (user_id, job_id),
            fetch_one=True,
        )
        return row is not None

    def submit_application(self, user_id, job_id, qualification_summary="", cover_note=""):
        if self.has_user_applied(user_id, job_id):
            return False, "You have already applied for this job opportunity."

        job = self.get_job_by_id(job_id)
        if not job or not job.get("is_active"):
            return False, "This job opportunity is no longer available."

        try:
            self.db.execute_query(
                """
                INSERT INTO applications (user_id, job_id, qualification_summary, cover_note, status)
                VALUES (%s, %s, %s, %s, 'Pending')
                """,
                (
                    user_id,
                    job_id,
                    (qualification_summary or "").strip(),
                    (cover_note or "").strip(),
                ),
                commit=True,
            )
            return True, "Your job application has been submitted successfully!"
        except IntegrityError:
            return False, "Duplicate application blocked: you have already applied for this job."

    def get_user_applications(self, user_id):
        return self.db.execute_query(
            """
            SELECT a.*, j.title AS job_title, j.company, j.location, j.category,
                   j.salary_min, j.salary_max, j.deadline
            FROM applications a
            INNER JOIN jobs j ON a.job_id = j.job_id
            WHERE a.user_id = %s
            ORDER BY a.applied_at DESC
            """,
            (user_id,),
            fetch_all=True,
        ) or []

    def get_all_applications(self, status_filter="", search_term=""):
        query = """
            SELECT a.*, u.full_name AS applicant_name, u.email AS applicant_email,
                   u.phone AS applicant_phone, u.location AS applicant_location,
                   u.username AS applicant_username,
                   j.title AS job_title, j.company, j.location AS job_location
            FROM applications a
            INNER JOIN users u ON a.user_id = u.user_id
            INNER JOIN jobs j ON a.job_id = j.job_id
            WHERE 1=1
        """
        params = []
        if status_filter:
            query += " AND a.status = %s"
            params.append(status_filter)
        if search_term:
            like = f"%{search_term.strip()}%"
            query += " AND (u.full_name LIKE %s OR j.title LIKE %s OR j.company LIKE %s)"
            params.extend([like, like, like])
        query += " ORDER BY a.applied_at DESC"
        return self.db.execute_query(query, tuple(params), fetch_all=True) or []

    def update_application_status(self, application_id, status, remarks=""):
        valid = {"Pending", "Under Review", "Approved", "Rejected"}
        if status not in valid:
            return False, "Invalid application status."
        rows = self.db.execute_query(
            "UPDATE applications SET status = %s, admin_remarks = %s WHERE application_id = %s",
            (status, (remarks or "").strip(), application_id),
            commit=True,
        )
        if rows == 0:
            return False, "Application record not found."
        return True, f"Application status updated to '{status}'."

    # ----------------------------------------------------------------- USERS
    def get_all_users(self, search_term=""):
        query = """
            SELECT u.user_id, u.full_name, u.email, u.phone, u.username, u.role,
                   u.location, u.qualification, u.skills, u.created_at,
                   COUNT(a.application_id) AS application_count
            FROM users u
            LEFT JOIN applications a ON u.user_id = a.user_id
            WHERE 1=1
        """
        params = []
        if search_term:
            like = f"%{search_term.strip()}%"
            query += " AND (u.full_name LIKE %s OR u.username LIKE %s OR u.email LIKE %s OR u.location LIKE %s)"
            params.extend([like, like, like, like])
        query += " GROUP BY u.user_id ORDER BY u.created_at DESC"
        return self.db.execute_query(query, tuple(params), fetch_all=True) or []

    def get_dashboard_counts(self):
        stats = {}
        queries = {
            "total_users": "SELECT COUNT(*) AS cnt FROM users WHERE role = 'user'",
            "total_admins": "SELECT COUNT(*) AS cnt FROM users WHERE role = 'admin'",
            "total_jobs": "SELECT COUNT(*) AS cnt FROM jobs WHERE is_active = 1",
            "total_trainings": "SELECT COUNT(*) AS cnt FROM training_programs WHERE is_active = 1",
            "total_schemes": "SELECT COUNT(*) AS cnt FROM government_schemes WHERE is_active = 1",
            "verified_schemes": "SELECT COUNT(*) AS cnt FROM government_schemes WHERE is_active = 1 AND is_verified = 1",
            "total_applications": "SELECT COUNT(*) AS cnt FROM applications",
            "pending_applications": "SELECT COUNT(*) AS cnt FROM applications WHERE status = 'Pending'",
            "under_review_applications": "SELECT COUNT(*) AS cnt FROM applications WHERE status = 'Under Review'",
            "approved_applications": "SELECT COUNT(*) AS cnt FROM applications WHERE status = 'Approved'",
            "rejected_applications": "SELECT COUNT(*) AS cnt FROM applications WHERE status = 'Rejected'",
        }
        for key, sql in queries.items():
            row = self.db.execute_query(sql, fetch_one=True)
            stats[key] = row["cnt"] if row else 0
        return stats
