from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from src.db.models import StudentWord, Word


async def bulk_create(
    session: AsyncSession,
    teacher_id: int,
    words: list[dict],
) -> int:
    objs = [
        Word(
            teacher_id=teacher_id,
            word=w["word"],
            translation=w["translation"],
            association=w.get("association"),
        )
        for w in words
    ]
    session.add_all(objs)
    await session.flush()
    return len(objs)


async def get_words_for_teacher(
    session: AsyncSession, teacher_id: int
) -> list[Word]:
    stmt = select(Word).where(Word.teacher_id == teacher_id)
    result = await session.execute(stmt)
    return list(result.scalars().all())


async def assign_words_to_student(
    session: AsyncSession, student_id: int, word_ids: list[int]
) -> int:
    if not word_ids:
        return 0
    stmt = pg_insert(StudentWord).values(
        [{"student_id": student_id, "word_id": wid} for wid in word_ids]
    )
    stmt = stmt.on_conflict_do_nothing(
        constraint="student_words_student_id_word_id_key"
    )
    result = await session.execute(stmt)
    await session.flush()
    return result.rowcount


async def get_student_words(
    session: AsyncSession, student_id: int
) -> list[StudentWord]:
    stmt = (
        select(StudentWord)
        .where(StudentWord.student_id == student_id)
        .options()
    )
    result = await session.execute(stmt)
    return list(result.scalars().all())


async def get_random_translations(
    session: AsyncSession, teacher_id: int, exclude_word_id: int, limit: int = 3
) -> list[str]:
    stmt = (
        select(Word.translation)
        .where(Word.teacher_id == teacher_id, Word.id != exclude_word_id)
        .order_by(func.random())
        .limit(limit)
    )
    result = await session.execute(stmt)
    return list(result.scalars().all())
