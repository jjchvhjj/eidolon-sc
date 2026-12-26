"""Tickets 05, 06, 07: romance mode (「恋爱模式」), a switch for each character: on, her
prompt gains the romance lines; off, or for a character it is not on for, it does not. With
it, an adult interaction switch for grown characters only adds the adult line and tells the
judge they opted in."""

from dataclasses import replace

import pytest

from eidolon.config import Settings
from eidolon.judge import SAID
from eidolon.romance import (
    ROMANCE_ADULT_LINE,
    ROMANCE_CLOSENESS_LINE,
    ROMANCE_LINE,
    romance_lines,
)
from tests.conftest import CharacterConfig, ClientFactory
from tests.fakes import FAKE_JUDGE, FakeLLM, FakeServiceClients, context_of, level
from tests.test_text_turn import send_turn, start_conversation

REPLY = ["<ja>はいっ</ja><zh>好的</zh>"]
ROMANCE = "恋爱模式"


def romance_state(*, on: tuple[str, ...] = (), adult: tuple[str, ...] = ()) -> dict:
    return {"on": list(on), "adult": list(adult), "adult_allowed": ["mano", "kogane"]}


async def test_romance_mode_is_per_character_and_off_by_default(make_client: ClientFactory):
    llm = FakeLLM(*[REPLY] * 4)
    client = make_client(llm)
    conversation = await start_conversation(client)

    await send_turn(client, conversation, "你好")
    context = context_of(llm.prompts[-1])
    assert ROMANCE not in context
    assert ROMANCE_LINE not in context
    assert ROMANCE_CLOSENESS_LINE not in context
    assert ROMANCE_ADULT_LINE not in context
    assert (await client.get("/api/romance")).json() == romance_state()

    assert (await client.put("/api/romance/mano", json={"on": True})).status_code == 204
    assert (await client.get("/api/romance")).json() == romance_state(on=("mano",))

    await send_turn(client, conversation, "你好")
    context = context_of(llm.prompts[-1])
    assert ROMANCE in context
    assert ROMANCE_LINE in context
    assert ROMANCE_CLOSENESS_LINE in context
    assert ROMANCE_ADULT_LINE not in context

    other = await start_conversation(client, "kogane")
    await send_turn(client, other, "你好")
    context = context_of(llm.prompts[-1])
    assert ROMANCE not in context
    assert ROMANCE_CLOSENESS_LINE not in context
    assert ROMANCE_ADULT_LINE not in context

    await client.put("/api/romance/mano", json={"on": False})
    await send_turn(client, conversation, "你好")
    context = context_of(llm.prompts[-1])
    assert ROMANCE not in context
    assert ROMANCE_CLOSENESS_LINE not in context
    assert ROMANCE_ADULT_LINE not in context


def test_romance_lines_open_up_closeness_within_her_own_limits():
    line = "\n".join(romance_lines())
    assert "恋人" in line
    assert "暧昧" in line
    assert "牵手" in line and "拥抱" in line and "依偎" in line
    assert "以这一段为准" in line
    assert "你们两个的私密时刻" in line
    assert "愿意的时候才接" in line
    assert "有别人在场或在工作场合" in line
    assert "不答应这些亲近" in line
    assert "照你自己的性格和口吻" in line
    assert "点到为止" in line
    assert "不写露骨的内容" in line
    assert "性方面的明示或暗示" in line and "仍然不接受" in line
    assert "别的硬性规则照旧" in line
    assert "成人向互动已开启" not in line


def test_romance_lines_adult_interaction_stays_in_character_and_sets_limits():
    line = ROMANCE_ADULT_LINE
    assert "成人向互动已开启" in line and "已满 18 岁" in line
    assert "性意味" in line and "性爱" in line
    assert "不再适用" in line and "以这一段为准" in line
    assert "照你自己的性格、口吻和步调" in line
    assert "别变成另一种人" in line
    assert "他说停或你说不要时就停" in line
    assert "有别人在场或在工作场合" in line
    assert "别的硬性规则照旧" in line
    assert romance_lines(adult=True)[-1] == ROMANCE_ADULT_LINE
    assert ROMANCE_ADULT_LINE not in romance_lines()


async def test_romance_mode_takes_a_known_character_and_a_session(make_client: ClientFactory):
    client = make_client(FakeLLM(REPLY))
    stranger = make_client(FakeLLM(REPLY), user=None)

    assert (await client.put("/api/romance/nobody", json={"on": True})).status_code == 404
    assert (
        await client.put("/api/romance/nobody/adult", json={"on": True})
    ).status_code == 404
    assert (await stranger.put("/api/romance/mano", json={"on": True})).status_code == 401
    assert (
        await stranger.put("/api/romance/mano/adult", json={"on": True})
    ).status_code == 401
    assert stranger is not None


