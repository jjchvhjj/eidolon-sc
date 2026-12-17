"""Producer views (「她眼中的你」): a short note on who the producer is, as one character
knows them from the memories she can see. The background model writes it, and it is kept
until the producer's memories change (ADR-0014).

One view is kept per (user, character). It is written on first look, from the memories
that character can see then (shared ones and those private to her); any change to the
user's memories drops the cached views, and the next look writes a fresh one.
"""

import logging
import sqlite3
from collections.abc import Mapping, Sequence
from datetime import UTC

from eidolon.characters import Character
from eidolon.clock import Clock
from eidolon.data_access import Database
from eidolon.llm import ChatLLM, ChatMessage
from eidolon.memory import Memory, Memories

log = logging.getLogger(__name__)

MAX_VIEW_LENGTH = 1000
"""The most of the model's answer, in characters, kept as the view."""

_SCHEMA = """
CREATE TABLE IF NOT EXISTS producer_views (
    user_id TEXT NOT NULL,
    character_id TEXT NOT NULL,
    text TEXT NOT NULL,
    generated_at TEXT NOT NULL,
    PRIMARY KEY (user_id, character_id)
);
"""


class ProducerViews:
    """「她眼中的你」: one view per character, written from the memories she can see."""

    def __init__(self, db: Database, characters: Mapping[str, Character], clock: Clock) -> None:
        self._db = db
        self._characters = characters
        self._clock = clock
        db.prepare(_open)

    async def invalidate(self, user_id: str) -> None:
        """Drop every view the user has; the next look writes it again."""
        await self._db.write(_invalidate, user_id)

    async def get(
        self,
        user_id: str,
        character_id: str,
        memories: Memories,
        llm: ChatLLM,
    ) -> dict:
        """The view for `character_id`: the cached one, or a new one written from the
        memories she can see now. `text` is None while she remembers nothing about the
        user; `generated_at` is when the view was written."""
        cached = await self._db.read(_cached, user_id, character_id)
        if cached is not None:
            text, generated_at = cached
            return {"text": text, "generated_at": generated_at}
        visible = await memories.for_character(user_id, character_id)
        if not visible:
            return {"text": None, "generated_at": None}
        character = self._characters[character_id]
        answer = "".join([
            chunk async for chunk in llm.stream(_prompt(character, visible))
            if isinstance(chunk, str)
        ])
        text = answer.strip()[:MAX_VIEW_LENGTH]
        if not text:
            return {"text": None, "generated_at": None}
        generated_at = self._clock().astimezone(UTC).isoformat()
        await self._db.write(_save, user_id, character_id, text, generated_at)
        return {"text": text, "generated_at": generated_at}


def _open(db: sqlite3.Connection) -> None:
    db.executescript(_SCHEMA)


def _cached(db: sqlite3.Connection, user_id: str, character_id: str) -> tuple[str, str] | None:
    row = db.execute(
        "SELECT text, generated_at FROM producer_views WHERE user_id = ? AND character_id = ?",
        (user_id, character_id),
    ).fetchone()
    return None if row is None else (row[0], row[1])


def _save(
    db: sqlite3.Connection, user_id: str, character_id: str, text: str, generated_at: str
) -> None:
    db.execute(
        "INSERT INTO producer_views (user_id, character_id, text, generated_at)"
        " VALUES (?, ?, ?, ?)"
        " ON CONFLICT (user_id, character_id) DO UPDATE SET"
        " text = excluded.text, generated_at = excluded.generated_at",
        (user_id, character_id, text, generated_at),
    )


def _invalidate(db: sqlite3.Connection, user_id: str) -> None:
    db.execute("DELETE FROM producer_views WHERE user_id = ?", (user_id,))


_INSTRUCTIONS = """\
你负责替《偶像大师 闪耀色彩》283 事务所的一位偶像写一段「她眼中的你」：从她记得的、关于制作人的事里，\
概括她眼里的制作人是个什么样的人。制作人就是正在和她对话的用户。
下面列出的是她记得的事，都是制作人亲口说过的。
- 只根据列出的事来写，不要编造或补充没写过的内容；记得少就写得简略些。
- 用第二人称「你」称呼制作人，写成一段连贯、温和的中文，约 120 到 260 字。
- 不要逐条罗列，不要提到「记忆」「记录」这类字眼，不要加标题或引号。
只输出这段正文。"""


def _prompt(character: Character, memories: Sequence[Memory]) -> list[ChatMessage]:
    lines = [f"# 她\n{character.name}", "# 她记得的、关于制作人的事"]
    lines += [f"- {m.text}" for m in memories]
    return [ChatMessage("system", _INSTRUCTIONS), ChatMessage("user", "\n".join(lines))]
