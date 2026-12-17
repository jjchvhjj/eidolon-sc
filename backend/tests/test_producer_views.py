"""Producer views (「她眼中的你」), driven through the API: one short view per character,
written from the memories she can see and written again whenever the user's memories
change."""

import httpx

from tests.conftest import ClientFactory
from tests.fakes import FakeBackgroundLLM, FakeEmbedder, FakeJudge, FakeLLM, FakeReranker
from tests.test_memory_management import memories
from tests.test_shared_memory import CAT, REPLY, TRIP, memorized, turn
from tests.test_text_turn import start_conversation

VIEW = "她记得你家里养了一只叫小白的猫。"
VIEW_AGAIN = "她记得你下周六要去北海道出差。"


def viewing(make_client: ClientFactory, background: FakeBackgroundLLM) -> httpx.AsyncClient:
    """A client with memory on, whose background model answers from `background`."""
    return make_client(
        FakeLLM(REPLY), retrieval_judge=FakeJudge(), embedder=FakeEmbedder(),
        reranker=FakeReranker("猫"), background_llm=background,
    )


async def test_a_view_is_written_from_the_memories_she_can_see(make_client: ClientFactory):
    background = FakeBackgroundLLM(memorized(CAT), VIEW)
    client = viewing(make_client, background)
    await turn(client, await start_conversation(client, "mano"), "我家的猫叫小白哦")
    await memories(client)  # written down and settled

    res = await client.get("/api/producer-views/mano")

    assert res.status_code == 200, res.text
    body = res.json()
    assert body["text"] == VIEW
    assert body["generated_at"]
    prompt = "\n".join(m.content for m in background.prompts[-1])
    assert CAT in prompt


async def test_a_view_is_cached_until_the_memories_change(make_client: ClientFactory):
    background = FakeBackgroundLLM(memorized(CAT), VIEW)
    client = viewing(make_client, background)
    await turn(client, await start_conversation(client, "mano"), "我家的猫叫小白哦")
    await memories(client)

    first = await client.get("/api/producer-views/mano")
    prompts = len(background.prompts)
    again = await client.get("/api/producer-views/mano")

    assert again.json() == first.json()
    assert len(background.prompts) == prompts  # cached: no new model call


async def test_a_view_is_written_again_after_a_memory_is_deleted(make_client: ClientFactory):
    background = FakeBackgroundLLM(memorized(CAT, TRIP), VIEW, VIEW_AGAIN)
    client = viewing(make_client, background)
    await turn(client, await start_conversation(client, "mano"), "我家的猫叫小白，下周六去北海道出差")
    await memories(client)
    assert (await client.get("/api/producer-views/mano")).json()["text"] == VIEW

    listed = await memories(client)
    cat = next(m for m in listed if m["text"] == CAT)
    assert (await client.delete(f"/api/memories/{cat['id']}")).status_code == 204

    res = await client.get("/api/producer-views/mano")
    assert res.json()["text"] == VIEW_AGAIN
    prompt = "\n".join(m.content for m in background.prompts[-1])
    assert TRIP in prompt and CAT not in prompt


async def test_a_private_memory_reaches_only_its_owners_view(make_client: ClientFactory):
    background = FakeBackgroundLLM(memorized(CAT), VIEW, VIEW_AGAIN)
    client = viewing(make_client, background)
    await turn(client, await start_conversation(client, "mano"), "我家的猫叫小白哦")
    await memories(client)
    assert (await client.get("/api/producer-views/mano")).json()["text"] == VIEW

    [cat] = await memories(client)
    patch = await client.patch(f"/api/memories/{cat['id']}", json={"visible_to": "mano"})
    assert patch.status_code == 200, patch.text

    kogane = await client.get("/api/producer-views/kogane")
    assert kogane.json()["text"] is None  # she can no longer see it

    mano = await client.get("/api/producer-views/mano")
    assert mano.json()["text"] == VIEW_AGAIN
    prompt = "\n".join(m.content for m in background.prompts[-1])
    assert CAT in prompt


async def test_without_memories_the_view_is_empty(make_client: ClientFactory):
    background = FakeBackgroundLLM()
    client = viewing(make_client, background)

    res = await client.get("/api/producer-views/mano")

    assert res.status_code == 200, res.text
    assert res.json() == {"text": None, "generated_at": None}
    assert background.prompts == []  # no model call without memories


async def test_a_view_needs_a_session(make_client: ClientFactory):
    stranger = make_client(FakeLLM(), user=None)

    assert (await stranger.get("/api/producer-views/mano")).status_code == 401


async def test_an_unknown_character_has_no_view(make_client: ClientFactory):
    client = make_client(FakeLLM())

    assert (await client.get("/api/producer-views/nobody")).status_code == 404
