from __future__ import annotations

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


def test_release_tag_matches_version() -> None:
    if os.environ.get("GITHUB_REF_TYPE") != "tag":
        pytest.skip("release tag build only")

    assert os.environ["GITHUB_REF_NAME"] == f"v{__version__}"
