

from typing import List, Optional
import re

from sqlalchemy.orm import Session

from app.models.resume import Resume


def _contains_skill(skills_data, target_skill: str) -> bool:
    """
    SQLite JSON column fallback filtering in Python.
    skills_data example:
    ["Python", "FastAPI", "AWS"]
    """
    if not skills_data:
        return False

    target = target_skill.lower()

    for item in skills_data:
        if str(item).lower() == target:
            return True

    return False


def _skill_score(candidate, requested_skills: List[str]) -> float:
    """
    Skill match score out of 10.
    Proportion of requested skills that candidate has.
    If no skills requested, returns 10 (neutral).
    """
    if not requested_skills:
        return 10.0

    matched_count = sum(
        1 for skill in requested_skills
        if _contains_skill(candidate.skills, skill)
    )
    return round((matched_count / len(requested_skills)) * 10, 2)


def extract_experience_years(text: str) -> float:
    """
    Extract total years of experience from resume text.
    Uses heuristic patterns to find the largest numeric value
    associated with "year(s)" or "yr(s)", often used to state
    overall experience (e.g., "5 years of experience", "10+ years").
    Returns 0 if not found.
    """
    if not text:
        return 0.0

    # Normalize whitespace
    text = " ".join(text.split())

    # Patterns to capture years
    patterns = [
        r'(\d+)\s*(?:years?|yrs?)\s*(?:of)?\s*(?:experience)?',  # "5 years experience"
        r'(\d+)\+?\s*(?:years?|yrs?)',                           # "10+ years"
        r'(?:overall|total)\s+(\d+)\s*(?:years?|yrs?)',          # "overall 5 years"
        r'(\d+)\s*(?:years?|yrs?)\s+(?:in\s+|with\s+)',          # "5 years in Python" (might be skill-specific)
    ]

    found = []
    for pat in patterns:
        matches = re.findall(pat, text, re.IGNORECASE)
        for m in matches:
            try:
                years = float(m)
                found.append(years)
            except ValueError:
                continue

    return max(found) if found else 0.0


def _experience_score(candidate_raw_text: str, min_experience: Optional[int]) -> float:
    """
    Experience score out of 10.
    If min_experience is None, returns 10 (neutral, no requirement).
    If candidate's years >= min_experience: 10.
    Else: proportional score = (candidate_years / min_experience) * 10.
    """
    if min_experience is None:
        return 10.0

    candidate_years = extract_experience_years(candidate_raw_text or "")

    if candidate_years >= min_experience:
        return 10.0

    if candidate_years == 0:
        return 0.0

    return round((candidate_years / min_experience) * 10, 2)


def _location_score(candidate_raw_text: str, location: Optional[str]) -> float:
    """
    Location score out of 10.
    If location is None, returns 0 (not counted; will be excluded from average).
    If location string is found in candidate text: 10, else 0.
    """
    if location is None:
        return 0.0  # will be excluded from average divisor

    text = (candidate_raw_text or "").lower()
    return 10.0 if location.lower() in text else 0.0


def search_candidates(
    db: Session,
    skills: Optional[List[str]] = None,
    min_experience: Optional[int] = None,
    location: Optional[str] = None,
    limit: int = 10,
    sort_by: str = "score_desc"
):
    """
    Candidate search with multi-criteria scoring:
    - Skill score: proportion of requested skills matched (0–10)
    - Experience score: candidate's years vs min_experience (0–10)
    - Location score: 10 if location matches, 0 otherwise (only if location filter provided)

    Final score = average of applicable scores.
    - Skills are also used as a filter: at least one skill must match if skills list is non-empty.
    - Location is a hard filter when provided: candidate must mention location to be included.
    - min_experience is NOT a filter; it's a scoring parameter only.
    """

    candidates = db.query(Resume).all()
    results = []

    for candidate in candidates:
        # --- Skill filter: require at least one match if skills requested ---
        if skills:
            if not any(_contains_skill(candidate.skills, s) for s in skills):
                continue

        # --- Location filter: must contain location if specified ---
        if location:
            text_lower = (candidate.raw_text or "").lower()
            if location.lower() not in text_lower:
                continue

        # --- Compute component scores ---
        s_score = _skill_score(candidate, skills or [])
        e_score = _experience_score(candidate.raw_text, min_experience)
        l_score = _location_score(candidate.raw_text, location)

        # --- Compute weighted average (only include dimensions that are "active") ---
        total = 0.0
        count = 0

        total += s_score; count += 1
        if min_experience is not None:
            total += e_score; count += 1
        if location is not None:
            total += l_score; count += 1

        final_score = round(total / count, 2) if count > 0 else 0.0

        results.append({
            "resume_id": candidate.id,
            "filename": candidate.filename,
            "skills": candidate.skills,
            "score": final_score,
            "skill_score": s_score,
            "experience_score": e_score if min_experience is not None else None,
            "location_score": l_score if location is not None else None,
        })

    # --- Sorting ---
    if sort_by == "score_desc":
        results.sort(key=lambda x: x["score"], reverse=True)

    return results[:limit]

