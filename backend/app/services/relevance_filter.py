from dataclasses import dataclass, field
import re
from typing import Any, Dict, List, Optional


def _clean(value: Any) -> str:
    return re.sub(r"\s+", " ", str(value or "")).strip().casefold()


def _as_strings(value: Any) -> List[str]:
    if not value:
        return []
    if isinstance(value, str):
        return [value]
    if isinstance(value, list):
        return [str(item) for item in value if item]
    return []


def _education_text(value: Any) -> str:
    if isinstance(value, list):
        parts = []
        for item in value:
            if isinstance(item, dict):
                parts.extend(str(part) for part in item.values() if part)
            elif item:
                parts.append(str(item))
        return _clean(" ".join(parts))
    return _clean(value)


def _experience_band(value: Optional[str]) -> Optional[tuple[int, int]]:
    level = _clean(value)
    if any(term in level for term in ("intern", "student", "fresher", "entry", "junior")):
        return 0, 2
    if any(term in level for term in ("associate", "mid", "intermediate")):
        return 2, 5
    if any(term in level for term in ("senior", "staff", "lead", "principal")):
        return 5, 20
    return None


def _experience_fit(requirement: Optional[str], level: Optional[str]) -> Optional[bool]:
    if not requirement:
        return None
    band = _experience_band(level)
    if not band:
        return None
    text = _clean(requirement)
    years = re.search(r"(\d+)\s*(?:\+|or more)?\s*(?:years?|yrs?)", text)
    if years:
        required_years = int(years.group(1))
        if band[0] >= required_years:
            return True
        if band[1] < required_years:
            return False
        return None
    required_band = _experience_band(text)
    if required_band:
        if band[0] >= required_band[0]:
            return True
        if band[1] < required_band[0]:
            return False
    return None


_ROLE_LEVEL_TOKENS = {
    "associate", "entry", "intern", "junior", "lead", "mid", "principal",
    "senior", "staff", "ii", "iii", "iv", "v", "1", "2", "3", "4", "5",
}
_GENERIC_ROLE_TOKENS = {
    "analyst", "associate", "developer", "engineer", "manager", "specialist",
    "software", "staff", "senior", "junior", "lead", "principal",
}
_MANAGEMENT_ROLE_TOKENS = {"director", "head", "manager", "vp"}


def _role_tokens(value: Any) -> set[str]:
    return {
        token
        for token in re.findall(r"[a-z0-9+#.]+", _clean(value))
        if token not in _ROLE_LEVEL_TOKENS
    }


def _role_matches(title: str, preference: str) -> bool:
    normalized_title, normalized_preference = _clean(title), _clean(preference)
    if not normalized_title or not normalized_preference:
        return False
    if normalized_preference in normalized_title or normalized_title in normalized_preference:
        return True

    title_tokens = _role_tokens(normalized_title)
    preference_tokens = _role_tokens(normalized_preference)
    title_management = title_tokens & _MANAGEMENT_ROLE_TOKENS
    preference_management = preference_tokens & _MANAGEMENT_ROLE_TOKENS
    if title_management != preference_management:
        return False
    shared = title_tokens & preference_tokens
    if len(shared) >= 2 and len(shared) / max(len(preference_tokens), 1) >= 0.6:
        return True
    return len(shared) == 1 and next(iter(shared)) not in _GENERIC_ROLE_TOKENS


_PROGRAMMING_LANGUAGES = {
    "c", "c++", "c#", "go", "java", "javascript", "kotlin", "php", "python",
    "ruby", "rust", "scala", "swift", "typescript",
}


def _skill_evidence(requirement: str, candidate_skills: set[str]) -> Optional[str]:
    normalized = _clean(requirement)
    if normalized in candidate_skills:
        return normalized
    if normalized in {"programming", "programming language", "programming languages", "coding"}:
        return next((skill for skill in sorted(candidate_skills) if skill in _PROGRAMMING_LANGUAGES), None)
    return None


def _education_fit(requirement: Optional[str], education: Any) -> Optional[bool]:
    if not requirement:
        return None
    actual = _education_text(education)
    if not actual:
        return None
    requested = _clean(requirement)
    degree_groups = (
        ("bachelor", "b.s", "bs ", "b.sc", "btech", "b.tech", "undergraduate"),
        ("master", "m.s", "ms ", "m.sc", "mba", "mtech", "m.tech", "graduate degree"),
        ("doctor", "ph.d", "phd", "doctoral"),
    )
    for group in degree_groups:
        if any(term in requested for term in group):
            return any(term in actual for term in group)
    requested_tokens = [token for token in requested.split() if len(token) > 3]
    return any(token in actual for token in requested_tokens) if requested_tokens else None


