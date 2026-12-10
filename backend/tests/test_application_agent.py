import pytest
from types import SimpleNamespace

from app.services.application_agent import prepare_application_packet, validate_status_transition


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
