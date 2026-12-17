"""世界线 (Worldlines), under `/api/worldlines`: the user's parallel lines — list them, create
one, rename one, switch to one, archive one. Each has its own conversations (and, in time,
memories and moments), invisible to the others; the line in effect is kept on the server.
"""

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from eidolon.assembly import Backend
from eidolon.sessions import UserId
from eidolon.worldlines import WorldlineError

NAME = Field(min_length=1, max_length=40)


class WorldlineName(BaseModel):
    name: str = NAME


def add_worldline_routes(app: FastAPI, backend: Backend) -> None:
    @app.get("/api/worldlines")
    async def list_worldlines(user_id: UserId) -> dict:
        """The user's worldlines that are not archived, the main one first, and which of
        them is in effect."""
        return {"worldlines": await backend.worldlines.listed(user_id)}

    @app.post("/api/worldlines", status_code=201)
    async def create_worldline(body: WorldlineName, user_id: UserId) -> dict:
        """A new worldline of the user's, empty; the one in effect stays as it was."""
        try:
            return await backend.worldlines.create(user_id, body.name)
        except WorldlineError as e:
            raise HTTPException(422, str(e)) from None

    @app.put("/api/worldlines/{worldline_id}")
    async def rename_worldline(
        worldline_id: str, body: WorldlineName, user_id: UserId
    ) -> dict:
        """Give one of the user's worldlines another name."""
        try:
            await backend.worldlines.rename(user_id, worldline_id, body.name)
        except WorldlineError as e:
            raise HTTPException(404, str(e)) from None
        return {"id": worldline_id, "name": body.name.strip()}

    @app.post("/api/worldlines/{worldline_id}/switch", status_code=204)
    async def switch_worldline(worldline_id: str, user_id: UserId) -> None:
        """Make one of the user's worldlines the one in effect."""
        try:
            await backend.worldlines.switch(user_id, worldline_id)
        except WorldlineError as e:
            raise HTTPException(404, str(e)) from None

    @app.post("/api/worldlines/{worldline_id}/archive", status_code=204)
    async def archive_worldline(worldline_id: str, user_id: UserId) -> None:
        """Put one of the user's worldlines away: not listed, not switchable; not the one in
        effect."""
        try:
            await backend.worldlines.archive(user_id, worldline_id)
        except WorldlineError as e:
            raise HTTPException(409, str(e)) from None
