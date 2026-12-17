"""世界线 (Worldlines) and memories: what she was told in one line is not in another's."""

from tests.conftest import ClientFactory
from tests.fakes import FakeLLM
from tests.test_memory_management import memories, memory_client
from tests.test_shared_memory import REPLY, TRIP, turn
from tests.test_shared_memory import CAT
from tests.test_text_turn import start_conversation


async def test_memories_belong_to_the_worldline_they_were_told_in(make_client: ClientFactory):
    client = memory_client(make_client, FakeLLM(REPLY, REPLY), CAT, TRIP)
    conversation = await start_conversation(client)

    await turn(client, conversation, "我家养了一只叫小白的猫")
    assert [m["text"] for m in await memories(client)] == [CAT]

    line = (await client.post("/api/worldlines", json={"name": "另一条"})).json()
    assert (await client.post(f"/api/worldlines/{line['id']}/switch")).status_code == 204
    assert await memories(client) == []

    other = await start_conversation(client)
    await turn(client, other, "下周我要去北海道出差")
    assert [m["text"] for m in await memories(client)] == [TRIP]

    assert (await client.post("/api/worldlines/main/switch")).status_code == 204
    assert [m["text"] for m in await memories(client)] == [CAT]
