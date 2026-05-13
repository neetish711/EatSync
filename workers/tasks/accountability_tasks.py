import asyncio
import logging

from workers.celery_app import celery_app

logger = logging.getLogger(__name__)


@celery_app.task
def run_daily_adherence_check_all_users() -> None:
    """Nightly sweep: compute adherence score for every active user."""

    async def _run() -> None:
        from shared.db.repositories import user_repo
        from shared.db.session import AsyncSessionLocal

        async with AsyncSessionLocal() as db:
            users = await user_repo.get_active_users(db)

        for user in users:
            if user.onboarding_status and user.onboarding_status.value == "completed":
                try:
                    from agents.accountability.agent import accountability_agent

                    await accountability_agent.run_daily_check(
                        str(user.id),
                        user.wa_phone_number,
                        user.display_name or "there",
                    )
                except Exception as exc:
                    logger.error(
                        "Daily adherence check failed for user %s: %s",
                        user.id,
                        exc,
                    )

    asyncio.run(_run())


@celery_app.task
def send_weekly_report(user_id: str, phone: str, user_name: str) -> None:
    """Generate and send a weekly progress report via WhatsApp."""

    async def _send() -> None:
        import uuid

        from langchain_openai import ChatOpenAI

        from shared.config import settings
        from shared.db.repositories import accountability_repo
        from shared.db.session import AsyncSessionLocal
        from shared.utils.whatsapp_formatter import wa_sender

        async with AsyncSessionLocal() as db:
            records = await accountability_repo.get_recent_records(
                db, uuid.UUID(user_id), days=7
            )

        if not records:
            logger.info("No records for weekly report: user=%s", user_id)
            return

        scores = [float(r.adherence_score or 0) for r in records]
        avg_score = round(sum(scores) / len(scores), 1)
        meals_logged = sum(r.meals_logged or 0 for r in records)
        meals_planned = sum(3 for _ in records)  # default 3 meals/day
        streak_days = sum(1 for s in scores if s >= 50)

        best_record = max(records, key=lambda r: r.adherence_score or 0)
        best_day = str(best_record.record_date)

        if avg_score >= 80:
            opening = f"🌟 Amazing week, {user_name}!"
        elif avg_score >= 60:
            opening = f"👍 Good effort this week, {user_name}!"
        else:
            opening = f"💪 Let's keep pushing, {user_name}!"

        report = (
            f"{opening}\n\n"
            f"📊 *Weekly Report*\n"
            f"• Average adherence: {avg_score}%\n"
            f"• Meals logged: {meals_logged}/{meals_planned}\n"
            f"• Days on track: {streak_days}/7\n"
            f"• Best day: {best_day}\n\n"
        )

        if avg_score < 60:
            report += "Remember: consistency beats perfection. Small steps every day! 🌱"
        elif avg_score < 80:
            report += "You're building great habits. Keep the momentum going! 🚀"
        else:
            report += "You're crushing it! Your body is thanking you 🎉"

        # Use LLM for a personalised coaching line if available
        try:
            llm = ChatOpenAI(
                model=settings.openai_model,
                api_key=settings.openai_api_key,
                temperature=0.7,
                max_tokens=80,
            )
            prompt = (
                f"Write one encouraging sentence (max 20 words) for a nutrition app user "
                f"who achieved {avg_score}% adherence this week with {streak_days} days on track. "
                f"Be warm and specific. No emojis."
            )
            resp = await llm.ainvoke(prompt)
            report += f"\n\n💬 Coach says: {resp.content.strip()}"
        except Exception as exc:
            logger.warning("LLM coaching line failed: %s", exc)

        await wa_sender.send_text(phone, report)

    asyncio.run(_send())


@celery_app.task
def trigger_weekly_reports_all_users() -> None:
    """Sunday evening: send weekly reports to all completed users."""

    async def _run() -> None:
        from shared.db.repositories import user_repo
        from shared.db.session import AsyncSessionLocal

        async with AsyncSessionLocal() as db:
            users = await user_repo.get_active_users(db)

        for user in users:
            if user.onboarding_status and user.onboarding_status.value == "completed":
                send_weekly_report.delay(
                    str(user.id),
                    user.wa_phone_number,
                    user.display_name or "there",
                )

    asyncio.run(_run())
