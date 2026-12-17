"""How the judge model has been answering lately (「判官失败诊断」): the last time it answered,
the last time it failed, and in a few words why — for the admin console.

Every answer through the live judge model goes through `RecordedJudge`, so every path that
asks it (retrieval, affinity, emotion, a photo) is counted alike. What is kept says nothing
of what was asked or said: only when, which kind of failure and the error's own words.
"""

import logging
import sqlite3
from typing import Any

from eidolon.clock import Clock
from eidolon.data_access import Database

log = logging.getLogger(__name__)

TIMEOUT = "timeout"
EMPTY = "empty"
FORMAT = "format"
NETWORK = "network"
REFUSED = "refused"
OTHER = "other"

KINDS = (TIMEOUT, EMPTY, FORMAT, NETWORK, REFUSED, OTHER)

MAX_REASON = 300

_SCHEMA = """
CREATE TABLE IF NOT EXISTS judge_health (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    last_ok_at TEXT,
    last_fail_at TEXT,
    kind TEXT,
    reason TEXT
);
"""


def classify(error: BaseException) -> str:
    """Which kind of failure `error` is: a timeout, an empty answer, an answer that could
    not be read, a connection failure, a refusal by the service, or something else."""
    name = type(error).__name__.lower()
    text = str(error)
    if "timeout" in name or "timeout" in text.lower() or "超时" in text:
        return TIMEOUT
    if "无法解析" in text or "没有任何选项" in text:
        return EMPTY if "（0 字）" in text or "0 字" in text else FORMAT
    if "无法连接" in text or "connect" in name:
        return NETWORK
    if "refused" in name or "返回 " in text:
        return REFUSED
    return OTHER


class JudgeHealth:
    """The judge model's last success and last failure, kept in the database."""

    def __init__(self, db: Database, clock: Clock) -> None:
        self._db = db
        self._clock = clock
        db.prepare(_open)

    async def record_ok(self) -> None:
        await self._db.write(_ok, self._clock().isoformat())

    async def record_failure(self, error: BaseException) -> None:
        reason = str(error) or type(error).__name__
        await self._db.write(
            _fail, self._clock().isoformat(), classify(error), reason[:MAX_REASON]
        )

    async def last(self) -> dict[str, Any]:
        """When it last answered, when it last failed and how; None for what never was."""
        row = await self._db.read(_last)
        if row is None:
            return {"last_ok_at": None, "last_fail_at": None, "kind": None, "reason": None}
        return dict(zip(("last_ok_at", "last_fail_at", "kind", "reason"), row, strict=True))


class RecordedJudge:
    """The judge model, noting how each answer went for the admin console's health line;
    every answer is passed on as it was, the error too."""

    def __init__(self, inner: Any, health: JudgeHealth) -> None:
        self._inner = inner
        self._health = health

    async def ask(self, state: dict[str, Any], questions: dict[str, dict]) -> dict[str, Any]:
        try:
            answers = await self._inner.ask(state, questions)
        except Exception as e:
            try:
                await self._health.record_failure(e)
            except Exception:
                log.warning("could not note the judge's failure", exc_info=True)
            raise
        try:
            await self._health.record_ok()
        except Exception:
            log.warning("could not note the judge's answer", exc_info=True)
        return answers

    async def aclose(self) -> None:
        await self._inner.aclose()


def _open(db: sqlite3.Connection) -> None:
    db.executescript(_SCHEMA)


def _ok(db: sqlite3.Connection, at: str) -> None:
    db.execute(
        "INSERT INTO judge_health (id, last_ok_at) VALUES (1, ?)"
        " ON CONFLICT(id) DO UPDATE SET last_ok_at = excluded.last_ok_at",
        (at,),
    )


def _fail(db: sqlite3.Connection, at: str, kind: str, reason: str) -> None:
    db.execute(
        "INSERT INTO judge_health (id, last_fail_at, kind, reason) VALUES (1, ?, ?, ?)"
        " ON CONFLICT(id) DO UPDATE SET last_fail_at = excluded.last_fail_at,"
        " kind = excluded.kind, reason = excluded.reason",
        (at, kind, reason),
    )


def _last(db: sqlite3.Connection) -> tuple[str | None, str | None, str | None, str | None] | None:
    row = db.execute(
        "SELECT last_ok_at, last_fail_at, kind, reason FROM judge_health WHERE id = 1"
    ).fetchone()
    return None if row is None else tuple(row)
