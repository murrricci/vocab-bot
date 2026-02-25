import logging

from aiogram import Bot, F, Router
from aiogram.types import Message, PollAnswer
from sqlalchemy.ext.asyncio import AsyncSession

from src.db.database import async_session
from src.db.models import Word
from src.db.repositories import quiz_repo
from src.services.quiz_engine import (
    check_fill_answer,
    get_correct_option,
    handle_wrong_answer,
    send_fill_blank,
)

logger = logging.getLogger(__name__)
router = Router()


@router.poll_answer()
async def on_poll_answer(poll_answer: PollAnswer, bot: Bot) -> None:
    user_id = poll_answer.user.id
    selected = poll_answer.option_ids[0] if poll_answer.option_ids else -1

    async with async_session() as session:
        unanswered = await quiz_repo.get_unanswered(session, user_id)
        if not unanswered:
            logger.warning("No unanswered quiz for user %d", user_id)
            return

        quiz_session = unanswered[0]
        word = await session.get(Word, quiz_session.word_id)
        if not word:
            return

        correct_option = get_correct_option(quiz_session.telegram_message_id)
        if correct_option is not None:
            is_correct = selected == correct_option
        else:
            # Fallback: if cache miss (e.g. bot restarted), mark as correct
            # since Telegram already showed the right answer to the user.
            is_correct = True
            logger.warning(
                "Cache miss for message_id=%d, defaulting to correct",
                quiz_session.telegram_message_id,
            )

        await quiz_repo.update_answer(session, quiz_session.id, is_correct)

        if not is_correct:
            await handle_wrong_answer(
                bot, session, user_id, quiz_session, word
            )
        else:
            await bot.send_message(user_id, "Правильно!")

        await session.commit()
        logger.info(
            "Poll answer from user %d, session %d, correct=%s",
            user_id,
            quiz_session.id,
            is_correct,
        )


@router.message(F.text & ~F.text.startswith("/"))
async def on_text_answer(message: Message, session: AsyncSession, bot: Bot) -> None:
    user_id = message.from_user.id

    fill_session = await quiz_repo.get_unanswered_fill(session, user_id)
    if not fill_session:
        return

    word = await session.get(Word, fill_session.word_id)
    if not word:
        return

    is_correct = check_fill_answer(message.text, word.word)
    await quiz_repo.update_answer(session, fill_session.id, is_correct)

    if is_correct:
        await message.answer("Правильно!")
    else:
        if word.association and not fill_session.hint_sent:
            await quiz_repo.mark_hint_sent(session, fill_session.id)
            success = await send_fill_blank(
                bot, session, user_id, word,
                attempt=fill_session.attempt + 1,
                hint=word.association,
            )
            if not success:
                await message.answer(
                    f"Неправильно! Правильный ответ: {word.word}"
                )
        else:
            await message.answer(
                f"Неправильно! Правильный ответ: {word.word}"
            )

    await session.commit()
    logger.info(
        "Fill answer from user %d, session %d, correct=%s",
        user_id,
        fill_session.id,
        is_correct,
    )
