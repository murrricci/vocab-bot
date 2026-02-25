import logging

from aiogram import Bot, Router
from aiogram.filters import Command
from aiogram.types import Message
from sqlalchemy.ext.asyncio import AsyncSession

from src.db.repositories import quiz_repo, user_repo, word_repo
from src.services.quiz_engine import send_fill_blank, send_quiz

logger = logging.getLogger(__name__)
router = Router()


@router.message(Command("addwords"))
async def cmd_addwords(message: Message, session: AsyncSession) -> None:
    user = await user_repo.get_by_id(session, message.from_user.id)
    if not user or user.role not in ("teacher", "both"):
        await message.answer("Эта команда доступна только учителям.")
        return

    text = message.text.replace("/addwords", "", 1).strip()
    if not text:
        await message.answer(
            "Формат:\n"
            "/addwords [@username]\n"
            "слово, перевод, ассоциация\n"
            "слово2, перевод2\n\n"
            "Ассоциация опциональна.\n"
            "@username — назначить слова конкретному ученику."
        )
        return

    lines = text.strip().split("\n")
    target_student = None
    first_line = lines[0].strip()

    if first_line.startswith("@") and "," not in first_line:
        student_ref = first_line
        lines = lines[1:]
        if student_ref.startswith("@"):
            target_student = await user_repo.get_by_username(session, student_ref[1:])
        if not target_student:
            await message.answer("Ученик не найден. Убедитесь, что он зарегистрирован в боте.")
            return
        if target_student.role not in ("student", "both"):
            await message.answer("Указанный пользователь не является учеником.")
            return
        students = await user_repo.get_students_for_teacher(session, user.id)
        if target_student.id not in {s.id for s in students}:
            await message.answer("Этот ученик не привязан к вам.")
            return
    elif first_line.isdigit() and "," not in first_line:
        student_id = int(first_line)
        lines = lines[1:]
        target_student = await user_repo.get_by_id(session, student_id)
        if not target_student:
            await message.answer("Ученик не найден.")
            return
        if target_student.role not in ("student", "both"):
            await message.answer("Указанный пользователь не является учеником.")
            return
        students = await user_repo.get_students_for_teacher(session, user.id)
        if target_student.id not in {s.id for s in students}:
            await message.answer("Этот ученик не привязан к вам.")
            return

    words = []
    errors = []
    for i, line in enumerate(lines, 1):
        line = line.strip()
        if not line:
            continue
        parts = [p.strip() for p in line.split(",")]
        if len(parts) < 2:
            errors.append(f"Строка {i}: нужно минимум слово и перевод")
            continue
        word_data = {
            "word": parts[0],
            "translation": parts[1],
        }
        if len(parts) >= 3:
            word_data["association"] = parts[2]
        words.append(word_data)

    if errors:
        await message.answer("Ошибки:\n" + "\n".join(errors))
        return

    if not words:
        await message.answer("Не найдено слов для добавления.")
        return

    count = await word_repo.bulk_create(session, user.id, words)

    if target_student:
        all_teacher_words = await word_repo.get_words_for_teacher(session, user.id)
        new_word_names = {w["word"] for w in words}
        new_word_ids = [w.id for w in all_teacher_words if w.word in new_word_names]
        assigned = await word_repo.assign_words_to_student(
            session, target_student.id, new_word_ids
        )
        await session.commit()
        student_display = f"@{target_student.username}" if target_student.username else target_student.name
        await message.answer(
            f"Добавлено слов: {count}\n"
            f"Назначено ученику {student_display}: {assigned}"
        )
        logger.info(
            "Teacher %d added %d words, assigned %d to student %d",
            user.id, count, assigned, target_student.id,
        )
    else:
        await session.commit()
        await message.answer(f"Добавлено слов: {count}")
        logger.info("Teacher %d added %d words", user.id, count)


@router.message(Command("addstudent"))
async def cmd_addstudent(message: Message, session: AsyncSession) -> None:
    teacher = await user_repo.get_by_id(session, message.from_user.id)
    if not teacher or teacher.role not in ("teacher", "both"):
        await message.answer("Эта команда доступна только учителям.")
        return

    text = message.text.replace("/addstudent", "", 1).strip()
    if not text:
        await message.answer(
            "Формат: /addstudent @username или /addstudent telegram_id"
        )
        return

    student = None
    if text.startswith("@"):
        username = text[1:]
        student = await user_repo.get_by_username(session, username)
    elif text.isdigit():
        student = await user_repo.get_by_id(session, int(text))

    if not student:
        await message.answer(
            "Ученик не найден. Убедитесь, что ученик зарегистрировался в боте."
        )
        return

    if student.role not in ("student", "both"):
        await message.answer("Указанный пользователь не является учеником.")
        return

    await user_repo.add_student_to_teacher(session, teacher.id, student.id)

    all_words = await word_repo.get_words_for_teacher(session, teacher.id)
    if all_words:
        word_ids = [w.id for w in all_words]
        assigned = await word_repo.assign_words_to_student(
            session, student.id, word_ids
        )
        await session.commit()
        await message.answer(
            f"Ученик {student.name} привязан! Назначено слов: {assigned}"
        )
    else:
        await session.commit()
        await message.answer(
            f"Ученик {student.name} привязан! "
            "Добавьте слова через /addwords, затем они будут назначены."
        )
    logger.info("Teacher %d linked student %d", teacher.id, student.id)


