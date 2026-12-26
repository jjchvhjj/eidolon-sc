"""Ticket 05, 06: romance mode (「恋爱模式」), a switch for each character: on, her prompt
gains the romance lines; off, or for a character it is not on for, it does not."""

from eidolon.romance import ROMANCE_CLOSENESS_LINE, ROMANCE_LINE, romance_lines
from tests.conftest import ClientFactory
from tests.fakes import FakeLLM, context_of
from tests.test_text_turn import send_turn, start_conversation

REPLY = ["<ja>はいっ</ja><zh>好的</zh>"]
ROMANCE = "恋爱模式"


async def test_romance_mode_is_per_character_and_off_by_default(make_client: ClientFactory):
    llm = FakeLLM(*[REPLY] * 4)
    client = make_client(llm)
    conversation = await start_conversation(client)

    await send_turn(client, conversation, "你好")
    context = context_of(llm.prompts[-1])
    assert ROMANCE not in context
    assert ROMANCE_LINE not in context
    assert ROMANCE_CLOSENESS_LINE not in context
    assert (await client.get("/api/romance")).json() == {"on": []}

    assert (await client.put("/api/romance/mano", json={"on": True})).status_code == 204
    assert (await client.get("/api/romance")).json() == {"on": ["mano"]}

    await send_turn(client, conversation, "你好")
    context = context_of(llm.prompts[-1])
    assert ROMANCE in context
    assert ROMANCE_LINE in context
    assert ROMANCE_CLOSENESS_LINE in context

    other = await start_conversation(client, "kogane")
    await send_turn(client, other, "你好")
    context = context_of(llm.prompts[-1])
    assert ROMANCE not in context
    assert ROMANCE_CLOSENESS_LINE not in context

    await client.put("/api/romance/mano", json={"on": False})
    await send_turn(client, conversation, "你好")
    context = context_of(llm.prompts[-1])
    assert ROMANCE not in context
    assert ROMANCE_CLOSENESS_LINE not in context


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


async def test_romance_mode_takes_a_known_character_and_a_session(make_client: ClientFactory):
    client = make_client(FakeLLM(REPLY))
    stranger = make_client(FakeLLM(REPLY), user=None)

    assert (await client.put("/api/romance/nobody", json={"on": True})).status_code == 404
    assert (await stranger.put("/api/romance/mano", json={"on": True})).status_code == 401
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
    assert (await client.get("/api/romance")).json() == {"on": []}
    other = await start_conversation(client)
    await send_turn(client, other, "你好")
    assert ROMANCE not in context_of(llm.prompts[-1])

    await client.put("/api/romance/mano", json={"on": True})
    await send_turn(client, other, "你好")
    assert ROMANCE in context_of(llm.prompts[-1])

    await client.post("/api/worldlines/main/switch")
    assert (await client.get("/api/romance")).json() == {"on": ["mano"]}
