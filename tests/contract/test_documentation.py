"""Run selected Markdown examples as scripts with offline SDK responses."""

import ast
import json
import re
import runpy
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from skport import AssetError, PrivacyError, Role, SkportAPI, SkportClient
from skport.api.endpoints import BINDING, PROFILE
from skport.assets import AssetManager
from skport.auth.pool import TokenPool
from skport.games.endfield.endpoints import ATTENDANCE, DETAIL, ENUMS, WEAPON_POOLS
from skport.games.endfield.models import PullHistory
from skport.games.endfield.pulls import PullHistoryAPI
from skport.transport import Transport

ROOT = Path(__file__).resolve().parents[2]
FIXTURES = ROOT / "tests" / "fixtures" / "skport"


def first_block(markdown: str, language: str) -> str:
    block = re.search(rf"^```{language}\n(.*?)^```", markdown, re.M | re.S)
    assert block, f"Missing {language} block"
    return block[1]


def fixture_data(name: str):
    return json.loads((FIXTURES / f"{name}.json").read_text(encoding="utf-8"))


@pytest.fixture(autouse=True)
def offline(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> list:
    calls = []
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("SKPORT_TOKEN", "fixture-viewer")
    monkeypatch.setenv("SKPORT_OWNER_TOKEN", "fixture-owner")
    monkeypatch.setenv("SKPORT_ID", "100")
    monkeypatch.setattr(Transport, "request", AsyncMock(side_effect=AssertionError("Unexpected HTTP call")))
    monkeypatch.setattr(AssetManager, "ensure", AsyncMock(side_effect=AssetError("Offline example")))

    async def request(self, method, path, **kwargs):
        assert method == "GET"
        calls.append((path, kwargs))
        if path == PROFILE:
            return {"user": {"basicUser": {"id": "100", "nickname": "Viewer", "profile": "Hello"}}}
        name = {
            BINDING: "owner_binding",
            DETAIL: "profile_snapshot",
            ENUMS: "enums",
            ATTENDANCE: "attendance",
        }
        return fixture_data(name[path])

    monkeypatch.setattr(SkportAPI, "request", request)
    return calls


def run_script(source: str, tmp_path: Path) -> dict:
    script = tmp_path / "example.py"
    script.write_text(source, encoding="utf-8")
    return runpy.run_path(str(script), run_name="__main__")


@pytest.mark.parametrize(
    ("page", "expected"),
    [
        ("README.md", "Viewer Hello"),
        ("docs/index.md", "Viewer Hello"),
        ("docs/getting-started/quickstart.md", "Viewer Fixture Player 1\n9000000002 Asia"),
        ("docs/clients/endfield/index.md", "9000000002 2"),
        ("docs/guides/errors-and-retries.md", "Fixture Player 1"),
        ("docs/examples/profile.md", "Yvonne 90 unavailable"),
        ("docs/examples/offline.md", None),
    ],
)
def test_first_script(page: str, expected: str | None, tmp_path: Path, capsys: pytest.CaptureFixture) -> None:
    markdown = (ROOT / page).read_text(encoding="utf-8")
    run_script(first_block(markdown, "python"), tmp_path)
    output = capsys.readouterr().out
    if expected is None:
        assert json.loads(output) == json.loads(first_block(markdown, "json"))
    else:
        assert expected in output


def test_private_profile_example(monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys) -> None:
    markdown = (ROOT / "docs/guides/errors-and-retries.md").read_text(encoding="utf-8")
    monkeypatch.setattr(SkportAPI, "request", AsyncMock(side_effect=PrivacyError("Private")))
    run_script(first_block(markdown, "python"), tmp_path)
    assert "This player's requested information is private." in capsys.readouterr().out


def test_model_round_trip_example(tmp_path: Path, capsys) -> None:
    markdown = (ROOT / "docs/guides/working-with-responses.md").read_text(encoding="utf-8")
    serialize = first_block(markdown.split("## Serialize a model")[1], "python")
    reload_model = first_block(markdown.split("## Reload a model from JSON")[1], "python")
    result = run_script(serialize + "\n" + reload_model, tmp_path)
    assert json.loads(capsys.readouterr().out) == json.loads(first_block(markdown, "json"))
    assert not result["restored"].model_extra
    assert result["restored"].ratio == 0.25


async def test_fresh_calendar_example(offline: list, capsys) -> None:
    markdown = (ROOT / "docs/guides/owner-accounts.md").read_text(encoding="utf-8")
    section = markdown.split("### Check the calendar after a timeout")[1]
    snippet = compile(
        first_block(section, "python"), "owner-accounts.md", "exec", ast.PyCF_ALLOW_TOP_LEVEL_AWAIT
    )
    role = Role("9000000002", "2")
    async with SkportClient(tokens=["fixture-viewer"]) as client:
        await eval(snippet, {"client": client, "owner_token": "fixture-owner", "role": role})
    assert [path for path, _ in offline] == [BINDING, ATTENDANCE]
    calendar = offline[-1][1]
    assert calendar["token"] == "fixture-owner"
    assert calendar["role"] == role.game_role
    assert calendar["ttl"] == 0
    assert capsys.readouterr().out.strip() == "False 1"


def test_history_example_resumes_from_saved_checkpoint(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    markdown = (ROOT / "docs/examples/history.md").read_text(encoding="utf-8")
    script = first_block(markdown, "python")
    pages = []

    async def page(self, path, *, parameters, **kwargs):
        if path == WEAPON_POOLS:
            return []
        if parameters["pool_type"] == "E_CharacterGachaPoolType_Special":
            pages.append(parameters.get("seq_id"))
            return fixture_data("pull_character_next" if pages[-1] else "pull_character_special")
        return {"list": [], "hasMore": False}

    credential = AsyncMock(return_value=SimpleNamespace(user_id="100"))
    monkeypatch.setattr(TokenPool, "credential_for", credential)
    monkeypatch.setattr(PullHistoryAPI, "_owned_page", page)
    run_script(script, tmp_path)
    path = tmp_path / "local/pull-history.json"
    initial = PullHistory.load(path)
    assert initial.records and initial.checkpoints and path.with_suffix(".csv").is_file()
    assert len(pages) == 2
    pages.clear()
    run_script(script, tmp_path)
    assert pages == [None]
    assert PullHistory.load(path) == initial
