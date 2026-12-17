"""The judge's self-test and its last-failure record, for admins only: the test asks the
judge model in effect what it makes of a line without writing a message, changing affinity
or recording a service call; every judge answer through the live model notes how it went."""

import sqlite3
from dataclasses import replace

import pytest

from eidolon.config import Settings
from eidolon.judge import JudgeError, JudgeRefused
from eidolon.judge_health import EMPTY, FORMAT, NETWORK, OTHER, REFUSED, TIMEOUT, classify
from tests.conftest import ClientFactory
from tests.fakes import FAKE_JUDGE, FakeLLM, FakeServiceClients, Judging, level
from tests.test_admin_users import ADMIN, admin_client


@pytest.fixture
def settings(settings: Settings) -> Settings:
    return replace(settings, admins=frozenset({ADMIN}), judge=FAKE_JUDGE)


async def test_the_judge_self_test_says_what_it_makes_of_a_line(
    make_client: ClientFactory, github, settings: Settings
):
    clients = FakeServiceClients(FakeLLM())
    clients.judge.judgings = [level(3, manipulation=True)]
    client = await admin_client(make_client, github, clients=clients)
    with sqlite3.connect(settings.database_path) as db:
        before = db.execute("SELECT COUNT(*) FROM service_calls").fetchone()

    res = await client.post("/api/admin/judge/test", json={"text": "今天也想见到你。"})

    assert res.status_code == 200, res.text
    body = res.json()
    assert (body["level"], body["out_of_line"], body["manipulation"]) == (3, False, True)
    assert body["text"] == "今天也想见到你。"
    assert body["probabilities"]["levels"] == {"3": 1.0}
    assert clients.judge.affinity_asked == ["今天也想见到你。"]
    assert (await client.get("/api/conversations", params={"character_id": "mano"})).json() == []
    with sqlite3.connect(settings.database_path) as db:
        assert db.execute("SELECT COUNT(*) FROM affinities").fetchone() == (0,)
        assert db.execute("SELECT COUNT(*) FROM service_calls").fetchone() == before
    health = (await client.get("/api/admin/judge/health")).json()
    assert health["last_ok_at"] is not None and health["last_fail_at"] is None


async def test_the_judge_self_test_says_when_there_is_no_judge(
    make_client: ClientFactory, github, settings: Settings
):
    settings = replace(settings, judge=None)
    client = await admin_client(make_client, github, settings=settings)

    res = await client.post("/api/admin/judge/test", json={"text": "你好"})

    assert res.status_code == 409


async def test_the_judge_self_test_is_for_admins_only(make_client: ClientFactory):
    res = await make_client(FakeLLM()).post("/api/admin/judge/test", json={"text": "你好"})

    assert res.status_code == 404


async def test_the_last_failure_is_kept_and_shown(make_client: ClientFactory, github, settings: Settings):
    clients = FakeServiceClients(FakeLLM())
    clients.judge.judgings = [Judging(fails=True)]
    client = await admin_client(make_client, github, clients=clients)

    res = await client.post("/api/admin/judge/test", json={"text": "你好"})

    assert res.status_code == 502
    health = (await client.get("/api/admin/judge/health")).json()
    assert health["last_fail_at"] is not None and health["last_ok_at"] is None
    assert health["kind"] == OTHER
    assert "fake judge model is down" in health["reason"]

    clients.judge.judgings = [level(2)]
    assert (await client.post("/api/admin/judge/test", json={"text": "你好"})).status_code == 200
    health = (await client.get("/api/admin/judge/health")).json()
    assert health["last_ok_at"] is not None and health["last_fail_at"] is not None


def test_failures_are_told_apart():
    assert classify(JudgeError("超时了")) == TIMEOUT
    assert classify(JudgeError("Jev 的返回无法解析（0 字）")) == EMPTY
    assert classify(JudgeError("Jev 的返回无法解析（55 字）")) == FORMAT
    assert classify(JudgeError("无法连接 Jev：ConnectError")) == NETWORK
    assert classify(JudgeRefused("Jev 返回 429: quota", 429, "quota")) == REFUSED
    assert classify(JudgeError("说不清哪里不对")) == OTHER
