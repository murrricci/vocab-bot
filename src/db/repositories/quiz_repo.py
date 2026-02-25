from datetime import datetime

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from src.db.models import QuizSchedule, QuizSession, StudentWord, Word


async def create_session(
    session: AsyncSession,
    student_id: int,
    word_id: int,
    telegram_message_id: int | None = None,
    attempt: int = 1,
    task_type: str = "quiz",
) -> QuizSession:
    qs = QuizSession(
        student_id=student_id,
        word_id=word_id,
        telegram_message_id=telegram_message_id,
        attempt=attempt,
        task_type=task_type,
    )
    session.add(qs)
    await session.flush()
    return qs


async def update_answer(
    session: AsyncSession,
    quiz_session_id: int,
    is_correct: bool,
) -> None:
    stmt = (
        update(QuizSession)
        .where(QuizSession.id == quiz_session_id)
        .values(answered_at=datetime.utcnow(), is_correct=is_correct)
    )
    await session.execute(stmt)
    await session.flush()


async def mark_hint_sent(
    session: AsyncSession, quiz_session_id: int
) -> None:
    stmt = (
        update(QuizSession)
        .where(QuizSession.id == quiz_session_id)
        .values(hint_sent=True)
    )
    await session.execute(stmt)
    await session.flush()


async def get_unanswered(
    session: AsyncSession, student_id: int, task_type: str | None = None
) -> list[QuizSession]:
    conditions = [
        QuizSession.student_id == student_id,
        QuizSession.answered_at.is_(None),
    ]
    if task_type:
        conditions.append(QuizSession.task_type == task_type)
    stmt = (
        select(QuizSession)
        .where(*conditions)
        .order_by(QuizSession.sent_at.desc())
    )
    result = await session.execute(stmt)
    return list(result.scalars().all())


async def get_unanswered_fill(
    session: AsyncSession, student_id: int
) -> QuizSession | None:
    stmt = (
        select(QuizSession)
        .where(
            QuizSession.student_id == student_id,
            QuizSession.answered_at.is_(None),
            QuizSession.task_type == "fill",
        )
        .order_by(QuizSession.sent_at.desc())
        .limit(1)
    )
    result = await session.execute(stmt)
    return result.scalar_one_or_none()


async def get_session_by_poll_id(
    session: AsyncSession, telegram_message_id: int
) -> QuizSession | None:
    stmt = select(QuizSession).where(
        QuizSession.telegram_message_id == telegram_message_id
    )
    result = await session.execute(stmt)
    return result.scalar_one_or_none()


async def get_schedule(
    session: AsyncSession, student_id: int
) -> QuizSchedule | None:
    stmt = select(QuizSchedule).where(QuizSchedule.student_id == student_id)
    result = await session.execute(stmt)
    return result.scalar_one_or_none()


async def set_schedule(
    session: AsyncSession,
    student_id: int,
    send_time: str,
    timezone: str = "UTC",
    task_type: str = "quiz",
) -> QuizSchedule:
    from datetime import time as dt_time

    parts = send_time.split(":")
    t = dt_time(int(parts[0]), int(parts[1]))

    schedule = await get_schedule(session, student_id)
    if schedule:
        schedule.send_time = t
        schedule.timezone = timezone
        schedule.active = True
        schedule.task_type = task_type
        schedule.updated_at = datetime.utcnow()
    else:
        schedule = QuizSchedule(
            student_id=student_id, send_time=t, timezone=timezone, task_type=task_type
        )
        session.add(schedule)
    await session.flush()
    return schedule


async def get_active_schedules(session: AsyncSession) -> list[QuizSchedule]:
    stmt = select(QuizSchedule).where(QuizSchedule.active.is_(True))
    result = await session.execute(stmt)
    return list(result.scalars().all())


async def get_stats(
    session: AsyncSession, student_id: int
) -> dict:
    total_words_stmt = select(func.count()).where(
        StudentWord.student_id == student_id
    )
    total_result = await session.execute(total_words_stmt)
    total_words = total_result.scalar() or 0

    total_quizzes_stmt = select(func.count()).where(
        QuizSession.student_id == student_id
    )
    total_quizzes_result = await session.execute(total_quizzes_stmt)
    total_quizzes = total_quizzes_result.scalar() or 0

    correct_stmt = select(func.count()).where(
        QuizSession.student_id == student_id,
        QuizSession.is_correct.is_(True),
    )
    correct_result = await session.execute(correct_stmt)
    correct = correct_result.scalar() or 0

    return {
        "total_words": total_words,
        "total_quizzes": total_quizzes,
        "correct": correct,
        "accuracy": round(correct / total_quizzes * 100, 1) if total_quizzes else 0,
    }


async def get_word_for_quiz(
    session: AsyncSession, student_id: int
) -> Word | None:
    answered_subq = (
        select(QuizSession.word_id)
        .where(
            QuizSession.student_id == student_id,
            QuizSession.is_correct.is_(True),
        )
        .correlate(None)
        .scalar_subquery()
    )
    stmt = (
        select(Word)
        .join(StudentWord, StudentWord.word_id == Word.id)
        .where(
            StudentWord.student_id == student_id,
            Word.id.notin_(answered_subq),
        )
        .order_by(func.random())
        .limit(1)
    )
    result = await session.execute(stmt)
    return result.scalar_one_or_none()
