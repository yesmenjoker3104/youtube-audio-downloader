from __future__ import annotations

import sys
import types
from pathlib import Path

import app
import user_data


class _SignalRecorder:
    def __init__(self) -> None:
        self.values: list[tuple] = []

    def emit(self, *values) -> None:
        self.values.append(values)


class _Signals:
    def __init__(self) -> None:
        self.info_ready = _SignalRecorder()
        self.thumb_data = _SignalRecorder()
        self.dl_progress = _SignalRecorder()
        self.dl_done = _SignalRecorder()
        self.dl_error = _SignalRecorder()
        self.sep_progress = _SignalRecorder()
        self.sep_done = _SignalRecorder()
        self.sep_error = _SignalRecorder()


def test_windows_user_data_uses_appdata(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.setenv("APPDATA", str(tmp_path))

    result = user_data.application_data_dir(
        frozen=True,
        platform="win32",
        executable=tmp_path / "app" / "YoutubeAudioDownloader.exe",
    )

    assert result == tmp_path / "YoutubeAudioDownloader"


def test_windows_legacy_data_is_migrated(tmp_path: Path) -> None:
    old_dir = tmp_path / "old"
    new_dir = tmp_path / "new"
    old_dir.mkdir()
    (old_dir / "download_list.json").write_text("{}", encoding="utf-8")
    (old_dir / "models").mkdir()
    (old_dir / "models" / "model.th").write_bytes(b"model")

    user_data.migrate_legacy_windows_data(old_dir, new_dir)

    assert (new_dir / "download_list.json").read_text(encoding="utf-8") == "{}"
    assert (new_dir / "models" / "model.th").read_bytes() == b"model"


def test_windows_migration_does_not_overwrite_current_data(tmp_path: Path) -> None:
    old_dir = tmp_path / "old"
    new_dir = tmp_path / "new"
    old_dir.mkdir()
    new_dir.mkdir()
    (old_dir / "download_list.json").write_text("old", encoding="utf-8")
    (new_dir / "download_list.json").write_text("new", encoding="utf-8")

    user_data.migrate_legacy_windows_data(old_dir, new_dir)

    assert (new_dir / "download_list.json").read_text(encoding="utf-8") == "new"


def _fake_yt_dlp(info: dict | None = None) -> types.SimpleNamespace:
    captured: dict = {}

    class YoutubeDL:
        def __init__(self, options) -> None:
            captured["options"] = options

        def __enter__(self):
            return self

        def __exit__(self, *_args) -> None:
            return None

        def extract_info(self, *_args, **_kwargs):
            return info or {}

        def download(self, urls) -> None:
            captured["urls"] = urls
            for hook in captured["options"].get("postprocessor_hooks", []):
                output = (
                    Path(captured["options"]["outtmpl"])
                    .parent
                    / "finished.mp3"
                )
                hook({"status": "finished", "info_dict": {"filepath": str(output)}})

    return types.SimpleNamespace(YoutubeDL=YoutubeDL, captured=captured)


def test_info_worker_prefers_jpeg_thumbnail(monkeypatch) -> None:
    fake = _fake_yt_dlp(
        {
            "title": "Test song",
            "thumbnails": [
                {"url": "https://example/low.jpg", "preference": 1},
                {"url": "https://example/high.webp", "preference": 9},
                {"url": "https://example/high.png", "preference": 5},
            ],
        }
    )
    monkeypatch.setitem(sys.modules, "yt_dlp", fake)
    signals = _Signals()

    app.InfoWorker("https://youtu.be/test", signals).run()

    assert signals.info_ready.values == [
        ("https://youtu.be/test", "Test song", "https://example/high.png")
    ]
    assert fake.captured["options"]["skip_download"] is True


def test_info_worker_reports_extraction_error(monkeypatch) -> None:
    class BrokenYoutubeDL:
        def __init__(self, _options) -> None:
            raise RuntimeError("network failure")

    monkeypatch.setitem(
        sys.modules,
        "yt_dlp",
        types.SimpleNamespace(YoutubeDL=BrokenYoutubeDL),
    )
    signals = _Signals()

    app.InfoWorker("https://youtu.be/broken", signals).run()

    assert signals.info_ready.values[0][0] == "https://youtu.be/broken"
    assert "[取得エラー:" in signals.info_ready.values[0][1]
    assert signals.info_ready.values[0][2] == ""


def test_download_worker_audio_options_and_result(monkeypatch, tmp_path: Path) -> None:
    fake = _fake_yt_dlp()
    monkeypatch.setitem(sys.modules, "yt_dlp", fake)
    monkeypatch.setattr(app, "_find_bundled_ffmpeg", lambda: None)
    signals = _Signals()

    app.DownloadWorker(
        "https://youtu.be/audio",
        str(tmp_path),
        False,
        signals,
    ).run()

    options = fake.captured["options"]
    assert options["format"] == "bestaudio/best"
    assert options["postprocessors"][0]["key"] == "FFmpegExtractAudio"
    assert options["noplaylist"] is True
    assert "%(title)s.%(ext)s" in options["outtmpl"]
    assert signals.dl_done.values[0][0] == "https://youtu.be/audio"
    assert signals.dl_done.values[0][1].endswith("finished.mp3")
    assert not signals.dl_error.values


def test_download_worker_playlist_and_subdirectory(monkeypatch, tmp_path: Path) -> None:
    fake = _fake_yt_dlp()
    monkeypatch.setitem(sys.modules, "yt_dlp", fake)
    signals = _Signals()

    app.DownloadWorker(
        "https://youtube.com/playlist",
        str(tmp_path),
        True,
        signals,
        allow_playlist=True,
    ).run()

    options = fake.captured["options"]
    assert options["noplaylist"] is False
    assert "%(title)s" in Path(options["outtmpl"]).parent.name


def test_youtube_search_worker_requests_50_results(monkeypatch) -> None:
    searched: dict = {}

    class YoutubeDL:
        def __init__(self, options) -> None:
            searched["options"] = options

        def __enter__(self):
            return self

        def __exit__(self, *_args) -> None:
            return None

        def extract_info(self, query, download):
            searched["query"] = query
            searched["download"] = download
            return {
                "entries": [
                    {
                        "id": "abc123",
                        "title": "Search result",
                        "uploader": "Channel",
                        "duration": 125,
                    }
                ]
            }

    monkeypatch.setitem(
        sys.modules,
        "yt_dlp",
        types.SimpleNamespace(YoutubeDL=YoutubeDL),
    )
    signals = app.SearchSignals()
    found: list[list[dict]] = []
    errors: list[str] = []
    signals.found.connect(found.append)
    signals.failed.connect(errors.append)

    app.YouTubeSearchWorker("query", signals, limit=50).run()

    assert searched["query"] == "ytsearch50:query"
    assert searched["download"] is False
    assert searched["options"]["extract_flat"] == "in_playlist"
    assert found[0][0]["url"] == "https://www.youtube.com/watch?v=abc123"
    assert not errors


def test_search_result_uses_webpage_url() -> None:
    result = app._search_result(
        {
            "id": "id",
            "webpage_url": "https://youtu.be/id",
            "title": "Title",
            "channel": "Channel",
        }
    )

    assert result["url"] == "https://youtu.be/id"


def test_parse_demucs_progress() -> None:
    assert app._parse_demucs_line(
        "Connecting to https://fbaipublicfiles..."
    ) == "モデルサーバーに接続中..."
    assert "50%" in app._parse_demucs_line(
        "50.0MiB/100.0MiB [00:01, 45.0MiB/s, 50%|#####]"
    )
    assert "分離処理中..." in app._parse_demucs_line(
        "sep 42%|####| 2.0it/s"
    )
    assert app._parse_demucs_line("ordinary output") is None


def test_separate_worker_exports_selected_stems(monkeypatch, tmp_path: Path) -> None:
    source = tmp_path / "song.mp3"
    source.write_bytes(b"audio")
    wav = tmp_path / "_sep_tmp" / "vocals.wav"
    wav.parent.mkdir()
    wav.write_bytes(b"wav")
    exports: list[tuple[str, str, str]] = []

    class Separator:
        def __init__(self, model) -> None:
            assert model == "htdemucs_6s"

        def separate(self, *_args, **_kwargs):
            return {"vocals": str(wav)}

    class AudioSegment:
        @classmethod
        def from_file(cls, path):
            return cls()

        def export(self, path, **kwargs) -> None:
            exports.append((path, kwargs["format"], kwargs["bitrate"]))
            Path(path).write_bytes(b"mp3")

    monkeypatch.setattr(app, "_DEMUCS_AVAILABLE", True)
    monkeypatch.setattr(app, "_AudioSeparator", Separator)
    monkeypatch.setitem(
        sys.modules,
        "pydub",
        types.SimpleNamespace(AudioSegment=AudioSegment),
    )
    signals = _Signals()

    app.SeparateWorker(
        "url",
        str(source),
        ["vocals"],
        signals,
    ).run()

    assert exports == [
        (str(tmp_path / "【vocals】song.mp3"), "mp3", "192k")
    ]
    assert signals.sep_done.values == [("url",)]
    assert signals.sep_error.values == []


def test_separate_worker_reports_missing_input(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.setattr(app, "_DEMUCS_AVAILABLE", True)
    signals = _Signals()

    app.SeparateWorker(
        "url",
        str(tmp_path / "missing.mp3"),
        ["vocals"],
        signals,
    ).run()

    assert "MP3 ファイルが見つかりません" in signals.sep_error.values[0][1]
