"""Step definitions for set_time.feature"""

import pytest
from pytest_bdd import given, when, then, scenarios, parsers

from src.bot.handlers.teacher import cmd_settime
from src.db.repositories import user_repo, quiz_repo
from tests.conftest import make_message

scenarios("../features/set_time.feature")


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
    parsers.parse(
        'a registered student with telegram_id {tid:d} and name "{name}" and username "{uname}"'
    ),
)
def given_student(tid, name, uname, session, run, ctx):
    run(user_repo.get_or_create(session, tid, name, uname, "student"))
    run(session.commit())


# ---------------------------------------------------------------------------
# WHEN
# ---------------------------------------------------------------------------
@when(parsers.parse('the teacher sends "{cmd}"'))
def when_teacher_sends(ctx, cmd, session, run):
    msg = make_message(cmd, user_id=ctx["tid"], first_name=ctx["name"])
    run(cmd_settime(msg, session))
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


@then(
    parsers.parse(
        'a quiz schedule should exist for student {sid:d} at "{time_str}" timezone "{tz}"'
    )
)
def then_schedule_exists(sid, time_str, tz, session, run):
    schedule = run(quiz_repo.get_schedule(session, sid))
    assert schedule is not None, f"No schedule found for student {sid}"
    h, m = time_str.split(":")
    assert schedule.send_time.hour == int(h), (
        f"Expected hour {h}, got {schedule.send_time.hour}"
    )
    assert schedule.send_time.minute == int(m), (
        f"Expected minute {m}, got {schedule.send_time.minute}"
    )
    assert schedule.timezone == tz, (
        f"Expected timezone '{tz}', got '{schedule.timezone}'"
    )
