from io import BytesIO

from PIL import Image, ImageDraw
import pytest

from app.services.resume_parser import extract_skills, extract_sections, extract_text_from_pdf, ParsedResume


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


def _serialize_pdf(objects: list[bytes]) -> bytes:
    output = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for object_id, body in enumerate(objects, start=1):
        offsets.append(len(output))
        output.extend(f"{object_id} 0 obj\n".encode())
        output.extend(body)
        output.extend(b"\nendobj\n")
    xref_offset = len(output)
    output.extend(f"xref\n0 {len(objects) + 1}\n".encode())
    output.extend(b"0000000000 65535 f \n")
    for offset in offsets[1:]:
        output.extend(f"{offset:010d} 00000 n \n".encode())
    output.extend(
        f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref_offset}\n%%EOF".encode()
    )
    return bytes(output)


def _text_pdf() -> bytes:
    content = b"BT /F1 16 Tf 72 720 Td (Python Engineer with SQL experience) Tj ET"
    return _serialize_pdf([
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
        f"<< /Length {len(content)} >>\nstream\n".encode() + content + b"\nendstream",
    ])


def _scanned_resume_pdf() -> bytes:
    image = Image.new("RGB", (320, 420), "white")
    draw = ImageDraw.Draw(image)
    for y, text in [(20, "Taylor Candidate"), (55, "EXPERIENCE"),
                    (90, "Software Engineer at Example Systems"),
                    (125, "Built Python APIs and improved SQL reports.")]:
        draw.text((14, y), text, fill="black")
    image = image.resize((1280, 1680), Image.Resampling.NEAREST)
    image_stream = BytesIO()
    image.save(image_stream, format="JPEG", quality=95)
    jpeg = image_stream.getvalue()
    content = b"q 612 0 0 792 0 0 cm /Im0 Do Q"
    image_object = (
        f"<< /Type /XObject /Subtype /Image /Width {image.width} /Height {image.height} "
        f"/ColorSpace /DeviceRGB /BitsPerComponent 8 /Filter /DCTDecode /Length {len(jpeg)} >>\nstream\n"
    ).encode() + jpeg + b"\nendstream"
    return _serialize_pdf([
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /XObject << /Im0 4 0 R >> >> /Contents 5 0 R >>",
        image_object,
        f"<< /Length {len(content)} >>\nstream\n".encode() + content + b"\nendstream",
    ])


def test_pdf_text_layer_avoids_loading_ocr(monkeypatch):
    def unexpected_ocr():
        raise AssertionError("OCR should not run for a text-based PDF")

    monkeypatch.setattr("app.services.resume_parser._get_ocr_engine", unexpected_ocr)
    extracted = extract_text_from_pdf(_text_pdf())

    assert "Python Engineer" in extracted
    assert "SQL" in extracted


def test_scanned_pdf_uses_ocr_to_extract_resume_context():
    extracted = extract_text_from_pdf(_scanned_resume_pdf())
    parsed = extract_sections(extracted)

    assert "Taylor Candidate" in extracted
    assert "EXPERIENCE" in extracted
    assert "Python" in extracted
    assert "SQL" in extracted
    assert "python" in parsed.skills
    assert any("SQL" in entry["text"] for entry in parsed.experience)


def test_pdf_page_limit_is_clear_and_prevents_unbounded_ocr(monkeypatch):
    class FakePdf:
        pages = [object() for _ in range(31)]

        def __enter__(self):
            return self

        def __exit__(self, *_):
            return None

    monkeypatch.setattr("app.services.resume_parser.pdfplumber.open", lambda _: FakePdf())
    with pytest.raises(ValueError, match="more than 30 pages"):
        extract_text_from_pdf(b"a PDF with too many pages")
