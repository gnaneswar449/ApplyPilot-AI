from dataclasses import dataclass
from io import BytesIO
import re
from threading import Lock
from typing import List

import docx
import pdfplumber


_OCR_ENGINE = None
_OCR_ENGINE_LOCK = Lock()
MAX_PDF_PAGES = 30


def _get_ocr_engine():
    """Load the OCR model only when a PDF page has no readable text layer."""
    global _OCR_ENGINE
    if _OCR_ENGINE is None:
        with _OCR_ENGINE_LOCK:
            if _OCR_ENGINE is None:
                from rapidocr import RapidOCR

                _OCR_ENGINE = RapidOCR()
    return _OCR_ENGINE


def _ocr_pdf_page(page) -> str:
    bitmap = page.render(scale=1.5)
    pil_image = bitmap.to_pil()
    try:
        result = _get_ocr_engine()(pil_image)
    finally:
        pil_image.close()
        bitmap.close()
    return "\n".join(text.strip() for text in (result.txts or ()) if text.strip())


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
    "statistics", "data visualization", "data storytelling", "business intelligence",
    "product strategy", "user research", "product analytics", "roadmapping",
    "stakeholder management", "prioritization", "seo", "content marketing",
    "copywriting", "campaign management", "marketing analytics", "google analytics",
    "prospecting", "crm", "lead generation", "negotiation", "pipeline management",
    "account management", "figma", "wireframing", "prototyping", "usability testing",
    "information architecture", "accessibility", "testing", "project planning",
    "risk management", "budgeting", "customer support", "troubleshooting",
    "written communication", "knowledge base", "zendesk", "cloud", "networking",
    "siem", "incident response",
]


def extract_text_from_pdf(file_bytes: bytes) -> str:
    parts: List[str] = []
    pdfium_document = None
    try:
        with pdfplumber.open(BytesIO(file_bytes)) as pdf:
            if len(pdf.pages) > MAX_PDF_PAGES:
                raise ValueError(f"This PDF has more than {MAX_PDF_PAGES} pages. Upload a shorter resume.")
            for page_index, page in enumerate(pdf.pages):
                text = (page.extract_text() or "").strip()
                readable_characters = sum(character.isalnum() for character in text)
                if readable_characters < 12 or text.count("\ufffd") > 2:
                    if pdfium_document is None:
                        import pypdfium2 as pdfium

                        pdfium_document = pdfium.PdfDocument(file_bytes)
                    if page_index < len(pdfium_document):
                        rendered_page = pdfium_document[page_index]
                        try:
                            text = _ocr_pdf_page(rendered_page) or text
                        finally:
                            rendered_page.close()
                if text:
                    parts.append(text)
    finally:
        if pdfium_document is not None:
            pdfium_document.close()
    return "\n".join(parts).strip()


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
    for skill in COMMON_SKILLS:
        pattern = re.escape(skill).replace(r"\ ", r"\s+")
        if skill == "api":
            pattern += r"s?"
        if re.search(rf"(?<![A-Za-z0-9]){pattern}(?![A-Za-z0-9])", text, re.IGNORECASE):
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


_SECTION_ALIASES = {
    "education": {
        "education", "academic background", "academic history", "education and coursework",
        "education and credentials",
    },
    "experience": {
        "experience", "work experience", "professional experience", "employment",
        "employment history", "work history", "professional background",
    },
    "projects": {
        "projects", "selected projects", "personal projects", "academic projects", "project experience",
    },
    "certifications": {
        "certification", "certifications", "certificates", "licenses", "licenses and certifications",
        "certifications and licenses",
    },
    "skills": {
        "skills", "technical skills", "core competencies", "competencies", "technologies", "technology",
    },
}
_HEADING_TO_SECTION = {
    re.sub(r"[^a-z0-9]+", " ", heading.casefold()).strip(): section
    for section, headings in _SECTION_ALIASES.items()
    for heading in headings
}
_BULLET_PREFIX = re.compile(r"^\s*(?:[-*•▪◦‣]|\d+[.)])\s*")


def _section_entries(lines: list[str]) -> list[dict[str, str]]:
    """Keep resume entries as source text; never infer employers or credentials."""
    entries: list[dict[str, str]] = []
    current: list[str] = []

    def flush() -> None:
        if current:
            entries.append({"text": "\n".join(current).strip()})
            current.clear()

    for raw_line in lines:
        line = raw_line.strip()
        if not line:
            flush()
        elif _BULLET_PREFIX.match(line):
            if not current:
                current.append(_BULLET_PREFIX.sub("", line))
            else:
                current.append(_BULLET_PREFIX.sub("", line))
        else:
            flush()
            current.append(line)
    flush()
    return entries


def extract_sections(text: str) -> ParsedResume:
    sections: dict[str, list[str]] = {name: [] for name in _SECTION_ALIASES}
    current_section: str | None = None

    for line in text.splitlines():
        normalized_heading = re.sub(r"[^a-z0-9]+", " ", line.casefold()).strip()
        detected_section = _HEADING_TO_SECTION.get(normalized_heading)
        if detected_section:
            current_section = detected_section
        elif current_section:
            sections[current_section].append(line)

    certifications = [
        _BULLET_PREFIX.sub("", line.strip())
        for line in sections["certifications"]
        if line.strip()
    ]
    return ParsedResume(
        raw_text=text,
        skills=extract_skills(text),
        education=_section_entries(sections["education"]),
        experience=_section_entries(sections["experience"]),
        projects=_section_entries(sections["projects"]),
        certifications=certifications,
    )
