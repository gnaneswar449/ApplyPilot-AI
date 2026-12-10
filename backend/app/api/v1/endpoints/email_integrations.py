from datetime import datetime, timedelta, timezone
import base64
import hashlib
import secrets
from typing import Literal
from urllib.parse import urlencode
from uuid import UUID, uuid4

import httpx
from fastapi import APIRouter, HTTPException
from fastapi.responses import RedirectResponse
from jose import JWTError, jwt
from sqlalchemy import select

from app.api.deps import CurrentUser, DbSession
from app.core.config import settings
from app.models.email import EmailAlertCandidate, EmailConnection, EmailOAuthState
from app.models.opportunity import Opportunity
from app.schemas.email import EmailAlertCandidateOut, EmailConnectionOut, EmailImportRequest, EmailSyncOut
from app.services.email_alerts import (
    PROVIDERS,
    SEND_SCOPES,
    account_email,
    authorization_url,
    decrypt_token,
    encrypt_token,
    exchange_code,
    fetch_job_alerts,
    refresh_access_token,
)
from app.services.opportunity_quality import listing_identity
from app.services.connectors.remote_ok import parse_remote_ok_date

router = APIRouter()
PROVIDER = Literal["gmail", "outlook"]
STATE_ALGORITHM = "HS256"


def _ensure_enabled(provider: str) -> None:
    if not settings.enable_email_integration:
        raise HTTPException(status_code=503, detail="Email integrations are disabled by the server")
    config = PROVIDERS[provider]
    if not config["client_id"] or not config["client_secret"]:
        raise HTTPException(status_code=503, detail=f"{provider.title()} OAuth credentials are not configured")


@router.get("/status")
async def email_integration_status(current_user: CurrentUser):
    return {
        "enabled": settings.enable_email_integration,
        "providers": {
            "gmail": bool(settings.google_client_id and settings.google_client_secret),
            "outlook": bool(settings.microsoft_client_id and settings.microsoft_client_secret),
        },
        "read_only": False,
        "user_review_required_before_send": True,
    }


async def _active_connection(db: DbSession, user_id: UUID, provider: str) -> EmailConnection:
    result = await db.execute(
        select(EmailConnection).where(
            EmailConnection.user_id == user_id,
            EmailConnection.provider == provider,
            EmailConnection.deleted_at.is_(None),
        )
    )
    connection = result.scalar_one_or_none()
    if not connection:
        raise HTTPException(status_code=404, detail="Connect this mailbox first")
    return connection


@router.get("/connections", response_model=list[EmailConnectionOut])
async def list_email_connections(current_user: CurrentUser, db: DbSession):
    result = await db.execute(
        select(EmailConnection).where(
            EmailConnection.user_id == current_user.id,
            EmailConnection.deleted_at.is_(None),
        )
    )
    return [
        EmailConnectionOut(
            provider=item.provider,
            email_address=item.email_address,
            connected_at=item.created_at,
            last_sync_at=item.last_sync_at,
            can_send=SEND_SCOPES[item.provider] in (item.granted_scopes or []),
        )
        for item in result.scalars().all()
    ]


async def _start_email_authorization(provider: str, current_user: CurrentUser, db: DbSession, purpose: str, include_send: bool):
    _ensure_enabled(provider)
    nonce = uuid4().hex
    code_verifier = secrets.token_urlsafe(64)
    code_challenge = base64.urlsafe_b64encode(hashlib.sha256(code_verifier.encode()).digest()).rstrip(b"=").decode()
    expires_at = datetime.now(timezone.utc) + timedelta(minutes=10)
    db.add(EmailOAuthState(user_id=current_user.id, provider=provider, nonce=nonce, code_verifier=code_verifier, expires_at=expires_at))
    state = jwt.encode(
        {"sub": str(current_user.id), "provider": provider, "nonce": nonce, "exp": expires_at, "purpose": purpose},
        settings.secret_key,
        algorithm=STATE_ALGORITHM,
    )
    await db.commit()
    return {"authorization_url": authorization_url(provider, state, code_challenge, include_send=include_send)}


