"""「过日子」的开关 (daily life): the per-user switches for the everyday touches — the weather
she mentions, the anniversary of when you met, her diary, and her own day plan.

Each feature is on by default; a row in `daily_life_off` means the user has turned that one
off. Turning one off leaves the others on, and stops that feature being read or told of.
"""

import sqlite3

from eidolon.data_access import Database

FEATURES = ("weather", "anniversary", "diary", "plan")
"""The daily-life features, each with a switch of its own."""

_SCHEMA = """
CREATE TABLE IF NOT EXISTS daily_life_off (
    user_id TEXT NOT NULL,
    feature TEXT NOT NULL,
    PRIMARY KEY (user_id, feature)
);
"""


class UnknownFeature(KeyError):
    """No daily-life feature by that name."""


class DailyLife:
    """Each user's switches for the daily-life features; all on unless turned off."""

    def __init__(self, db: Database) -> None:
        self._db = db
        db.prepare(_open)

    async def switches(self, user_id: str) -> dict[str, bool]:
        """Each feature's switch for the user: True when it is on."""
        off = await self._db.read(_off, user_id)
        return {feature: feature not in off for feature in FEATURES}

    async def on(self, user_id: str, feature: str) -> bool:
        """Whether the user has `feature` on."""
        if feature not in FEATURES:
            raise UnknownFeature(feature)
        return await self._db.read(_is_on, user_id, feature)

    async def switch(self, user_id: str, feature: str, on: bool) -> None:
        """Turn `feature` on or off for the user."""
        if feature not in FEATURES:
            raise UnknownFeature(feature)
        await self._db.write(_switch, user_id, feature, on)


def _open(db: sqlite3.Connection) -> None:
    db.executescript(_SCHEMA)


def _off(db: sqlite3.Connection, user_id: str) -> set[str]:
    return {row[0] for row in db.execute(
        "SELECT feature FROM daily_life_off WHERE user_id = ?", (user_id,)
    )}


def _is_on(db: sqlite3.Connection, user_id: str, feature: str) -> bool:
    row = db.execute(
        "SELECT 1 FROM daily_life_off WHERE user_id = ? AND feature = ?", (user_id, feature)
    ).fetchone()
    return row is None


def _switch(db: sqlite3.Connection, user_id: str, feature: str, on: bool) -> None:
    if on:
        db.execute(
            "DELETE FROM daily_life_off WHERE user_id = ? AND feature = ?", (user_id, feature)
        )
    else:
        db.execute(
            "INSERT OR IGNORE INTO daily_life_off (user_id, feature) VALUES (?, ?)",
            (user_id, feature),
        )
