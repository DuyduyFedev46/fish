"""Sinh giọng đọc tiếng Việt cho từng bước kịch bản video hướng dẫn.

- Ưu tiên ``edge-tts`` giọng ``vi-VN-HoaiMyNeural`` (tự nhiên, rõ dấu).
- Tự động rơi về giọng ``Linh`` của macOS (``say -v Linh``) nếu mạng gián đoạn.
- Lưu đệm theo mã băm SHA-256 của câu thoại nên chạy lại không tốn thời gian sinh lại.
- Chế độ ``--draft`` sinh tệp âm thanh im lặng đúng thời lượng ước tính để thử luồng nhanh.
"""

from __future__ import annotations

import hashlib
import math
import re
import shutil
import subprocess
import wave
from dataclasses import dataclass
from pathlib import Path

from . import FFMPEG_BIN, PACKAGE_DIR

PRIMARY_VOICE = "vi-VN-HoaiMyNeural"
FALLBACK_MACOS_VOICE = "Linh"
SAMPLE_RATE = 44100
CACHE_DIR = PACKAGE_DIR / ".cache" / "tts"

# Chặn gửi nhầm số điện thoại thật lên dịch vụ đọc giọng bên ngoài (bất biến 9).
# Dải 0900000xxx là dải số giả quy ước của bộ seed/e2e Cá Về.
_PHONE_PATTERN = re.compile(r"(?:\+?84|0)\d{9,10}\b")
_FAKE_PHONE_PREFIX = re.compile(r"^(?:\+?84|0)900000\d{3}$")


@dataclass(frozen=True)
class VoiceClip:
    """Thông tin một đoạn âm thanh lời thoại đã chuẩn hoá WAV 44.1 kHz mono 16-bit."""

    text: str
    wav_path: Path
    duration_sec: float
    engine: str


def _assert_safe_narration(text: str) -> None:
    for match in _PHONE_PATTERN.finditer(text):
        candidate = match.group(0)
        if not _FAKE_PHONE_PREFIX.match(candidate):
            raise ValueError(
                f"Lời thoại chứa số điện thoại không thuộc dải giả 0900000xxx, chặn theo bất biến 9: {text!r}"
            )


def _wav_duration(wav_path: Path) -> float:
    with wave.open(str(wav_path), "rb") as handle:
        frames = handle.getnframes()
        rate = handle.getframerate()
        return frames / float(rate) if rate else 0.0


def _convert_to_standard_wav(source_path: Path, target_wav: Path) -> None:
    """Chuẩn hoá tệp âm thanh bất kỳ về WAV PCM 16-bit mono 44.1 kHz và cắt khoảng lặng thừa."""
    tmp_wav = target_wav.with_suffix(".tmp.wav")
    audio_filter = (
        "silenceremove=start_periods=1:start_duration=0.05:start_threshold=-45dB,"
        "areverse,silenceremove=start_periods=1:start_duration=0.08:start_threshold=-45dB,areverse"
    )
    result = subprocess.run(
        [
            FFMPEG_BIN,
            "-v",
            "error",
            "-y",
            "-i",
            str(source_path),
            "-af",
            audio_filter,
            "-ac",
            "1",
            "-ar",
            str(SAMPLE_RATE),
            "-sample_fmt",
            "s16",
            str(tmp_wav),
        ],
        capture_output=True,
        text=True,
    )
    if result.returncode != 0 or not tmp_wav.exists() or _wav_duration(tmp_wav) < 0.15:
        # Nếu bộ lọc cắt khoảng lặng làm rỗng câu quá ngắn, chuyển trực tiếp không lọc.
        subprocess.run(
            [
                FFMPEG_BIN,
                "-v",
                "error",
                "-y",
                "-i",
                str(source_path),
                "-ac",
                "1",
                "-ar",
                str(SAMPLE_RATE),
                "-sample_fmt",
                "s16",
                str(tmp_wav),
            ],
            check=True,
            capture_output=True,
            text=True,
        )
    tmp_wav.replace(target_wav)