@router.post("/{provider}/connect")
async def begin_email_connection(provider: PROVIDER, current_user: CurrentUser, db: DbSession):
    return await _start_email_authorization(provider, current_user, db, "email_oauth_read", include_send=False)


@router.post("/{provider}/send-permission")
async def begin_email_send_permission(provider: PROVIDER, current_user: CurrentUser, db: DbSession):
    return await _start_email_authorization(provider, current_user, db, "email_oauth_send", include_send=True)


@router.get("/{provider}/callback")
async def email_oauth_callback(
    provider: PROVIDER,
    db: DbSession,
    code: str | None = None,
    state: str | None = None,
    error: str | None = None,
):
    frontend = settings.frontend_url.rstrip("/") + "/integrations"
    if error or not code or not state:
        return RedirectResponse(f"{frontend}?{urlencode({'email_error': 'authorization_not_completed'})}")
    try:
        claims = jwt.decode(state, settings.secret_key, algorithms=[STATE_ALGORITHM])
        if claims.get("purpose") not in {"email_oauth_read", "email_oauth_send"} or claims.get("provider") != provider:
            raise JWTError("OAuth state mismatch")
        user_id = UUID(claims["sub"])
        nonce = claims["nonce"]
        result = await db.execute(
            select(EmailOAuthState).where(
                EmailOAuthState.user_id == user_id,
                EmailOAuthState.provider == provider,
                EmailOAuthState.nonce == nonce,
                EmailOAuthState.expires_at > datetime.now(timezone.utc),
            )
        )
        oauth_state = result.scalar_one_or_none()
        if not oauth_state:
            raise JWTError("OAuth state expired or already consumed")
        code_verifier = oauth_state.code_verifier
        await db.delete(oauth_state)
        await db.commit()
        _ensure_enabled(provider)
        tokens = await exchange_code(provider, code, code_verifier)
        access_token = tokens["access_token"]
        email = await account_email(provider, access_token)
        existing_result = await db.execute(
            select(EmailConnection).where(EmailConnection.user_id == user_id, EmailConnection.provider == provider)
        )
        connection = existing_result.scalar_one_or_none()
        now = datetime.now(timezone.utc)
        if connection is None:
            connection = EmailConnection(user_id=user_id, provider=provider, email_address=email,
                access_token_encrypted=encrypt_token(access_token), refresh_token_encrypted=None,
                token_expires_at=None, processed_message_ids=[])
            db.add(connection)
        connection.email_address = email
        connection.access_token_encrypted = encrypt_token(access_token)
        if tokens.get("refresh_token"):
            connection.refresh_token_encrypted = encrypt_token(tokens["refresh_token"])
        connection.granted_scopes = (tokens.get("scope") or "").split()
        connection.token_expires_at = now + timedelta(seconds=int(tokens.get("expires_in", 3600)))
        connection.deleted_at = None
        await db.commit()
        return RedirectResponse(f"{frontend}?{urlencode({'email_connected': provider})}")
    except (JWTError, KeyError, ValueError, httpx.HTTPError, RuntimeError):
        await db.rollback()
        return RedirectResponse(f"{frontend}?{urlencode({'email_error': 'connection_failed'})}")


async def _get_fresh_access_token(connection: EmailConnection, db: DbSession) -> str:
    now = datetime.now(timezone.utc)
    expires = connection.token_expires_at
    if expires and expires > now + timedelta(seconds=60):
        return decrypt_token(connection.access_token_encrypted)
    if not connection.refresh_token_encrypted:
        raise HTTPException(status_code=401, detail="Mailbox authorization expired. Reconnect the account.")
    try:
        result = await refresh_access_token(connection.provider, decrypt_token(connection.refresh_token_encrypted), connection.granted_scopes or None)
    except (httpx.HTTPError, ValueError) as exc:
        raise HTTPException(status_code=401, detail="Mailbox authorization expired. Reconnect the account.") from exc
    connection.access_token_encrypted = encrypt_token(result["access_token"])
    if result.get("refresh_token"):
        connection.refresh_token_encrypted = encrypt_token(result["refresh_token"])
    connection.token_expires_at = now + timedelta(seconds=int(result.get("expires_in", 3600)))
    await db.commit()
    return result["access_token"]


