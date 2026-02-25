import logging
from datetime import datetime, time

import pytz
from apscheduler.schedulers.asyncio import AsyncIOScheduler

from src.db.database import async_session
from src.db.repositories import quiz_repo
from src.services.quiz_engine import send_fill_blank, send_quiz

logger = logging.getLogger(__name__)

scheduler = AsyncIOScheduler()


async def check_and_send_quizzes(bot) -> None:
    async with async_session() as session:
        schedules = await quiz_repo.get_active_schedules(session)
        now_utc = datetime.utcnow()

        for schedule in schedules:
            try:
                tz = pytz.timezone(schedule.timezone)
                now_local = now_utc.astimezone(tz)
                current_time = now_local.time()

                send_time = schedule.send_time
                if (
                    send_time.hour == current_time.hour
                    and send_time.minute == current_time.minute
                ):
                    word = await quiz_repo.get_word_for_quiz(
                        session, schedule.student_id
                    )
                    if word:
                        if schedule.task_type == "fill":
                            success = await send_fill_blank(
                                bot, session, schedule.student_id, word
                            )
                            if not success:
                                await send_quiz(bot, session, schedule.student_id, word)
                        else:
                            await send_quiz(bot, session, schedule.student_id, word)
                        logger.info(
                            "Scheduled %s sent to student %d",
                            schedule.task_type,
                            schedule.student_id,
                        )
                    else:
                        logger.debug(
                            "No words for student %d", schedule.student_id
                        )
            except Exception:
                logger.exception(
                    "Error sending scheduled quiz to %d", schedule.student_id
                )


def start_scheduler(bot) -> None:
    scheduler.add_job(
        check_and_send_quizzes,
        "interval",
        minutes=1,
        args=[bot],
        id="quiz_checker",
        replace_existing=True,
    )
    scheduler.start()
    logger.info("Scheduler started")


def stop_scheduler() -> None:
    scheduler.shutdown(wait=False)
    logger.info("Scheduler stopped")