async def test_romance_mode_is_per_worldline(make_client: ClientFactory):
    llm = FakeLLM(*[REPLY] * 4)
    client = make_client(llm)
    conversation = await start_conversation(client)
    await client.put("/api/romance/mano", json={"on": True})
    await send_turn(client, conversation, "你好")
    assert ROMANCE in context_of(llm.prompts[-1])

    line = (await client.post("/api/worldlines", json={"name": "另一条"})).json()
    await client.post(f"/api/worldlines/{line['id']}/switch")
    assert (await client.get("/api/romance")).json() == romance_state()
    other = await start_conversation(client)
    await send_turn(client, other, "你好")
    assert ROMANCE not in context_of(llm.prompts[-1])

    await client.put("/api/romance/mano", json={"on": True})
    await send_turn(client, other, "你好")
    assert ROMANCE in context_of(llm.prompts[-1])

    await client.post("/api/worldlines/main/switch")
    assert (await client.get("/api/romance")).json() == romance_state(on=("mano",))


async def test_adult_interaction_switch_needs_romance_and_turns_off_with_it(
    make_client: ClientFactory,
):
    llm = FakeLLM(*[REPLY] * 3)
    client = make_client(llm)
    conversation = await start_conversation(client)

    res = await client.put("/api/romance/mano/adult", json={"on": True})
    assert res.status_code == 409
    assert res.json()["detail"] == "先开启恋爱模式，才能打开成人向互动"

    await client.put("/api/romance/mano", json={"on": True})
    assert (await client.put("/api/romance/mano/adult", json={"on": True})).status_code == 204
    assert (await client.get("/api/romance")).json() == romance_state(
        on=("mano",), adult=("mano",)
    )

    await send_turn(client, conversation, "今晚想和你更亲近。")
    assert ROMANCE_ADULT_LINE in context_of(llm.prompts[-1])

    assert (await client.put("/api/romance/mano/adult", json={"on": False})).status_code == 204
    assert (await client.get("/api/romance")).json() == romance_state(on=("mano",))

    assert (await client.put("/api/romance/mano/adult", json={"on": True})).status_code == 204
    await client.put("/api/romance/mano", json={"on": False})
    assert (await client.get("/api/romance")).json() == romance_state()
    await send_turn(client, conversation, "你好")
    context = context_of(llm.prompts[-1])
    assert ROMANCE_ADULT_LINE not in context and ROMANCE_LINE not in context


async def test_adult_interaction_is_only_for_grown_characters(
    make_client: ClientFactory, characters: CharacterConfig
):
    characters.add("young", "年少", "sheet", age=17)
    client = make_client(FakeLLM(REPLY))
    state = (await client.get("/api/romance")).json()
    assert state["adult_allowed"] == ["mano", "kogane"]
    assert "young" not in state["adult_allowed"]

    await client.put("/api/romance/young", json={"on": True})
    res = await client.put("/api/romance/young/adult", json={"on": True})
    assert res.status_code == 403
    assert "18" in res.json()["detail"]
    assert (await client.get("/api/romance")).json()["adult"] == []


@pytest.fixture
def judged_settings(settings: Settings) -> Settings:
    """With a judge model, and affinity on."""
    return replace(settings, judge=FAKE_JUDGE, affinity_and_gifts=True)


async def test_adult_interaction_is_told_to_the_judge_only_when_on(
    make_client: ClientFactory, judged_settings: Settings
):
    llm = FakeLLM(REPLY, REPLY)
    clients = FakeServiceClients()
    clients.judge.judgings = [level(3), level(3)]
    client = make_client(llm, clients=clients, settings=judged_settings)
    conversation = await start_conversation(client)
    await client.put("/api/romance/mano", json={"on": True})

    await send_turn(client, conversation, "今天想你了。")
    before = next(s for s in reversed(clients.judge.states) if s.get(SAID) == "今天想你了。")
    assert "关系" not in before

    await client.put("/api/romance/mano/adult", json={"on": True})
    await send_turn(client, conversation, "今晚想和你更亲近。")
    after = next(
        s for s in reversed(clients.judge.states)
        if s.get(SAID) == "今晚想和你更亲近。"
    )
    assert "成人向互动" in after["关系"] and "成年恋人" in after["关系"]