@router.post("/{provider}/sync", response_model=EmailSyncOut)
async def sync_job_alerts(provider: PROVIDER, current_user: CurrentUser, db: DbSession):
    _ensure_enabled(provider)
    connection = await _active_connection(db, current_user.id, provider)
    access_token = await _get_fresh_access_token(connection, db)
    try:
        candidates, scanned = await fetch_job_alerts(provider, access_token)
    except httpx.HTTPStatusError as exc:
        if exc.response.status_code == 401:
            raise HTTPException(status_code=401, detail="Mailbox authorization expired. Reconnect the account.") from exc
        raise HTTPException(status_code=502, detail="Mailbox provider could not return messages") from exc
    except httpx.HTTPError as exc:
        raise HTTPException(status_code=502, detail="Could not contact mailbox provider") from exc
    processed = set(connection.processed_message_ids or [])
    candidates = [candidate for candidate in candidates if candidate["message_id"] not in processed]
    result = await db.execute(
        select(Opportunity).where(Opportunity.user_id == current_user.id, Opportunity.deleted_at.is_(None))
    )
    known_identities = {
        listing_identity(item.title, item.company, item.location)
        for item in result.scalars().all()
    }
    visible_candidates = []
    for candidate in candidates:
        candidate["duplicate"] = listing_identity(candidate["title"], candidate["company"], candidate["location"]) in known_identities
        existing_candidate_result = await db.execute(select(EmailAlertCandidate).where(
            EmailAlertCandidate.connection_id == connection.id,
            EmailAlertCandidate.message_id == candidate["message_id"],
            EmailAlertCandidate.deleted_at.is_(None),
        ))
        saved_candidate = existing_candidate_result.scalar_one_or_none()
        if saved_candidate is not None and saved_candidate.status != "pending":
            continue
        if saved_candidate is None:
            saved_candidate = EmailAlertCandidate(
                user_id=current_user.id,
                connection_id=connection.id,
                message_id=candidate["message_id"],
                subject=candidate["subject"],
                title=candidate["title"],
                company=candidate["company"],
                location=candidate["location"],
                description=candidate["description"],
                application_url=str(candidate["application_url"]),
                posted_at=parse_remote_ok_date(candidate.get("posted_at")),
                is_duplicate=candidate["duplicate"],
                status="pending",
            )
            db.add(saved_candidate)
        else:
            saved_candidate.is_duplicate = candidate["duplicate"]
            saved_candidate.description = candidate["description"]
        candidate["id"] = str(saved_candidate.id)
        visible_candidates.append(candidate)
    candidates = visible_candidates
    await db.flush()
    connection.last_sync_at = datetime.now(timezone.utc)
    await db.commit()
    return {"candidates": candidates, "scanned_count": scanned, "ignored_count": scanned - len(candidates)}


@router.get("/candidates", response_model=list[EmailAlertCandidateOut])
async def list_email_candidates(current_user: CurrentUser, db: DbSession):
    result = await db.execute(
        select(EmailAlertCandidate, EmailConnection.provider)
        .join(EmailConnection, EmailConnection.id == EmailAlertCandidate.connection_id)
        .where(
            EmailAlertCandidate.user_id == current_user.id,
            EmailAlertCandidate.status == "pending",
            EmailAlertCandidate.deleted_at.is_(None),
            EmailConnection.deleted_at.is_(None),
        )
        .order_by(EmailAlertCandidate.created_at.desc())
        .limit(100)
    )
    return [
        EmailAlertCandidateOut(
            id=candidate.id,
            provider=provider,
            status=candidate.status,
            message_id=candidate.message_id,
            subject=candidate.subject,
            title=candidate.title,
            company=candidate.company,
            location=candidate.location,
            description=candidate.description,
            application_url=candidate.application_url,
            posted_at=candidate.posted_at,
            duplicate=candidate.is_duplicate,
        )
        for candidate, provider in result.all()
    ]


