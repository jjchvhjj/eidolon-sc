"""恋爱模式 (Romance Mode): each user's own switch for one character, off by default.

Turned on, what she is told of now (「此刻」) gains a line more: the two of them are lovers,
so she may speak to the producer more intimately than her sheet otherwise lets her. Nothing
else changes — her sheet, the affinity tiers and the memories she can see stay as they are.
The switches are kept in `romance_on`, one row for each character it is on for.
"""

import sqlite3

from eidolon.data_access import Database

ROMANCE_LINE = (
    "恋爱模式：你和制作人现在是恋人了。和他说话可以更亲近、更黏一点——撒撒娇、吃吃小醋、"
    "说想他，用恋人之间的称呼和口吻；这份心意只你们两个知道，不要对别人讲。"
    "仍按你自己的性格来说，别每句都提你们的关系。"
)

_SCHEMA = """
CREATE TABLE IF NOT EXISTS romance_on (
    user_id TEXT NOT NULL,
    character_id TEXT NOT NULL,
    PRIMARY KEY (user_id, character_id)
);
"""


class Romance:
    """Which characters each user has turned romance mode on for."""

    def __init__(self, db: Database) -> None:
        self._db = db
        db.prepare(_open)

    async def on(self, user_id: str, character_id: str) -> bool:
        """Whether romance mode is on for the user and the character."""
        return await self._db.read(_on, user_id, character_id)

    async def on_for(self, user_id: str) -> list[str]:
        """The characters romance mode is on for."""
        return await self._db.read(_on_for, user_id)

    async def switch(self, user_id: str, character_id: str, on: bool) -> None:
        """Turn romance mode for the user and the character on or off."""
        await self._db.write(_switch, user_id, character_id, on)


def romance_lines() -> list[str]:
    """What her prompt is told more when romance mode is on."""
    return [ROMANCE_LINE]


_REBUILD = """
CREATE TABLE romance_on_without_fk (
    user_id TEXT NOT NULL,
    character_id TEXT NOT NULL,
    PRIMARY KEY (user_id, character_id)
);
INSERT INTO romance_on_without_fk SELECT * FROM romance_on;
DROP TABLE romance_on;
ALTER TABLE romance_on_without_fk RENAME TO romance_on;
"""


def _open(db: sqlite3.Connection) -> None:
    db.executescript(_SCHEMA)
    row = db.execute(
        "SELECT sql FROM sqlite_master WHERE type = 'table' AND name = 'romance_on'"
    ).fetchone()
    if row is not None and row[0] and "REFERENCES users" in row[0]:
        # 世界线: a user's switch is kept by scope id (the user, or the user and the line),
        # no row in `users`; drop that foreign key once.
        db.executescript(_REBUILD)


def _on(db: sqlite3.Connection, user_id: str, character_id: str) -> bool:
    return db.execute(
        "SELECT 1 FROM romance_on WHERE user_id = ? AND character_id = ?",
        (user_id, character_id),
    ).fetchone() is not None


def _on_for(db: sqlite3.Connection, user_id: str) -> list[str]:
    return [
        character_id
        for (character_id,) in db.execute(
            "SELECT character_id FROM romance_on WHERE user_id = ? ORDER BY character_id",
            (user_id,),
        )
    ]


def _switch(db: sqlite3.Connection, user_id: str, character_id: str, on: bool) -> None:
    if on:
        db.execute(
            "INSERT OR IGNORE INTO romance_on (user_id, character_id) VALUES (?, ?)",
            (user_id, character_id),
        )
    else:
        db.execute(
            "DELETE FROM romance_on WHERE user_id = ? AND character_id = ?",
            (user_id, character_id),
        )
