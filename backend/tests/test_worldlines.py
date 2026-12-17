"""世界线 (Worldlines): parallel lines of a user, each with its own conversations — they do
not see each other's; lines can be created, renamed, switched to and archived."""

from tests.conftest import ClientFactory
from tests.fakes import FakeLLM
from tests.test_text_turn import start_conversation


async def test_worldlines_start_with_main_and_keep_conversations_apart(make_client: ClientFactory):
    client = make_client(FakeLLM())
    lines = (await client.get("/api/worldlines")).json()["worldlines"]
    assert [line["id"] for line in lines] == ["main"]
    assert lines[0]["is_current"] is True

    created = await client.post("/api/worldlines", json={"name": "另一条线"})
    assert created.status_code == 201
    line = created.json()
    assert line["name"] == "另一条线"
    assert [one["id"] for one in (await client.get("/api/worldlines")).json()["worldlines"]] == [
        "main", line["id"],
    ]

    first = await start_conversation(client)
    assert (await client.get("/api/conversations/latest")).json()[0]["conversation_id"] == first

    switched = await client.post(f"/api/worldlines/{line['id']}/switch")
    assert switched.status_code == 204
    assert (await client.get("/api/conversations/latest")).json() == []
    assert (await client.get("/api/conversations", params={"character_id": "mano"})).json() == []
    assert (await client.get(f"/api/conversations/{first}/messages")).status_code == 404

    second = await start_conversation(client)
    listed = (await client.get("/api/conversations", params={"character_id": "mano"})).json()
    assert [c["id"] for c in listed] == [second]
    assert (await client.get("/api/conversations/latest")).json()[0]["conversation_id"] == second

    assert (await client.post("/api/worldlines/main/switch")).status_code == 204
    listed = (await client.get("/api/conversations", params={"character_id": "mano"})).json()
    assert [c["id"] for c in listed] == [first]
    assert (await client.get("/api/conversations/latest")).json()[0]["conversation_id"] == first
    assert (await client.get(f"/api/conversations/{second}/messages")).status_code == 404


async def test_worldlines_can_be_renamed_and_archived(make_client: ClientFactory):
    client = make_client(FakeLLM())
    line = (await client.post("/api/worldlines", json={"name": "临时"})).json()

    assert (await client.put(f"/api/worldlines/{line['id']}", json={"name": "改名后"})).status_code == 200
    lines = (await client.get("/api/worldlines")).json()["worldlines"]
    assert [one["name"] for one in lines] == ["主线", "改名后"]

    # The line in effect cannot be archived.
    assert (await client.post("/api/worldlines/main/archive")).status_code == 409

    assert (await client.post(f"/api/worldlines/{line['id']}/archive")).status_code == 204
    lines = (await client.get("/api/worldlines")).json()["worldlines"]
    assert [one["id"] for one in lines] == ["main"]
    assert (await client.post(f"/api/worldlines/{line['id']}/switch")).status_code == 404


async def test_worldlines_need_a_session(make_client: ClientFactory):
    stranger = make_client(FakeLLM(), user=None)
    assert (await stranger.get("/api/worldlines")).status_code == 401
