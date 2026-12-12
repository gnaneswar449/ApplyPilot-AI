from app.services.resume_parser import extract_skills, extract_sections, ParsedResume


def test_extract_skills():
    text = "I know Python, Java, SQL, and React. Also familiar with AWS and Docker."
    skills = extract_skills(text)
    assert "python" in skills
    assert "java" in skills
    assert "sql" in skills
    assert "react" in skills
    assert "aws" in skills
    assert "docker" in skills


def test_extract_skills_dedupe_and_order():
    text = "python Python java Java sql SQL"
    skills = extract_skills(text)
    # de-duplicated case-insensitively
    assert skills.count("python") <= 1 or skills == ["python", "java", "sql"]
    lower = [s.lower() for s in skills]
    assert lower.count("python") == 1
    assert lower.count("java") == 1
    assert lower.count("sql") == 1


def test_extract_skills_unknown_not_invented():
    text = "I have experience with MadeUpFramework999 and QuantumFlux."
    skills = extract_skills(text)
    assert "MadeUpFramework999" not in skills
    assert "QuantumFlux" not in skills


def test_extract_sections_returns_dataclass():
    text = """Taylor Candidate

EXPERIENCE
Software Engineer | Example Systems | 2022–2025
- Built Python and FastAPI services.
- Improved PostgreSQL query performance.

EDUCATION
Bachelor of Science in Computer Science | Example University

PROJECTS
Job Match Dashboard
- Built a React and TypeScript interface.

CERTIFICATIONS
AWS Certified Cloud Practitioner

SKILLS
Python, SQL, FastAPI, React, TypeScript
"""
    parsed = extract_sections(text)
    assert isinstance(parsed, ParsedResume)
    assert parsed.raw_text == text
    assert "python" in parsed.skills
    assert "sql" in parsed.skills
    assert parsed.experience == [{
        "text": "Software Engineer | Example Systems | 2022–2025\nBuilt Python and FastAPI services.\nImproved PostgreSQL query performance."
    }]
    assert parsed.education == [{"text": "Bachelor of Science in Computer Science | Example University"}]
    assert parsed.projects == [{"text": "Job Match Dashboard\nBuilt a React and TypeScript interface."}]
    assert parsed.certifications == ["AWS Certified Cloud Practitioner"]


def test_extract_skills_respects_word_boundaries():
    skills = extract_skills("JavaScript, Golang, and Google Apps Script.")
    assert "javascript" in skills
    assert "java" not in skills
    assert "go" not in skills
    assert "golang" not in skills


def test_extract_skills_recognizes_common_plural_api_form():
    assert "api" in extract_skills("Built APIs for internal teams.")