@router.message(Command("settime"))
async def cmd_settime(message: Message, session: AsyncSession) -> None:
    teacher = await user_repo.get_by_id(session, message.from_user.id)
    if not teacher or teacher.role not in ("teacher", "both"):
        await message.answer("Эта команда доступна только учителям.")
        return

    text = message.text.replace("/settime", "", 1).strip()
    if not text:
        await message.answer(
            "Формат: /settime @username HH:MM [timezone] [quiz|fill]\n"
            "Пример: /settime @student 09:00 Europe/Moscow fill"
        )
        return

    parts = text.split()
    if len(parts) < 2:
        await message.answer("Укажите ученика и время. Пример: /settime @student 09:00")
        return

    student_ref = parts[0]
    time_str = parts[1]
    timezone = "UTC"
    task_type = "quiz"

    for part in parts[2:]:
        if part in ("quiz", "fill"):
            task_type = part
        else:
            timezone = part

    student = None
    if student_ref.startswith("@"):
        student = await user_repo.get_by_username(session, student_ref[1:])
    elif student_ref.isdigit():
        student = await user_repo.get_by_id(session, int(student_ref))

    if not student:
        await message.answer("Ученик не найден.")
        return

    try:
        h, m = time_str.split(":")
        int(h)
        int(m)
    except (ValueError, AttributeError):
        await message.answer("Неверный формат времени. Используйте HH:MM")
        return

    await quiz_repo.set_schedule(session, student.id, time_str, timezone, task_type)
    await session.commit()

    type_label = "квиз" if task_type == "quiz" else "вставь слово"
    await message.answer(
        f"Расписание для {student.name}: ежедневно в {time_str} ({timezone}), тип: {type_label}"
    )
    logger.info(
        "Schedule set for student %d: %s %s %s", student.id, time_str, timezone, task_type
    )


@router.message(Command("stats"))
async def cmd_stats(message: Message, session: AsyncSession) -> None:
    teacher = await user_repo.get_by_id(session, message.from_user.id)
    if not teacher or teacher.role not in ("teacher", "both"):
        await message.answer("Эта команда доступна только учителям.")
        return

    students = await user_repo.get_students_for_teacher(session, teacher.id)
    if not students:
        await message.answer("У вас пока нет учеников.")
        return

    lines = ["Статистика учеников:\n"]
    for student in students:
        stats = await quiz_repo.get_stats(session, student.id)
        lines.append(
            f"{student.name}:\n"
            f"  Слов назначено: {stats['total_words']}\n"
            f"  Квизов пройдено: {stats['total_quizzes']}\n"
            f"  Правильных: {stats['correct']}\n"
            f"  Точность: {stats['accuracy']}%\n"
        )

    await message.answer("\n".join(lines))


@router.message(Command("quiz"))
async def cmd_quiz(message: Message, session: AsyncSession, bot: Bot) -> None:
    teacher = await user_repo.get_by_id(session, message.from_user.id)
    if not teacher or teacher.role not in ("teacher", "both"):
        await message.answer("Эта команда доступна только учителям.")
        return

    text = message.text.replace("/quiz", "", 1).strip()
    if not text:
        await message.answer(
            "Формат: /quiz @username [quiz|fill]"
        )
        return

    parts = text.split()
    student_ref = parts[0]
    task_type = parts[1] if len(parts) > 1 and parts[1] in ("quiz", "fill") else "quiz"

    student = None
    if student_ref.startswith("@"):
        student = await user_repo.get_by_username(session, student_ref[1:])
    elif student_ref.isdigit():
        student = await user_repo.get_by_id(session, int(student_ref))

    if not student:
        await message.answer(
            "Ученик не найден. Убедитесь, что ученик зарегистрировался в боте."
        )
        return

    if student.role not in ("student", "both"):
        await message.answer("Указанный пользователь не является учеником.")
        return

    students = await user_repo.get_students_for_teacher(session, teacher.id)
    student_ids = {s.id for s in students}
    if student.id not in student_ids:
        await message.answer("Этот ученик не привязан к вам.")
        return

    word = await quiz_repo.get_word_for_quiz(session, student.id)
    if not word:
        await message.answer("У ученика нет неотвеченных слов для квиза.")
        return

    student_display = f"@{student.username}" if student.username else student.name

    if task_type == "fill":
        success = await send_fill_blank(bot, session, student.id, word)
        if success:
            await message.answer(f"Задание «вставь слово» отправлено ученику {student_display}")
        else:
            await message.answer(
                "Не удалось сгенерировать предложение. Попробуйте позже или используйте обычный квиз."
            )
    else:
        await send_quiz(bot, session, student.id, word)
        await message.answer(f"Квиз отправлен ученику {student_display}")

    logger.info("Teacher %d sent %s to student %d", teacher.id, task_type, student.id)
