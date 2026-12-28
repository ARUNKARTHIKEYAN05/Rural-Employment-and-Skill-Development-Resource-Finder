"""Administrator validation and management helper functions."""

from datetime import datetime
from urllib.parse import urlparse


ALLOWED_EMPLOYMENT_TYPES = {"Full-Time", "Part-Time", "Contract", "Apprenticeship", "Seasonal"}
ALLOWED_TRAINING_MODES = {"Offline", "Online", "Hybrid"}
ALLOWED_APP_STATUSES = {"Pending", "Under Review", "Approved", "Rejected"}


def _is_valid_url(url):
    if not url:
        return True
    parsed = urlparse(url.strip())
    return parsed.scheme in ("http", "https") and bool(parsed.netloc)


def parse_and_validate_job_form(form, posted_by=None):
    """Validate admin job create/edit form and return (errors, cleaned_data)."""
    errors = []
    title = (form.get("title") or "").strip()
    company = (form.get("company") or "").strip()
    category = (form.get("category") or "").strip()
    location = (form.get("location") or "").strip()
    employment_type = (form.get("employment_type") or "Full-Time").strip()
    description = (form.get("description") or "").strip()
    eligibility = (form.get("eligibility") or "").strip()
    skills_required = (form.get("skills_required") or "").strip()
    deadline_str = (form.get("deadline") or "").strip()
    is_verified = 1 if form.get("is_verified") in ("1", "on", "true") else 0
    is_active = 1 if form.get("is_active", "1") in ("1", "on", "true") else 0

    if len(title) < 2:
        errors.append("Job title is required.")
    if len(company) < 2:
        errors.append("Company/employer name is required.")
    if not category:
        errors.append("Job category is required.")
    if not location:
        errors.append("Location is required.")
    if employment_type not in ALLOWED_EMPLOYMENT_TYPES:
        errors.append("Select a valid employment type.")
    if len(description) < 15:
        errors.append("Job description must be at least 15 characters.")
    if not eligibility:
        errors.append("Eligibility criteria is required.")

    try:
        salary_min = float(form.get("salary_min") or 0)
        salary_max = float(form.get("salary_max") or 0)
        if salary_min < 0 or salary_max < 0:
            errors.append("Salary values cannot be negative.")
        if salary_max < salary_min:
            errors.append("Maximum salary must be greater than or equal to minimum salary.")
    except ValueError:
        salary_min, salary_max = 0.0, 0.0
        errors.append("Salary fields must be valid numbers.")

    try:
        vacancies = int(form.get("vacancies") or 1)
        if vacancies < 1:
            errors.append("Vacancies must be at least 1.")
    except ValueError:
        vacancies = 1
        errors.append("Vacancies must be a whole number.")

    try:
        priority_score = float(form.get("priority_score") or 50.0)
        priority_score = max(0.0, min(100.0, priority_score))
    except ValueError:
        priority_score = 50.0
        errors.append("Priority score must be a number between 0 and 100.")

    deadline = None
    try:
        deadline = datetime.strptime(deadline_str, "%Y-%m-%d").strftime("%Y-%m-%d")
    except ValueError:
        errors.append("Please provide a valid application deadline date (YYYY-MM-DD).")

    data_source = (
        "Verified Official Opportunity" if is_verified else "Sample Demonstration Record"
    )
    cleaned = {
        "title": title,
        "company": company,
        "category": category,
        "location": location,
        "salary_min": salary_min,
        "salary_max": salary_max,
        "employment_type": employment_type,
        "description": description,
        "eligibility": eligibility,
        "skills_required": skills_required,
        "vacancies": vacancies,
        "deadline": deadline,
        "priority_score": priority_score,
        "is_verified": is_verified,
        "data_source": data_source,
        "is_active": is_active,
        "posted_by": posted_by,
    }
    return errors, cleaned


