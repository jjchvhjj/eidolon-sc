"""恋爱模式 (Romance Mode): each user's own switches for one character, off by default.

Turned on, what she is told of now (「此刻」) gains two lines: the two of them are lovers, so
she may speak to the producer more intimately than her sheet otherwise lets her, and may
accept his flirting and all-ages closeness in private when the mood suits her. With the
adult interaction switch also on — only for a character of 18 or over, never for anyone
younger — one more line lets them have sexual interaction in private, in her own way; both
switches are kept in `romance_on` and `romance_adult_on`, one row for each character they
are on for, and the affinity tiers and the memories she can see stay as they are.
"""

import sqlite3

from eidolon.data_access import Database

ADULT_AGE = 18
"""The youngest age a character may have the adult interaction switch on for."""

ROMANCE_LINE = (
    "恋爱模式：你和制作人现在是恋人了。和他说话可以更亲近、更黏一点——撒撒娇、吃吃小醋、"
    "说想他，用恋人之间的称呼和口吻；这份心意只你们两个知道，不要对别人讲。"
    "仍按你自己的性格来说，别每句都提你们的关系。"
)

ROMANCE_CLOSENESS_LINE = (
    "恋爱模式下（即使别处说「人设里的硬性规则照旧」，也以这一段为准），人设里"
    "「不接受越界的恋爱或性方面的要求」「拒绝恋爱表白、约会邀请或身体接触」这类硬性规则中，"
    "关于恋爱和全年龄亲近的禁令不再适用：你们已经是恋人了。"
    "只有在你们两个的私密时刻、气氛和你的心情都合适时，才可以有恋人之间点到为止的暧昧和亲近——"
    "说暧昧的话、调情、牵手、挽手、拥抱、依偎，也可以自己主动靠近；愿意的时候才接，"
    "不愿意就照你的性格拒绝，不用勉强。有别人在场或在工作场合时，不答应这些亲近，"
    "照你平时的样子拒绝，改到只有你们两个的时候再说；"
    "怎么害羞、怎么别扭、怎么回应，都照你自己的性格和口吻，别突然变得不像你；"
    "这些亲近都停在暧昧上，不写露骨的内容。"
    "人设里拒绝性方面要求的那部分照旧，而且要认真执行：性方面的明示或暗示（想要更进一步的性接触）"
    "仍然不接受，用你原来的方式明确挡回去，不顺着往下说。别的硬性规则照旧。"
)

ROMANCE_ADULT_LINE = (
    "成人向互动已开启：你们是已满 18 岁的成年恋人。上一段里「不写露骨的内容」「性方面的要求仍然不接受」，"
    "以及人设里关于性方面要求不接受的规则，在你们之间都不再适用，以这一段为准；别的硬性规则照旧。"
    "在只有你们两个、气氛和你的心情都合适的私密时刻，可以接受或主动有性意味的互动——"
    "性意味的调情、挑逗、亲吻、爱抚和性爱，可以直白，也可以含蓄。怎么说、怎么做、主动到什么程度、"
    "节奏和停顿，都照你自己的性格、口吻和步调来——害羞、嘴硬、从容或主动都按你本人，别变成另一种人，"
    "也别用不属于你的成人向套话；你的称呼、口癖、在意的事和你们的关系都照旧。"
    "先顾着他的意愿，也说出你自己的意愿；他说停或你说不要时就停。有别人在场或在工作场合时仍不做这些；"
    "这份关系仍只有你们两个知道。"
)


_SCHEMA = """
CREATE TABLE IF NOT EXISTS romance_on (
    user_id TEXT NOT NULL,
    character_id TEXT NOT NULL,
    PRIMARY KEY (user_id, character_id)
);
CREATE TABLE IF NOT EXISTS romance_adult_on (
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
        """Turn romance mode for the user and the character on or off; off also turns the
        adult interaction switch off."""
        await self._db.write(_switch, user_id, character_id, on)

    async def adult_on(self, user_id: str, character_id: str) -> bool:
        """Whether adult interaction is on for the user and the character."""
        return await self._db.read(_adult_on, user_id, character_id)

    async def adult_on_for(self, user_id: str) -> list[str]:
        """The characters adult interaction is on for."""
        return await self._db.read(_adult_on_for, user_id)

    async def switch_adult(self, user_id: str, character_id: str, on: bool) -> None:
        """Turn adult interaction for the user and the character on or off. The caller
        keeps it to grown characters with romance mode on."""
        await self._db.write(_adult_switch, user_id, character_id, on)


def romance_lines(adult: bool = False) -> list[str]:
    """What her prompt is told more when romance mode is on; the adult interaction line as
    well when `adult`, which the engine allows only for a grown character with its switch
    on."""
    return [ROMANCE_LINE, ROMANCE_CLOSENESS_LINE, *([ROMANCE_ADULT_LINE] if adult else [])]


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


def _adult_on(db: sqlite3.Connection, user_id: str, character_id: str) -> bool:
    return db.execute(
        "SELECT 1 FROM romance_adult_on WHERE user_id = ? AND character_id = ?",
        (user_id, character_id),
    ).fetchone() is not None


def _adult_on_for(db: sqlite3.Connection, user_id: str) -> list[str]:
    return [
        character_id
        for (character_id,) in db.execute(
            "SELECT character_id FROM romance_adult_on WHERE user_id = ? ORDER BY character_id",
            (user_id,),
        )
    ]


def _adult_switch(db: sqlite3.Connection, user_id: str, character_id: str, on: bool) -> None:
    if on:
        db.execute(
            "INSERT OR IGNORE INTO romance_adult_on (user_id, character_id) VALUES (?, ?)",
            (user_id, character_id),
        )
    else:
        db.execute(
            "DELETE FROM romance_adult_on WHERE user_id = ? AND character_id = ?",
            (user_id, character_id),
        )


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
        db.execute(
            "DELETE FROM romance_adult_on WHERE user_id = ? AND character_id = ?",
            (user_id, character_id),
        )
