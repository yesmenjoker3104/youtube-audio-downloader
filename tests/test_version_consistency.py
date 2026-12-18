from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "youtube_dl"))

from version import __version__


def test_changelog_top_entry_matches_version() -> None:
    changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    match = re.search(r"^## \[(\d+\.\d+\.\d+)\]", changelog, re.MULTILINE)

    assert match is not None
    assert match.group(1) == __version__


def test_plugin_manifest_matches_version() -> None:
    manifest = json.loads((ROOT / "plugin.json").read_text(encoding="utf-8"))

    assert manifest["version"] == __version__


def test_distribution_instructions_use_latest_stable_release() -> None:
    setup = (ROOT / "setup.ps1").read_text(encoding="utf-8-sig")
    readme = (ROOT / "README.md").read_text(encoding="utf-8")

    assert "release download --repo $Repository" in setup
    assert "download/dev-latest/" not in readme
    assert "releases/latest/download/" in readme


def test_release_tag_matches_version() -> None:
    if os.environ.get("GITHUB_REF_TYPE") != "tag":
        pytest.skip("release tag build only")

    assert os.environ["GITHUB_REF_NAME"] == f"v{__version__}"
