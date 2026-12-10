import base64
import hashlib
import html
import re
from datetime import datetime, timedelta, timezone
from html.parser import HTMLParser
from typing import Any, Optional
from urllib.parse import urlencode, urlparse

import httpx
from cryptography.fernet import Fernet

from app.core.config import settings

PROVIDERS = {
    "gmail": {
        "client_id": settings.google_client_id,
        "client_secret": settings.google_client_secret,
        "redirect_uri": settings.google_redirect_uri,
        "authorize_url": "https://accounts.google.com/o/oauth2/v2/auth",
        "token_url": "https://oauth2.googleapis.com/token",
    },
    "outlook": {
        "client_id": settings.microsoft_client_id,
        "client_secret": settings.microsoft_client_secret,
        "redirect_uri": settings.microsoft_redirect_uri,
        "authorize_url": "https://login.microsoftonline.com/common/oauth2/v2.0/authorize",
        "token_url": "https://login.microsoftonline.com/common/oauth2/v2.0/token",
    },
}
SCOPES = {
    "gmail": "openid email https://www.googleapis.com/auth/gmail.readonly",
    "outlook": "openid profile offline_access User.Read Mail.Read",
}
SEND_SCOPES = {"gmail": "https://www.googleapis.com/auth/gmail.send", "outlook": "Mail.Send"}
ALERT_TERMS = ("job", "career", "hiring", "opening", "vacancy", "position", "recruit", "role")
URL_PREFERENCE = ("job", "career", "apply", "greenhouse", "lever", "workday", "ashby", "jobs")


class _TextExtractor(HTMLParser):
    def __init__(self):
        super().__init__()
        self.text: list[str] = []
        self.links: list[str] = []

    def handle_data(self, data: str) -> None:
        if data.strip():
            self.text.append(data.strip())

    def handle_starttag(self, tag: str, attrs) -> None:
        if tag.lower() == "a":
            href = dict(attrs).get("href")
            if href:
                self.links.append(html.unescape(href))


def token_cipher() -> Fernet:
    configured = settings.email_token_encryption_key.strip()
    key = configured.encode() if configured else base64.urlsafe_b64encode(
        hashlib.sha256(("applypilot-email-token:" + settings.secret_key).encode()).digest()
    )
    return Fernet(key)


def encrypt_token(value: str) -> str:
    return token_cipher().encrypt(value.encode()).decode()


def decrypt_token(value: str) -> str:
    return token_cipher().decrypt(value.encode()).decode()


def authorization_url(provider: str, state: str, code_challenge: str, include_send: bool = False) -> str:
    config = PROVIDERS[provider]
    scopes = SCOPES[provider].split()
    if include_send:
        scopes.append(SEND_SCOPES[provider])
    params = {
        "client_id": config["client_id"],
        "redirect_uri": config["redirect_uri"],
        "response_type": "code",
        "scope": " ".join(scopes),
        "state": state,
        "code_challenge": code_challenge,
        "code_challenge_method": "S256",
    }
    if provider == "gmail":
        params.update({"access_type": "offline", "prompt": "consent", "include_granted_scopes": "true"})
    else:
        params["response_mode"] = "query"
        params["prompt"] = "select_account"
    return f"{config['authorize_url']}?{urlencode(params)}"


async def exchange_code(provider: str, code: str, code_verifier: str) -> dict[str, Any]:
    config = PROVIDERS[provider]
    async with httpx.AsyncClient(timeout=20) as client:
        response = await client.post(config["token_url"], data={
            "client_id": config["client_id"],
            "client_secret": config["client_secret"],
            "code": code,
            "redirect_uri": config["redirect_uri"],
            "grant_type": "authorization_code",
            "code_verifier": code_verifier,
        })
        response.raise_for_status()
        return response.json()


async def refresh_access_token(provider: str, refresh_token: str, scopes: list[str] | None = None) -> dict[str, Any]:
    config = PROVIDERS[provider]
    async with httpx.AsyncClient(timeout=20) as client:
        response = await client.post(config["token_url"], data={
            "client_id": config["client_id"],
            "client_secret": config["client_secret"],
            "refresh_token": refresh_token,
            "grant_type": "refresh_token",
            **({"scope": " ".join(scopes or SCOPES[provider].split())} if provider == "outlook" else {}),
        })
        response.raise_for_status()
        return response.json()


async def account_email(provider: str, access_token: str) -> str:
    url = "https://gmail.googleapis.com/gmail/v1/users/me/profile" if provider == "gmail" else "https://graph.microsoft.com/v1.0/me?$select=mail,userPrincipalName"
    async with httpx.AsyncClient(timeout=20) as client:
        response = await client.get(url, headers={"Authorization": f"Bearer {access_token}"})
        response.raise_for_status()
        data = response.json()
    return data.get("emailAddress") or data.get("mail") or data.get("userPrincipalName") or "Connected mailbox"


