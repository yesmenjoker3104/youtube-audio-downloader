from __future__ import annotations

import subprocess
from pathlib import Path

import pytest
from utils import musescore_exporter


def test_find_musescore_uses_path(monkeypatch) -> None:
    monkeypatch.setattr(
        musescore_exporter.shutil if hasattr(musescore_exporter, "shutil") else __import__("shutil"),
        "which",
        lambda name: "musescore.exe" if name == "mscore4" else None,
    )

    assert musescore_exporter.find_musescore() == "musescore.exe"


def test_run_musescore_requires_executable(monkeypatch) -> None:
    monkeypatch.setattr(musescore_exporter, "find_musescore", lambda: None)

    with pytest.raises(musescore_exporter.MuseScoreNotFoundError):
        musescore_exporter._run_musescore("score.xml", "score.pdf")


def test_run_musescore_reports_nonzero_exit(monkeypatch) -> None:
    monkeypatch.setattr(musescore_exporter, "find_musescore", lambda: "musescore.exe")
    monkeypatch.setattr(
        musescore_exporter.subprocess,
        "run",
        lambda *args, **kwargs: subprocess.CompletedProcess(
            args, 1, stdout="out", stderr="bad score"
        ),
    )

    with pytest.raises(RuntimeError, match="bad score"):
        musescore_exporter._run_musescore("score.xml", "score.pdf")


def test_xml_to_pdf_removes_temporary_xml(monkeypatch, tmp_path: Path) -> None:
    temporary_paths: list[Path] = []
    output = tmp_path / "score.pdf"

    def fake_run(input_path, output_path) -> None:
        temporary_paths.append(Path(input_path))
        Path(output_path).write_bytes(b"pdf")

    monkeypatch.setattr(musescore_exporter, "_run_musescore", fake_run)

    assert musescore_exporter.xml_to_pdf("<score/>", str(output)) == str(output)
    assert output.read_bytes() == b"pdf"
    assert temporary_paths and not temporary_paths[0].exists()
