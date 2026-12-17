"""Ticket 02: when her affinity rises to another tier (「升档」), she plans one moment about
it (in addition to the day's drawn moments) and posts it; a fall or no move plans none."""

import sqlite3
from dataclasses import replace

import pytest

from eidolon.config import Settings
from eidolon.moment_prompt import TIER_UP
from tests.conftest import ClientFactory
from tests.fakes import FAKE_JUDGE, FakeClock, FakeLLM, FakeServiceClients, level
from tests.test_affinity import keep
from tests.test_reach_outs import backend_of
from tests.test_text_turn import send_turn, start_conversation

TURN = ["<ja>はいっ</ja><zh>好的</zh>"]
POST = (
    "<post><ja>今日もいい日だった。</ja><zh>今天也是好日子。</zh></post>"
    "<place>none</place><likes></likes>"
)


@pytest.fixture
def settings(settings: Settings) -> Settings:
    return replace(settings, judge=FAKE_JUDGE, affinity_and_gifts=True, moments=True)


def plans(database):
    with sqlite3.connect(database) as db:
        return db.execute("SELECT kind, character_id FROM moment_plans").fetchall()


def moment_count(database):
    with sqlite3.connect(database) as db:
        return db.execute("SELECT COUNT(*) FROM moments").fetchone()[0]


async def test_a_tier_rising_plans_and_posts_one_tier_up_moment(
    make_client: ClientFactory, settings: Settings
):
    clock = FakeClock()
    llm = FakeLLM(TURN, POST)
    clients = FakeServiceClients(llm)
    clients.judge.judgings = [level(4)]  # +2.0: 39 -> 41, distant -> trust
    client = make_client(llm, clients=clients, clock=clock, settings=settings)
    conversation = await start_conversation(client)
    keep(settings.database_path, "producer", 39, clock.now)

    await send_turn(client, conversation, "今天也想见到你。")

    assert plans(settings.database_path) == [("tier_up", "mano")]
    await backend_of(client).moments.run_due()
    assert moment_count(settings.database_path) == 1
    assert ("tier_up", "mano") not in plans(settings.database_path)
    assert any(TIER_UP in "\n".join(m.content for m in prompt) for prompt in llm.prompts)


async def test_no_move_or_a_fall_plans_no_tier_up_moment(
    make_client: ClientFactory, settings: Settings
):
    clock = FakeClock()
    llm = FakeLLM(TURN, TURN)
    clients = FakeServiceClients(llm)
    clients.judge.judgings = [level(2), level(0)]  # 39: no effect; 40: trust -> distant, down
    client = make_client(llm, clients=clients, clock=clock, settings=settings)
    conversation = await start_conversation(client)
    keep(settings.database_path, "producer", 39, clock.now)

    await send_turn(client, conversation, "你好。")
    assert plans(settings.database_path) == []

    keep(settings.database_path, "producer", 40, clock.now)
    await send_turn(client, conversation, "哼。")
    assert plans(settings.database_path) == []


async def test_moments_off_plans_no_tier_up_moment(
    make_client: ClientFactory, settings: Settings
):
    settings = replace(settings, moments=False)
    clock = FakeClock()
    llm = FakeLLM(TURN)
    clients = FakeServiceClients(llm)
    clients.judge.judgings = [level(4)]
    client = make_client(llm, clients=clients, clock=clock, settings=settings)
    conversation = await start_conversation(client)
    keep(settings.database_path, "producer", 39, clock.now)

    await send_turn(client, conversation, "今天也想见到你。")

    assert plans(settings.database_path) == []