def _message_text_and_links(message: dict[str, Any], provider: str) -> tuple[str, list[str]]:
    if provider == "outlook":
        body = message.get("body", {}).get("content", "") or message.get("bodyPreview", "")
        parser = _TextExtractor()
        parser.feed(body)
        plain = " ".join(parser.text) if parser.text else html.unescape(re.sub(r"<[^>]+>", " ", body))
        links = parser.links
        headers = message.get("from", {}).get("emailAddress", {})
        from_text = f"{headers.get('name', '')} {headers.get('address', '')}"
        return " ".join((message.get("subject", ""), from_text, plain)), links + re.findall(r"https://[^\s<>\"']+", plain)

    payload = message.get("payload", {})
    headers = {header.get("name", "").lower(): header.get("value", "") for header in payload.get("headers", [])}
    parts: list[str] = []
    links: list[str] = []

    def walk(part: dict[str, Any]) -> None:
        body = part.get("body", {}).get("data")
        if body:
            try:
                decoded = base64.urlsafe_b64decode(body + "=" * (-len(body) % 4)).decode("utf-8", errors="replace")
                if part.get("mimeType", "").lower() == "text/html":
                    parser = _TextExtractor()
                    parser.feed(decoded)
                    parts.append(" ".join(parser.text))
                    links.extend(parser.links)
                else:
                    parts.append(decoded)
            except (ValueError, UnicodeError):
                pass
        for child in part.get("parts", []):
            walk(child)

    walk(payload)
    text = " ".join((headers.get("subject", ""), headers.get("from", ""), message.get("snippet", ""), *parts))
    links.extend(re.findall(r"https://[^\s<>\"']+", text))
    return html.unescape(text), links


def _clean_subject(subject: str) -> str:
    cleaned = re.sub(r"(?i)^(?:fwd?:\s*|new\s+jobs?:\s*|job\s+alert:?\s*|daily\s+job\s+alert:?\s*)+", "", subject).strip()
    cleaned = re.sub(r"\s*[|–—-]\s*(?:new jobs?|job alert|careers?).*$", "", cleaned, flags=re.IGNORECASE)
    return cleaned[:255] or "Job opportunity from email alert"


def _candidate_from_message(message: dict[str, Any], provider: str, message_id: str) -> Optional[dict[str, Any]]:
    text, links = _message_text_and_links(message, provider)
    subject = (message.get("subject") if provider == "outlook" else next(
        (h.get("value", "") for h in message.get("payload", {}).get("headers", []) if h.get("name", "").lower() == "subject"), ""
    )) or ""
    folded = f"{subject} {text}".casefold()
    if not any(term in folded for term in ALERT_TERMS):
        return None
    valid_links = []
    for link in links:
        try:
            parsed = urlparse(link.strip(".,);]"))
            if parsed.scheme == "https" and parsed.netloc and not any(x in parsed.netloc.casefold() for x in ("unsubscribe", "google.com")):
                valid_links.append(parsed.geturl())
        except ValueError:
            continue
    if not valid_links:
        return None
    application_url = next((url for url in valid_links if any(term in url.casefold() for term in URL_PREFERENCE)), valid_links[0])
    title = _clean_subject(subject)
    company_match = re.search(r"(?i)\b(?:at|from)\s+([A-Z][\w&.' -]{1,60}?)(?:\s*[|,.;\n]|$)", subject)
    company = company_match.group(1).strip() if company_match else "Company listed in alert"
    location_match = re.search(r"(?i)\b(?:in|location:)\s+([A-Z][\w ,.-]{1,60}?)(?:\s*[|.;\n]|$)", text)
    location = location_match.group(1).strip() if location_match else "Unknown"
    body_text = re.sub(r"\s+", " ", text).strip()[:10000]
    timestamp = message.get("internalDate") if provider == "gmail" else message.get("receivedDateTime")
    try:
        posted_at = datetime.fromtimestamp(int(timestamp) / 1000, timezone.utc).isoformat() if provider == "gmail" and timestamp else timestamp
    except (ValueError, TypeError, OSError):
        posted_at = None
    return {
        "message_id": str(message_id)[:255], "subject": subject[:255] or title, "title": title,
        "company": company or "Company listed in alert", "location": location or "Unknown",
        "description": body_text, "application_url": application_url, "posted_at": posted_at,
    }


async def fetch_job_alerts(provider: str, access_token: str, since_days: int = 14, limit: int = 25) -> tuple[list[dict[str, Any]], int]:
    headers = {"Authorization": f"Bearer {access_token}"}
    messages: list[dict[str, Any]] = []
    async with httpx.AsyncClient(timeout=25) as client:
        if provider == "gmail":
            query = f"newer_than:{since_days}d (job OR career OR hiring OR opening OR vacancy OR recruitment)"
            listed = await client.get("https://gmail.googleapis.com/gmail/v1/users/me/messages", headers=headers, params={"q": query, "maxResults": limit})
            listed.raise_for_status()
            for item in listed.json().get("messages", []):
                response = await client.get(f"https://gmail.googleapis.com/gmail/v1/users/me/messages/{item['id']}", headers=headers, params={"format": "full"})
                response.raise_for_status()
                messages.append(response.json())
        else:
            cutoff = (datetime.now(timezone.utc) - timedelta(days=since_days)).isoformat(timespec="seconds").replace("+00:00", "Z")
            response = await client.get(
                "https://graph.microsoft.com/v1.0/me/messages",
                headers=headers,
                params={"$filter": f"receivedDateTime ge {cutoff}", "$top": limit, "$select": "id,subject,body,bodyPreview,from,receivedDateTime,webLink"},
            )
            response.raise_for_status()
            messages = response.json().get("value", [])
    candidates = []
    for message in messages:
        message_id = message.get("id")
        if not message_id:
            continue
        candidate = _candidate_from_message(message, provider, str(message_id))
        if candidate:
            candidates.append(candidate)
    return candidates, len(messages)
