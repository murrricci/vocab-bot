"""Step definitions for quiz.feature"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from pytest_bdd import given, when, then, scenarios, parsers
from sqlalchemy import select

from src.db.models import QuizSession, Word
from src.db.repositories import user_repo, word_repo, quiz_repo
from src.services.quiz_engine import send_quiz, handle_wrong_answer

scenarios("../features/quiz.feature")


@pytest.fixture
def ctx():
    return {}


@pytest.fixture
def mock_bot():
    bot = AsyncMock()
    poll_msg = MagicMock()
    poll_msg.message_id = 9999
    bot.send_poll = AsyncMock(return_value=poll_msg)
    bot.send_message = AsyncMock()
    return bot


# ---------------------------------------------------------------------------
# GIVEN
# ---------------------------------------------------------------------------
@given(
    parsers.parse('a registered teacher with telegram_id {tid:d} and name "{name}"'),
    target_fixture="ctx",
)
def given_teacher(tid, name, session, run, ctx):
    run(user_repo.get_or_create(session, tid, name, name.lower(), "teacher"))
    run(session.commit())
    ctx["tid"] = tid
    ctx["name"] = name
    return ctx


@given(
    parsers.parse('a registered student with telegram_id {tid:d} and name "{name}"'),
)
def given_student(tid, name, session, run, ctx):
    run(user_repo.get_or_create(session, tid, name, name.lower(), "student"))
    run(session.commit())
    ctx.setdefault("students", []).append(tid)


@given(parsers.parse("student {sid:d} is linked to teacher {tid:d}"))
def given_student_linked(sid, tid, session, run):
    run(user_repo.add_student_to_teacher(session, tid, sid))
    run(session.commit())


@given(parsers.parse("teacher {tid:d} has words:"))
def given_teacher_words(tid, session, run, ctx, datatable):
    # datatable is list of lists; first row is headers
    headers = datatable[0]
    words = []
    for row in datatable[1:]:
        row_dict = dict(zip(headers, row))
        w = {"word": row_dict["word"], "translation": row_dict["translation"]}
        if "association" in row_dict and row_dict["association"].strip():
            w["association"] = row_dict["association"].strip()
        words.append(w)
    run(word_repo.bulk_create(session, tid, words))
    run(session.commit())


@given(parsers.parse("words are assigned to student {sid:d}"))
def given_words_assigned(sid, session, run, ctx):
    tid = ctx["tid"]
    all_words = run(word_repo.get_words_for_teacher(session, tid))
    word_ids = [w.id for w in all_words]
    run(word_repo.assign_words_to_student(session, sid, word_ids))
    run(session.commit())


@given(parsers.parse('a quiz session exists for student {sid:d} with word "{word_text}"'))
def given_quiz_session(sid, word_text, session, run, ctx):
    result = run(session.execute(select(Word).where(Word.word == word_text)))
    word = result.scalar_one()
    qs = run(quiz_repo.create_session(session, sid, word.id, telegram_message_id=8888))
    run(session.commit())
    ctx["quiz_session_id"] = qs.id
    ctx["quiz_word"] = word


# ---------------------------------------------------------------------------
# WHEN
# ---------------------------------------------------------------------------
@when(parsers.parse("a quiz is sent to student {sid:d}"))
def when_quiz_sent(sid, session, run, ctx, mock_bot):
    word = run(quiz_repo.get_word_for_quiz(session, sid))
    assert word is not None, f"No word available for quiz for student {sid}"

    with patch("src.services.quiz_engine.generate_quiz_options", new_callable=AsyncMock) as mock_llm:
        mock_llm.return_value = {
            "wrong_options": ["неверный1", "неверный2", "неверный3"],
            "example_sentence": "This is an example.",
        }
        run(send_quiz(mock_bot, session, sid, word))

    ctx["quiz_student"] = sid


@when(parsers.parse("student {sid:d} answers correctly"))
def when_student_answers_correctly(sid, session, run, ctx):
    run(quiz_repo.update_answer(session, ctx["quiz_session_id"], True))
    run(session.commit())


@when(parsers.parse("student {sid:d} answers incorrectly"))
def when_student_answers_incorrectly(sid, session, run, ctx, mock_bot):
    run(quiz_repo.update_answer(session, ctx["quiz_session_id"], False))
    run(session.commit())

    qs = run(session.get(QuizSession, ctx["quiz_session_id"]))
    word = ctx["quiz_word"]

    with patch("src.services.quiz_engine.generate_quiz_options", new_callable=AsyncMock) as mock_llm:
        mock_llm.return_value = {
            "wrong_options": ["неверный1", "неверный2", "неверный3"],
            "example_sentence": "Example.",
        }
        run(handle_wrong_answer(mock_bot, session, sid, qs, word))
    run(session.commit())


# ---------------------------------------------------------------------------
# THEN
# ---------------------------------------------------------------------------
@then(parsers.parse("a quiz session should be created for student {sid:d}"))
def then_quiz_session_created(sid, session, run):
    result = run(
        session.execute(select(QuizSession).where(QuizSession.student_id == sid))
    )
    sessions = result.scalars().all()
    assert len(sessions) > 0, f"No quiz sessions found for student {sid}"


@then("the quiz session should be marked as correct")
def then_quiz_correct(ctx, session, run):
    session.expire_all()
    qs = run(session.get(QuizSession, ctx["quiz_session_id"]))
    assert qs.is_correct is True, f"Expected correct, got is_correct={qs.is_correct}"


@then("the quiz session should be marked as incorrect")
def then_quiz_incorrect(ctx, session, run):
    session.expire_all()
    qs = run(session.get(QuizSession, ctx["quiz_session_id"]))
    assert qs.is_correct is False, f"Expected incorrect, got is_correct={qs.is_correct}"


@then("a hint should be sent for the quiz session")
def then_hint_sent(ctx, session, run):
    session.expire_all()
    qs = run(session.get(QuizSession, ctx["quiz_session_id"]))
    assert qs.hint_sent is True, f"Expected hint_sent=True, got {qs.hint_sent}"
