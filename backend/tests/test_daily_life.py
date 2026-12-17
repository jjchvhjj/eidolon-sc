"""「过日子」 switches: each feature is on by default, turned off per user; turning weather
off keeps it from her, and turning it back on brings it back."""

import sqlite3
from datetime import UTC, date, datetime

from eidolon.anniversary import anniversary_lines
from tests.conftest import ClientFactory
from tests.fakes import FakeBackgroundLLM, FakeClock, FakeLLM, FakeWeather, context_of
from tests.test_text_turn import send_turn, start_conversation
from tests.test_reach_outs import backend_of

REPLY = ["<ja>はいっ</ja><zh>好的</zh>"]
NOON = datetime(2026, 10, 31, 3, 20, tzinfo=UTC)
ALL_ON = {"weather": True, "anniversary": True, "diary": True, "plan": True}


async def test_daily_life_switches_start_on_and_can_be_turned_off(make_client: ClientFactory):
    client = make_client(FakeLLM(REPLY))

    assert (await client.get("/api/account")).json()["daily_life"] == ALL_ON
    res = await client.put("/api/account/daily-life/weather", json={"on": False})

    assert res.status_code == 204
    assert (await client.get("/api/account")).json()["daily_life"] == {
        **ALL_ON, "weather": False,
    }
    assert (await client.put("/api/account/daily-life/weather", json={"on": True})).status_code == 204
    assert (await client.get("/api/account")).json()["daily_life"] == ALL_ON


async def test_an_unknown_daily_life_feature_is_not_found(make_client: ClientFactory):
    client = make_client(FakeLLM(REPLY))

    res = await client.put("/api/account/daily-life/nope", json={"on": False})

    assert res.status_code == 404


async def test_daily_life_switches_need_a_session(make_client: ClientFactory):
    stranger = make_client(FakeLLM(), user=None)

    assert (
        await stranger.put("/api/account/daily-life/weather", json={"on": False})
    ).status_code == 401


async def test_turning_weather_off_keeps_the_weather_from_her(make_client: ClientFactory):
    clock = FakeClock(NOON)
    weather = FakeWeather(clock=clock)
    llm = FakeLLM(*[REPLY] * 3)
    client = make_client(llm, clock=clock, weather_transport=weather.transport())
    assert (
        await client.put("/api/account/daily-life/weather", json={"on": False})
    ).status_code == 204

    await send_turn(client, await start_conversation(client), "你好")

    told = context_of(llm.prompts[-1])
    assert "东京（你这边）" not in told
    assert weather.days_asked() == []


async def test_turning_weather_back_on_tells_her_again(make_client: ClientFactory):
    clock = FakeClock(NOON)
    weather = FakeWeather(clock=clock)
    llm = FakeLLM(*[REPLY] * 3)
    client = make_client(llm, clock=clock, weather_transport=weather.transport())
    await client.put("/api/account/daily-life/weather", json={"on": False})
    await client.put("/api/account/daily-life/weather", json={"on": True})

    await send_turn(client, await start_conversation(client), "你好")

    assert "东京（你这边）" in context_of(llm.prompts[-1])
    assert weather.days_asked() != []


def test_the_anniversary_line_is_only_on_the_day_each_year_from_the_first():
    met = date(2025, 10, 31)
    on = datetime(2026, 10, 31, 3, 20, tzinfo=UTC)  # 12:20 in Tokyo

    assert anniversary_lines(on, met)
    assert "认识 1 周年" in anniversary_lines(on, met)[0]
    assert anniversary_lines(datetime(2026, 11, 1, 3, 20, tzinfo=UTC), met) == []
    assert anniversary_lines(datetime(2025, 10, 31, 3, 20, tzinfo=UTC), met) == []
    assert anniversary_lines(on, None) == []


def met_at(client, conversation: str, at: datetime) -> None:
    """Make the conversation's created_at `at`: the day they first talked."""
    with sqlite3.connect(backend_of(client).settings.database_path) as db:
        db.execute(
            "UPDATE conversations SET created_at = ? WHERE id = ?",
            (at.isoformat(), conversation),
        )


async def test_on_the_anniversary_she_is_told_of_it(make_client: ClientFactory):
    clock = FakeClock(datetime(2026, 10, 31, 3, 20, tzinfo=UTC))
    llm = FakeLLM(*[REPLY] * 3)
    client = make_client(llm, clock=clock)
    conversation = await start_conversation(client)
    met_at(client, conversation, datetime(2025, 10, 31, 3, 20, tzinfo=UTC))

    await send_turn(client, conversation, "你好")

    assert "认识 1 周年" in context_of(llm.prompts[-1])


async def test_turning_the_anniversary_off_keeps_her_from_it(make_client: ClientFactory):
    clock = FakeClock(datetime(2026, 10, 31, 3, 20, tzinfo=UTC))
    llm = FakeLLM(*[REPLY] * 3)
    client = make_client(llm, clock=clock)
    conversation = await start_conversation(client)
    met_at(client, conversation, datetime(2025, 10, 31, 3, 20, tzinfo=UTC))
    await client.put("/api/account/daily-life/anniversary", json={"on": False})

    await send_turn(client, conversation, "你好")

    assert "认识 1 周年" not in context_of(llm.prompts[-1])


async def test_her_diary_is_written_once_a_day_and_kept(make_client: ClientFactory):
    background = FakeBackgroundLLM("今天……")
    client = make_client(FakeLLM(), background_llm=background)

    res = await client.get("/api/diaries/mano")

    assert res.status_code == 200, res.text
    body = res.json()
    assert body["enabled"] is True
    assert [entry["text"] for entry in body["entries"]] == ["今天……"]
    prompts = len(background.prompts)
    again = await client.get("/api/diaries/mano")
    assert again.json() == body
    assert len(background.prompts) == prompts  # kept: no second call that day


async def test_turning_the_diary_off_stops_it(make_client: ClientFactory):
    background = FakeBackgroundLLM("今天……")
    client = make_client(FakeLLM(), background_llm=background)
    await client.put("/api/account/daily-life/diary", json={"on": False})

    res = await client.get("/api/diaries/mano")

    assert res.json() == {"enabled": False, "entries": []}
    assert background.prompts == []


async def test_an_unknown_character_has_no_diary(make_client: ClientFactory):
    client = make_client(FakeLLM(), background_llm=FakeBackgroundLLM("今天……"))

    assert (await client.get("/api/diaries/nobody")).status_code == 404


async def test_her_day_plan_is_written_once_a_day_and_told_to_her(
    make_client: ClientFactory,
):
    background = FakeBackgroundLLM("上午练习，下午休息。")
    llm = FakeLLM(*[REPLY] * 3)
    client = make_client(llm, background_llm=background)
    conversation = await start_conversation(client)

    await send_turn(client, conversation, "你好")

    assert "今天的安排：上午练习，下午休息。" in context_of(llm.prompts[-1])
    calls = len(background.plan_prompts)
    await send_turn(client, conversation, "嗨")
    assert len(background.plan_prompts) == calls  # kept: written once that day


async def test_turning_the_day_plan_off_stops_it(make_client: ClientFactory):
    background = FakeBackgroundLLM("上午练习，下午休息。")
    llm = FakeLLM(*[REPLY] * 3)
    client = make_client(llm, background_llm=background)
    await client.put("/api/account/daily-life/plan", json={"on": False})

    await send_turn(client, await start_conversation(client), "你好")

    assert "今天的安排" not in context_of(llm.prompts[-1])
    assert background.plan_prompts == []
