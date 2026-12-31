"""Inspect a public profile using environment-supplied account tokens."""

import asyncio
import json
import os

from skport import SkportAPI, SkportClient
from skport.games.endfield.models import CharacterBuild


async def main() -> None:
    """Reuse one API across public profile and character requests."""
    tokens = json.loads(os.environ["SKPORT_TOKENS"])
    skport_id = os.environ["SKPORT_ID"]
    game_uid = os.environ.get("ENDFIELD_UID")
    async with SkportAPI(tokens=tokens) as api:
        await api.warm()
        async with SkportClient(api=api) as client:
            characters = await client.endfield.characters(skport_id=skport_id, role_id=game_uid)
            roster = []
            for character in characters:
                assert isinstance(character, CharacterBuild)
                roster.append({"id": character.identity.skport_id, "name": character.name})
            print(json.dumps(roster))


if __name__ == "__main__":
    asyncio.run(main())
