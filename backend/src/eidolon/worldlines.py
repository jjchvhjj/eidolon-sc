"""世界线 (Worldlines): a user's parallel lines — each with its own conversations, memories
and moments, invisible to the others. They may be created, renamed, switched to and archived.

The first line of every user is `MAIN` (`"main"`), where their data already is. The line in
effect is kept per user (`worldline_state`), so it holds on every device. An archived line
is not listed and cannot be switched to.
"""

import sqlite3
import secrets

from eidolon.clock import Clock
from eidolon.data_access import Database

MAIN = "main"
"""Every user's first worldline, where their data already is."""

MAX_NAME = 40
MAX_LINES = 20
"""The most worldlines one user may have (not counting archived ones)."""

_SCHEMA = """
CREATE TABLE IF NOT EXISTS worldlines (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL REFERENCES users(id),
    name TEXT NOT NULL,
    created_at TEXT NOT NULL,
    archived_at TEXT
);
CREATE INDEX IF NOT EXISTS worldlines_by_user ON worldlines(user_id);

CREATE TABLE IF NOT EXISTS worldline_state (
    user_id TEXT PRIMARY KEY REFERENCES users(id),
    current_id TEXT NOT NULL
);
"""


class WorldlineError(Exception):
    """Something about the worldlines asked for is not right; the message is for the user."""


class Worldlines:
    """Each user's worldlines, and which one is in effect."""

    def __init__(self, db: Database, clock: Clock) -> None:
        self._db = db
        self._clock = clock
        db.prepare(_open)

    async def listed(self, user_id: str) -> list[dict]:
        """The user's worldlines that are not archived, the main one first; each says
        whether it is the one in effect."""
        await self._ensure(user_id)
        return await self._db.read(_listed, user_id)

    async def current(self, user_id: str) -> str:
        """The id of the worldline in effect for the user: `MAIN` if none chosen yet."""
        await self._ensure(user_id)
        return await self._db.read(_current, user_id) or MAIN

    async def create(self, user_id: str, name: str) -> dict:
        """Create a worldline for the user and return it; it starts empty, and in effect
        stays as it was."""
        await self._ensure(user_id)
        name = _checked_name(name)
        lines = await self._db.read(_listed, user_id)
        if len(lines) >= MAX_LINES:
            raise WorldlineError(f"最多 {MAX_LINES} 条世界线")
        line_id = secrets.token_hex(8)
        now = self._clock().isoformat()
        await self._db.write(_insert, line_id, user_id, name, now)
        return {"id": line_id, "name": name, "created_at": now, "archived_at": None}

    async def rename(self, user_id: str, line_id: str, name: str) -> None:
        """Give one of the user's worldlines another name."""
        await self._ensure(user_id)
        name = _checked_name(name)
        if not await self._db.write(_rename, user_id, line_id, name):
            raise WorldlineError("没有这条世界线")

    async def switch(self, user_id: str, line_id: str) -> None:
        """Make one of the user's worldlines the one in effect, from the next request on."""
        await self._ensure(user_id)
        if not await self._db.write(_switch, user_id, line_id):
            raise WorldlineError("没有这条世界线，或者它已经归档了")

    async def archive(self, user_id: str, line_id: str) -> None:
        """Put one of the user's worldlines away: not listed, not switchable; not the one in
        effect."""
        await self._ensure(user_id)
        if await self._db.read(_is_current, user_id, line_id):
            raise WorldlineError("当前的世界线不能归档，先切换到别的")
        if not await self._db.write(_archive, user_id, line_id, self._clock().isoformat()):
            raise WorldlineError("没有这条世界线")

    async def _ensure(self, user_id: str) -> None:
        """Have the main worldline and a state for the user, if they have none yet."""
        await self._db.write(_ensure, user_id, self._clock().isoformat())


def _checked_name(name: str) -> str:
    name = name.strip()
    if not name:
        raise WorldlineError("世界线要有名字")
    if len(name) > MAX_NAME:
        raise WorldlineError(f"名字最多 {MAX_NAME} 个字")
    return name


def _open(db: sqlite3.Connection) -> None:
    db.executescript(_SCHEMA)


def _ensure(db: sqlite3.Connection, user_id: str, now: str) -> None:
    db.execute(
        "INSERT OR IGNORE INTO worldlines (id, user_id, name, created_at)"
        " VALUES (?, ?, '主线', ?)",
        (MAIN, user_id, now),
    )
    db.execute(
        "INSERT OR IGNORE INTO worldline_state (user_id, current_id) VALUES (?, ?)",
        (user_id, MAIN),
    )


def _listed(db: sqlite3.Connection, user_id: str) -> list[dict]:
    current = _current(db, user_id) or MAIN
    rows = db.execute(
        "SELECT id, name, created_at, archived_at FROM worldlines"
        " WHERE user_id = ? AND archived_at IS NULL"
        " ORDER BY CASE id WHEN ? THEN 0 ELSE 1 END, created_at, rowid",
        (user_id, MAIN),
    ).fetchall()
    return [
        {"id": r[0], "name": r[1], "created_at": r[2], "archived_at": r[3],
         "is_current": r[0] == current}
        for r in rows
    ]


def _current(db: sqlite3.Connection, user_id: str) -> str | None:
    row = db.execute(
        "SELECT current_id FROM worldline_state WHERE user_id = ?", (user_id,)
    ).fetchone()
    return row[0] if row is not None else None


def _is_current(db: sqlite3.Connection, user_id: str, line_id: str) -> bool:
    return _current(db, user_id) == line_id


def _insert(db: sqlite3.Connection, line_id: str, user_id: str, name: str, now: str) -> None:
    db.execute(
        "INSERT INTO worldlines (id, user_id, name, created_at) VALUES (?, ?, ?, ?)",
        (line_id, user_id, name, now),
    )


def _rename(db: sqlite3.Connection, user_id: str, line_id: str, name: str) -> bool:
    return db.execute(
        "UPDATE worldlines SET name = ? WHERE id = ? AND user_id = ? AND archived_at IS NULL",
        (name, line_id, user_id),
    ).rowcount == 1


def _switch(db: sqlite3.Connection, user_id: str, line_id: str) -> bool:
    found = db.execute(
        "SELECT 1 FROM worldlines WHERE id = ? AND user_id = ? AND archived_at IS NULL",
        (line_id, user_id),
    ).fetchone()
    if found is None:
        return False
    db.execute("UPDATE worldline_state SET current_id = ? WHERE user_id = ?", (line_id, user_id))
    return True


def _archive(db: sqlite3.Connection, user_id: str, line_id: str, now: str) -> bool:
    return db.execute(
        "UPDATE worldlines SET archived_at = ? WHERE id = ? AND user_id = ?"
        " AND archived_at IS NULL",
        (now, line_id, user_id),
    ).rowcount == 1