@dataclass
class FilterCriteria:
    min_match_score: int = 0
    preferred_skills: List[str] = field(default_factory=list)
    preferred_job_titles: List[str] = field(default_factory=list)
    target_industries: List[str] = field(default_factory=list)
    preferred_locations: List[str] = field(default_factory=list)
    remote_preference: Optional[str] = None
    employment_type: Optional[str] = None
    experience_level: Optional[str] = None
    education: Any = None
    excluded_roles: List[str] = field(default_factory=list)
    excluded_companies: List[str] = field(default_factory=list)

    @classmethod
    def from_candidate(cls, candidate: Dict[str, Any]) -> "FilterCriteria":
        profile = candidate.get("profile") or {}
        preferences = candidate.get("preferences") or {}
        return cls(
            min_match_score=max(0, min(100, int(preferences.get("min_match_score") or 0))),
            preferred_skills=list(dict.fromkeys(
                _as_strings(profile.get("skills"))
                + _as_strings(profile.get("programming_languages"))
                + _as_strings(profile.get("frameworks"))
                + _as_strings(profile.get("certifications"))
                + _as_strings(candidate.get("resume_skills"))
            )),
            preferred_job_titles=list(dict.fromkeys(
                _as_strings(preferences.get("preferred_job_titles"))
                + _as_strings(profile.get("preferred_job_titles"))
            )),
            target_industries=list(dict.fromkeys(
                _as_strings(preferences.get("target_industries"))
                + _as_strings(profile.get("target_industries"))
            )),
            preferred_locations=list(dict.fromkeys(
                _as_strings(preferences.get("preferred_locations"))
                + _as_strings(profile.get("preferred_locations"))
            )),
            remote_preference=preferences.get("remote_preference") or profile.get("remote_preference"),
            employment_type=preferences.get("employment_type") or profile.get("employment_type"),
            experience_level=preferences.get("experience_level") or profile.get("experience_level"),
            education=profile.get("education"),
            excluded_roles=list(dict.fromkeys(
                _as_strings(preferences.get("excluded_roles")) + _as_strings(profile.get("excluded_roles"))
            )),
            excluded_companies=list(dict.fromkeys(
                _as_strings(preferences.get("excluded_companies")) + _as_strings(profile.get("excluded_companies"))
            )),
        )


@dataclass
class FilterResult:
    opportunity_id: str
    match_score: Optional[int]
    skill_matches: List[str] = field(default_factory=list)
    skill_gaps: List[str] = field(default_factory=list)
    experience_match: Optional[bool] = None
    education_match: Optional[bool] = None
    location_match: Optional[bool] = None
    work_mode_match: Optional[bool] = None
    employment_type_match: Optional[bool] = None
    eligibility_status: str = "needs_review"
    meets_minimum: bool = False
    score_breakdown: Dict[str, int] = field(default_factory=dict)
    explanation: str = ""