def parse_and_validate_training_form(form, created_by=None):
    """Validate admin training programme form and return (errors, cleaned_data)."""
    errors = []
    title = (form.get("title") or "").strip()
    skill_name = (form.get("skill_name") or "").strip()
    training_centre = (form.get("training_centre") or "").strip()
    location = (form.get("location") or "").strip()
    duration = (form.get("duration") or "").strip()
    mode = (form.get("mode") or "Offline").strip()
    fees = (form.get("fees") or "Free").strip()
    description = (form.get("description") or "").strip()
    eligibility = (form.get("eligibility") or "").strip()
    certification = (form.get("certification") or "").strip()
    official_link = (form.get("official_link") or "").strip()
    start_date = (form.get("start_date") or "").strip()
    is_verified = 1 if form.get("is_verified") in ("1", "on", "true") else 0
    is_active = 1 if form.get("is_active", "1") in ("1", "on", "true") else 0

    if len(title) < 2:
        errors.append("Programme title is required.")
    if not skill_name:
        errors.append("Skill name is required.")
    if not training_centre:
        errors.append("Training centre name is required.")
    if not location:
        errors.append("Location is required.")
    if not duration:
        errors.append("Course duration is required.")
    if mode not in ALLOWED_TRAINING_MODES:
        errors.append("Select a valid training mode.")
    if len(description) < 15:
        errors.append("Programme description must be at least 15 characters.")
    if not eligibility:
        errors.append("Eligibility requirement is required.")
    if official_link and not _is_valid_url(official_link):
        errors.append("Official link must start with http:// or https://.")

    formatted_date = None
    if start_date:
        try:
            formatted_date = datetime.strptime(start_date, "%Y-%m-%d").strftime("%Y-%m-%d")
        except ValueError:
            errors.append("Start date must be a valid date (YYYY-MM-DD).")

    data_source = (
        "Verified Official Training Centre" if is_verified else "Sample Demonstration Record"
    )
    cleaned = {
        "title": title,
        "skill_name": skill_name,
        "training_centre": training_centre,
        "location": location,
        "duration": duration,
        "mode": mode,
        "fees": fees,
        "description": description,
        "eligibility": eligibility,
        "certification": certification,
        "official_link": official_link,
        "start_date": formatted_date,
        "is_verified": is_verified,
        "data_source": data_source,
        "is_active": is_active,
        "created_by": created_by,
    }
    return errors, cleaned


def parse_and_validate_scheme_form(form):
    """Validate admin government scheme form and return (errors, cleaned_data)."""
    errors = []
    name = (form.get("name") or "").strip()
    short_code = (form.get("short_code") or "").strip().upper()
    ministry = (form.get("ministry") or "").strip()
    category = (form.get("category") or "").strip()
    description = (form.get("description") or "").strip()
    eligibility = (form.get("eligibility") or "").strip()
    benefits = (form.get("benefits") or "").strip()
    how_to_apply = (form.get("how_to_apply") or "").strip()
    official_url = (form.get("official_url") or "").strip()
    is_verified = 1 if form.get("is_verified") in ("1", "on", "true") else 0
    is_active = 1 if form.get("is_active", "1") in ("1", "on", "true") else 0
    last_verified_date = (form.get("last_verified_date") or "").strip()

    if len(name) < 3:
        errors.append("Scheme name is required.")
    if not short_code:
        errors.append("Short code is required (e.g., MGNREGA, PMKVY).")
    if not ministry:
        errors.append("Ministry / department name is required.")
    if not category:
        errors.append("Scheme category is required.")
    if len(description) < 15:
        errors.append("Scheme description must be at least 15 characters.")
    if not eligibility:
        errors.append("Eligibility criteria is required.")
    if not benefits:
        errors.append("Benefits description is required.")
    if not how_to_apply:
        errors.append("How to apply instructions are required.")
    if not official_url or not _is_valid_url(official_url):
        errors.append("Please provide a valid official URL starting with http:// or https://.")

    formatted_date = None
    if last_verified_date:
        try:
            formatted_date = datetime.strptime(last_verified_date, "%Y-%m-%d").strftime("%Y-%m-%d")
        except ValueError:
            errors.append("Verification date must be valid (YYYY-MM-DD).")

    data_source = (
        "Verified Official Government Scheme" if is_verified else "Sample Demonstration Record"
    )
    cleaned = {
        "name": name,
        "short_code": short_code,
        "ministry": ministry,
        "category": category,
        "description": description,
        "eligibility": eligibility,
        "benefits": benefits,
        "how_to_apply": how_to_apply,
        "official_url": official_url,
        "is_verified": is_verified,
        "data_source": data_source,
        "last_verified_date": formatted_date,
        "is_active": is_active,
    }
    return errors, cleaned
