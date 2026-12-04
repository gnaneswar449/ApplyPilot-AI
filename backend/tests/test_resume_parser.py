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
    text = "Software Engineer with Python and SQL experience."
    parsed = extract_sections(text)
    assert isinstance(parsed, ParsedResume)
    assert parsed.raw_text == text
    assert "python" in parsed.skills
    assert "sql" in parsed.skills
    assert parsed.education == []
    assert parsed.experience == []
    assert parsed.projects == []
    assert parsed.certifications == []
