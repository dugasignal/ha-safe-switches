"""Static checks for the repository metadata."""

from __future__ import annotations

import json
import tomllib
from pathlib import Path

from custom_components.safe_switches.const import VERSION

REPO_ROOT = Path(__file__).parent.parent
INTEGRATION_DIR = REPO_ROOT / "custom_components" / "safe_switches"


def _load_json(path: Path) -> dict:
    with path.open(encoding="utf-8") as file:
        return json.load(file)


def test_manifest_matches_const_version() -> None:
    """The manifest version and required metadata stay in sync."""
    manifest = _load_json(INTEGRATION_DIR / "manifest.json")
    assert list(manifest) == [
        "domain",
        "name",
        *sorted(manifest.keys() - {"domain", "name"}),
    ]
    assert "helpers" in manifest["categories"]
    assert manifest["domain"] == "safe_switches"
    assert manifest["config_flow"] is True
    project = tomllib.loads((REPO_ROOT / "pyproject.toml").read_text())
    assert project["project"]["version"] == VERSION
    assert manifest["version"] == VERSION
    assert "frontend" in manifest["dependencies"]
    assert "http" in manifest["dependencies"]


def test_translations_are_valid_and_complete() -> None:
    """All translation files are valid JSON and share their key structure."""
    strings = _load_json(INTEGRATION_DIR / "strings.json")
    english = _load_json(INTEGRATION_DIR / "translations" / "en.json")
    german = _load_json(INTEGRATION_DIR / "translations" / "de.json")
    assert strings == english

    def flatten(value: dict, prefix: str = "") -> set[str]:
        keys: set[str] = set()
        for key, item in value.items():
            path = f"{prefix}.{key}" if prefix else key
            if isinstance(item, dict):
                keys |= flatten(item, path)
            else:
                keys.add(path)
        return keys

    assert flatten(english) == flatten(german)


def test_bundled_card_exists() -> None:
    """The card script is bundled with the integration."""
    card = INTEGRATION_DIR / "frontend" / "safe-switches-card.js"
    assert card.is_file()
    content = card.read_text(encoding="utf-8")
    assert "safe-switches-card" in content
    assert "customElements.define" in content
