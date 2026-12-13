"""GitHub Release からの自己更新処理。"""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

from version import __version__

REPO = "yesmenjoker3104/youtube-audio-downloader"
APP_NAME = "YoutubeAudioDownloader"
_GH_TIMEOUT = 900
_SHA256_PATTERN = re.compile(r"[0-9a-fA-F]{64}")

_WIN_SCRIPT = r"""@echo off
rem Wait for the running app to exit, copy the new files, then restart the app
:wait
tasklist /FI "PID eq %YAD_PID%" 2>nul | find "%YAD_PID%" >nul
if errorlevel 1 goto copy
ping -n 2 127.0.0.1 >nul
goto wait
:copy
robocopy "%YAD_SRC%" "%YAD_DST%" /E /R:5 /W:1 /NFL /NDL /NJH /NJS /NP /XF download_list.json /XD models >nul
if errorlevel 8 goto fail
start "" "%YAD_EXE%"
goto done
:fail
echo %date% %time% update failed >> "%TEMP%\YoutubeAudioDownloader-update.log"
start "" "%YAD_EXE%"
:done
(goto) 2>nul & rmdir /S /Q "%YAD_BASE%"
"""

_MAC_SCRIPT = """#!/bin/sh
pid="$1"; new_app="$2"; target="$3"; base="$4"
while kill -0 "$pid" 2>/dev/null; do sleep 1; done
old="$target.old"
rm -rf "$old"
if mv "$target" "$old"; then
  if ditto "$new_app" "$target"; then
    rm -rf "$old"
  else
    rm -rf "$target"
    mv "$old" "$target"
  fi
fi
open "$target"
rm -rf "$base"
"""


class UpdateError(Exception):
    """ユーザーに表示するアップデートエラー。"""


class ChecksumMismatchError(UpdateError):
    """ダウンロードした更新のSHA-256が一致しない。"""


@dataclass(frozen=True, slots=True)
class ReleaseInfo:
    tag: str
    version: str
    notes: str
    asset: str
    checksum_asset: str


@dataclass(frozen=True, slots=True)
class UpdatePackage:
    base: Path
    app: Path


def is_frozen() -> bool:
    return bool(getattr(sys, "frozen", False))


def parse_version(text: str) -> tuple[int, int, int]:
    match = re.fullmatch(r"v?(\d+)\.(\d+)\.(\d+)", text.strip())
    if match is None:
        raise ValueError(f"バージョンの形式が不正です: {text}")
    return tuple(int(match.group(index)) for index in range(1, 4))


def is_newer(remote: str, local: str) -> bool:
    return parse_version(remote) > parse_version(local)


def asset_name() -> str:
    if sys.platform == "win32":
        return f"{APP_NAME}-Windows.zip"
    if sys.platform == "darwin":
        return f"{APP_NAME}-macOS.zip"
    raise UpdateError("このOSでは自動アップデートに対応していません。")


def _run_gh(args: list[str], timeout: int = _GH_TIMEOUT) -> str:
    gh = shutil.which("gh")
    if gh is None:
        raise UpdateError(
            "GitHub CLI (gh) が見つかりません。\n"
            "https://cli.github.com/ からインストールし、`gh auth login` "
            "を実行してください。"
        )
    try:
        process = subprocess.run(
            [gh, *args],
            check=False,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            stdin=subprocess.DEVNULL,
            timeout=timeout,
        )
    except subprocess.TimeoutExpired as error:
        raise UpdateError(
            "更新確認がタイムアウトしました。ネットワーク接続を確認してください。"
        ) from error
    if process.returncode != 0:
        raise UpdateError(
            f"GitHubへのアクセスに失敗しました:\n"
            f"{(process.stderr or process.stdout).strip()}"
        )
    return process.stdout


def check_for_update() -> ReleaseInfo | None:
    """最新の正式リリースが現在の版より新しければ返す。"""
    try:
        data = json.loads(
            _run_gh(["api", f"repos/{REPO}/releases/latest"], timeout=60)
        )
    except UpdateError as error:
        if "HTTP 404" in str(error):
            return None
        raise
    except json.JSONDecodeError as error:
        raise UpdateError("GitHub Release の応答を読み取れませんでした。") from error

    tag = str(data.get("tag_name", ""))
    try:
        version = ".".join(str(value) for value in parse_version(tag))
    except ValueError as error:
        raise UpdateError(f"最新リリースのタグが不正です: {tag}") from error
    if not is_newer(version, __version__):
        return None

    asset = asset_name()
    checksum_asset = f"{asset}.sha256"
    available = {
        item.get("name")
        for item in data.get("assets", [])
        if isinstance(item, dict)
    }
    missing = [name for name in (asset, checksum_asset) if name not in available]
    if missing:
        raise UpdateError(
            f"{tag} に必要なファイルがありません: {', '.join(missing)}"
        )
    return ReleaseInfo(
        tag=tag,
        version=version,
        notes=str(data.get("body") or ""),
        asset=asset,
        checksum_asset=checksum_asset,
    )


