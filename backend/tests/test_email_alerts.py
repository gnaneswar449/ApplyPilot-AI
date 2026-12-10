import base64
from urllib.parse import parse_qs, urlparse

from app.services.email_alerts import (
    _candidate_from_message,
    decrypt_token,
    encrypt_token,
    authorization_url,
)


def test_gmail_alert_parser_extracts_role_company_and_https_application_link():
    body = base64.urlsafe_b64encode(
        b"We are hiring for a Python Engineer in Austin, TX. Apply today at https://jobs.lever.co/acme/123"
    ).decode().rstrip("=")
    message = {
        "id": "gmail-message-1",
        "internalDate": "1796947200000",
        "snippet": "New opportunity",
        "payload": {
            "mimeType": "text/plain",
            "headers": [
                {"name": "Subject", "value": "Job alert: Python Engineer at Acme"},
                {"name": "From", "value": "Jobs <alerts@example.com>"},
            ],
            "body": {"data": body},
        },
    }

    candidate = _candidate_from_message(message, "gmail", "gmail-message-1")

    assert candidate is not None
    assert candidate["title"] == "Python Engineer at Acme"
    assert candidate["company"] == "Acme"
    assert candidate["application_url"] == "https://jobs.lever.co/acme/123"
    assert candidate["message_id"] == "gmail-message-1"


def test_email_parser_ignores_non_job_messages_without_application_links():
    message = {
        "subject": "Your weekly news digest",
        "body": {"contentType": "text", "content": "Read these articles today."},
    }
    assert _candidate_from_message(message, "outlook", "message-2") is None


def test_oauth_tokens_are_encrypted_and_round_trip():
    token = "sample-access-token-with-sensitive-data"
    encrypted = encrypt_token(token)
    assert token not in encrypted
    assert decrypt_token(encrypted) == token


def test_read_authorization_is_read_only_and_uses_pkce():
    parsed = urlparse(authorization_url("gmail", "signed-state", "challenge-value"))
    query = parse_qs(parsed.query)
    assert query["state"] == ["signed-state"]
    assert query["code_challenge"] == ["challenge-value"]
    assert query["code_challenge_method"] == ["S256"]
    assert "gmail.readonly" in query["scope"][0]
    assert "gmail.send" not in query["scope"][0]


def test_send_permission_is_a_separate_oauth_consent():
    parsed = urlparse(authorization_url("gmail", "signed-state", "challenge-value", include_send=True))
    query = parse_qs(parsed.query)
    assert "gmail.readonly" in query["scope"][0]
    assert "gmail.send" in query["scope"][0]