class RelevanceFilter:
    """Deterministic, explainable opportunity scoring from profile evidence."""

    def __init__(self, criteria: Optional[FilterCriteria] = None):
        self.criteria = criteria or FilterCriteria()

    def filter_opportunity(self, opportunity: Dict[str, Any], resume: Dict[str, Any]) -> FilterResult:
        candidate_skills = {
            _clean(skill)
            for skill in _as_strings(resume.get("skills"))
            if _clean(skill)
        }
        required_skills = list(dict.fromkeys(
            skill.strip()
            for skill in _as_strings(opportunity.get("required_skills"))
            if skill.strip()
        ))
        preferred_skills = list(dict.fromkeys(
            skill.strip()
            for skill in self.criteria.preferred_skills
            if skill.strip()
        ))
        skill_evidence = {
            skill: _skill_evidence(skill, candidate_skills)
            for skill in required_skills
        }
        skill_matches = [skill for skill, evidence in skill_evidence.items() if evidence]
        skill_gaps = [skill for skill, evidence in skill_evidence.items() if not evidence]
        if not required_skills:
            skill_matches = [skill for skill in preferred_skills if _clean(skill) in candidate_skills]

        score_breakdown: Dict[str, int] = {}
        explanations: List[str] = []
        weighted_score = 0.0
        available_weight = 0
        review_required = False

        if required_skills and candidate_skills:
            skill_score = round(100 * len(skill_matches) / len(required_skills))
            score_breakdown["skills"] = skill_score
            weighted_score += skill_score * 35
            available_weight += 35
            explanations.append(f"Skills: {len(skill_matches)} of {len(required_skills)} listed requirements found in your profile.")
            if skill_matches:
                evidence = [f"{skill} ({skill_evidence[skill]})" for skill in skill_matches[:5]]
                explanations.append(f"Supported by profile skills: {', '.join(evidence)}.")
            if skill_gaps:
                explanations.append(f"Missing listed skills: {', '.join(skill_gaps[:5])}.")
        elif required_skills:
            explanations.append("Add skills to your profile or resume to calculate skill fit.")

        title = _clean(opportunity.get("title"))
        role_preferences = [_clean(item) for item in self.criteria.preferred_job_titles if _clean(item)]
        if role_preferences and title:
            role_match = any(_role_matches(title, pref) for pref in role_preferences)
            role_score = 100 if role_match else 0
            score_breakdown["role"] = role_score
            weighted_score += role_score * 20
            available_weight += 20
            explanations.append("Role matches a target title." if role_match else "Role does not match your target titles.")

        experience_match = _experience_fit(
            opportunity.get("experience_requirements"),
            self.criteria.experience_level,
        )
        if experience_match is not None:
            experience_score = 100 if experience_match else 0
            score_breakdown["experience"] = experience_score
            weighted_score += experience_score * 5
            available_weight += 5
            explanations.append("Experience level appears to meet the listing." if experience_match else "Experience level may be below the listing requirement; review before applying.")
            review_required = review_required or not experience_match
        elif opportunity.get("experience_requirements"):
            review_required = True
            explanations.append("Experience requirement needs a manual review.")

        education_match = _education_fit(opportunity.get("education_requirements"), self.criteria.education)
        if education_match is not None:
            education_score = 100 if education_match else 0
            score_breakdown["education"] = education_score
            weighted_score += education_score * 5
            available_weight += 5
            explanations.append("Education appears to meet the listing." if education_match else "Education differs from the listing requirement; review before applying.")
            review_required = review_required or not education_match
        elif opportunity.get("education_requirements"):
            review_required = True
            explanations.append("Education requirement needs a manual review.")

        location = _clean(opportunity.get("location"))
        location_preferences = [_clean(item) for item in self.criteria.preferred_locations if _clean(item)]
        if location_preferences and location:
            location_match = any(pref in location or location in pref for pref in location_preferences)
            location_score = 100 if location_match else 0
            score_breakdown["location"] = location_score
            weighted_score += location_score * 10
            available_weight += 10
            explanations.append("Location matches your preferences." if location_match else "Location differs from your preferences.")
            review_required = review_required or not location_match
        else:
            location_match = None

        work_mode = _clean(opportunity.get("work_mode"))
        remote_preference = _clean(self.criteria.remote_preference)
        if remote_preference and remote_preference != "any" and work_mode:
            work_mode_match = remote_preference == work_mode
            mode_score = 100 if work_mode_match else 0
            score_breakdown["work_mode"] = mode_score
            weighted_score += mode_score * 10
            available_weight += 10
            explanations.append("Work mode matches your preference." if work_mode_match else "Work mode differs from your preference.")
            review_required = review_required or not work_mode_match
        else:
            work_mode_match = None

        job_type = _clean(opportunity.get("employment_type"))
        preferred_type = _clean(self.criteria.employment_type)
        if preferred_type and preferred_type != "any" and job_type:
            employment_match = preferred_type in job_type or job_type in preferred_type
            type_score = 100 if employment_match else 0
            score_breakdown["employment_type"] = type_score
            weighted_score += type_score * 5
            available_weight += 5
            explanations.append("Employment type matches your preference." if employment_match else "Employment type differs from your preference.")
            review_required = review_required or not employment_match
        else:
            employment_match = None

        job_industry_text = _clean(" ".join(
            _as_strings(opportunity.get("required_skills"))
            + _as_strings(opportunity.get("preferred_skills"))
            + [str(opportunity.get("description") or "")]
        ))
        industries = [_clean(item) for item in self.criteria.target_industries if _clean(item)]
        if industries and job_industry_text:
            industry_match = any(industry in job_industry_text for industry in industries)
            industry_score = 100 if industry_match else 0
            score_breakdown["industry"] = industry_score
            weighted_score += industry_score * 5
            available_weight += 5
            explanations.append("Listing mentions a target industry." if industry_match else "No target industry was found in the listing.")

        excluded_company = _clean(opportunity.get("company")) in {_clean(item) for item in self.criteria.excluded_companies}
        excluded_role = any(_clean(item) and _clean(item) in title for item in self.criteria.excluded_roles)
        if excluded_company or excluded_role:
            eligibility = "ineligible"
            explanations.append("Excluded by your company or role preferences.")
        elif available_weight == 0 or review_required:
            eligibility = "needs_review"
            if available_weight == 0:
                explanations.append("Add profile skills or preferences to calculate a useful match score.")
        else:
            eligibility = "eligible"

        score = round(weighted_score / available_weight) if available_weight else None
        meets_minimum = score is not None and score >= self.criteria.min_match_score and eligibility != "ineligible"
        if score is not None:
            explanations.insert(0, f"Match score: {score}% from {len(score_breakdown)} available profile signals.")
        return FilterResult(
            opportunity_id=str(opportunity.get("id", "")),
            match_score=score,
            skill_matches=skill_matches,
            skill_gaps=skill_gaps,
            experience_match=experience_match,
            education_match=education_match,
            location_match=location_match,
            work_mode_match=work_mode_match,
            employment_type_match=employment_match,
            eligibility_status=eligibility,
            meets_minimum=meets_minimum,
            score_breakdown=score_breakdown,
            explanation=" ".join(explanations),
        )
