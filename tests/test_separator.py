from __future__ import annotations

from pathlib import Path

from utils.separator import AudioSeparator


def test_collects_only_existing_stems(tmp_path: Path) -> None:
    track = tmp_path / "htdemucs" / "song"
    track.mkdir(parents=True)
    (track / "vocals.wav").write_bytes(b"vocals")
    (track / "drums.wav").write_bytes(b"drums")
    separator = AudioSeparator(model="htdemucs", device="cpu")

    result = separator._collect_output_paths(
        str(tmp_path / "song.wav"),
        str(tmp_path),
    )

    assert result == {
        "vocals": str(track / "vocals.wav"),
        "drums": str(track / "drums.wav"),
    }


def test_collect_output_rejects_missing_directory(tmp_path: Path) -> None:
    separator = AudioSeparator(device="cpu")

    try:
        separator._collect_output_paths("song.wav", str(tmp_path))
    except RuntimeError as error:
        assert "分離結果のディレクトリ" in str(error)
    else:
        raise AssertionError("RuntimeError was not raised")


def test_existing_wav_is_not_reconverted(tmp_path: Path) -> None:
    audio = tmp_path / "song.wav"
    audio.write_bytes(b"wav")
    separator = AudioSeparator(device="cpu")

    assert separator._ensure_wav(str(audio), str(tmp_path)) == str(audio.resolve())


def test_device_override_is_preserved() -> None:
    separator = AudioSeparator(device="cuda")

    assert separator.device == "cuda"
