"""Step definitions for add_words.feature"""

import pytest
from pytest_bdd import given, when, then, scenarios, parsers
from sqlalchemy import select

from src.bot.handlers.teacher import cmd_addwords
from src.db.models import Word
from src.db.repositories import user_repo
from tests.conftest import make_message

scenarios("../features/add_words.feature")


@pytest.fixture
def ctx():
    return {}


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
    ctx["student_tid"] = tid


# ---------------------------------------------------------------------------
# WHEN
# ---------------------------------------------------------------------------
@when(parsers.parse('the teacher sends "{cmd}"'))
def when_teacher_sends(ctx, cmd, session, run):
    cmd = cmd.replace("\\n", "\n")
    msg = make_message(cmd, user_id=ctx["tid"], first_name=ctx["name"])
    run(cmd_addwords(msg, session))
    ctx["last_msg"] = msg


@when(parsers.parse('user {uid:d} sends "{cmd}"'))
def when_user_sends(ctx, uid, cmd, session, run):
    cmd = cmd.replace("\\n", "\n")
    msg = make_message(cmd, user_id=uid, first_name="AnyUser")
    run(cmd_addwords(msg, session))
    ctx["last_msg"] = msg


# ---------------------------------------------------------------------------
# THEN
# ---------------------------------------------------------------------------
@then(parsers.parse('the bot should reply with text containing "{fragment}"'))
def then_reply_contains(ctx, fragment):
    calls = ctx["last_msg"].answer.call_args_list
    texts = [str(c.args[0]) if c.args else str(c.kwargs.get("text", "")) for c in calls]
    assert any(fragment in t for t in texts), (
        f"Expected '{fragment}' in one of: {texts}"
    )


@then(parsers.parse("{count:d} words should exist in the database for teacher {tid:d}"))
def then_words_count(count, tid, session, run):
    result = run(session.execute(select(Word).where(Word.teacher_id == tid)))
    words = result.scalars().all()
    assert len(words) == count, f"Expected {count} words, got {len(words)}"


@then(parsers.parse('the word "{word}" should have association "{assoc}"'))
def then_word_has_association(word, assoc, session, run):
    result = run(session.execute(select(Word).where(Word.word == word)))
    w = result.scalar_one_or_none()
    assert w is not None, f"Word '{word}' not found"
    assert w.association == assoc, f"Expected association '{assoc}', got '{w.association}'"


@then(parsers.parse('the word "{word}" should have no association'))
def then_word_no_association(word, session, run):
    result = run(session.execute(select(Word).where(Word.word == word)))
    w = result.scalar_one_or_none()
    assert w is not None, f"Word '{word}' not found"
    assert w.association is None, f"Expected no association, got '{w.association}'"
