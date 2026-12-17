"""Ticket 05: romance mode (「恋爱模式」), a switch for each character: on, her prompt gains
the romance line; off, or for a character it is not on for, it does not."""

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
    assert ROMANCE not in context_of(llm.prompts[-1])
    assert (await client.get("/api/romance")).json() == {"on": []}

    assert (await client.put("/api/romance/mano", json={"on": True})).status_code == 204
    assert (await client.get("/api/romance")).json() == {"on": ["mano"]}

    await send_turn(client, conversation, "你好")
    assert ROMANCE in context_of(llm.prompts[-1])

    other = await start_conversation(client, "kogane")
    await send_turn(client, other, "你好")
    assert ROMANCE not in context_of(llm.prompts[-1])

    await client.put("/api/romance/mano", json={"on": False})
    await send_turn(client, conversation, "你好")
    assert ROMANCE not in context_of(llm.prompts[-1])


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
