"""Authentication, authorization, validation, and session management module."""

import re
from functools import wraps
from flask import flash, redirect, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash
from database.database import get_db


EMAIL_REGEX = re.compile(r"^[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}$")
PHONE_REGEX = re.compile(r"^[6-9]\d{9}$")
USERNAME_REGEX = re.compile(r"^[a-zA-Z0-9_]{3,30}$")


def validate_registration(full_name, email, phone, username, password, confirm_password):
    """Validate user registration fields and return a list of readable error messages."""
    errors = []
    if not full_name or len(full_name.strip()) < 2:
        errors.append("Full name must be at least 2 characters long.")
    if not email or not EMAIL_REGEX.match(email.strip()):
        errors.append("Please enter a valid email address.")
    cleaned_phone = re.sub(r"[\s\-+]", "", phone or "")
    if cleaned_phone.startswith("91") and len(cleaned_phone) == 12:
        cleaned_phone = cleaned_phone[2:]
    if not PHONE_REGEX.match(cleaned_phone):
        errors.append("Please enter a valid 10-digit Indian mobile number.")
    if not username or not USERNAME_REGEX.match(username.strip()):
        errors.append("Username must be 3-30 characters using letters, numbers, or underscores.")
    if not password or len(password) < 6:
        errors.append("Password must be at least 6 characters long.")
    if password != confirm_password:
        errors.append("Password and confirm password do not match.")
    return errors, cleaned_phone


def register_user(full_name, email, phone, username, password, confirm_password,
                  location="", qualification="", skills="", db=None):
    """Register a standard rural job seeker account with Werkzeug password hashing."""
    manager = db or get_db()
    errors, cleaned_phone = validate_registration(
        full_name, email, phone, username, password, confirm_password
    )
    if errors:
        return False, errors, None

    email_norm = email.strip().lower()
    username_norm = username.strip()

    existing = manager.execute_query(
        "SELECT user_id, email, username FROM users WHERE email = %s OR username = %s",
        (email_norm, username_norm),
        fetch_one=True,
    )
    if existing:
        if existing.get("email", "").lower() == email_norm:
            return False, ["An account with that email address already exists."], None
        return False, ["That username is already taken. Please choose another."], None

    password_hash = generate_password_hash(password)
    user_id = manager.execute_query(
        """
        INSERT INTO users
            (full_name, email, phone, username, password_hash, role, location, qualification, skills)
        VALUES (%s, %s, %s, %s, %s, 'user', %s, %s, %s)
        """,
        (
            full_name.strip(),
            email_norm,
            cleaned_phone,
            username_norm,
            password_hash,
            (location or "").strip(),
            (qualification or "").strip(),
            (skills or "").strip(),
        ),
        commit=True,
    )
    return True, ["Registration successful! You can now log in."], user_id


def authenticate_user(identifier, password, required_role=None, db=None):
    """Verify user credentials by username or email and optionally enforce role."""
    manager = db or get_db()
    if not identifier or not password:
        return None, "Please enter both username/email and password."

    ident = identifier.strip()
    user = manager.execute_query(
        """
        SELECT user_id, full_name, email, phone, username, password_hash, role,
               location, qualification, skills, created_at
        FROM users
        WHERE username = %s OR email = %s
        LIMIT 1
        """,
        (ident, ident.lower()),
        fetch_one=True,
    )
    if not user or not check_password_hash(user["password_hash"], password):
        return None, "Invalid credentials. Please check your username/email and password."

    if required_role and user["role"] != required_role:
        if required_role == "admin":
            return None, "Administrator privileges are required to sign in here."
        return None, "Please use the Administrator Login portal for admin accounts."

    return user, None


def establish_session(user):
    """Populate Flask session cleanly after authentication (preventing session fixation)."""
    session.clear()
    session.permanent = True
    session["user_id"] = user["user_id"]
    session["username"] = user["username"]
    session["full_name"] = user["full_name"]
    session["email"] = user["email"]
    session["role"] = user["role"]


