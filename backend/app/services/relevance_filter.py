from typing import List, Dict, Any, Optional
from dataclasses import dataclass


@dataclass
class FilterCriteria:
    min_match_score: int = 50
    required_skills: List[str] = None
    preferred_skills: List[str] = None
    required_experience: int = 0
    min_education: str = "high_school"
    location_filter: str = "any"
    work_mode_filter: str = "any"
    employment_type_filter: str = "any"


@dataclass
class FilterResult:
    opportunity_id: str
    match_score: int
    skill_matches: List[str] = None
    skill_gaps: List[str] = None
    experience_match: bool = False
    education_match: bool = False
    location_match: bool = False
    work_mode_match: bool = False
    employment_type_match: bool = False
    explanation: str = ""


class RelevanceFilter:
    """Engine for filtering and ranking opportunities based on resume compatibility."""

    def __init__(self, criteria: FilterCriteria = None):
        self.criteria = criteria or FilterCriteria()

    def filter_opportunity(self, opportunity: Dict[str, Any], resume: Dict[str, Any]) -> FilterResult:
        """Filter a single opportunity against a resume and criteria."""
        
        # Skill matching
        opp_skills = opp.get("required_skills", []) + opp.get("preferred_skills", [])
        resume_skills = resume.get("skills", [])
        
        skill_matches = []
        skill_gaps = []
        
        for skill in self.criteria.required_skills or []:
            if skill.lower() in [s.lower() for s in opp_skills]:
                skill_matches.append(skill)
            else:
                skill_gaps.append(skill)
        
        for skill in self.criteria.preferred_skills or []:
            if skill.lower() in [s.lower() for s in opp_skills] and skill not in skill_matches:
                skill_matches.append(skill)
        
        # Experience matching
        exp_match = True
        if self.criteria.required_experience > 0:
            opp_exp = opp.get("experience_requirements", "0")
            try:
                exp_num = int(opp_exp.split("+")[0].split("-")[-1]) if "-" in opp_exp else int(opp_exp.split("+")[0])
                exp_match = exp_num >= self.criteria.required_experience
            except:
                exp_match = False
        
        # Education matching (simplified)
        edu_match = True
        
        # Location matching
        loc_match = True
        if self.criteria.location_filter and self.criteria.location_filter != "any":
            opp_loc = opp.get("location", "").lower()
            req_loc = self.criteria.location_filter.lower()
            loc_match = req_loc in opp_loc or opp_loc in req_loc
        
        # Work mode matching
        wmode_match = True
        if self.criteria.work_mode_filter and self.criteria.work_mode_filter != "any":
            wmode_match = opp.get("work_mode", "") == self.criteria.work_mode_filter
        
        # Employment type matching
        emp_type_match = True
        if self.criteria.employment_type_filter and self.criteria.employment_type_filter != "any":
            emp_type_match = opp.get("employment_type", "") == self.criteria.employment_type_filter
        
        # Calculate match score
        score = 0
        max_score = 100
        score += len(skill_matches) * 20  # 20 points per required skill matched
        if edu_match: score += 15
        if exp_match: score += 15
        if loc_match: score += 15
        if wmode_match: score += 15
        if emp_type_match: score += 15
        score = min(score, 100)
        
        # Overall match against minimum criteria
        meets_min = score >= self.criteria.min_match_score
        
        # Generate explanation
        explanation_parts = []
        if skill_matches: explanation_parts.append(f"Skills matched: {', '.join(skill_matches)}")
        if skill_gaps: explanation_parts.append(f"Skills needed: {', '.join(skill_gaps[:3])}")
        if exp_match: explanation_parts.append("Experience meets requirements")
        if not exp_match: explanation_parts.append("Experience below requirements")
        if edu_match: explanation_parts.append("Education requirements met")
        if not edu_match: explanation_parts.append("Education requirements not met")
        if loc_match: explanation_parts.append("Location suitable")
        if not loc_match: explanation_parts.append("Location mismatch")
        if wmode_match: explanation_parts.append("Work mode suitable")
        if not wmode_match: explanation_parts.append("Work mode mismatch")
        if emp_type_match: explanation_parts.append("Employment type suitable")
        if not emp_type_match: explanation_parts.append("Employment type mismatch")
        
        explanation = ". ".join(explanation_parts) + "." if explanation_parts else "No specific criteria evaluated"
        
        return FilterResult(
            opportunity_id=opportunity.get("id", ""),
            match_score=score,
            skill_matches=skill_matches,
            skill_gaps=skill_gaps,
            experience_match=exp_match,
            education_match=edu_match,
            location_match=loc_match,
            work_mode_match=wmode_match,
            employment_type_match=emp_type_match,
            explanation=explanation
        )