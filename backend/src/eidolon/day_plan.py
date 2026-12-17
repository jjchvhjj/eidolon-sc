"""Her own day plan (「她的每日行程」): what she means to do today, written for her once a day by
the background model from her persona and the weekday, and told to her in what she knows of
now (GLOSSARY.md「此刻」).

Written on first use of the day: a turn reads it, and if today's plan is not there yet it has
the background model write one and keeps it. The `plan` daily-life switch turns it off.
"""

import logging
import sqlite3
from collections.abc import Callable, Mapping
from datetime import date

from eidolon.characters import Character
from eidolon.clock import Clock
from eidolon.daily_life import DailyLife
from eidolon.data_access import Database
from eidolon.llm import ChatMessage
from eidolon.own_keys import DeployerLease
from eidolon.today import tokyo_date

log = logging.getLogger(__name__)

MAX_PLAN_LENGTH = 800
"""The most of the model's answer, in characters, kept as the plan."""

_WEEKDAYS = ("一", "二", "三", "四", "五", "六", "日")

_SCHEMA = """
CREATE TABLE IF NOT EXISTS her_day_plans (
    user_id TEXT NOT NULL,
    character_id TEXT NOT NULL,
    day TEXT NOT NULL,
    plan TEXT NOT NULL,
    created_at TEXT NOT NULL,
    PRIMARY KEY (user_id, character_id, day)
);
"""


class DayPlans:
    """Her own plan for each day, written on first use and kept."""

    def __init__(
        self, db: Database, characters: Mapping[str, Character], daily_life: DailyLife,
        clock: Clock, lease: Callable[[], DeployerLease],
    ) -> None:
        self._db = db
        self._characters = characters
        self._daily_life = daily_life
        self._clock = clock
        self._lease = lease
        db.prepare(_open)

    async def today(self, user_id: str, character_id: str) -> str | None:
        """Today's plan for her, written now if there is not one yet; None while the `plan`
        switch is off, or for a character not in the configuration."""
        if not await self._daily_life.on(user_id, "plan"):
            return None
        day = tokyo_date(self._clock())
        existing = await self._db.read(_one, user_id, character_id, day.isoformat())
        if existing is not None:
            return existing
        character = self._characters.get(character_id)
        if character is None:
            return None
        lease = self._lease()
        try:
            answer = "".join([
                chunk async for chunk in lease.keys.memory_llm.stream(_prompt(character, day))
                if isinstance(chunk, str)
            ])
        finally:
            lease.release()
        text = answer.strip()[:MAX_PLAN_LENGTH]
        if not text:
            return None
        await self._db.write(
            _save, user_id, character_id, day.isoformat(), text,
            self._clock().isoformat(),
        )
        return text


def _open(db: sqlite3.Connection) -> None:
    db.executescript(_SCHEMA)


def _one(db: sqlite3.Connection, user_id: str, character_id: str, day: str) -> str | None:
    row = db.execute(
        "SELECT plan FROM her_day_plans WHERE user_id = ? AND character_id = ? AND day = ?",
        (user_id, character_id, day),
    ).fetchone()
    return None if row is None else row[0]


def _save(
    db: sqlite3.Connection, user_id: str, character_id: str, day: str, plan: str,
    created_at: str,
) -> None:
    db.execute(
        "INSERT OR REPLACE INTO her_day_plans"
        " (user_id, character_id, day, plan, created_at) VALUES (?, ?, ?, ?, ?)",
        (user_id, character_id, day, plan, created_at),
    )


_INSTRUCTIONS = """\
你替《偶像大师 闪耀色彩》283 事务所的偶像写她今天的安排（上午、下午、晚上大概做什么），\
用中文，简单的几句话，40 到 120 字。
- 按她的设定和今天是星期几来写，只写她今天自己的安排（练习、上课、休息、和谁见面等）。
- 不要提到「日程」「设定」这些字眼，不要加标题，也不要用列表。
只输出安排正文。"""


def _prompt(character: Character, day: date) -> list[ChatMessage]:
    lines = [
        f"# 今天\n{day.isoformat()}，星期{_WEEKDAYS[day.weekday()]}",
        f"# 她\n{character.sheet}",
    ]
    return [ChatMessage("system", _INSTRUCTIONS), ChatMessage("user", "\n".join(lines))]
