import pytest
from types import SimpleNamespace

from app.services.application_agent import prepare_application_materials, prepare_application_packet, validate_status_transition


def test_packet_uses_only_user_profile_and_resume_facts():
    opportunity = SimpleNamespace(
        title="Python Engineer", company="Example", description="Build Python APIs", required_skills=["Python"]
    )
    profile = SimpleNamespace(full_name="Riley Example", summary="I build reliable web services.")
    packet = prepare_application_packet(opportunity, profile, "Python, FastAPI, SQL")

    assert packet["status"] == "draft"
    assert "Riley Example" in packet["cover_letter"]
    assert "I build reliable web services." in packet["cover_letter"]
    assert "python" in packet["cover_letter"].casefold()
    assert "AWS" not in packet["cover_letter"]
    assert packet["form_answers"] == {}


def test_prepare_materials_creates_source_preserving_ats_resume_version():
    opportunity = SimpleNamespace(
        title="Python Engineer", company="Example", description="Python and Docker APIs", required_skills=["Python"]
    )
    profile = SimpleNamespace(full_name="Riley Example", summary="I build web services.")
    source = "EXPERIENCE\nBuilt APIs with Python.\nSKILLS\nPython"
    packet, version = prepare_application_materials(opportunity, profile, source)

    assert packet["status"] == "draft"
    assert version["content"]["ats_analysis"]["requested_keywords"] == ["python", "docker"]
    assert version["content"]["ats_analysis"]["score"] >= 0
    assert source in version["rendered_text"]
    assert version["match_score"] == 50
    assert version["export_status"] == "ready"


def test_prepare_materials_does_not_create_a_resume_version_without_source_text():
    opportunity = SimpleNamespace(title="Engineer", company="Example", description="")
    packet, version = prepare_application_materials(opportunity, None)
    assert packet["status"] == "draft"
    assert version is None


@pytest.mark.parametrize(
    ("current", "target"),
    [("draft", "approved"), ("approved", "submitted"), ("submitted", "interview"), ("submitted", "rejected"), ("interview", "withdrawn")],
)
def test_valid_application_status_transitions(current, target):
    validate_status_transition(current, target)


@pytest.mark.parametrize(
    ("current", "target"),
    [("draft", "submitted"), ("approved", "interview"), ("rejected", "submitted"), ("withdrawn", "approved")],
)
def test_invalid_application_status_transitions(current, target):
    with pytest.raises(ValueError, match="Cannot change application status"):
        validate_status_transition(current, target)
