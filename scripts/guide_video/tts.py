"""Sinh giọng đọc tiếng Việt cho từng bước kịch bản video hướng dẫn.

- Mặc định dùng ``gTTS`` (Google Dịch ``lang="vi"``), tăng tốc bằng FFmpeg ``atempo=1.15``.
- Khi ``gTTS`` lỗi mạng: thử lại 3 lần trước khi chuyển sang dự phòng ``edge-tts``
  (``vi-VN-HoaiMyNeural``), rồi ``say -v Linh`` của macOS.
- Lưu đệm WAV PCM 16-bit mono 44.1 kHz theo mã băm SHA-256 gồm ``(bộ đọc, tốc độ, câu thoại)``
  để không dùng nhầm tệp âm thanh của bộ đọc hay tốc độ cũ.
- Chế độ ``--draft`` sinh tệp âm thanh im lặng đúng thời lượng ước tính để thử luồng nhanh.
"""

from __future__ import annotations

import argparse
import array
import hashlib
import math
import os
import re
import shutil
import subprocess
import sys
import time
import wave
from dataclasses import dataclass
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from guide_video import FFMPEG_BIN, PACKAGE_DIR
else:
    from . import FFMPEG_BIN, PACKAGE_DIR

VOICE_ENGINES: tuple[str, ...] = ("google", "edge", "say")
DEFAULT_VOICE_ENGINE = "google"
DEFAULT_VOICE_SPEED = 1.15
MIN_VOICE_SPEED = 0.5
MAX_VOICE_SPEED = 3.0

GOOGLE_LANG = "vi"
GOOGLE_TIMEOUT_SEC = 15.0
GOOGLE_MAX_RETRIES = 3
GOOGLE_RETRY_DELAY_SEC = 0.6

EDGE_VOICE = "vi-VN-HoaiMyNeural"
PRIMARY_VOICE = EDGE_VOICE  # Giữ hằng tương thích nếu có mã cũ tham chiếu tên giọng Edge.
FALLBACK_MACOS_VOICE = "Linh"
SAMPLE_RATE = 44100
CACHE_DIR = PACKAGE_DIR / ".cache" / "tts"

ENGINE_CACHE_IDS: dict[str, str] = {
    "google": f"google-gtts-{GOOGLE_LANG}",
    "edge": f"edge-{EDGE_VOICE}",
    "say": f"say-{FALLBACK_MACOS_VOICE}",
    "draft": "draft",
}

_active_voice_engine: str = DEFAULT_VOICE_ENGINE
_active_voice_speed: float = DEFAULT_VOICE_SPEED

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


def _normalize_engine(engine: str | None) -> str:
    candidate = (_active_voice_engine if engine is None else engine).strip().lower()
    if candidate not in VOICE_ENGINES:
        valid = ", ".join(VOICE_ENGINES)
        raise ValueError(f"Bộ đọc không hợp lệ: {engine!r}. Chọn một trong: {valid}.")
    return candidate


def _normalize_speed(speed: float | None) -> float:
    raw = _active_voice_speed if speed is None else float(speed)
    if not math.isfinite(raw) or raw < MIN_VOICE_SPEED or raw > MAX_VOICE_SPEED:
        raise ValueError(
            f"Tốc độ đọc phải nằm trong khoảng [{MIN_VOICE_SPEED}, {MAX_VOICE_SPEED}], nhận: {speed!r}."
        )
    return round(raw, 3)


def configure_voice(
    *,
    engine: str = DEFAULT_VOICE_ENGINE,
    speed: float = DEFAULT_VOICE_SPEED,
) -> tuple[str, float]:
    """Thiết lập bộ đọc và tốc độ mặc định cho toàn tiến trình ``render.py``."""
    global _active_voice_engine, _active_voice_speed
    _active_voice_engine = _normalize_engine(engine)
    _active_voice_speed = _normalize_speed(speed)
    return _active_voice_engine, _active_voice_speed


def get_voice_config() -> tuple[str, float]:
    """Trả cấu hình ``(engine, speed)`` hiện hành của mô-đun."""
    return _active_voice_engine, _active_voice_speed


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


def _build_atempo_filter(speed: float) -> str:
    """Sinh chuỗi bộ lọc ``atempo`` cho FFmpeg (mỗi mắt xích trong khoảng [0.5, 2.0])."""
    if abs(speed - 1.0) < 1e-3:
        return ""
    remaining = round(speed, 4)
    stages: list[str] = []
    while remaining > 2.0:
        stages.append("atempo=2.0")
        remaining = round(remaining / 2.0, 4)
    while remaining < 0.5:
        stages.append("atempo=0.5")
        remaining = round(remaining / 0.5, 4)
    stages.append(f"atempo={remaining:g}")
    return ",".join(stages)


