from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path

APP_DIRECTORY_NAME = "YoutubeAudioDownloader"


def default_output_dir() -> Path:
    return Path.home() / "Downloads" / APP_DIRECTORY_NAME


def application_data_dir(
    *,
    frozen: bool,
    platform: str = sys.platform,
    executable: Path | None = None,
    source_file: Path | None = None,
) -> Path:
    if frozen and platform == "win32":
        appdata = Path(os.environ.get("APPDATA", Path.home() / "AppData" / "Roaming"))
        return appdata / APP_DIRECTORY_NAME
    if frozen and platform == "darwin":
        return Path.home() / "Library" / "Application Support" / APP_DIRECTORY_NAME
    if executable is not None:
        return executable.parent if frozen else (source_file or executable).parent
    return (source_file or Path(__file__)).parent


def migrate_legacy_windows_data(old_dir: Path, new_dir: Path) -> None:
    if old_dir.resolve() == new_dir.resolve():
        return

    new_dir.mkdir(parents=True, exist_ok=True)
    legacy_history = old_dir / "download_list.json"
    current_history = new_dir / "download_list.json"
    if legacy_history.is_file() and not current_history.exists():
        shutil.copy2(legacy_history, current_history)

    legacy_models = old_dir / "models"
    current_models = new_dir / "models"
    if legacy_models.is_dir() and not current_models.exists():
        shutil.copytree(legacy_models, current_models)
