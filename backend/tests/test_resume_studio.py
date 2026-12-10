from app.services.resume_studio import analyze_resume, build_tailored_resume


def test_analysis_matches_only_skills_present_and_reports_structure():
    text = """Taylor Candidate\ntaylor@example.com\n(555) 123-4567\n\nEXPERIENCE\nBuilt APIs with Python and FastAPI.\n\nSKILLS\nPython, FastAPI, PostgreSQL\n"""
    analysis = analyze_resume(text, "We need Python, FastAPI, AWS, and JavaScript experience.")

    assert analysis["matched_keywords"] == ["python", "fastapi"]
    assert analysis["missing_keywords"] == ["javascript", "aws"]
    assert analysis["word_count"] > 0
    checks = {check["id"]: check["passed"] for check in analysis["checks"]}
    assert checks["contact_email"] is True
    assert checks["contact_phone"] is True
    assert checks["section_experience"] is True
    assert checks["section_skills"] is True


def test_skill_detection_uses_word_boundaries():
    analysis = analyze_resume("Google Apps Script and JavaScript developer", "Go, Java, and JavaScript")
    assert "go" not in analysis["matched_keywords"]
    assert "java" not in analysis["matched_keywords"]
    assert "javascript" in analysis["matched_keywords"]


def test_tailored_version_preserves_source_without_fabricating_claims():
    source = "Python developer\nBuilt internal automation."
    rendered, analysis = build_tailored_resume(source, "Backend Engineer", "Example Co", "Python and AWS backend experience required.")

    assert rendered.endswith(source)
    assert "Backend Engineer" in rendered
    assert "Relevant skills already present" in rendered
    assert "python" in analysis["matched_keywords"]
    assert "aws" in analysis["missing_keywords"]
    assert "AWS" not in rendered
