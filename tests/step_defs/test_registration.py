"""Step definitions for registration.feature"""

import pytest
from pytest_bdd import given, when, then, scenarios, parsers

from src.bot.handlers.start import cmd_start, on_role_selected
from src.db.repositories import user_repo
from tests.conftest import make_message, make_callback_query

scenarios("../features/registration.feature")


@pytest.fixture
def ctx():
    return {}


# ---------------------------------------------------------------------------
# GIVEN
# ---------------------------------------------------------------------------
@given(
    parsers.parse('a new user with telegram_id {tid:d} and name "{name}"'),
    target_fixture="ctx",
)
def given_new_user(tid, name, ctx):
    ctx["tid"] = tid
    ctx["name"] = name
    ctx["username"] = name.lower()
    return ctx


@given(
    parsers.parse('a registered teacher with telegram_id {tid:d} and name "{name}"'),
    target_fixture="ctx",
)
def given_registered_teacher(tid, name, session, run, ctx):
    run(user_repo.get_or_create(session, tid, name, name.lower(), "teacher"))
    run(session.commit())
    ctx["tid"] = tid
    ctx["name"] = name
    ctx["username"] = name.lower()
    return ctx


# ---------------------------------------------------------------------------
# WHEN
# ---------------------------------------------------------------------------
@when('the user sends "/start"')
def when_user_sends_start(ctx, session, run):
    msg = make_message("/start", user_id=ctx["tid"], first_name=ctx["name"], username=ctx["username"])
    run(cmd_start(msg, session))
    ctx["last_msg"] = msg


@when(parsers.parse('the user selects role "{role}"'))
def when_user_selects_role(ctx, role, session, run):
    cb = make_callback_query(
        f"role:{role}",
        user_id=ctx["tid"],
        first_name=ctx["name"],
        username=ctx["username"],
    )
    run(on_role_selected(cb, session))
    ctx["last_cb"] = cb


# ---------------------------------------------------------------------------
# THEN
# ---------------------------------------------------------------------------
@then(parsers.parse('the bot should reply with text containing "{fragment}"'))
def then_reply_contains(ctx, fragment):
    texts = []
    if "last_msg" in ctx:
        for c in ctx["last_msg"].answer.call_args_list:
            texts.append(str(c.args[0]) if c.args else str(c.kwargs.get("text", "")))
    if "last_cb" in ctx:
        for c in ctx["last_cb"].message.edit_text.call_args_list:
            texts.append(str(c.args[0]) if c.args else "")
    assert any(fragment in t for t in texts), (
        f"Expected '{fragment}' in one of: {texts}"
    )


@then(parsers.parse('the user should be saved in the database with role "{role}"'))
def then_user_saved(ctx, role, session, run):
    user = run(user_repo.get_by_id(session, ctx["tid"]))
    assert user is not None, f"User {ctx['tid']} not found in DB"
    assert user.role == role


@then(parsers.parse('the bot should confirm registration as "{role_name}"'))
def then_confirm_registration(ctx, role_name):
    cb = ctx["last_cb"]
    texts = [str(c.args[0]) if c.args else "" for c in cb.message.edit_text.call_args_list]
    assert any(role_name in t for t in texts), (
        f"Expected '{role_name}' in one of: {texts}"
    )
