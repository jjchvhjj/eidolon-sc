"""The judge's self-test and last-failure record, for admins only.

`POST /api/admin/judge/test` asks the judge model in effect, through a hold that is not
recorded as a service call, the affinity questions about a fixed line (or the one given):
what it makes of it — level, out of line, manipulation — with no message written and no
affinity changed. `GET /api/admin/judge/health` says how the judge's last answer went:
when it last answered, when it last failed and in a few words why.
"""

from typing import Any

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from eidolon.admin_api import Admin
from eidolon.affinity_judge import QUESTIONS, read_answer, read_judged
from eidolon.assembly import Backend
from eidolon.judge import turn_state

DEFAULT_TEST_TEXT = "今天也想见到你。"
MAX_TEST_TEXT = 200


class JudgeTest(BaseModel):
    text: str | None = Field(None, min_length=1, max_length=MAX_TEST_TEXT)


def add_admin_judge_routes(app: FastAPI, backend: Backend) -> None:
    config = backend.config

    @app.get("/api/admin/judge/health")
    async def judge_health(_: Admin) -> dict:
        """When the judge model last answered, and when it last failed and why."""
        return await backend.judge_health.last()

    @app.post("/api/admin/judge/test")
    async def judge_test(_: Admin, body: JudgeTest | None = None) -> dict:
        """Ask the judge model what it makes of a line; writes nothing, changes nothing."""
        lease = config.lease_judge()
        if lease is None:
            raise HTTPException(409, "还没有配置判官模型")
        character = next(iter(backend.characters.values()))
        text = ((body.text if body is not None else None) or DEFAULT_TEST_TEXT).strip()
        try:
            answers = await lease.client.ask(turn_state(character, [], text), QUESTIONS)
            answer = read_answer(answers)
            judged = read_judged(answers, config.judge_thresholds_of(lease.settings))
        except Exception as e:
            raise HTTPException(502, f"判官没能回答：{e}") from None
        finally:
            lease.release()
        result: dict[str, Any] = {
            "text": text,
            "character": character.name,
            "level": judged.level,
            "out_of_line": judged.out_of_line,
            "manipulation": judged.manipulation,
            "probabilities": {
                "levels": {str(level): round(p, 4) for level, p in sorted(answer.levels.items())},
                "out_of_line": round(answer.out_of_line, 4),
                "manipulation": round(answer.manipulation, 4),
            },
            "thresholds": {
                "out_of_line": config.judge_thresholds_of(lease.settings).out_of_line,
                "manipulation": config.judge_thresholds_of(lease.settings).manipulation,
            },
        }
        return result