def clear_session():
    """Log out the active user and clear session data."""
    session.clear()


def get_current_user(db=None):
    """Fetch the full user record for the currently logged-in session user."""
    user_id = session.get("user_id")
    if not user_id:
        return None
    manager = db or get_db()
    return manager.execute_query(
        """
        SELECT user_id, full_name, email, phone, username, role,
               location, qualification, skills, created_at, updated_at
        FROM users
        WHERE user_id = %s
        """,
        (user_id,),
        fetch_one=True,
    )


def update_user_profile(user_id, full_name, phone, location, qualification, skills, db=None):
    """Update editable profile details for the authenticated user."""
    manager = db or get_db()
    errors = []
    if not full_name or len(full_name.strip()) < 2:
        errors.append("Full name must be at least 2 characters long.")
    cleaned_phone = re.sub(r"[\s\-+]", "", phone or "")
    if cleaned_phone.startswith("91") and len(cleaned_phone) == 12:
        cleaned_phone = cleaned_phone[2:]
    if not PHONE_REGEX.match(cleaned_phone):
        errors.append("Please enter a valid 10-digit Indian mobile number.")
    if errors:
        return False, errors

    manager.execute_query(
        """
        UPDATE users
        SET full_name = %s, phone = %s, location = %s, qualification = %s, skills = %s
        WHERE user_id = %s
        """,
        (
            full_name.strip(),
            cleaned_phone,
            (location or "").strip(),
            (qualification or "").strip(),
            (skills or "").strip(),
            user_id,
        ),
        commit=True,
    )
    if session.get("user_id") == user_id:
        session["full_name"] = full_name.strip()
    return True, ["Profile updated successfully."]


def change_user_password(user_id, current_password, new_password, confirm_password, db=None):
    """Verify current password and securely store a newly hashed password."""
    manager = db or get_db()
    if not current_password or not new_password:
        return False, ["All password fields are required."]
    if len(new_password) < 6:
        return False, ["New password must be at least 6 characters long."]
    if new_password != confirm_password:
        return False, ["New password and confirm password do not match."]

    row = manager.execute_query(
        "SELECT password_hash FROM users WHERE user_id = %s",
        (user_id,),
        fetch_one=True,
    )
    if not row or not check_password_hash(row["password_hash"], current_password):
        return False, ["Current password is incorrect."]

    manager.execute_query(
        "UPDATE users SET password_hash = %s WHERE user_id = %s",
        (generate_password_hash(new_password), user_id),
        commit=True,
    )
    return True, ["Password updated successfully."]


def login_required(view_func):
    """Route decorator requiring any authenticated user."""
    @wraps(view_func)
    def wrapped(*args, **kwargs):
        if not session.get("user_id"):
            flash("Please log in to continue.", "warning")
            return redirect(url_for("login"))
        return view_func(*args, **kwargs)
    return wrapped


def user_required(view_func):
    """Route decorator requiring a logged-in standard user (or redirects admin nicely)."""
    @wraps(view_func)
    def wrapped(*args, **kwargs):
        if not session.get("user_id"):
            flash("Please log in as a job seeker to access this page.", "warning")
            return redirect(url_for("login"))
        if session.get("role") != "user":
            flash("This page is for registered job seekers. Redirected to Admin Dashboard.", "info")
            return redirect(url_for("admin_dashboard"))
        return view_func(*args, **kwargs)
    return wrapped


def admin_required(view_func):
    """Route decorator strictly protecting administrator routes."""
    @wraps(view_func)
    def wrapped(*args, **kwargs):
        if not session.get("user_id"):
            flash("Please sign in with an administrator account.", "warning")
            return redirect(url_for("admin_login"))
        if session.get("role") != "admin":
            flash("Access denied: administrator authorization required.", "danger")
            return redirect(url_for("user_dashboard"))
        return view_func(*args, **kwargs)
    return wrapped
