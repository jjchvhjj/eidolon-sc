"""世界线 (Worldlines) and moments: what was posted in one line is not in another's."""

import sqlite3
from dataclasses import replace
from datetime import UTC, datetime

from eidolon.config import Settings
from tests.conftest import ClientFactory
from tests.fakes import FakeClock, FakeLLM


def add_moment(database, user_id: str, ja: str, zh: str, at: datetime) -> None:
    with sqlite3.connect(database) as db:
        db.execute(
            "INSERT INTO moments (user_id, character_id, ja, zh, day, posted_at)"
            " VALUES (?, ?, ?, ?, ?, ?)",
            (user_id, "mano", ja, zh, at.date().isoformat(), at.isoformat()),
        )


async def test_moments_belong_to_the_worldline_they_were_posted_in(
    make_client: ClientFactory, settings: Settings
):
    clock = FakeClock(datetime(2026, 6, 1, 4, 0, tzinfo=UTC))
    client = make_client(
        FakeLLM(), clock=clock, settings=replace(settings, moments=True)
    )
    uid = (await client.get("/api/account")).json()["id"]
    add_moment(settings.database_path, uid, "主线", "主线", clock.now)
    assert [m["ja"] for m in (await client.get("/api/moments")).json()["moments"]] == ["主线"]

    line = (await client.post("/api/worldlines", json={"name": "另一条"})).json()
    assert (await client.post(f"/api/worldlines/{line['id']}/switch")).status_code == 204
    assert (await client.get("/api/moments")).json()["moments"] == []

    add_moment(settings.database_path, f"{uid}::{line['id']}", "別線", "另一条", clock.now)
    assert [m["ja"] for m in (await client.get("/api/moments")).json()["moments"]] == ["別線"]

    assert (await client.post("/api/worldlines/main/switch")).status_code == 204
    assert [m["ja"] for m in (await client.get("/api/moments")).json()["moments"]] == ["主线"]
