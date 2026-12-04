from dataclasses import dataclass
from typing import List

import docx
import pdfplumber


@dataclass
class ParsedResume:
    raw_text: str
    skills: List[str]
    education: List[dict]
    experience: List[dict]
    projects: List[dict]
    certifications: List[str]


# A conservative, extensible skill dictionary. Unknown skills are not
# fabricated — only skills present in this list (or clearly skill-like
# tokens found in the text) are reported, and the user must review them.
COMMON_SKILLS = [
    "python", "java", "javascript", "typescript", "c++", "c#", "go", "rust",
    "ruby", "php", "swift", "kotlin", "sql", "html", "css", "react", "angular",
    "vue", "django", "flask", "fastapi", "spring", "spring boot", "node.js",
    "express", "aws", "azure", "gcp", "docker", "kubernetes", "git", "linux",
    "jenkins", "terraform", "ansible", "mongodb", "postgresql", "mysql",
    "redis", "elasticsearch", "graphql", "rest", "api", "microservices",
    "machine learning", "deep learning", "nlp", "computer vision", "pandas",
    "numpy", "tensorflow", "pytorch", "scikit-learn", "tableau", "powerbi",
    "excel", "jira", "agile", "scrum", "ci/cd", "tdd",
]


def extract_text_from_pdf(file_bytes: bytes) -> str:
    parts: List[str] = []
    import tempfile
    import os
    with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp:
        tmp.write(file_bytes)
        tmp_path = tmp.name
    try:
        with pdfplumber.open(tmp_path) as pdf:
            for page in pdf.pages:
                text = page.extract_text()
                if text:
                    parts.append(text)
    finally:
        try:
            os.unlink(tmp_path)
        except OSError:
            pass
    return "\n".join(parts)


def extract_text_from_docx(file_bytes: bytes) -> str:
    import tempfile
    import os
    with tempfile.NamedTemporaryFile(suffix=".docx", delete=False) as tmp:
        tmp.write(file_bytes)
        tmp_path = tmp.name
    try:
        doc = docx.Document(tmp_path)
        parts = [p.text for p in doc.paragraphs if p.text.strip()]
        for table in doc.tables:
            for row in table.rows:
                cells = [c.text for c in row.cells]
                parts.append(" | ".join(cells))
    finally:
        try:
            os.unlink(tmp_path)
        except OSError:
            pass
    return "\n".join(parts)


def extract_text(filename: str, file_bytes: bytes) -> str:
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if ext == "pdf":
        return extract_text_from_pdf(file_bytes)
    if ext == "docx":
        return extract_text_from_docx(file_bytes)
    raise ValueError(f"Unsupported file type: {ext or 'unknown'}")


def extract_skills(text: str) -> List[str]:
    found: List[str] = []
    lower = text.lower()
    for skill in COMMON_SKILLS:
        if skill.lower() in lower:
            found.append(skill)
    # Preserve a sensible order, de-duplicate
    seen = set()
    ordered: List[str] = []
    for s in found:
        key = s.lower()
        if key not in seen:
            seen.add(key)
            ordered.append(s)
    return ordered


def extract_sections(text: str) -> ParsedResume:
    skills = extract_skills(text)
    return ParsedResume(
        raw_text=text,
        skills=skills,
        education=[],
        experience=[],
        projects=[],
        certifications=[],
    )
