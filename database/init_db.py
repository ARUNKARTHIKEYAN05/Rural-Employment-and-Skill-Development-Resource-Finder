"""Initialize the MySQL database schema and seed initial admin/demo users securely."""

import os
import sys
from werkzeug.security import generate_password_hash

# Ensure project root is importable when executed directly
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from config import Config
from database.database import DatabaseManager


def init_database(db=None):
    """Apply database/schema.sql and seed default admin/sample user accounts."""
    manager = db or DatabaseManager(Config)
    schema_path = os.path.join(PROJECT_ROOT, "database", "schema.sql")

    with open(schema_path, "r", encoding="utf-8") as fh:
        sql_script = fh.read()

    print("Applying database/schema.sql to MySQL...")
    manager.execute_sql_script(sql_script, include_db=False)
    print("Schema and seed resources created successfully.")

    seed_users(manager)
    seed_sample_applications(manager)
    ok, msg = manager.test_connection()
    print(f"Database status: {msg}")
    return ok


def seed_users(manager):
    """Insert initial administrator and sample rural applicant accounts idempotently."""
    admin_username = os.environ.get("ADMIN_DEFAULT_USERNAME", "admin")
    admin_email = os.environ.get("ADMIN_DEFAULT_EMAIL", "admin@ruralfinder.gov.demo")
    admin_password = os.environ.get("ADMIN_DEFAULT_PASSWORD", "Admin@2026")

    existing_admin = manager.execute_query(
        "SELECT user_id FROM users WHERE username = %s OR email = %s",
        (admin_username, admin_email),
        fetch_one=True,
    )
    if not existing_admin:
        manager.execute_query(
            """
            INSERT INTO users (full_name, email, phone, username, password_hash, role, location, qualification, skills)
            VALUES (%s, %s, %s, %s, %s, 'admin', %s, %s, %s)
            """,
            (
                "Portal Administrator",
                admin_email,
                "9000000001",
                admin_username,
                generate_password_hash(admin_password),
                "State Headquarters, Tamil Nadu",
                "MCA - System Administration",
                "Administration, Information Retrieval, Resource Verification",
            ),
            commit=True,
        )
        print(f"Created administrator account: username='{admin_username}'")
    else:
        print(f"Administrator account '{admin_username}' already exists.")

    demo_username = "arun_rural"
    demo_email = "arun.demo@ruralfinder.local"
    demo_password = os.environ.get("DEMO_USER_PASSWORD", "User@2026")

    existing_demo = manager.execute_query(
        "SELECT user_id FROM users WHERE username = %s OR email = %s",
        (demo_username, demo_email),
        fetch_one=True,
    )
    if not existing_demo:
        manager.execute_query(
            """
            INSERT INTO users (full_name, email, phone, username, password_hash, role, location, qualification, skills)
            VALUES (%s, %s, %s, %s, %s, 'user', %s, %s, %s)
            """,
            (
                "Arun Karthikeyan (Demo)",
                demo_email,
                "9876543210",
                demo_username,
                generate_password_hash(demo_password),
                "Coimbatore, Tamil Nadu",
                "MCA Graduate",
                "Python, Flask, MySQL, Software Testing, HTML, CSS",
            ),
            commit=True,
        )
        print(f"Created sample user account: username='{demo_username}'")


def seed_sample_applications(manager):
    """Create illustrative applications for the demo user if none exist."""
    user = manager.execute_query(
        "SELECT user_id FROM users WHERE username = %s",
        ("arun_rural",),
        fetch_one=True,
    )
    if not user:
        return

    count_row = manager.execute_query(
        "SELECT COUNT(*) AS cnt FROM applications WHERE user_id = %s",
        (user["user_id"],),
        fetch_one=True,
    )
    if count_row and count_row["cnt"] > 0:
        return

    sample_apps = [
        (user["user_id"], 1, "MCA Graduate with Python & Flask skills", "Interested in contributing to rural digital portals.", "Under Review", "Shortlisted for technical discussion."),
        (user["user_id"], 4, "Hands-on interest in rural renewable energy", "Ready to join field solar installation team in Erode.", "Pending", "Awaiting document verification."),
    ]
    for uid, jid, qual, note, status, remarks in sample_apps:
        job_exists = manager.execute_query("SELECT job_id FROM jobs WHERE job_id = %s", (jid,), fetch_one=True)
        if job_exists:
            manager.execute_query(
                """
                INSERT IGNORE INTO applications (user_id, job_id, qualification_summary, cover_note, status, admin_remarks)
                VALUES (%s, %s, %s, %s, %s, %s)
                """,
                (uid, jid, qual, note, status, remarks),
                commit=True,
            )
    print("Seeded sample applications for demo user.")


if __name__ == "__main__":
    success = init_database()
    sys.exit(0 if success else 1)
