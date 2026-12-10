"""Daily public-source and authorized-mail discovery cycle."""
from fastapi import HTTPException
from sqlalchemy import select

from app.api.v1.endpoints.connectors import SyncRequest, sync_connector
from app.api.v1.endpoints.email_integrations import sync_job_alerts
from app.core.config import settings
from app.core.database import AsyncSessionLocal
from app.models import email as _email_models  # noqa: F401 - register ORM relationships
from app.models import notification as _notification_models  # noqa: F401 - register ORM relationships
from app.models import opportunity as _opportunity_models  # noqa: F401 - register ORM relationships
from app.models import outreach as _outreach_models  # noqa: F401 - register ORM relationships
from app.models import profile as _profile_models  # noqa: F401 - register ORM relationships
from app.models import resume as _resume_models  # noqa: F401 - register ORM relationships
from app.models import user as _user_models  # noqa: F401 - register ORM relationships
from app.models.email import EmailConnection
from app.models.opportunity import OpportunitySource
from app.models.profile import CareerPreference
from app.models.user import User
from app.tasks.daily_digest import run_daily_digest
from app.services.connector import ConnectorFactory
from app.services.connectors import public_feeds, remote_ok  # noqa: F401 - registers built-in feeds


async def run_discovery_cycle() -> dict[str, int]:
    stats = {"users": 0, "source_syncs": 0, "mailbox_syncs": 0, "errors": 0}
    async with AsyncSessionLocal() as db:
        users_result = await db.execute(select(User).where(User.is_active.is_(True), User.deleted_at.is_(None)))
        users = users_result.scalars().all()
        active_sources_result = await db.execute(select(OpportunitySource.name).where(OpportunitySource.is_active.is_(True)))
        active_sources = set(active_sources_result.scalars().all())
        for user in users:
            stats["users"] += 1
            preference_result = await db.execute(select(CareerPreference).where(
                CareerPreference.user_id == user.id,
                CareerPreference.deleted_at.is_(None),
            ))
            preference = preference_result.scalar_one_or_none()
            preferred = set(preference.preferred_sources or []) if preference and preference.preferred_sources else None
            for connector_name in ConnectorFactory.list_registered():
                if connector_name not in active_sources or (preferred and connector_name not in preferred):
                    continue
                try:
                    await sync_connector(connector_name, SyncRequest(), user, db)
                    stats["source_syncs"] += 1
                except HTTPException as exc:
                    stats["errors"] += 1
                    print(f"Source sync failed for user {user.id}, {connector_name}: {exc.detail}")
                except Exception as exc:  # keep this cycle moving for other sources/users
                    stats["errors"] += 1
                    await db.rollback()
                    print(f"Source sync failed for user {user.id}, {connector_name}: {exc}")

            if settings.enable_email_integration:
                connections_result = await db.execute(select(EmailConnection).where(
                    EmailConnection.user_id == user.id,
                    EmailConnection.deleted_at.is_(None),
                ))
                for connection in connections_result.scalars().all():
                    try:
                        await sync_job_alerts(connection.provider, user, db)
                        stats["mailbox_syncs"] += 1
                    except HTTPException as exc:
                        stats["errors"] += 1
                        await db.rollback()
                        print(f"Mailbox sync failed for user {user.id}, {connection.provider}: {exc.detail}")
                    except Exception as exc:
                        stats["errors"] += 1
                        await db.rollback()
                        print(f"Mailbox sync failed for user {user.id}, {connection.provider}: {exc}")
    return stats


async def run_agent_cycle() -> dict[str, dict[str, int]]:
    discovery = await run_discovery_cycle()
    digest = await run_daily_digest()
    return {"discovery": discovery, "digest": digest}
