"""Her diary (「她的日记」): a short first-person entry a character writes for a day, from the
memories she can see and what they last talked about.

It is written on first look: opening her diary writes today's with the background model if
it is not there yet, and keeps it, one entry a day. The `diary` daily-life switch turns it
off (`daily_life`).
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
from eidolon.store import Message, Store
from eidolon.today import tokyo_date

log = logging.getLogger(__name__)

MAX_DIARY_LENGTH = 1000
"""The most of the model's answer, in characters, kept as the diary."""
RECENT = 7
"""How many of her latest diaries are listed."""
RECENT_MESSAGES = 6
"""How many of the latest messages of their conversation the diary reads."""

_SCHEMA = """
CREATE TABLE IF NOT EXISTS her_diaries (
    user_id TEXT NOT NULL,
    character_id TEXT NOT NULL,
    day TEXT NOT NULL,
    text TEXT NOT NULL,
    created_at TEXT NOT NULL,
    PRIMARY KEY (user_id, character_id, day)
);
"""


class Diaries:
    """Each user's diaries, one entry a day for each character, written on first look."""

    def __init__(
        self, db: Database, characters: Mapping[str, Character], store: Store, clock: Clock
    ) -> None:
        self._db = db
        self._characters = characters
        self._store = store
        self._clock = clock
        db.prepare(_open)

    async def recent(self, user_id: str, character_id: str) -> list[dict]:
        """Her latest diaries, newest day first."""
        rows = await self._db.read(_recent, user_id, character_id, RECENT)
        return [{"day": day, "text": text, "created_at": at} for day, text, at in rows]

    async def ensure_today(
        self, user_id: str, character_id: str, memories: Memories, llm: ChatLLM
    ) -> None:
        """Write today's diary if there is not one yet, from the memories she can see and
        what they last said; keep it."""
        day = tokyo_date(self._clock()).isoformat()
        if await self._db.read(_one, user_id, character_id, day):
            return
        text = await self._compose(user_id, character_id, day, memories, llm)
        if not text:
            return
        created_at = self._clock().astimezone(UTC).isoformat()
        await self._db.write(_save, user_id, character_id, day, text, created_at)

    async def _compose(
        self, user_id: str, character_id: str, day: str, memories: Memories, llm: ChatLLM
    ) -> str:
        character = self._characters.get(character_id)
        if character is None:
            return ""
        visible = await memories.for_character(user_id, character_id)
        history = await self._recent_messages(user_id, character_id)
        prompt = _prompt(character, day, visible, history)
        answer = "".join([
            chunk async for chunk in llm.stream(prompt)
            if isinstance(chunk, str)
        ])
        return answer.strip()[:MAX_DIARY_LENGTH]

    async def _recent_messages(self, user_id: str, character_id: str) -> list[Message]:
        conversations = await self._store.list_conversations(user_id, character_id)
        if not conversations:
            return []
        messages = await self._store.list_messages(conversations[0][0].id)
        return [m for m in messages if m.role in ("user", "character")][-RECENT_MESSAGES:]


def _open(db: sqlite3.Connection) -> None:
    db.executescript(_SCHEMA)


def _recent(
    db: sqlite3.Connection, user_id: str, character_id: str, limit: int
) -> list[tuple[str, str, str]]:
    return db.execute(
        "SELECT day, text, created_at FROM her_diaries"
        " WHERE user_id = ? AND character_id = ? ORDER BY day DESC LIMIT ?",
        (user_id, character_id, limit),
    ).fetchall()


def _one(db: sqlite3.Connection, user_id: str, character_id: str, day: str) -> bool:
    row = db.execute(
        "SELECT 1 FROM her_diaries WHERE user_id = ? AND character_id = ? AND day = ?",
        (user_id, character_id, day),
    ).fetchone()
    return row is not None


def _save(
    db: sqlite3.Connection, user_id: str, character_id: str, day: str, text: str,
    created_at: str,
) -> None:
    db.execute(
        "INSERT OR REPLACE INTO her_diaries"
        " (user_id, character_id, day, text, created_at) VALUES (?, ?, ?, ?, ?)",
        (user_id, character_id, day, text, created_at),
    )


_INSTRUCTIONS = """\
你替《偶像大师 闪耀色彩》283 事务所的偶像写一篇今天的日记。用第一人称「我」，用中文写，\
约 80 到 200 字，写她今天的心情和一天里的一件小事。
下面是她记得的、关于制作人的事，以及最近和制作人说过的话。
- 只根据下面的内容和她的设定来写，不要编造不知道的事。
- 不要逐条罗列，不要提到「记忆」「记录」这些字眼，不要加标题或引号。
只输出日记正文。"""


def _prompt(
    character: Character, day: str, memories: Sequence[Memory], history: Sequence[Message]
) -> list[ChatMessage]:
    lines = [f"# 今天\n{day}（东京）", f"# 她\n{character.name}"]
    lines.append("# 她记得的、关于制作人的事")
    lines += [f"- {m.text}" for m in memories] or ["（还没有）"]
    lines.append("# 最近和制作人说过的话")
    for message in history:
        if message.role == "user":
            lines.append(f"制作人：{message.text or ''}")
        else:
            said = "".join(s.zh for s in message.segments) or message.zh or ""
            lines.append(f"{character.name}：{said}")
    return [ChatMessage("system", _INSTRUCTIONS), ChatMessage("user", "\n".join(lines))]
