"""End-to-end integration tests for Flask routes, MySQL persistence, Auth, and ADS search."""

import os
import pytest
from app import create_app
from config import TestingConfig


@pytest.fixture(scope="module")
def app_instance():
    app = create_app(TestingConfig)
    yield app


@pytest.fixture
def client(app_instance):
    return app_instance.test_client()


def test_database_connectivity(app_instance):
    ok, msg = app_instance.extensions["db"].test_connection()
    assert ok is True, msg


def test_public_pages_render_cleanly(client):
    for route in ["/", "/jobs", "/jobs/1", "/training", "/training/1", "/schemes", "/search?q=Python+programming", "/login", "/register", "/admin/login"]:
        resp = client.get(route)
        assert resp.status_code == 200, f"Route {route} returned {resp.status_code}"


def test_trie_autocomplete_api(client):
    resp = client.get("/api/autocomplete?q=soft&scope=jobs")
    assert resp.status_code == 200
    payload = resp.get_json()
    texts = [item["text"] for item in payload["suggestions"]]
    assert any("Software Developer" in t for t in texts)
    assert any("Software Testing" in t for t in texts)


def test_ads_stats_api(client):
    resp = client.get("/api/ads-stats")
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["trie"]["global"]["total_phrases"] > 0
    assert data["inverted_index"]["unique_terms"] > 0
    assert data["hash_table"]["jobs"]["size"] >= 10
    assert data["max_heap"]["jobs"]["size"] >= 10


def test_registration_login_application_and_duplicate_block(client, app_instance):
    test_username = "pytest_rural_user"
    test_email = "pytest_rural@example.com"
    db = app_instance.extensions["db"]
    # Clean any leftover row from previous run
    db.execute_query("DELETE FROM users WHERE username = %s", (test_username,), commit=True)

    try:
        reg_resp = client.post(
            "/register",
            data={
                "full_name": "Pytest Rural Candidate",
                "username": test_username,
                "email": test_email,
                "phone": "9876501234",
                "location": "Erode, Tamil Nadu",
                "qualification": "MCA",
                "skills": "Python, Flask",
                "password": "Password123",
                "confirm_password": "Password123",
            },
            follow_redirects=True,
        )
        assert reg_resp.status_code == 200
        assert b"Registration successful" in reg_resp.data

        login_resp = client.post(
            "/login",
            data={"identifier": test_username, "password": "Password123"},
            follow_redirects=True,
        )
        assert login_resp.status_code == 200
        assert b"Welcome, Pytest Rural Candidate" in login_resp.data

        # Apply to job 2
        apply_resp = client.post(
            "/jobs/2/apply",
            data={"qualification_summary": "MCA Graduate", "cover_note": "Testing application flow."},
            follow_redirects=True,
        )
        assert apply_resp.status_code == 200
        assert b"submitted successfully" in apply_resp.data

        # Duplicate application MUST be blocked
        dup_resp = client.post(
            "/jobs/2/apply",
            data={"qualification_summary": "MCA Graduate", "cover_note": "Duplicate try."},
            follow_redirects=True,
        )
        assert b"already applied" in dup_resp.data

        # Non-admin MUST be blocked from admin dashboard
        admin_block = client.get("/admin/dashboard", follow_redirects=False)
        assert admin_block.status_code == 302

        client.get("/logout")
    finally:
        db.execute_query("DELETE FROM users WHERE username = %s", (test_username,), commit=True)


def test_admin_crud_and_live_index_rebuild(client, app_instance):
    admin_user = os.environ.get("ADMIN_DEFAULT_USERNAME", "admin")
    admin_pw = os.environ.get("ADMIN_DEFAULT_PASSWORD", "Admin@2026")

    login_resp = client.post(
        "/admin/login",
        data={"identifier": admin_user, "password": admin_pw},
        follow_redirects=True,
    )
    assert login_resp.status_code == 200
    assert b"Administrator Dashboard" in login_resp.data

    # Create a new unique job
    create_resp = client.post(
        "/admin/jobs",
        data={
            "action": "create",
            "title": "Biogas Plant Technician",
            "company": "GreenVillage BioEnergy",
            "category": "Renewable Energy",
            "location": "Theni, Tamil Nadu",
            "salary_min": "15000",
            "salary_max": "22000",
            "employment_type": "Full-Time",
            "vacancies": "3",
            "deadline": "2027-06-30",
            "priority_score": "88",
            "skills_required": "Biogas, Maintenance, Safety",
            "eligibility": "ITI Mechanical or 10th pass with rural energy training.",
            "description": "Operate and maintain community biogas digesters and rural power generators.",
            "is_active": "1",
        },
        follow_redirects=True,
    )
    assert create_resp.status_code == 200
    assert b"Biogas Plant Technician" in create_resp.data

    # Verify it immediately appears in Trie autocomplete AND Inverted Index search
    auto_resp = client.get("/api/autocomplete?q=biog&scope=jobs").get_json()
    assert any("Biogas Plant Technician" in item["text"] for item in auto_resp["suggestions"])

    search_resp = client.get("/search?q=Biogas")
    assert b"Biogas Plant Technician" in search_resp.data

    # Find created job ID and delete it cleanly
    db = app_instance.extensions["db"]
    created = db.execute_query(
        "SELECT job_id FROM jobs WHERE title = %s ORDER BY job_id DESC LIMIT 1",
        ("Biogas Plant Technician",),
        fetch_one=True,
    )
    assert created is not None

    del_resp = client.post(
        "/admin/jobs",
        data={"action": "delete", "job_id": str(created["job_id"])},
        follow_redirects=True,
    )
    assert del_resp.status_code == 200

    # Verify deleted job is gone from Trie and search
    auto_after = client.get("/api/autocomplete?q=biog&scope=jobs").get_json()
    assert not any("Biogas Plant Technician" in item["text"] for item in auto_after["suggestions"])
    client.get("/logout")
