from datetime import datetime, timezone
from uuid import UUID

from fastapi import APIRouter, HTTPException, Query
from sqlalchemy import func, select, update

from app.api.deps import CurrentUser, DbSession
from app.models.notification import Notification
from app.models.profile import CareerPreference
from app.schemas.notification import NotificationPage

router = APIRouter()


async def _in_app_enabled(db: DbSession, user_id: UUID) -> bool:
    result = await db.execute(
        select(CareerPreference.in_app_notifications).where(
            CareerPreference.user_id == user_id, CareerPreference.deleted_at.is_(None)
        )
    )
    value = result.scalar_one_or_none()
    return value is not False


@router.get("/", response_model=NotificationPage)
async def list_notifications(
    current_user: CurrentUser,
    db: DbSession,
    limit: int = Query(default=30, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    unread_only: bool = False,
):
    base = select(Notification).where(
        Notification.user_id == current_user.id, Notification.deleted_at.is_(None)
    )
    unread = base.where(Notification.read_at.is_(None))
    unread_count = int((await db.execute(select(func.count()).select_from(unread.subquery()))).scalar_one())
    if not await _in_app_enabled(db, current_user.id):
        return NotificationPage(items=[], total=0, unread_count=0, limit=limit, offset=offset)
    query = unread if unread_only else base
    total = int((await db.execute(select(func.count()).select_from(query.subquery()))).scalar_one())
    rows = await db.execute(
        query.order_by(Notification.created_at.desc()).offset(offset).limit(limit)
    )
    return NotificationPage(items=rows.scalars().all(), total=total, unread_count=unread_count, limit=limit, offset=offset)


@router.get("/unread-count", response_model=dict[str, int])
async def unread_notification_count(current_user: CurrentUser, db: DbSession):
    if not await _in_app_enabled(db, current_user.id):
        return {"count": 0}
    result = await db.execute(
        select(func.count()).select_from(Notification).where(
            Notification.user_id == current_user.id,
            Notification.deleted_at.is_(None),
            Notification.read_at.is_(None),
        )
    )
    return {"count": int(result.scalar_one())}


@router.post("/{notification_id}/read", response_model=dict[str, bool])
async def mark_notification_read(notification_id: UUID, current_user: CurrentUser, db: DbSession):
    result = await db.execute(
        select(Notification).where(
            Notification.id == notification_id,
            Notification.user_id == current_user.id,
            Notification.deleted_at.is_(None),
        )
    )
    notification = result.scalar_one_or_none()
    if notification is None:
        raise HTTPException(status_code=404, detail="Notification not found")
    if notification.read_at is None:
        notification.read_at = datetime.now(timezone.utc)
        await db.commit()
    return {"success": True}


@router.post("/read-all", response_model=dict[str, int])
async def mark_all_notifications_read(current_user: CurrentUser, db: DbSession):
    result = await db.execute(
        update(Notification)
        .where(
            Notification.user_id == current_user.id,
            Notification.deleted_at.is_(None),
            Notification.read_at.is_(None),
        )
        .values(read_at=datetime.now(timezone.utc))
    )
    await db.commit()
    return {"updated": result.rowcount or 0}
