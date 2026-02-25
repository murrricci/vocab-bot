from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.db.models import TeacherStudent, User


async def get_or_create(
    session: AsyncSession,
    telegram_id: int,
    name: str,
    username: str | None,
    role: str,
) -> User:
    user = await session.get(User, telegram_id)
    if user:
        return user
    user = User(id=telegram_id, name=name, username=username, role=role)
    session.add(user)
    await session.flush()
    return user


async def get_by_id(session: AsyncSession, telegram_id: int) -> User | None:
    return await session.get(User, telegram_id)


async def get_students_for_teacher(
    session: AsyncSession, teacher_id: int
) -> list[User]:
    stmt = (
        select(User)
        .join(TeacherStudent, TeacherStudent.student_id == User.id)
        .where(TeacherStudent.teacher_id == teacher_id)
    )
    result = await session.execute(stmt)
    return list(result.scalars().all())


async def add_student_to_teacher(
    session: AsyncSession, teacher_id: int, student_id: int
) -> TeacherStudent:
    link = TeacherStudent(teacher_id=teacher_id, student_id=student_id)
    session.add(link)
    await session.flush()
    return link


async def get_by_username(session: AsyncSession, username: str) -> User | None:
    stmt = select(User).where(User.username == username)
    result = await session.execute(stmt)
    return result.scalar_one_or_none()
