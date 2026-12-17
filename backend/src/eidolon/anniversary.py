"""The anniversary of the day the producer and a character first talked (「相识纪念日」): on
that day each year from the first, she is told of it in what she knows of now (GLOSSARY.md
「此刻」, `HerNow`).

The day is the (Tokyo) day of the earliest conversation they have left with each other;
none while there is no conversation. The `anniversary` daily-life switch (`daily_life`)
turns the line off.
"""

from datetime import date, datetime

from eidolon.today import tokyo_date


def anniversary_lines(now: datetime, met: date | None) -> list[str]:
    """The line for the day it is in Tokyo, if it is the anniversary of `met` (the day they
    first talked) from its first year on; none on any other day, nor without `met`."""
    if met is None:
        return []
    today = tokyo_date(now)
    years = today.year - met.year
    if years < 1 or (met.month, met.day) != (today.month, today.day):
        return []
    return [
        f"今天是你和制作人认识 {years} 周年的日子。可以自然地对制作人提一句，"
        "不要每句都提；不向制作人要礼物。"
    ]