def _write_silent_wav(target_wav: Path, duration_sec: float) -> None:
    frame_count = max(1, int(round(duration_sec * SAMPLE_RATE)))
    tmp_wav = target_wav.with_suffix(".tmp.wav")
    with wave.open(str(tmp_wav), "wb") as handle:
        handle.setnchannels(1)
        handle.setsampwidth(2)
        handle.setframerate(SAMPLE_RATE)
        handle.writeframes(b"\x00\x00" * frame_count)
    tmp_wav.replace(target_wav)


def _estimate_draft_duration(text: str) -> float:
    words = [w for w in re.split(r"\s+", text.strip()) if w]
    return round(max(1.2, len(words) / 3.3 + 0.3), 3)


def synthesize_text(text: str, *, draft: bool = False) -> VoiceClip:
    """Sinh (hoặc lấy từ bộ nhớ đệm) tệp WAV cho một câu thuyết minh."""
    cleaned = re.sub(r"\s+", " ", text).strip()
    if not cleaned:
        raise ValueError("Câu thuyết minh không được rỗng.")
    _assert_safe_narration(cleaned)

    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    mode_tag = "draft" if draft else PRIMARY_VOICE
    digest = hashlib.sha256(f"{mode_tag}|{cleaned}".encode("utf-8")).hexdigest()[:20]
    wav_path = CACHE_DIR / f"{mode_tag.replace('-', '_')}_{digest}.wav"

    if wav_path.exists() and wav_path.stat().st_size > 100:
        return VoiceClip(
            text=cleaned,
            wav_path=wav_path,
            duration_sec=_wav_duration(wav_path),
            engine="cache-draft" if draft else "cache",
        )

    if draft:
        duration = _estimate_draft_duration(cleaned)
        _write_silent_wav(wav_path, duration)
        return VoiceClip(text=cleaned, wav_path=wav_path, duration_sec=duration, engine="draft")

    raw_mp3 = CACHE_DIR / f"raw_{digest}.mp3"
    try:
        import edge_tts

        communicator = edge_tts.Communicate(cleaned, voice=PRIMARY_VOICE)
        communicator.save_sync(str(raw_mp3))
        _convert_to_standard_wav(raw_mp3, wav_path)
        engine_used = "edge-tts"
    except Exception as edge_err:
        say_bin = shutil.which("say")
        if not say_bin:
            raise RuntimeError(f"edge-tts lỗi ({edge_err}) và máy không có lệnh `say`.") from edge_err
        raw_aiff = CACHE_DIR / f"raw_{digest}.aiff"
        try:
            subprocess.run(
                [say_bin, "-v", FALLBACK_MACOS_VOICE, "-o", str(raw_aiff), cleaned],
                check=True,
                capture_output=True,
                text=True,
            )
            _convert_to_standard_wav(raw_aiff, wav_path)
            engine_used = "macos-say"
        finally:
            raw_aiff.unlink(missing_ok=True)
    finally:
        raw_mp3.unlink(missing_ok=True)

    duration = _wav_duration(wav_path)
    if not math.isfinite(duration) or duration <= 0.05:
        raise RuntimeError(f"Tệp âm thanh sinh ra không hợp lệ cho câu: {cleaned!r}")
    return VoiceClip(text=cleaned, wav_path=wav_path, duration_sec=duration, engine=engine_used)


def prewarm_narrations(texts: list[str], *, draft: bool = False) -> list[VoiceClip]:
    """Sinh trước toàn bộ câu thoại để trong lúc quay trình duyệt không phải chờ mạng."""
    clips: list[VoiceClip] = []
    seen: set[str] = set()
    for text in texts:
        cleaned = re.sub(r"\s+", " ", text).strip()
        if not cleaned or cleaned in seen:
            continue
        seen.add(cleaned)
        clips.append(synthesize_text(cleaned, draft=draft))
    return clips
