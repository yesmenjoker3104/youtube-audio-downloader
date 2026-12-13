from __future__ import annotations

import hashlib
import json
import sys
import zipfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "youtube_dl"))

import updater


def _release_payload(version: str = "1.2.3") -> str:
    asset = updater.asset_name()
    return json.dumps(
        {
            "tag_name": f"v{version}",
            "body": "更新内容です。",
            "assets": [
                {"name": asset},
                {"name": f"{asset}.sha256"},
            ],
        }
    )


def test_parse_version_requires_semver() -> None:
    assert updater.parse_version("v1.2.3") == (1, 2, 3)
    with pytest.raises(ValueError):
        updater.parse_version("1.2")


def test_is_newer_compares_semver() -> None:
    assert updater.is_newer("0.2.0", "0.1.9")
    assert not updater.is_newer("0.1.0", "0.1.0")
    assert not updater.is_newer("0.0.9", "0.1.0")


def test_check_for_update_reads_release_and_required_assets(monkeypatch) -> None:
    monkeypatch.setattr(updater, "_run_gh", lambda *_args, **_kwargs: _release_payload())

    release = updater.check_for_update()

    assert release is not None
    assert release.version == "1.2.3"
    assert release.notes == "更新内容です。"
    assert release.checksum_asset == f"{release.asset}.sha256"


def test_check_for_update_returns_none_for_older_release(monkeypatch) -> None:
    monkeypatch.setattr(
        updater,
        "_run_gh",
        lambda *_args, **_kwargs: _release_payload("0.0.9"),
    )

    assert updater.check_for_update() is None


def test_check_for_update_requires_checksum_asset(monkeypatch) -> None:
    asset = updater.asset_name()
    payload = json.dumps(
        {
            "tag_name": "v1.2.3",
            "assets": [{"name": asset}],
        }
    )
    monkeypatch.setattr(updater, "_run_gh", lambda *_args, **_kwargs: payload)

    with pytest.raises(updater.UpdateError, match="sha256"):
        updater.check_for_update()


def test_verify_checksum_accepts_matching_archive(tmp_path: Path) -> None:
    archive = tmp_path / "app.zip"
    archive.write_bytes(b"archive")
    checksum = tmp_path / "app.zip.sha256"
    checksum.write_text(
        f"{hashlib.sha256(b'archive').hexdigest()}  app.zip\n",
        encoding="utf-8",
    )

    updater.verify_checksum(archive, checksum)


def test_verify_checksum_rejects_mismatch(tmp_path: Path) -> None:
    archive = tmp_path / "app.zip"
    archive.write_bytes(b"archive")
    checksum = tmp_path / "app.zip.sha256"
    checksum.write_text(f"{hashlib.sha256(b'other').hexdigest()}  app.zip\n")

    with pytest.raises(updater.ChecksumMismatchError):
        updater.verify_checksum(archive, checksum)


@pytest.mark.parametrize(
    "name",
    ["../evil.txt", "/evil.txt", "app/C:evil.txt", "app/..\\evil.txt"],
)
def test_extract_rejects_unsafe_paths(tmp_path: Path, monkeypatch, name: str) -> None:
    monkeypatch.setattr(updater.sys, "platform", "win32")
    archive = tmp_path / "app.zip"
    with zipfile.ZipFile(archive, "w") as output:
        output.writestr("YoutubeAudioDownloader.exe", b"exe")
        output.writestr(name, b"unsafe")

    with pytest.raises(updater.UpdateError, match="安全でない"):
        updater._extract(archive, tmp_path / "extract")

    assert not (tmp_path / "evil.txt").exists()


def test_extract_and_find_windows_app_root(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setattr(updater.sys, "platform", "win32")
    archive = tmp_path / "app.zip"
    with zipfile.ZipFile(archive, "w") as output:
        output.writestr("YoutubeAudioDownloader/YoutubeAudioDownloader.exe", b"exe")
        output.writestr("YoutubeAudioDownloader/_internal/library.dll", b"dll")

    updater._extract(archive, tmp_path / "extract")
    app_root = updater._find_app_root(tmp_path / "extract")

    assert app_root.name == "YoutubeAudioDownloader"
    assert (app_root / "YoutubeAudioDownloader.exe").read_bytes() == b"exe"
