"""Step definitions for add_student.feature"""

import pytest
from pytest_bdd import given, when, then, scenarios, parsers
from sqlalchemy import select

from src.bot.handlers.teacher import cmd_addstudent
from src.db.models import TeacherStudent
from src.db.repositories import user_repo
from tests.conftest import make_message

scenarios("../features/add_student.feature")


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
def given_student_with_username(tid, name, uname, session, run, ctx):
    run(user_repo.get_or_create(session, tid, name, uname, "student"))
    run(session.commit())
    ctx["student_tid"] = tid


# ---------------------------------------------------------------------------
# WHEN
# ---------------------------------------------------------------------------
@when(parsers.parse('the teacher sends "{cmd}"'))
def when_teacher_sends(ctx, cmd, session, run):
    msg = make_message(cmd, user_id=ctx["tid"], first_name=ctx["name"])
    run(cmd_addstudent(msg, session))
    ctx["last_msg"] = msg


@when(parsers.parse('user {uid:d} sends "{cmd}"'))
def when_user_sends(ctx, uid, cmd, session, run):
    msg = make_message(cmd, user_id=uid, first_name="AnyUser")
    run(cmd_addstudent(msg, session))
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


@then(parsers.parse("student {sid:d} should be linked to teacher {tid:d}"))
def then_student_linked(sid, tid, session, run):
    result = run(
        session.execute(
            select(TeacherStudent).where(
                TeacherStudent.teacher_id == tid,
                TeacherStudent.student_id == sid,
            )
        )
    )
    link = result.scalar_one_or_none()
    assert link is not None, f"Student {sid} is not linked to teacher {tid}"
