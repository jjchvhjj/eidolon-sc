"""识图: a picture the producer sends with a turn. The vision model (阿里云百炼 qwen-vl)
looks at it, what it sees is told to the character, and the picture stays in the record."""

import base64
import json
from dataclasses import replace

import httpx

from eidolon.config import Settings, VisionSettings
from eidolon.vision import MAX_IMAGE_BYTES
from tests.conftest import ClientFactory
from tests.fakes import FakeLLM
from tests.test_shared_memory import REPLY
from tests.test_text_turn import send_turn, start_conversation

PICTURE = b"\xff\xd8\xff\xe0fake-jpeg-bytes"
DESCRIPTION = "照片里是一只白色的猫，蜷在窗台上。"


class FakeVisionService:
    """Stands in for the vision model's chat/completions endpoint: records each request and
    answers with `description`; `status` other than 200 fails it."""

    def __init__(self, description: str = DESCRIPTION, status: int = 200) -> None:
        self.description = description
        self.status = status
        self.requests: list[dict] = []

    def transport(self) -> httpx.AsyncBaseTransport:
        return httpx.MockTransport(self.handle)

    def handle(self, request: httpx.Request) -> httpx.Response:
        self.requests.append({
            "url": str(request.url),
            "auth": request.headers.get("authorization"),
            "body": json.loads(request.content),
        })
        if self.status != 200:
            return httpx.Response(self.status, json={"error": "vision is down"})
        return httpx.Response(200, json={
            "choices": [{"message": {"content": self.description}}]
        })


def with_vision(
    make_client: ClientFactory, settings: Settings, vision: FakeVisionService, llm: FakeLLM
) -> httpx.AsyncClient:
    """A client whose deployment has the vision model on, on `vision`'s transport."""
    return make_client(
        llm,
        settings=replace(settings, vision=VisionSettings("vision-key")),
        vision_transport=vision.transport(),
    )


def picture_body(text: str, data: bytes = PICTURE, media_type: str = "image/jpeg") -> dict:
    return {
        "text": text,
        "image": {"media_type": media_type, "data": base64.b64encode(data).decode()},
    }


async def send_picture(
    client: httpx.AsyncClient, conversation_id: str, text: str, **body: object
) -> list[dict]:
    """Send a picture turn and collect the events it streams back."""
    events: list[dict] = []
    async with client.stream(
        "POST", f"/api/conversations/{conversation_id}/turns", json=picture_body(text, **body)
    ) as res:
        assert res.status_code == 200
        async for line in res.aiter_lines():
            if line.startswith("data: "):
                events.append(json.loads(line.removeprefix("data: ")))
    return events


async def test_a_picture_turn_is_seen_by_the_vision_model_and_answered(
    make_client: ClientFactory, settings: Settings
):
    vision, llm = FakeVisionService(), FakeLLM(REPLY)
    client = with_vision(make_client, settings, vision, llm)
    conversation = await start_conversation(client, "mano")

    events = await send_picture(client, conversation, "看我的猫")

    assert events[-1]["type"] == "done", events[-1]
    assert len(vision.requests) == 1
    request = vision.requests[0]
    assert request["url"].endswith("/chat/completions")
    assert request["auth"] == "Bearer vision-key"
    assert request["body"]["model"] == "qwen-vl-plus"
    parts = request["body"]["messages"][-1]["content"]
    image_part = next(p for p in parts if p["type"] == "image_url")
    assert image_part["image_url"]["url"] == (
        "data:image/jpeg;base64," + base64.b64encode(PICTURE).decode()
    )
    # What the character is told of this turn carries what was seen.
    said = llm.prompts[0][-1]
    assert said.role == "user"
    assert DESCRIPTION in said.content and "看我的猫" in said.content

    # The record: the user's own words, and the picture by an id of its own.
    messages = (await client.get(f"/api/conversations/{conversation}/messages")).json()
    user = next(m for m in messages if m["role"] == "user")
    assert user["text"] == "看我的猫"
    assert user["image"]["media_type"] == "image/jpeg"
    assert user["image"]["description"] == DESCRIPTION
    picture = await client.get(f"/api/user-images/{user['image']['id']}")
    assert picture.status_code == 200 and picture.content == PICTURE
    assert picture.headers["content-type"].startswith("image/jpeg")


async def test_a_picture_without_words_is_a_turn_of_its_own(
    make_client: ClientFactory, settings: Settings
):
    vision, llm = FakeVisionService(), FakeLLM(REPLY)
    client = with_vision(make_client, settings, vision, llm)
    conversation = await start_conversation(client, "mano")

    events = await send_picture(client, conversation, "")

    assert events[-1]["type"] == "done", events[-1]
    assert len(vision.requests) == 1
    assert DESCRIPTION in llm.prompts[0][-1].content


async def test_a_turn_without_a_picture_never_asks_the_vision_model(
    make_client: ClientFactory, settings: Settings
):
    vision, llm = FakeVisionService(), FakeLLM(REPLY)
    client = with_vision(make_client, settings, vision, llm)
    conversation = await start_conversation(client, "mano")

    await send_turn(client, conversation, "你好")

    assert vision.requests == []


async def test_a_turn_without_a_vision_model_refuses_a_picture(make_client: ClientFactory):
    client = make_client(FakeLLM(REPLY))
    conversation = await start_conversation(client, "mano")

    res = await client.post(
        f"/api/conversations/{conversation}/turns", json=picture_body("看我的猫")
    )

    assert res.status_code == 503


async def test_a_failed_vision_call_leaves_no_turn(
    make_client: ClientFactory, settings: Settings
):
    vision = FakeVisionService(status=500)
    client = with_vision(make_client, settings, vision, FakeLLM(REPLY))
    conversation = await start_conversation(client, "mano")

    res = await client.post(
        f"/api/conversations/{conversation}/turns", json=picture_body("看我的猫")
    )

    assert res.status_code == 502
    messages = (await client.get(f"/api/conversations/{conversation}/messages")).json()
    assert messages == []


async def test_a_picture_must_be_a_supported_image_of_a_reasonable_size(
    make_client: ClientFactory, settings: Settings
):
    vision = FakeVisionService()
    client = with_vision(make_client, settings, vision, FakeLLM(REPLY))
    conversation = await start_conversation(client, "mano")

    wrong_type = await client.post(
        f"/api/conversations/{conversation}/turns",
        json=picture_body("看", media_type="text/plain"),
    )
    too_big = await client.post(
        f"/api/conversations/{conversation}/turns",
        json=picture_body("看", data=b"a" * (MAX_IMAGE_BYTES + 1)),
    )

    assert wrong_type.status_code == 422
    assert too_big.status_code == 422
    assert vision.requests == []


async def test_user_pictures_are_the_owner_s_alone(
    make_client: ClientFactory, settings: Settings
):
    vision = FakeVisionService()
    client = with_vision(make_client, settings, vision, FakeLLM(REPLY))
    conversation = await start_conversation(client, "mano")
    await send_picture(client, conversation, "看我的猫")
    messages = (await client.get(f"/api/conversations/{conversation}/messages")).json()
    image_id = next(m for m in messages if m["role"] == "user")["image"]["id"]

    stranger = make_client(FakeLLM(), user=None)
    other = make_client(FakeLLM(), user="friend")

    assert (await stranger.get(f"/api/user-images/{image_id}")).status_code == 401
    assert (await other.get(f"/api/user-images/{image_id}")).status_code == 404
    assert (await other.get("/api/user-images/nope")).status_code == 404
