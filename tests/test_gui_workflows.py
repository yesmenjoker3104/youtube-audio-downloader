from __future__ import annotations

import json
from pathlib import Path

import app
import pytest
from PySide6.QtCore import QItemSelectionModel


@pytest.fixture
def data_file(monkeypatch, tmp_path: Path) -> Path:
    path = tmp_path / "download_list.json"
    monkeypatch.setattr(app, "DATA_FILE", path)
    return path


def test_main_window_saves_and_loads_entries(qapp, data_file: Path, tmp_path: Path) -> None:
    first = app.MainWindow()
    first.output_dir = str(tmp_path)
    first.entries = [
        {
            "url": "https://youtu.be/song",
            "title": "Song",
            "thumb_url": "",
            "downloaded": True,
            "mp3_path": str(tmp_path / "song.mp3"),
            "_sep_done": True,
            "_pixmap": object(),
        }
    ]
    first.spin_concurrency.setValue(5)
    first._save_data()
    first.close()

    payload = json.loads(data_file.read_text(encoding="utf-8"))
    assert payload["concurrency"] == 5
    assert payload["entries"][0]["sep_done"] is True
    assert "_pixmap" not in payload["entries"][0]

    second = app.MainWindow()
    assert second.output_dir == str(tmp_path)
    assert second.spin_concurrency.value() == 5
    assert second.entries[0]["_sep_done"] is True
    second.close()


def test_add_url_validates_duplicates_and_limit(
    qapp, data_file: Path, monkeypatch
) -> None:
    window = app.MainWindow()
    started: list[object] = []
    monkeypatch.setattr(window._pool_misc, "start", started.append)
    monkeypatch.setattr(app.QMessageBox, "warning", lambda *_args: 0)
    monkeypatch.setattr(app.QMessageBox, "information", lambda *_args: 0)

    window.url_edit.setText("not-a-url")
    window._add_url()
    assert window.entries == []

    window.url_edit.setText("https://youtu.be/song")
    window._add_url()
    window.url_edit.setText("https://youtu.be/song")
    window._add_url()

    assert len(window.entries) == 1
    assert window.entries[0]["title"] == "情報取得中..."
    assert len(started) == 1
    window.close()


def test_download_callbacks_update_entry_state(qapp, data_file: Path) -> None:
    window = app.MainWindow()
    url = "https://youtu.be/song"
    window.entries = [{"url": url, "title": "Song"}]
    window._dl_pending = {url}
    window._dl_total = 1
    window._full_refresh()

    window._on_dl_progress(url, "50%", 50.0)
    assert window.entries[0]["_progress"] == "50%"
    assert window.entries[0]["_pct"] == 50.0

    window._on_dl_done(url, "song.mp3")
    assert window.entries[0]["downloaded"] is True
    assert window.entries[0]["mp3_path"] == "song.mp3"
    assert url not in window._dl_pending
    assert window.btn_start.isEnabled()
    window.close()


def test_search_dialog_selects_multiple_results(qapp) -> None:
    dialog = app.YouTubeSearchDialog()
    dialog._on_found(
        [
            {"title": "One", "channel": "", "duration": 60, "url": "one"},
            {"title": "Two", "channel": "Channel", "duration": 125, "url": "two"},
        ]
    )
    selection = QItemSelectionModel.SelectionFlag.Select
    selection |= QItemSelectionModel.SelectionFlag.Rows
    dialog.table.selectionModel().select(
        dialog.table.model().index(0, 0),
        selection,
    )
    dialog.table.selectionModel().select(
        dialog.table.model().index(1, 0),
        selection,
    )

    dialog._add_selected()

    assert dialog.selected_results == dialog.results


def test_add_search_results_skips_duplicates(
    qapp, data_file: Path, monkeypatch, tmp_path: Path
) -> None:
    window = app.MainWindow()
    window.entries = [
        {
            "url": "existing",
            "title": "Existing",
            "thumb_url": "",
            "downloaded": False,
        }
    ]
    started: list[object] = []
    monkeypatch.setattr(window._pool_misc, "start", started.append)

    window._add_search_results(
        [
            {"url": "existing", "title": "Existing", "thumb_url": ""},
            {"url": "new-1", "title": "New 1", "thumb_url": "thumb-1"},
            {"url": "new-2", "title": "New 2", "thumb_url": ""},
        ]
    )

    assert [entry["url"] for entry in window.entries] == [
        "new-1",
        "new-2",
        "existing",
    ]
    assert len(started) == 1
    window.close()


def test_local_sep_accepts_supported_files_only(
    qapp, tmp_path: Path
) -> None:
    widget = app.LocalSepWidget()
    audio = tmp_path / "track.MP3"
    text = tmp_path / "readme.txt"
    audio.write_bytes(b"audio")
    text.write_text("text")

    widget._add_file(str(audio))
    widget._add_file(str(audio))
    widget._add_file(str(text))

    assert widget.files == [str(audio), str(text)]
    assert widget.lbl_count.text() == "登録数: 2"
    widget.close()


def test_local_sep_state_slots_advance_pending(qapp, tmp_path: Path) -> None:
    widget = app.LocalSepWidget()
    path = str(tmp_path / "track.wav")
    Path(path).write_bytes(b"wav")
    widget._add_file(path)
    widget._pending = {path}
    widget._total = 1

    widget._on_progress(path, "変換中")
    assert widget.states[path]["separating"] is True
    assert widget.states[path]["progress"] == "変換中"

    widget._on_done(path)
    assert widget.states[path]["done"] is True
    assert not widget._pending
    assert widget.btn_start.isEnabled()
    widget.close()


def test_source_mode_update_check_reports_version(
    qapp, data_file: Path, monkeypatch
) -> None:
    messages: list[tuple] = []
    monkeypatch.setattr(app.updater, "is_frozen", lambda: False)
    monkeypatch.setattr(
        app.QMessageBox,
        "information",
        lambda *args: messages.append(args),
    )
    window = app.MainWindow()

    window._check_for_updates()

    assert app.__version__ in messages[0][2]
    window.close()


def test_stale_background_separation_signal_is_ignored(
    qapp, data_file: Path
) -> None:
    window = app.MainWindow()
    url = "https://youtu.be/song"
    window.entries = [
        {"url": url, "title": "Song", "downloaded": False}
    ]
    window._sep_pending = {url}
    window._dl_pending = {url}
    window._full_refresh()

    window._on_sep_done(url)

    assert "_sep_done" not in window.entries[0]
    assert not window._sep_pending
    window._dl_pending.clear()
    window.close()
