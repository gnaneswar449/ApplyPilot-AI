from app.services.relevance_filter import FilterCriteria, RelevanceFilter


def test_relevance_score_uses_candidate_skills_and_explains_gaps():
    matcher = RelevanceFilter(FilterCriteria(preferred_job_titles=["Platform Engineer"], remote_preference="remote"))
    result = matcher.filter_opportunity(
        {
            "id": "job-1",
            "title": "Senior Platform Engineer",
            "company": "Acme",
            "required_skills": ["Python", "Go"],
            "work_mode": "remote",
        },
        {"skills": ["python", "SQL"]},
    )

    assert result.match_score == 73
    assert result.skill_matches == ["Python"]
    assert result.skill_gaps == ["Go"]
    assert result.eligibility_status == "eligible"
    assert result.meets_minimum
    assert "Missing listed skills: Go" in result.explanation


def test_minimum_score_and_excluded_company_are_respected():
    matcher = RelevanceFilter(FilterCriteria(
        min_match_score=85,
        preferred_job_titles=["Data Engineer"],
        excluded_companies=["Bad Corp"],
    ))
    opportunity = {"id": "job-2", "title": "Data Engineer", "company": "BAD CORP"}
    result = matcher.filter_opportunity(opportunity, {})

    assert result.eligibility_status == "ineligible"
    assert result.match_score == 100
    assert not result.meets_minimum


def test_no_candidate_signals_returns_unknown_score_not_a_fake_zero():
    result = RelevanceFilter().filter_opportunity(
        {"id": "job-3", "title": "Engineer", "required_skills": ["Python"]},
        {"skills": []},
    )

    assert result.match_score is None
    assert result.eligibility_status == "needs_review"
    assert not result.meets_minimum


def test_candidate_criteria_merge_profile_preferences_and_resume_skills():
    criteria = FilterCriteria.from_candidate({
        "profile": {"skills": ["Python"], "preferred_job_titles": ["Developer"]},
        "preferences": {"preferred_job_titles": ["Engineer"], "min_match_score": 70},
        "resume_skills": ["SQL"],
    })

    assert criteria.preferred_skills == ["Python", "SQL"]
    assert criteria.preferred_job_titles == ["Engineer", "Developer"]
    assert criteria.min_match_score == 70


def test_experience_and_education_mismatches_require_review():
    matcher = RelevanceFilter(FilterCriteria(
        experience_level="entry level",
        education=[{"degree": "BSc Computer Science"}],
    ))
    result = matcher.filter_opportunity(
        {
            "id": "job-4",
            "title": "Engineer",
            "experience_requirements": "5+ years",
            "education_requirements": "Master's degree",
        },
        {"skills": []},
    )

    assert result.experience_match is False
    assert result.education_match is False
    assert result.eligibility_status == "needs_review"


def test_broad_programming_requirement_matches_a_listed_language_with_evidence():
    result = RelevanceFilter().filter_opportunity(
        {"id": "job-5", "title": "Software Engineer", "required_skills": ["programming"]},
        {"skills": ["Python", "FastAPI"]},
    )

    assert result.skill_matches == ["programming"]
    assert result.skill_gaps == []
    assert "programming (python)" in result.explanation


def test_related_role_titles_match_without_matching_generic_engineer_alone():
    matcher = RelevanceFilter(FilterCriteria(preferred_job_titles=["Backend Software Engineer"]))

    related = matcher.filter_opportunity(
        {"id": "job-6", "title": "Staff, Software Engineer (L4)"},
        {},
    )
    unrelated = matcher.filter_opportunity(
        {"id": "job-7", "title": "Senior Product Engineer"},
        {},
    )
    management = matcher.filter_opportunity(
        {"id": "job-9", "title": "Engineering Manager – Backend"},
        {},
    )

    assert related.score_breakdown["role"] == 100
    assert "Role matches a target title." in related.explanation
    assert unrelated.score_breakdown["role"] == 0
    assert management.score_breakdown["role"] == 0


def test_location_mismatch_requires_review_even_for_a_remote_listing():
    result = RelevanceFilter(FilterCriteria(
        preferred_locations=["Remote"],
        remote_preference="remote",
    )).filter_opportunity(
        {
            "id": "job-8",
            "title": "Backend Engineer",
            "location": "Canada Only",
            "work_mode": "remote",
        },
        {"skills": ["Python"]},
    )

    assert result.location_match is False
    assert result.work_mode_match is True
    assert result.eligibility_status == "needs_review"
