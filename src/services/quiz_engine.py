import logging
import random

from aiogram import Bot
from sqlalchemy.ext.asyncio import AsyncSession

from src.db.models import Word
from src.db.repositories import quiz_repo, word_repo
from src.services.llm import generate_fill_sentence, generate_quiz_options

logger = logging.getLogger(__name__)

# In-memory cache: poll_message_id -> correct_option_id
# Survives for the lifetime of the bot process.
_poll_correct_option: dict[int, int] = {}


async def send_quiz(
    bot: Bot,
    session: AsyncSession,
    student_id: int,
    word: Word,
    attempt: int = 1,
    hint: str | None = None,
) -> None:
    llm_result = await generate_quiz_options(word.word, word.translation)

    if llm_result and len(llm_result.get("wrong_options", [])) >= 3:
        wrong_options = llm_result["wrong_options"][:3]
        example = llm_result.get("example_sentence", "")
    else:
        wrong_options = await word_repo.get_random_translations(
            session, word.teacher_id, word.id, limit=3
        )
        example = ""

    if len(wrong_options) < 3:
        fallback = ["вариант А", "вариант Б", "вариант В"]
        wrong_options.extend(fallback[: 3 - len(wrong_options)])

    options = [word.translation] + wrong_options[:3]
    random.shuffle(options)
    correct_index = options.index(word.translation)

    question = f"Как переводится слово '{word.word}'?"
    if example:
        question += f"\n\nПример: {example}"
    if hint and attempt > 1:
        question += f"\n\nПодсказка: {hint}"

    poll_message = await bot.send_poll(
        chat_id=student_id,
        question=question,
        options=options,
        type="quiz",
        correct_option_id=correct_index,
        is_anonymous=False,
    )

    _poll_correct_option[poll_message.message_id] = correct_index

    quiz_session = await quiz_repo.create_session(
        session,
        student_id=student_id,
        word_id=word.id,
        telegram_message_id=poll_message.message_id,
        attempt=attempt,
    )
    await session.commit()
    logger.info(
        "Quiz sent to %d, word=%s, session_id=%d",
        student_id,
        word.word,
        quiz_session.id,
    )


def get_correct_option(message_id: int) -> int | None:
    return _poll_correct_option.pop(message_id, None)


async def handle_wrong_answer(
    bot: Bot,
    session: AsyncSession,
    student_id: int,
    quiz_session_obj,
    word: Word,
) -> None:
    if word.association and not quiz_session_obj.hint_sent:
        await quiz_repo.mark_hint_sent(session, quiz_session_obj.id)
        await send_quiz(
            bot,
            session,
            student_id,
            word,
            attempt=quiz_session_obj.attempt + 1,
            hint=word.association,
        )
    else:
        await bot.send_message(
            student_id,
            f"Неправильно! Правильный ответ: {word.translation}",
        )


async def send_fill_blank(
    bot: Bot,
    session: AsyncSession,
    student_id: int,
    word: Word,
    attempt: int = 1,
    hint: str | None = None,
) -> bool:
    llm_result = await generate_fill_sentence(word.word, word.translation)
    if not llm_result:
        logger.warning("Failed to generate fill sentence for word=%s", word.word)
        return False

    text = f"Вставьте пропущенное слово:\n{llm_result['sentence']}\n\nПеревод слова: {word.translation}"
    if hint and attempt > 1:
        text += f"\n\nПодсказка: {hint}"

    msg = await bot.send_message(student_id, text)

    quiz_session = await quiz_repo.create_session(
        session,
        student_id=student_id,
        word_id=word.id,
        telegram_message_id=msg.message_id,
        attempt=attempt,
        task_type="fill",
    )
    await session.commit()
    logger.info(
        "Fill-blank sent to %d, word=%s, session_id=%d",
        student_id,
        word.word,
        quiz_session.id,
    )
    return True


def check_fill_answer(answer: str, expected: str) -> bool:
    return answer.strip().lower() == expected.strip().lower()
