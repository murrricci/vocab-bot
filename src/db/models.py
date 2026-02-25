from datetime import datetime, time

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    SmallInteger,
    String,
    Text,
    Time,
    UniqueConstraint,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    role: Mapped[str] = mapped_column(String(10), nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    username: Mapped[str | None] = mapped_column(String(255))
    timezone: Mapped[str] = mapped_column(String(50), nullable=False, default="UTC")
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default="now()"
    )

    __table_args__ = (
        CheckConstraint("role IN ('teacher', 'student', 'both')", name="users_role_check"),
    )

    words: Mapped[list["Word"]] = relationship(back_populates="teacher")
    schedule: Mapped["QuizSchedule | None"] = relationship(back_populates="student")


class TeacherStudent(Base):
    __tablename__ = "teacher_students"

    teacher_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    student_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default="now()"
    )


class Word(Base):
    __tablename__ = "words"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    teacher_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    word: Mapped[str] = mapped_column(String(255), nullable=False)
    translation: Mapped[str] = mapped_column(String(255), nullable=False)
    association: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default="now()"
    )

    teacher: Mapped["User"] = relationship(back_populates="words")


class StudentWord(Base):
    __tablename__ = "student_words"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    student_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    word_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("words.id", ondelete="CASCADE"), nullable=False
    )
    assigned_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default="now()"
    )

    __table_args__ = (
        UniqueConstraint("student_id", "word_id", name="student_words_student_id_word_id_key"),
    )

    word: Mapped["Word"] = relationship()


class QuizSchedule(Base):
    __tablename__ = "quiz_schedules"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    student_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
    )
    send_time: Mapped[time] = mapped_column(Time, nullable=False, default=time(9, 0))
    timezone: Mapped[str] = mapped_column(String(50), nullable=False, default="UTC")
    active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    task_type: Mapped[str] = mapped_column(String(10), nullable=False, default="quiz")
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default="now()"
    )

    student: Mapped["User"] = relationship(back_populates="schedule")


class QuizSession(Base):
    __tablename__ = "quiz_sessions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    student_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    word_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("words.id", ondelete="CASCADE"), nullable=False
    )
    telegram_message_id: Mapped[int | None] = mapped_column(Integer)
    sent_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default="now()"
    )
    answered_at: Mapped[datetime | None] = mapped_column(DateTime)
    is_correct: Mapped[bool | None] = mapped_column(Boolean)
    attempt: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=1)
    hint_sent: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    task_type: Mapped[str] = mapped_column(String(10), nullable=False, default="quiz")

    word: Mapped["Word"] = relationship()
