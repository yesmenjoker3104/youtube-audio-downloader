from __future__ import annotations

import json
from pathlib import Path

import pytest

import cli


def test_download_parser_accepts_multiple_urls() -> None:
    parser = cli._configure_parser()
    args = parser.parse_args(
        [
            "download",
            "https://youtu.be/a",
            "https://youtu.be/b",
            "--playlist",
            "--stems",
            "vocals",
            "drums",
        ]
    )

    assert args.urls == ["https://youtu.be/a", "https://youtu.be/b"]
    assert args.playlist is True
    assert args.stems == ["vocals", "drums"]


def test_separate_parser_defaults_to_all_stems() -> None:
    args = cli._configure_parser().parse_args(["separate", "song.mp3"])

    assert args.files == [Path("song.mp3")]
    assert set(args.stems) == set(cli.STEM_CHOICES)


def test_version_flag_prints_application_version(capsys) -> None:
    with pytest.raises(SystemExit) as exit_info:
        cli._configure_parser().parse_args(["--version"])

    assert exit_info.value.code == 0
    assert capsys.readouterr().out.strip() == cli.__version__


def test_history_returns_serialized_entries(monkeypatch, tmp_path: Path, capsys) -> None:
    data_file = tmp_path / "download_list.json"
    data_file.write_text(
        json.dumps(
            {
                "entries": [
                    {
                        "url": "url",
                        "title": "title",
                        "downloaded": True,
                        "mp3_path": "song.mp3",
                        "_private": "ignored",
                    }
                ]
            }
        ),
        encoding="utf-8",
    )
    monkeypatch.setattr(cli, "DATA_FILE", data_file)

    assert cli._history() is True
    payload = json.loads(capsys.readouterr().out)
    assert payload["count"] == 1
    assert "_private" not in payload["entries"][0]


def test_main_returns_failure_when_download_fails(monkeypatch, tmp_path: Path, capsys) -> None:
    monkeypatch.setattr(
        cli,
        "_download",
        lambda *_args: {"ok": False, "url": "url", "error": "failed"},
    )
    monkeypatch.setattr(
        cli.sys,
        "argv",
        ["cli.py", "download", "https://youtu.be/a", "-o", str(tmp_path)],
    )

    assert cli.main() == 1
    payload = json.loads(capsys.readouterr().out.strip().splitlines()[-1])
    assert payload["downloaded"] == 0
    assert payload["failed"] == 1
