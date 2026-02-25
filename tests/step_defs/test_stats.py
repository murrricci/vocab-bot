"""Step definitions for stats.feature"""

import pytest
from pytest_bdd import given, when, then, scenarios, parsers

from src.bot.handlers.teacher import cmd_stats
from src.db.repositories import user_repo, word_repo, quiz_repo
from tests.conftest import make_message

scenarios("../features/stats.feature")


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


@given(parsers.parse("student {sid:d} has completed {total:d} quizzes with {correct:d} correct"))
def given_quiz_history(sid, total, correct, session, run, ctx):
    tid = ctx["tid"]
    all_words = run(word_repo.get_words_for_teacher(session, tid))
    for i in range(total):
        qs = run(quiz_repo.create_session(session, sid, all_words[i % len(all_words)].id))
        is_correct = i < correct
        run(quiz_repo.update_answer(session, qs.id, is_correct))
    run(session.commit())


# ---------------------------------------------------------------------------
# WHEN
# ---------------------------------------------------------------------------
@when('the teacher sends "/stats"')
def when_teacher_sends_stats(ctx, session, run):
    msg = make_message("/stats", user_id=ctx["tid"], first_name=ctx["name"])
    run(cmd_stats(msg, session))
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
