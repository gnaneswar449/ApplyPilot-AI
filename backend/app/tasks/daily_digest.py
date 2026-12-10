"""Run once daily from a system scheduler: python -m app.tasks.daily_digest."""
import asyncio
import smtplib
from datetime import datetime, timedelta, timezone

from sqlalchemy import select

from app.core.database import AsyncSessionLocal
from app.models.notification import Notification
from app.models.email import EmailAlertCandidate
from app.models.opportunity import JobApplication, Opportunity
from app.models.profile import CareerPreference
from app.models.user import User
from app.services.notification_digest import (
    build_digest_email,
    deadline_stage,
    digest_summary,
    send_digest_email,
    smtp_configured,
)


async def run_daily_digest(now: datetime | None = None) -> dict[str, int]:
    now = now or datetime.now(timezone.utc)
    today = now.date()
    cutoff = now - timedelta(days=1)
    deadline_cutoff = now + timedelta(days=7)
    result_counts = {"users": 0, "notifications": 0, "emails_sent": 0}

    async with AsyncSessionLocal() as db:
        user_rows = await db.execute(select(User.id, User.email, User.full_name).where(User.is_active.is_(True), User.deleted_at.is_(None)))
        for user_id, email, full_name in user_rows.all():
            result_counts["users"] += 1
            preferences_result = await db.execute(
                select(CareerPreference).where(CareerPreference.user_id == user_id, CareerPreference.deleted_at.is_(None))
            )
            preferences = preferences_result.scalar_one_or_none()
            in_app = preferences.in_app_notifications if preferences else True
            email_enabled = preferences.email_notifications if preferences else True

            new_jobs_result = await db.execute(
                select(Opportunity).where(
                    Opportunity.user_id == user_id,
                    Opportunity.deleted_at.is_(None),
                    Opportunity.is_duplicate.is_(False),
                    Opportunity.created_at >= cutoff,
                ).order_by(Opportunity.created_at.desc()).limit(10)
            )
            new_jobs = [
                {"title": job.title, "company": job.company, "url": job.original_application_url}
                for job in new_jobs_result.scalars().all()
            ]

            deadline_result = await db.execute(
                select(Opportunity).where(
                    Opportunity.user_id == user_id,
                    Opportunity.deleted_at.is_(None),
                    Opportunity.application_deadline > now,
                    Opportunity.application_deadline <= deadline_cutoff,
                ).order_by(Opportunity.application_deadline.asc())
            )
            upcoming = deadline_result.scalars().all()
            deadlines = [
                {
                    "title": opportunity.title,
                    "company": opportunity.company,
                    "deadline": opportunity.application_deadline.isoformat(),
                    "url": opportunity.original_application_url,
                }
                for opportunity in upcoming
            ]

            application_result = await db.execute(
                select(JobApplication).where(
                    JobApplication.user_id == user_id,
                    JobApplication.deleted_at.is_(None),
                    JobApplication.updated_at >= cutoff,
                    JobApplication.status.in_(["submitted", "interview", "rejected", "withdrawn"]),
                ).order_by(JobApplication.updated_at.desc()).limit(10)
            )
            application_updates = [
                {"title": f"{application.title} at {application.company}", "company": application.company, "status": application.status}
                for application in application_result.scalars().all()
            ]

            email_alerts_result = await db.execute(select(EmailAlertCandidate).where(
                EmailAlertCandidate.user_id == user_id,
                EmailAlertCandidate.deleted_at.is_(None),
                EmailAlertCandidate.status == "pending",
                EmailAlertCandidate.created_at >= cutoff,
            ).order_by(EmailAlertCandidate.created_at.desc()).limit(10))
            email_alerts = [
                {"title": candidate.title, "company": candidate.company, "url": candidate.application_url}
                for candidate in email_alerts_result.scalars().all()
            ]

            generated: list[Notification] = []
            if in_app:
                reminder_specs = []
                for opportunity in upcoming:
                    stage = deadline_stage(opportunity.application_deadline, today)
                    if stage:
                        stage_name, days_left = stage
                        reminder_specs.append((opportunity, stage_name, days_left))
                keys = [f"deadline:{opportunity.id}:{stage}" for opportunity, stage, _ in reminder_specs]
                existing_keys = set()
                if keys:
                    existing_result = await db.execute(
                        select(Notification.dedupe_key).where(
                            Notification.user_id == user_id,
                            Notification.deleted_at.is_(None),
                            Notification.dedupe_key.in_(keys),
                        )
                    )
                    existing_keys = set(existing_result.scalars().all())
                for opportunity, stage, days_left in reminder_specs:
                    key = f"deadline:{opportunity.id}:{stage}"
                    if key in existing_keys:
                        continue
                    day_label = "tomorrow" if days_left == 1 else "in 3 days"
                    generated.append(Notification(
                        user_id=user_id,
                        kind="deadline_reminder",
                        dedupe_key=key,
                        title=f"Application deadline {day_label}",
                        message=f"{opportunity.title} at {opportunity.company} closes {day_label}.",
                        action_url="/inbox",
                        data={"opportunity_id": str(opportunity.id), "deadline": opportunity.application_deadline.isoformat(), "days_left": days_left},
                    ))

            has_activity = bool(new_jobs or deadlines or application_updates or email_alerts)
            digest = None
            digest_key = f"digest:{today.isoformat()}"
            if has_activity and (in_app or email_enabled):
                digest_result = await db.execute(
                    select(Notification).where(
                        Notification.user_id == user_id,
                        Notification.dedupe_key == digest_key,
                        Notification.deleted_at.is_(None),
                    )
                )
                digest = digest_result.scalar_one_or_none()
                if digest is None:
                    summary = digest_summary(new_jobs, deadlines, application_updates, email_alerts)
                    digest = Notification(
                        user_id=user_id,
                        kind="daily_digest",
                        dedupe_key=digest_key,
                        title="Your daily job-search digest",
                        message=summary,
                        action_url="/integrations" if email_alerts else "/dashboard",
                        data={"opportunities": new_jobs, "deadlines": deadlines, "applications": application_updates, "email_alerts": email_alerts},
                    )
                    generated.append(digest)

            db.add_all(generated)
            await db.flush()
            result_counts["notifications"] += len(generated)
            if digest and email_enabled and smtp_configured() and not digest.emailed_at:
                body = build_digest_email(full_name, digest.message, new_jobs, deadlines, application_updates, email_alerts)
                try:
                    await asyncio.to_thread(send_digest_email, email, digest.title, body)
                    digest.emailed_at = now
                    for notification in generated:
                        if notification.kind == "deadline_reminder":
                            notification.emailed_at = now
                    result_counts["emails_sent"] += 1
                except (OSError, TimeoutError, smtplib.SMTPException) as exc:
                    print(f"Daily digest email failed for user {user_id}: {exc}")
            await db.commit()

    return result_counts


def main() -> None:
    print(asyncio.run(run_daily_digest()))


if __name__ == "__main__":
    main()
