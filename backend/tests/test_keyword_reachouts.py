"""Ticket 03: what the user says that says they are off to be busy (「关键词延时搭话」) plans
one reach-out two hours later: not before, and none for a turn without the words."""

import sqlite3
from dataclasses import replace
from datetime import UTC, datetime, timedelta

import pytest

from eidolon.config import Settings
from tests.conftest import ClientFactory
from tests.fakes import FakeClock, FakeLLM
from tests.test_reach_outs import afternoon, backend_of, live_in, reach_outs, record
from tests.test_text_turn import send_turn, start_conversation

REPLY = ["<ja>はい</ja><zh>好的</zh>"]
REACH_OUT = ["<ja>忙しくなった？</ja><zh>忙完了吗？</zh>"]


@pytest.fixture
def settings(settings: Settings) -> Settings:
    return replace(settings, reach_outs=True)


def keyword_tasks(database):
    with sqlite3.connect(database) as db:
        return db.execute(
            "SELECT keyword, said, due_at FROM reach_out_keywords"
        ).fetchall()


async def a_turn(make_client: ClientFactory, settings: Settings, text: str):
    clock = FakeClock(datetime(2026, 6, 1, 4, 0, tzinfo=UTC))
    llm = FakeLLM(REPLY, REACH_OUT)
    client = make_client(llm, clock=clock, settings=settings)
    await live_in(client, afternoon(clock.now))
    conversation = await start_conversation(client)
    await send_turn(client, conversation, text)
    return client, llm, clock, conversation


async def test_saying_they_are_busy_plans_a_reach_out_two_hours_later(
    make_client: ClientFactory, settings: Settings
):
    client, llm, clock, conversation = await a_turn(make_client, settings, "我要去忙了，回头聊。")

    [row] = keyword_tasks(settings.database_path)
    assert row[0] == "去忙"
    assert datetime.fromisoformat(row[2]) == clock.now + timedelta(hours=2)

    await backend_of(client).reach_outs.run_due()
    assert reach_outs(await record(client, conversation)) == []  # not yet

    clock.advance(hours=2)
    await backend_of(client).reach_outs.run_due()
    [said] = reach_outs(await record(client, conversation))
    assert said["zh"] == "忙完了吗？"
    assert keyword_tasks(settings.database_path) == []
    assert any(
        "像是要去忙一会儿" in "\n".join(m.content for m in prompt) for prompt in llm.prompts
    )


async def test_a_turn_without_the_words_plans_nothing(
    make_client: ClientFactory, settings: Settings
):
    client, llm, clock, conversation = await a_turn(make_client, settings, "今天天气真好。")

    assert keyword_tasks(settings.database_path) == []
    clock.advance(hours=2)
    await backend_of(client).reach_outs.run_due()
    assert reach_outs(await record(client, conversation)) == []


async def test_reach_outs_off_plans_nothing(make_client: ClientFactory, settings: Settings):
    settings = replace(settings, reach_outs=False)
    client, llm, clock, conversation = await a_turn(make_client, settings, "我要去忙了。")

    assert keyword_tasks(settings.database_path) == []
