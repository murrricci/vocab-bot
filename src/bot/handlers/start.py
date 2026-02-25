import logging

from aiogram import F, Router
from aiogram.filters import Command, CommandStart
from aiogram.types import CallbackQuery, Message
from sqlalchemy.ext.asyncio import AsyncSession

from src.bot.keyboards.common import add_student_role_keyboard, role_keyboard
from src.db.repositories import user_repo

logger = logging.getLogger(__name__)
router = Router()


@router.message(CommandStart())
async def cmd_start(message: Message, session: AsyncSession) -> None:
    user = await user_repo.get_by_id(session, message.from_user.id)
    if user:
        if user.role == "teacher":
            await message.answer(
                "Вы зарегистрированы как учитель.\n"
                "Используйте /help для списка команд.\n\n"
                "Хотите также стать учеником, чтобы тестировать квизы на себе?",
                reply_markup=add_student_role_keyboard(),
            )
        else:
            await message.answer(
                f"Вы уже зарегистрированы как {user.role}.\n"
                f"Используйте /help для списка команд."
            )
        return
    await message.answer(
        "Добро пожаловать в Vocab Bot!\n"
        "Выберите вашу роль:",
        reply_markup=role_keyboard(),
    )


@router.message(Command("help"))
async def cmd_help(message: Message, session: AsyncSession) -> None:
    user = await user_repo.get_by_id(session, message.from_user.id)
    if not user:
        await message.answer(
            "Вы ещё не зарегистрированы. Нажмите /start для начала."
        )
        return

    teacher_text = (
        "📚 *Команды учителя:*\n\n"
        "/addwords — добавить слова массивом\n"
        "  Формат: `слово, перевод[, ассоциация]`\n"
        "  Каждое слово с новой строки\n"
        "  Можно указать ученика: `/addwords @username`\n\n"
        "/addstudent @username — привязать ученика\n\n"
        "/settime @username HH:MM \\[timezone\\] \\[quiz\\|fill\\] — расписание\n"
        "  quiz — квиз с вариантами, fill — вставь слово\n\n"
        "/stats — статистика учеников\n\n"
        "/quiz @username \\[quiz\\|fill\\] — отправить задание вручную\n\n"
        "/guide — подробная инструкция\n\n"
        "/help — эта справка"
    )
    student_text = (
        "📖 *Команды ученика:*\n\n"
        "Задания приходят автоматически по расписанию\\.\n"
        "Квиз — отвечайте на опрос\\.\n"
        "Вставь слово — напишите ответ текстом\\.\n\n"
        "/help — эта справка"
    )

    if user.role == "teacher":
        text = teacher_text
    elif user.role == "both":
        text = teacher_text + "\n\n" + student_text
    else:
        text = student_text
    await message.answer(text, parse_mode="MarkdownV2")


@router.message(Command("guide"))
async def cmd_guide(message: Message, session: AsyncSession) -> None:
    user = await user_repo.get_by_id(session, message.from_user.id)
    if not user or user.role not in ("teacher", "both"):
        await message.answer(
            "Инструкция доступна только учителям. "
            "Нажмите /start для регистрации."
        )
        return

    text = (
        "📖 *Инструкция для учителя*\n\n"
        "*Шаг 1\\. Зарегистрируйтесь*\n"
        "Отправьте /start и выберите роль «Учитель»\\.\n\n"
        "*Шаг 2\\. Добавьте слова*\n"
        "Отправьте команду /addwords, а после неё — "
        "список слов, каждое с новой строки\\.\n"
        "Формат: `слово, перевод, ассоциация`\n"
        "Ассоциация необязательна\\.\n\n"
        "Пример:\n"
        "`ephemeral, мимолётный, эфир — быстро исчезает`\n"
        "`resilient, стойкий`\n"
        "`eloquent, красноречивый, элоквент — говорит красиво`\n\n"
        "*Шаг 3\\. Попросите ученика зарегистрироваться*\n"
        "Ученик должен открыть бота и нажать /start, "
        "затем выбрать роль «Ученик»\\.\n\n"
        "*Шаг 4\\. Привяжите ученика*\n"
        "Отправьте: `/addstudent @username_ученика`\n"
        "Все ваши слова автоматически назначатся ученику\\.\n\n"
        "*Шаг 5\\. Настройте расписание*\n"
        "Отправьте: `/settime @username_ученика HH:MM часовой_пояс [quiz|fill]`\n"
        "Например: `/settime @student 09:00 Europe/Moscow`\n"
        "Или с типом «вставь слово»: `/settime @student 09:00 Europe/Moscow fill`\n"
        "Каждый день в указанное время ученик получит задание\\.\n\n"
        "*Шаг 5b\\. Слова для конкретного ученика*\n"
        "Можно добавлять слова сразу для конкретного ученика:\n"
        "`/addwords @username_ученика`\n"
        "слово, перевод, ассоциация\n"
        "Слова добавятся в ваш пул и сразу назначатся ученику\\.\n\n"
        "*Шаг 6\\. Или отправьте задание вручную*\n"
        "Квиз: `/quiz @username_ученика`\n"
        "Вставь слово: `/quiz @username_ученика fill`\n"
        "Ученик сразу получит задание\\.\n\n"
        "*Шаг 7\\. Следите за прогрессом*\n"
        "Команда /stats покажет статистику по всем ученикам: "
        "сколько слов назначено, сколько квизов пройдено, точность\\.\n\n"
        "*Как это работает для ученика?*\n"
        "Два типа заданий:\n"
        "• *Квиз* — опрос с 4 вариантами перевода\\.\n"
        "• *Вставь слово* — предложение с пропуском, ученик пишет ответ текстом\\.\n"
        "Если ответ неправильный и у слова есть ассоциация — "
        "придёт повторное задание с подсказкой\\.\n\n"
        "*Хотите протестировать на себе?*\n"
        "Нажмите /start и выберите «Стать также учеником», "
        "затем привяжите себя командой `/addstudent @ваш_username` "
        "и отправьте себе квиз через `/quiz @ваш_username`\\."
    )
    await message.answer(text, parse_mode="MarkdownV2")


@router.callback_query(F.data.startswith("role:"))
async def on_role_selected(
    callback: CallbackQuery, session: AsyncSession
) -> None:
    role = callback.data.split(":")[1]
    if role not in ("teacher", "student", "both"):
        await callback.answer("Неизвестная роль")
        return

    if role == "both":
        user = await user_repo.get_by_id(session, callback.from_user.id)
        if not user or user.role not in ("teacher", "both"):
            await callback.answer("Эта опция доступна только учителям")
            return
        user.role = "both"
        await session.commit()
        await callback.message.edit_text(
            "Теперь вы учитель и ученик! Можете тестировать квизы на себе."
        )
        await callback.answer()
        logger.info("User %d upgraded to both", user.id)
        return

    user = await user_repo.get_or_create(
        session,
        telegram_id=callback.from_user.id,
        name=callback.from_user.full_name,
        username=callback.from_user.username,
        role=role,
    )
    await session.commit()

    role_name = "учитель" if role == "teacher" else "ученик"
    await callback.message.edit_text(f"Вы зарегистрированы как {role_name}!")
    await callback.answer()
    logger.info("User %d registered as %s", user.id, role)