def _validate_member(name: str) -> None:
    normalized = name.replace("\\", "/")
    path = PurePosixPath(normalized)
    if (
        path.is_absolute()
        or ".." in path.parts
        or not normalized
        or any(":" in part for part in path.parts)
    ):
        raise UpdateError(f"更新パッケージに安全でないパスがあります: {name}")


def _extract(zip_path: Path, destination: Path) -> None:
    destination.mkdir(parents=True, exist_ok=True)
    try:
        with zipfile.ZipFile(zip_path) as archive:
            for member in archive.infolist():
                _validate_member(member.filename)
            if sys.platform == "darwin":
                pass
            else:
                archive.extractall(destination)
    except (OSError, zipfile.BadZipFile) as error:
        shutil.rmtree(destination, ignore_errors=True)
        raise UpdateError("更新パッケージを展開できませんでした。") from error
    except UpdateError:
        shutil.rmtree(destination, ignore_errors=True)
        raise

    if sys.platform == "darwin":
        result = subprocess.run(
            ["ditto", "-x", "-k", str(zip_path), str(destination)],
            check=False,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        if result.returncode != 0:
            shutil.rmtree(destination, ignore_errors=True)
            raise UpdateError(f"更新パッケージの展開に失敗しました:\n{result.stderr}")


def _is_app_root(path: Path) -> bool:
    if sys.platform == "darwin":
        return (path / "Contents" / "MacOS").is_dir()
    return (path / "_internal").is_dir()


def _find_app_root(extract_dir: Path) -> Path:
    if sys.platform == "darwin":
        candidates = [path for path in extract_dir.rglob("*.app") if path.is_dir()]
    else:
        candidates = [
            path.parent for path in extract_dir.rglob(f"{APP_NAME}.exe")
        ]
    for candidate in sorted(candidates, key=lambda path: len(path.parts)):
        if _is_app_root(candidate):
            return candidate
    raise UpdateError("更新パッケージにアプリ本体が見つかりません。")


def sha256_of(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def verify_checksum(archive: Path, checksum_file: Path) -> None:
    match = _SHA256_PATTERN.search(checksum_file.read_text(encoding="utf-8"))
    if match is None:
        raise UpdateError("チェックサムファイルにSHA-256が見つかりません。")
    if sha256_of(archive) != match.group(0).lower():
        raise ChecksumMismatchError("ダウンロードした更新ファイルが破損しています。")


def download_update(info: ReleaseInfo) -> UpdatePackage:
    base = Path(tempfile.mkdtemp(prefix="yad-update-"))
    try:
        package_dir = base / "download"
        package_dir.mkdir()
        _run_gh(
            [
                "release",
                "download",
                info.tag,
                "--repo",
                REPO,
                "--pattern",
                info.asset,
                "--pattern",
                info.checksum_asset,
                "--dir",
                str(package_dir),
                "--clobber",
            ]
        )
        archive = package_dir / info.asset
        verify_checksum(archive, package_dir / info.checksum_asset)
        extract_dir = base / "app"
        _extract(archive, extract_dir)
        return UpdatePackage(base=base, app=_find_app_root(extract_dir))
    except Exception:
        shutil.rmtree(base, ignore_errors=True)
        raise


def discard_update(package: UpdatePackage) -> None:
    shutil.rmtree(package.base, ignore_errors=True)


def install_target() -> Path:
    """差し替え先（Windows: exeのフォルダ / macOS: .app）。"""
    executable = Path(sys.executable).resolve()
    if sys.platform == "darwin":
        for parent in executable.parents:
            if parent.suffix == ".app":
                return parent
        raise UpdateError(".appバンドルとして実行されていません。")
    return executable.parent


def start_update(package: UpdatePackage, target: Path, pid: int) -> None:
    """アプリ終了後に更新を適用する補助プロセスを開始する。"""
    if sys.platform == "darwin":
        script = package.base / "update.sh"
        script.write_text(_MAC_SCRIPT, encoding="utf-8")
        subprocess.Popen(
            [
                "/bin/sh",
                str(script),
                str(pid),
                str(package.app),
                str(target),
                str(package.base),
            ],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
        )
        return

    script = package.base / "update.cmd"
    script.write_bytes(_WIN_SCRIPT.replace("\n", "\r\n").encode("ascii"))
    environment = {
        **os.environ,
        "YAD_PID": str(pid),
        "YAD_SRC": str(package.app),
        "YAD_DST": str(target),
        "YAD_EXE": str(target / f"{APP_NAME}.exe"),
        "YAD_BASE": str(package.base),
    }
    subprocess.Popen(
        ["cmd.exe", "/c", str(script)],
        env=environment,
        creationflags=(
            subprocess.CREATE_NO_WINDOW | subprocess.CREATE_NEW_PROCESS_GROUP
        ),
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        close_fds=True,
    )