def _convert_to_standard_wav(
    source_path: Path,
    target_wav: Path,
    *,
    speed: float = DEFAULT_VOICE_SPEED,
) -> None:
    """Chuẩn hoá âm thanh về WAV PCM 16-bit mono 44.1 kHz, chỉnh tốc độ ``atempo`` và cắt khoảng lặng thừa."""
    tmp_wav = target_wav.with_suffix(".tmp.wav")
    tempo_filter = _build_atempo_filter(speed)
    trim_filter = (
        "silenceremove=start_periods=1:start_duration=0.05:start_threshold=-45dB,"
        "areverse,silenceremove=start_periods=1:start_duration=0.08:start_threshold=-45dB,areverse"
    )
    full_filter = f"{tempo_filter},{trim_filter}" if tempo_filter else trim_filter
    result = subprocess.run(
        [
            FFMPEG_BIN,
            "-v",
            "error",
            "-y",
            "-i",
            str(source_path),
            "-af",
            full_filter,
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
        # Nếu bộ lọc cắt khoảng lặng làm rỗng câu quá ngắn, chuyển trực tiếp vẫn giữ atempo và chuẩn PCM.
        fallback_cmd = [
            FFMPEG_BIN,
            "-v",
            "error",
            "-y",
            "-i",
            str(source_path),
        ]
        if tempo_filter:
            fallback_cmd.extend(["-af", tempo_filter])
        fallback_cmd.extend(
            [
                "-ac",
                "1",
                "-ar",
                str(SAMPLE_RATE),
                "-sample_fmt",
                "s16",
                str(tmp_wav),
            ]
        )
        subprocess.run(
            fallback_cmd,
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


def _estimate_draft_duration(text: str, *, speed: float = DEFAULT_VOICE_SPEED) -> float:
    words = [w for w in re.split(r"\s+", text.strip()) if w]
    base_sec = max(1.2, len(words) / 3.3 + 0.3)
    scaled_sec = base_sec * (DEFAULT_VOICE_SPEED / max(0.5, speed))
    return round(max(0.8, scaled_sec), 3)


def _cache_wav_path(engine_name: str, speed: float, cleaned_text: str) -> tuple[Path, str]:
    """Tạo đường dẫn cache WAV và mã băm phụ thuộc cả tên bộ đọc, tốc độ đọc và câu thoại."""
    engine_id = ENGINE_CACHE_IDS[engine_name]
    speed_key = f"{speed:.3f}"
    raw_key = f"v2|{engine_id}|speed={speed_key}|{cleaned_text}"
    digest = hashlib.sha256(raw_key.encode("utf-8")).hexdigest()[:20]
    speed_slug = f"{speed:.2f}".replace(".", "_")
    wav_path = CACHE_DIR / f"{engine_name}_s{speed_slug}_{digest}.wav"
    return wav_path, digest


def _fallback_chain_for(primary_engine: str) -> tuple[str, ...]:
    if primary_engine == "google":
        return ("google", "edge", "say")
    if primary_engine == "edge":
        return ("edge", "say")
    return ("say",)


def _synthesize_with_google(cleaned: str, target_wav: Path, digest: str, speed: float) -> None:
    """Gọi ``gTTS(text, lang='vi')`` với tối đa 3 lần thử lại khi gặp lỗi mạng."""
    from gtts import gTTS

    raw_mp3 = CACHE_DIR / f"raw_google_{digest}.mp3"
    last_err: Exception | None = None
    for retry_idx in range(GOOGLE_MAX_RETRIES + 1):
        try:
            raw_mp3.unlink(missing_ok=True)
            tts_client = gTTS(text=cleaned, lang=GOOGLE_LANG, timeout=GOOGLE_TIMEOUT_SEC)
            tts_client.save(str(raw_mp3))
            if not raw_mp3.exists() or raw_mp3.stat().st_size == 0:
                raise RuntimeError("gTTS trả về tệp MP3 rỗng.")
            _convert_to_standard_wav(raw_mp3, target_wav, speed=speed)
            return
        except Exception as err:
            last_err = err
            if retry_idx < GOOGLE_MAX_RETRIES:
                print(
                    f"[tts] gTTS lỗi ({err}), thử lại lần {retry_idx + 1}/{GOOGLE_MAX_RETRIES}...",
                    flush=True,
                )
                time.sleep(GOOGLE_RETRY_DELAY_SEC * (retry_idx + 1))
        finally:
            raw_mp3.unlink(missing_ok=True)

    assert last_err is not None
    raise last_err


def _synthesize_with_edge(cleaned: str, target_wav: Path, digest: str, speed: float) -> None:
    import edge_tts

    raw_mp3 = CACHE_DIR / f"raw_edge_{digest}.mp3"
    try:
        communicator = edge_tts.Communicate(cleaned, voice=EDGE_VOICE)
        communicator.save_sync(str(raw_mp3))
        if not raw_mp3.exists() or raw_mp3.stat().st_size == 0:
            raise RuntimeError("edge-tts trả về tệp MP3 rỗng.")
        _convert_to_standard_wav(raw_mp3, target_wav, speed=speed)
    finally:
        raw_mp3.unlink(missing_ok=True)


def _synthesize_with_say(cleaned: str, target_wav: Path, digest: str, speed: float) -> None:
    say_bin = shutil.which("say")
    if not say_bin:
        raise RuntimeError("Máy không có lệnh `say` của macOS.")
    raw_aiff = CACHE_DIR / f"raw_say_{digest}.aiff"
    try:
        subprocess.run(
            [say_bin, "-v", FALLBACK_MACOS_VOICE, "-o", str(raw_aiff), cleaned],
            check=True,
            capture_output=True,
            text=True,
        )
        _convert_to_standard_wav(raw_aiff, target_wav, speed=speed)
    finally:
        raw_aiff.unlink(missing_ok=True)


def synthesize_text(
    text: str,
    *,
    draft: bool = False,
    engine: str | None = None,
    speed: float | None = None,
) -> VoiceClip:
    """Sinh (hoặc lấy từ bộ nhớ đệm) tệp WAV cho một câu thuyết minh.

    Chỉ gửi nguyên câu thoại kịch bản (đã qua bộ lọc chặn SĐT thật) lên dịch vụ TTS.
    """
    cleaned = re.sub(r"\s+", " ", text).strip()
    if not cleaned:
        raise ValueError("Câu thuyết minh không được rỗng.")
    _assert_safe_narration(cleaned)

    resolved_engine = _normalize_engine(engine)
    resolved_speed = _normalize_speed(speed)
    CACHE_DIR.mkdir(parents=True, exist_ok=True)

    if draft:
        wav_path, _digest = _cache_wav_path("draft", resolved_speed, cleaned)
        if wav_path.exists() and wav_path.stat().st_size > 100:
            return VoiceClip(
                text=cleaned,
                wav_path=wav_path,
                duration_sec=_wav_duration(wav_path),
                engine="cache-draft",
            )
        duration = _estimate_draft_duration(cleaned, speed=resolved_speed)
        _write_silent_wav(wav_path, duration)
        return VoiceClip(text=cleaned, wav_path=wav_path, duration_sec=duration, engine="draft")

    errors: list[str] = []
    chain = _fallback_chain_for(resolved_engine)
    for idx, candidate in enumerate(chain):
        wav_path, digest = _cache_wav_path(candidate, resolved_speed, cleaned)
        if wav_path.exists() and wav_path.stat().st_size > 100:
            cached_dur = _wav_duration(wav_path)
            if math.isfinite(cached_dur) and cached_dur > 0.05:
                return VoiceClip(
                    text=cleaned,
                    wav_path=wav_path,
                    duration_sec=cached_dur,
                    engine=f"cache-{candidate}",
                )

        try:
            if candidate == "google":
                _synthesize_with_google(cleaned, wav_path, digest, resolved_speed)
            elif candidate == "edge":
                _synthesize_with_edge(cleaned, wav_path, digest, resolved_speed)
            else:
                _synthesize_with_say(cleaned, wav_path, digest, resolved_speed)
        except Exception as err:
            errors.append(f"{candidate}: {err}")
            if idx + 1 < len(chain):
                next_engine = chain[idx + 1]
                print(
                    f"[tts] Bộ đọc {candidate} không khả dụng ({err}); chuyển sang dự phòng {next_engine}...",
                    flush=True,
                )
            continue

        duration = _wav_duration(wav_path)
        if not math.isfinite(duration) or duration <= 0.05:
            wav_path.unlink(missing_ok=True)
            errors.append(f"{candidate}: tệp âm thanh sinh ra quá ngắn ({duration:.3f}s)")
            continue
        return VoiceClip(text=cleaned, wav_path=wav_path, duration_sec=duration, engine=candidate)

    joined_errors = "; ".join(errors) if errors else "không rõ nguyên nhân"
    raise RuntimeError(f"Không sinh được giọng đọc ({joined_errors}) cho câu: {cleaned!r}")


def prewarm_narrations(
    texts: list[str],
    *,
    draft: bool = False,
    engine: str | None = None,
    speed: float | None = None,
) -> list[VoiceClip]:
    """Sinh trước toàn bộ câu thoại để trong lúc quay trình duyệt không phải chờ mạng."""
    resolved_engine = _normalize_engine(engine)
    resolved_speed = _normalize_speed(speed)
    if texts:
        mode_desc = "draft" if draft else f"{resolved_engine}, tốc độ {resolved_speed:g}x"
        print(f"[tts] Bộ đọc đang dùng: {mode_desc}", flush=True)

    clips: list[VoiceClip] = []
    seen: set[str] = set()
    for text in texts:
        cleaned = re.sub(r"\s+", " ", text).strip()
        if not cleaned or cleaned in seen:
            continue
        seen.add(cleaned)
        clips.append(
            synthesize_text(
                cleaned,
                draft=draft,
                engine=resolved_engine,
                speed=resolved_speed,
            )
        )
    return clips


def concat_clips_to_wav(clips: list[VoiceClip], target_wav: Path, *, gap_sec: float = 0.25) -> float:
    """Nối các đoạn WAV 44.1 kHz mono 16-bit thành một tệp WAV duy nhất để nghe thử nhanh."""
    gap_samples = max(0, int(round(gap_sec * SAMPLE_RATE)))
    combined = array.array("h")
    for idx, clip in enumerate(clips):
        with wave.open(str(clip.wav_path), "rb") as handle:
            chunk = array.array("h")
            chunk.frombytes(handle.readframes(handle.getnframes()))
            combined.extend(chunk)
        if idx + 1 < len(clips) and gap_samples > 0:
            combined.extend([0] * gap_samples)

    target_wav.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(target_wav), "wb") as out_wave:
        out_wave.setnchannels(1)
        out_wave.setsampwidth(2)
        out_wave.setframerate(SAMPLE_RATE)
        out_wave.writeframes(combined.tobytes())
    return len(combined) / float(SAMPLE_RATE) if SAMPLE_RATE else 0.0


def main() -> None:
    tool_venv_dir = PACKAGE_DIR / ".venv"
    tool_python = tool_venv_dir / "bin" / "python"
    if tool_python.exists() and Path(sys.prefix).resolve() != tool_venv_dir.resolve():
        os.execv(str(tool_python), [str(tool_python), str(Path(__file__).resolve()), *sys.argv[1:]])

    from guide_video.dsl import collect_static_narrations, load_session

    parser = argparse.ArgumentParser(description="Sinh thử giọng đọc WAV cho kịch bản video hướng dẫn Cá Về.")
    parser.add_argument("--session", help="Mã hoặc tên tệp kịch bản (vd: s1_browse hoặc S1)")
    parser.add_argument("--text", action="append", dest="texts", help="Câu thoại lẻ cần đọc thử")
    parser.add_argument("--voice-engine", choices=VOICE_ENGINES, default=DEFAULT_VOICE_ENGINE)
    parser.add_argument("--voice-speed", type=float, default=DEFAULT_VOICE_SPEED)
    parser.add_argument("--draft", action="store_true")
    parser.add_argument("--out-wav", type=Path, help="Đường dẫn tệp WAV gộp đầu ra để kiểm bằng ffprobe")
    args = parser.parse_args()

    if not args.session and not args.texts:
        parser.error("Cần truyền --session <tên> hoặc --text <câu thoại>.")

    configure_voice(engine=args.voice_engine, speed=args.voice_speed)
    narrations: list[str] = []
    if args.session:
        loaded = load_session(args.session)
        narrations.extend(collect_static_narrations(loaded.steps_fn))
    if args.texts:
        narrations.extend(args.texts)

    clips = prewarm_narrations(
        narrations,
        draft=args.draft,
        engine=args.voice_engine,
        speed=args.voice_speed,
    )
    total_clip_sec = sum(c.duration_sec for c in clips)
    print(f"[tts] Đã chuẩn bị {len(clips)} câu thoại, tổng thời lượng thoại: {total_clip_sec:.2f}s", flush=True)
    if args.out_wav:
        out_path = args.out_wav.expanduser().resolve()
        merged_sec = concat_clips_to_wav(clips, out_path)
        print(f"[tts] Đã gộp WAV: {out_path} ({merged_sec:.2f}s)", flush=True)


if __name__ == "__main__":
    main()