@router.delete("/candidates/{candidate_id}", status_code=204)
async def dismiss_email_candidate(candidate_id: UUID, current_user: CurrentUser, db: DbSession):
    result = await db.execute(select(EmailAlertCandidate).where(
        EmailAlertCandidate.id == candidate_id,
        EmailAlertCandidate.user_id == current_user.id,
        EmailAlertCandidate.status == "pending",
        EmailAlertCandidate.deleted_at.is_(None),
    ))
    candidate = result.scalar_one_or_none()
    if candidate is None:
        raise HTTPException(status_code=404, detail="Email alert candidate not found")
    candidate.status = "dismissed"
    await db.commit()
    return None


@router.post("/{provider}/import")
async def import_email_candidate(provider: PROVIDER, request: EmailImportRequest, current_user: CurrentUser, db: DbSession):
    _ensure_enabled(provider)
    connection = await _active_connection(db, current_user.id, provider)
    candidate = request.candidate
    processed = set(connection.processed_message_ids or [])
    if candidate.message_id in processed:
        raise HTTPException(status_code=409, detail="This email alert was already imported")
    identity = listing_identity(candidate.title, candidate.company, candidate.location)
    existing_result = await db.execute(
        select(Opportunity).where(Opportunity.user_id == current_user.id, Opportunity.deleted_at.is_(None))
    )
    for existing in existing_result.scalars().all():
        if listing_identity(existing.title, existing.company, existing.location) == identity:
            raise HTTPException(status_code=409, detail="A matching opportunity is already in your inbox")
    url = str(candidate.application_url)
    if not url.startswith("https://"):
        raise HTTPException(status_code=422, detail="Application links must use HTTPS")
    opportunity = Opportunity(
        source_id=None,
        source_internal_id=f"{provider}:{candidate.message_id}"[:255],
        title=candidate.title,
        company=candidate.company,
        description=candidate.description,
        required_skills=[],
        preferred_skills=[],
        location=candidate.location,
        work_mode=request.work_mode,
        employment_type=request.employment_type,
        posted_date=parse_remote_ok_date(candidate.posted_at),
        last_verified_date=datetime.now(timezone.utc),
        source_platform=f"email:{provider}",
        original_application_url=url,
        user_id=current_user.id,
    )
    db.add(opportunity)
    await db.flush()
    saved_candidate_result = await db.execute(select(EmailAlertCandidate).where(
        EmailAlertCandidate.user_id == current_user.id,
        EmailAlertCandidate.connection_id == connection.id,
        EmailAlertCandidate.message_id == candidate.message_id,
        EmailAlertCandidate.deleted_at.is_(None),
    ))
    saved_candidate = saved_candidate_result.scalar_one_or_none()
    if saved_candidate is not None:
        saved_candidate.status = "imported"
        saved_candidate.imported_opportunity_id = opportunity.id
    connection.processed_message_ids = [*processed, candidate.message_id][-5000:]
    await db.commit()
    await db.refresh(opportunity)
    return {"id": opportunity.id, "title": opportunity.title, "company": opportunity.company, "status": "imported"}


@router.delete("/{provider}", status_code=204)
async def disconnect_email(provider: PROVIDER, current_user: CurrentUser, db: DbSession):
    connection = await _active_connection(db, current_user.id, provider)
    connection.deleted_at = datetime.now(timezone.utc)
    connection.access_token_encrypted = ""
    connection.refresh_token_encrypted = None
    connection.processed_message_ids = []
    connection.granted_scopes = []
    await db.commit()
    return None
