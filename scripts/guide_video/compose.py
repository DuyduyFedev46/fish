"""Dựng video hoàn chỉnh bằng Pillow + FFmpeg: ghép giọng, zoom mượt, phụ đề cháy chữ, thẻ đầu/cuối."""

from __future__ import annotations

import array
import datetime as dt
import json
import subprocess
import wave
from dataclasses import asdict
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFont

from . import FFMPEG_BIN, REPO_ROOT
from .dsl import LoadedSession, Session
from .recorder import RecordedStep, RecordingResult, probe_media_duration
from .tts import SAMPLE_RATE

TITLE_CARD_SEC = 2.6
END_CARD_SEC = 2.4
ZOOM_EASE_SEC = 0.4
FPS = 30

BRAND_DIR = REPO_ROOT / "frontend" / "public" / "brand"
LOGO_FULL_PATH = BRAND_DIR / "logo-full.png"
LOGO_MARK_PATH = BRAND_DIR / "logo-mark.png"
LOGO_WORDMARK_WHITE_PATH = BRAND_DIR / "logo-wordmark-white.png"

FONT_BOLD_CANDIDATES = (
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
    "/System/Library/Fonts/Supplemental/Arial Unicode.ttf",
    "/System/Library/Fonts/SFNS.ttf",
)
FONT_REGULAR_CANDIDATES = (
    "/System/Library/Fonts/Supplemental/Arial.ttf",
    "/System/Library/Fonts/Supplemental/Arial Unicode.ttf",
    "/System/Library/Fonts/SFNS.ttf",
)


def _load_font(size: int, *, bold: bool = False) -> ImageFont.FreeTypeFont:
    candidates = FONT_BOLD_CANDIDATES if bold else FONT_REGULAR_CANDIDATES
    for font_path in candidates:
        if Path(font_path).exists():
            return ImageFont.truetype(font_path, size)
    raise FileNotFoundError("Không tìm thấy phông chữ hỗ trợ tiếng Việt trên hệ thống.")


def _wrap_text(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.FreeTypeFont, max_width: int) -> list[str]:
    words = text.strip().split()
    if not words:
        return []
    lines: list[str] = []
    current = words[0]
    for word in words[1:]:
        candidate = f"{current} {word}"
        bbox = draw.textbbox((0, 0), candidate, font=font)
        if (bbox[2] - bbox[0]) <= max_width:
            current = candidate
        else:
            lines.append(current)
            current = word
    lines.append(current)
    return lines


def _draw_ocean_gradient(width: int, height: int) -> Image.Image:
    """Vẽ nền xanh biển đậm thương hiệu Cá Về cho thẻ mở đầu và thẻ kết."""
    strip = Image.new("RGB", (1, height))
    top_rgb = (8, 22, 40)
    bottom_rgb = (16, 48, 82)
    for y in range(height):
        ratio = y / max(1, height - 1)
        r = int(top_rgb[0] + (bottom_rgb[0] - top_rgb[0]) * ratio)
        g = int(top_rgb[1] + (bottom_rgb[1] - top_rgb[1]) * ratio)
        b = int(top_rgb[2] + (bottom_rgb[2] - top_rgb[2]) * ratio)
        strip.putpixel((0, y), (r, g, b))
    canvas = strip.resize((width, height), Image.Resampling.BILINEAR).convert("RGBA")

    # Vòng sáng nhẹ trang trí phía trên
    glow = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    gdraw = ImageDraw.Draw(glow)
    radius = int(min(width, height) * 0.52)
    cx = width // 2
    cy = int(height * 0.28)
    gdraw.ellipse((cx - radius, cy - radius, cx + radius, cy + radius), fill=(14, 165, 233, 26))
    return Image.alpha_composite(canvas, glow)


def _paste_centered_image(base: Image.Image, overlay_path: Path, *, center_y: int, max_w: int, max_h: int) -> int:
    """Dán ảnh PNG có kênh alpha căn giữa theo trục ngang, trả toạ độ đáy sau khi dán."""
    if not overlay_path.exists():
        return center_y
    mark = Image.open(overlay_path).convert("RGBA")
    scale = min(max_w / mark.width, max_h / mark.height)
    new_w = max(1, int(round(mark.width * scale)))
    new_h = max(1, int(round(mark.height * scale)))
    resized = mark.resize((new_w, new_h), Image.Resampling.LANCZOS)
    x = (base.width - new_w) // 2
    y = center_y - new_h // 2
    base.alpha_composite(resized, (x, y))
    return y + new_h


def render_title_card(session: Session, target_png: Path) -> None:
    """Sinh ảnh thẻ mở đầu: logo Cá Về, mã & tên phần, đối tượng xem, và nhãn 'Nội bộ' nếu internal=True."""
    out_w, out_h = session.output_size
    is_portrait = out_h > out_w
    card = _draw_ocean_gradient(out_w, out_h)
    draw = ImageDraw.Draw(card)

    # Cụm logo thương hiệu phía trên
    mark_bottom = _paste_centered_image(
        card,
        LOGO_MARK_PATH,
        center_y=int(out_h * (0.23 if is_portrait else 0.22)),
        max_w=170 if is_portrait else 150,
        max_h=170 if is_portrait else 150,
    )
    word_bottom = _paste_centered_image(
        card,
        LOGO_WORDMARK_WHITE_PATH,
        center_y=mark_bottom + (48 if is_portrait else 42),
        max_w=260 if is_portrait else 240,
        max_h=95 if is_portrait else 85,
    )

    cursor_y = word_bottom + (58 if is_portrait else 42)

    # Nhãn Nội bộ bắt buộc cho mọi video ERP
    if session.internal:
        badge_font = _load_font(30 if is_portrait else 28, bold=True)
        badge_text = "NỘI BỘ — TÀI LIỆU VẬN HÀNH"
        tb = draw.textbbox((0, 0), badge_text, font=badge_font)
        bw = (tb[2] - tb[0]) + 56
        bh = (tb[3] - tb[1]) + 28
        bx = (out_w - bw) // 2
        draw.rounded_rectangle(
            (bx, cursor_y, bx + bw, cursor_y + bh),
            radius=bh // 2,
            fill=(245, 158, 11, 235),
        )
        draw.text(
            (bx + 28, cursor_y + 13 - tb[1]),
            badge_text,
            font=badge_font,
            fill=(15, 23, 42, 255),
        )
        cursor_y += bh + (34 if is_portrait else 26)

    # Nhãn mã phần (ví dụ: HƯỚNG DẪN SỬ DỤNG · PHẦN S1)
    code_font = _load_font(30 if is_portrait else 28, bold=True)
    surface_label = "ERP VẬN HÀNH" if session.app == "erp" else "SHOP CÁ VỀ"
    code_text = f"HƯỚNG DẪN {surface_label} · PHẦN {session.code.upper()}"
    cb = draw.textbbox((0, 0), code_text, font=code_font)
    cw = (cb[2] - cb[0]) + 48
    ch = (cb[3] - cb[1]) + 24
    cx = (out_w - cw) // 2
    draw.rounded_rectangle(
        (cx, cursor_y, cx + cw, cursor_y + ch),
        radius=ch // 2,
        fill=(14, 165, 233, 46),
        outline=(56, 189, 248, 150),
        width=2,
    )
    draw.text((cx + 24, cursor_y + 11 - cb[1]), code_text, font=code_font, fill=(125, 211, 252, 255))
    cursor_y += ch + (44 if is_portrait else 34)

    # Tên phần lớn ở trung tâm
    title_font = _load_font(64 if is_portrait else 62, bold=True)
    title_lines = _wrap_text(draw, session.title, title_font, int(out_w * 0.82))
    line_step = 82 if is_portrait else 78
    for line in title_lines:
        lb = draw.textbbox((0, 0), line, font=title_font)
        lx = (out_w - (lb[2] - lb[0])) // 2
        draw.text((lx, cursor_y - lb[1]), line, font=title_font, fill=(255, 255, 255, 255))
        cursor_y += line_step

    cursor_y += 26

    # Dòng đối tượng người xem
    aud_font = _load_font(34 if is_portrait else 32, bold=False)
    aud_text = f"Dành cho: {session.audience}"
    ab = draw.textbbox((0, 0), aud_text, font=aud_font)
    ax = (out_w - (ab[2] - ab[0])) // 2
    draw.text((ax, cursor_y - ab[1]), aud_text, font=aud_font, fill=(203, 213, 225, 255))

    card.convert("RGB").save(target_png, format="PNG")


def render_end_card(session: Session, target_png: Path) -> None:
    """Sinh ảnh thẻ kết thúc có logo đầy đủ Cá Về từ ``frontend/public/brand/logo-full.png``."""
    out_w, out_h = session.output_size
    is_portrait = out_h > out_w
    card = _draw_ocean_gradient(out_w, out_h)
    draw = ImageDraw.Draw(card)

    # Khung nền sáng bo góc để đặt logo đầy đủ Cá Về nổi bật
    box_size = 300 if is_portrait else 250
    bx = (out_w - box_size) // 2
    by = int(out_h * (0.28 if is_portrait else 0.20))
    draw.rounded_rectangle(
        (bx, by, bx + box_size, by + box_size),
        radius=48,
        fill=(255, 255, 255, 248),
    )
    _paste_centered_image(
        card,
        LOGO_FULL_PATH if LOGO_FULL_PATH.exists() else LOGO_MARK_PATH,
        center_y=by + box_size // 2,
        max_w=int(box_size * 0.80),
        max_h=int(box_size * 0.80),
    )

    cursor_y = by + box_size + (58 if is_portrait else 44)
    done_font = _load_font(46 if is_portrait else 44, bold=True)
    done_lines = _wrap_text(
        draw,
        f"Hoàn thành phần {session.code.upper()}: {session.title}",
        done_font,
        int(out_w * 0.82),
    )
    for line in done_lines:
        lb = draw.textbbox((0, 0), line, font=done_font)
        lx = (out_w - (lb[2] - lb[0])) // 2
        draw.text((lx, cursor_y - lb[1]), line, font=done_font, fill=(255, 255, 255, 255))
        cursor_y += 62 if is_portrait else 58

    cursor_y += 18
    sub_font = _load_font(32 if is_portrait else 30, bold=False)
    tagline = (
        "Tài liệu hướng dẫn nội bộ Cá Về — Không chia sẻ ra ngoài"
        if session.internal
        else "Cá Về — Hải sản cấp đông theo lô, từ cảng về bếp nhà bạn"
    )
    tag_lines = _wrap_text(draw, tagline, sub_font, int(out_w * 0.80))
    for line in tag_lines:
        tb = draw.textbbox((0, 0), line, font=sub_font)
        tx = (out_w - (tb[2] - tb[0])) // 2
        draw.text((tx, cursor_y - tb[1]), line, font=sub_font, fill=(148, 163, 184, 255))
        cursor_y += 46

    card.convert("RGB").save(target_png, format="PNG")


def _render_subtitle_strip(
    text: str,
    *,
    out_w: int,
    strip_h: int,
    is_portrait: bool,
    target_png: Path,
) -> None:
    """Vẽ một dải phụ đề RGBA trong suốt đặt ở chân video."""
    img = Image.new("RGBA", (out_w, strip_h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    font = _load_font(35 if is_portrait else 33, bold=True)
    max_text_w = int(out_w * (0.86 if is_portrait else 0.78))
    lines = _wrap_text(draw, text, font, max_text_w)[:3]
    if not lines:
        img.save(target_png, format="PNG")
        return

    line_heights: list[int] = []
    line_widths: list[int] = []
    bboxes: list[tuple[int, int, int, int]] = []
    for line in lines:
        bb = draw.textbbox((0, 0), line, font=font)
        bboxes.append(bb)
        line_widths.append(bb[2] - bb[0])
        line_heights.append(bb[3] - bb[1])

    line_gap = 12
    total_text_h = sum(line_heights) + line_gap * (len(lines) - 1)
    pad_x = 34
    pad_y = 20
    box_w = min(out_w - 48, max(line_widths) + pad_x * 2)
    box_h = total_text_h + pad_y * 2
    box_x = (out_w - box_w) // 2
    box_y = max(6, strip_h - box_h - (22 if is_portrait else 18))

    draw.rounded_rectangle(
        (box_x, box_y, box_x + box_w, box_y + box_h),
        radius=22,
        fill=(8, 19, 35, 232),
        outline=(56, 189, 248, 120),
        width=2,
    )

    cur_y = box_y + pad_y
    for line, bb, lw, lh in zip(lines, bboxes, line_widths, line_heights):
        lx = (out_w - lw) // 2
        draw.text((lx, cur_y - bb[1]), line, font=font, fill=(255, 255, 255, 255))
        cur_y += lh + line_gap

    img.save(target_png, format="PNG")


def _build_subtitle_concat(
    steps: list[RecordedStep],
    *,
    main_duration_sec: float,
    out_w: int,
    is_portrait: bool,
    subs_dir: Path,
) -> tuple[Path, int]:
    """Tạo chuỗi tệp PNG phụ đề + tệp ``subs.ffconcat`` khớp từng mili-giây với lời thoại."""
    subs_dir.mkdir(parents=True, exist_ok=True)
    strip_h = 230 if is_portrait else 190
    blank_png = subs_dir / "blank.png"
    Image.new("RGBA", (out_w, strip_h), (0, 0, 0, 0)).save(blank_png, format="PNG")

    entries: list[tuple[Path, float]] = []
    cursor_t = 0.0

    for step in steps:
        if not step.say:
            continue
        sub_start = max(cursor_t, step.start_sec)
        visible_dur = max(step.audio_duration_sec + 0.18, min(step.end_sec - sub_start, step.audio_duration_sec + 0.35))
        sub_end = min(main_duration_sec, max(sub_start + 0.25, sub_start + visible_dur))
        if sub_end <= sub_start + 0.05:
            continue

        if sub_start > cursor_t + 0.02:
            entries.append((blank_png, round(sub_start - cursor_t, 3)))

        sub_png = subs_dir / f"sub_{step.index:03d}.png"
        _render_subtitle_strip(
            step.say,
            out_w=out_w,
            strip_h=strip_h,
            is_portrait=is_portrait,
            target_png=sub_png,
        )
        entries.append((sub_png, round(sub_end - sub_start, 3)))
        cursor_t = sub_end

    if main_duration_sec > cursor_t + 0.02:
        entries.append((blank_png, round(main_duration_sec - cursor_t + 1.0, 3)))
    else:
        entries.append((blank_png, 1.0))

    lines = ["ffconcat version 1.0"]
    for img_path, dur in entries:
        escaped = str(img_path).replace("'", r"'\''")
        lines.append(f"file '{escaped}'")
        lines.append(f"duration {max(0.04, dur):.3f}")
    last_escaped = str(entries[-1][0]).replace("'", r"'\''")
    lines.append(f"file '{last_escaped}'")

    manifest_path = subs_dir / "subs.ffconcat"
    manifest_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return manifest_path, strip_h


def _canvas_layout(session: Session) -> dict[str, int | float]:
    """Tính kích thước khung đệm 1.5x để vừa giữ tỉ lệ màn hình thật vừa chừa dải phụ đề dưới đáy."""
    out_w, out_h = session.output_size
    vp_css_w, vp_css_h = session.viewport
    canvas_w = (out_w * 3) // 2
    canvas_h = (out_h * 3) // 2

    if session.device == "mobile":
        # Màn 390x844 quay ở 3x = 1170x2532, đặt nguyên độ phân giải gốc lên canvas 1620x2880.
        vp_draw_w = 1170
        vp_draw_h = 2532
        pad_x = (canvas_w - vp_draw_w) // 2
        pad_y = 54
    else:
        # Màn 1440x900 (tỉ lệ 1.6) đặt lên canvas 2880x1620, chừa vùng phụ đề phía dưới.
        vp_draw_h = 1395
        vp_draw_w = int(round(vp_draw_h * (vp_css_w / vp_css_h)))
        vp_draw_w -= vp_draw_w % 2
        pad_x = (canvas_w - vp_draw_w) // 2
        pad_y = 28

    return {
        "out_w": out_w,
        "out_h": out_h,
        "canvas_w": canvas_w,
        "canvas_h": canvas_h,
        "vp_draw_w": vp_draw_w,
        "vp_draw_h": vp_draw_h,
        "pad_x": pad_x,
        "pad_y": pad_y,
        "scale_x": vp_draw_w / float(vp_css_w),
        "scale_y": vp_draw_h / float(vp_css_h),
    }


def _choose_zoom_factor(bbox: dict[str, float], viewport: tuple[int, int]) -> float:
    """Chọn hệ số phóng trong khoảng [1.6, 2.2] dựa trên diện tích tương đối của phần tử."""
    vp_w, vp_h = viewport
    width_ratio = max(0.05, bbox["width"] / float(vp_w))
    height_ratio = max(0.03, bbox["height"] / float(vp_h))
    dominant_ratio = max(width_ratio * 0.75, height_ratio)
    raw_zoom = 0.78 / dominant_ratio
    return round(max(1.6, min(2.2, raw_zoom)), 3)


def _build_zoom_filter(session: Session, steps: list[RecordedStep], layout: dict[str, int | float]) -> str:
    """Sinh biểu thức ``zoompan`` mượt (vào 0.4 s, giữ, ra 0.4 s) bằng hàm cos nâng phẳng."""
    out_w = int(layout["out_w"])
    out_h = int(layout["out_h"])
    canvas_w = float(layout["canvas_w"])
    canvas_h = float(layout["canvas_h"])
    pad_x = float(layout["pad_x"])
    pad_y = float(layout["pad_y"])
    scale_x = float(layout["scale_x"])
    scale_y = float(layout["scale_y"])

    zoom_terms: list[str] = []
    cx_terms: list[str] = []
    cy_terms: list[str] = []
    last_end = -1.0

    for step in steps:
        if not step.zoom or not step.bbox:
            continue
        start_t = max(step.start_sec, last_end + 0.03)
        end_t = step.end_sec
        if (end_t - start_t) < 0.95:
            continue
        last_end = end_t

        z_val = _choose_zoom_factor(step.bbox, session.viewport)
        target_cx = pad_x + (step.bbox["x"] + step.bbox["width"] * 0.5) * scale_x
        target_cy = pad_y + (step.bbox["y"] + step.bbox["height"] * 0.5) * scale_y

        ramp = (
            f"min(1,min((in_time-{start_t:.3f})/{ZOOM_EASE_SEC:.2f},"
            f"({end_t:.3f}-in_time)/{ZOOM_EASE_SEC:.2f}))"
        )
        weight = f"(between(in_time,{start_t:.3f},{end_t:.3f})*(0.5-0.5*cos(PI*max(0,{ramp}))))"

        zoom_terms.append(f"{(z_val - 1.0):.4f}*{weight}")
        dx = target_cx - (canvas_w * 0.5)
        dy = target_cy - (canvas_h * 0.5)
        if abs(dx) >= 0.5:
            cx_terms.append(f"({dx:.2f})*{weight}")
        if abs(dy) >= 0.5:
            cy_terms.append(f"({dy:.2f})*{weight}")

    if not zoom_terms:
        return f"scale={out_w}:{out_h}:flags=lanczos"

    z_expr = "1+" + "+".join(zoom_terms)
    cx_expr = f"{canvas_w * 0.5:.2f}" + ("" if not cx_terms else "+" + "+".join(cx_terms))
    cy_expr = f"{canvas_h * 0.5:.2f}" + ("" if not cy_terms else "+" + "+".join(cy_terms))
    x_expr = f"clip(({cx_expr})-(iw/zoom/2),0,iw-iw/zoom)"
    y_expr = f"clip(({cy_expr})-(ih/zoom/2),0,ih-ih/zoom)"

    return f"zoompan=z='{z_expr}':x='{x_expr}':y='{y_expr}':d=1:s={out_w}x{out_h}:fps={FPS}"


def _build_master_audio_wav(
    steps: list[RecordedStep],
    *,
    total_duration_sec: float,
    title_offset_sec: float,
    target_wav: Path,
) -> None:
    """Trộn chính xác tới từng mẫu âm thanh (44.1 kHz PCM 16-bit) của mọi bước vào một rãnh chung."""
    total_samples = max(1, int(round(total_duration_sec * SAMPLE_RATE)))
    mix_buffer = array.array("h", [0]) * total_samples
    fade_samples = min(360, SAMPLE_RATE // 100)  # làm mềm 8 ms đầu/cuối tránh tiếng bụp

    for step in steps:
        if not step.audio_path:
            continue
        clip_path = Path(step.audio_path)
        if not clip_path.exists():
            continue
        with wave.open(str(clip_path), "rb") as handle:
            raw_bytes = handle.readframes(handle.getnframes())
            samples = array.array("h")
            samples.frombytes(raw_bytes)

        n_clip = len(samples)
        if n_clip == 0:
            continue

        start_idx = max(0, int(round((title_offset_sec + step.start_sec + 0.04) * SAMPLE_RATE)))
        end_idx = min(total_samples, start_idx + n_clip)
        usable = end_idx - start_idx
        if usable <= 0:
            continue

        for i in range(usable):
            val = int(samples[i])
            if i < fade_samples:
                val = int(val * (i / float(fade_samples)))
            elif i > usable - fade_samples:
                val = int(val * ((usable - i) / float(fade_samples)))
            mixed = int(mix_buffer[start_idx + i]) + val
            if mixed > 32767:
                mixed = 32767
            elif mixed < -32768:
                mixed = -32768
            mix_buffer[start_idx + i] = mixed

    with wave.open(str(target_wav), "wb") as out_wave:
        out_wave.setnchannels(1)
        out_wave.setsampwidth(2)
        out_wave.setframerate(SAMPLE_RATE)
        out_wave.writeframes(mix_buffer.tobytes())


def compose_video(
    loaded: LoadedSession,
    recording: RecordingResult,
    output_dir: Path,
    scratch_dir: Path,
) -> Path:
    """Ghép thẻ đầu, video thao tác (đã zoom + phụ đề), thẻ kết và âm thanh ra MP4 H.264 + AAC."""
    session = loaded.session
    output_dir.mkdir(parents=True, exist_ok=True)
    meta_dir = output_dir / ".meta"
    meta_dir.mkdir(parents=True, exist_ok=True)

    out_w, out_h = session.output_size
    is_portrait = out_h > out_w

    title_png = scratch_dir / "title_card.png"
    end_png = scratch_dir / "end_card.png"
    render_title_card(session, title_png)
    render_end_card(session, end_png)

    # Bảo đảm thời lượng phần chính ôm trọn câu thoại cuối cùng.
    last_audio_end = max(
        (st.start_sec + st.audio_duration_sec + 0.25 for st in recording.steps if st.audio_duration_sec > 0),
        default=0.0,
    )
    main_dur = round(max(recording.main_duration_sec, last_audio_end), 3)
    total_dur = round(TITLE_CARD_SEC + main_dur + END_CARD_SEC, 3)

    subs_manifest, _strip_h = _build_subtitle_concat(
        recording.steps,
        main_duration_sec=main_dur,
        out_w=out_w,
        is_portrait=is_portrait,
        subs_dir=scratch_dir / "subs",
    )

    master_wav = scratch_dir / "master_audio.wav"
    _build_master_audio_wav(
        recording.steps,
        total_duration_sec=total_dur,
        title_offset_sec=TITLE_CARD_SEC,
        target_wav=master_wav,
    )

    layout = _canvas_layout(session)
    zoom_filter = _build_zoom_filter(session, recording.steps, layout)

    title_fade_out = round(max(0.0, TITLE_CARD_SEC - 0.35), 3)
    end_fade_out = round(max(0.0, END_CARD_SEC - 0.35), 3)

    filter_lines = [
        f"[0:v]fps={FPS},format=yuv420p,fade=t=in:st=0:d=0.35,fade=t=out:st={title_fade_out}:d=0.35[v_title]",
        (
            f"[1:v]fps={FPS},tpad=stop_mode=clone:stop_duration=2.0,trim=0:{main_dur:.3f},setpts=PTS-STARTPTS,"
            f"scale={int(layout['vp_draw_w'])}:{int(layout['vp_draw_h'])}:flags=lanczos,unsharp=3:3:0.35:3:3:0.0,"
            f"pad={int(layout['canvas_w'])}:{int(layout['canvas_h'])}:{int(layout['pad_x'])}:{int(layout['pad_y'])}:color=#0B192C,"
            f"{zoom_filter},format=yuv420p[v_zoomed]"
        ),
        f"[2:v]fps={FPS},trim=0:{main_dur:.3f},setpts=PTS-STARTPTS,format=rgba[v_subs]",
        "[v_zoomed][v_subs]overlay=0:H-h:eof_action=pass,format=yuv420p[v_main]",
        f"[3:v]fps={FPS},format=yuv420p,fade=t=in:st=0:d=0.35,fade=t=out:st={end_fade_out}:d=0.35[v_end]",
        "[v_title][v_main][v_end]concat=n=3:v=1:a=0[v_out]",
    ]
    filter_script_path = scratch_dir / "compose.ffscript"
    filter_script_path.write_text(";\n".join(filter_lines) + "\n", encoding="utf-8")

    output_mp4 = output_dir / loaded.output_filename
    tmp_mp4 = scratch_dir / f"{loaded.output_stem}.building.mp4"

    cmd = [
        FFMPEG_BIN,
        "-v",
        "error",
        "-y",
        "-loop",
        "1",
        "-framerate",
        str(FPS),
        "-t",
        f"{TITLE_CARD_SEC:.3f}",
        "-i",
        str(title_png),
        "-ss",
        f"{recording.trim_start_sec:.3f}",
        "-i",
        str(recording.raw_video_path),
        "-f",
        "concat",
        "-safe",
        "0",
        "-i",
        str(subs_manifest),
        "-loop",
        "1",
        "-framerate",
        str(FPS),
        "-t",
        f"{END_CARD_SEC:.3f}",
        "-i",
        str(end_png),
        "-i",
        str(master_wav),
        "-filter_complex_script",
        str(filter_script_path),
        "-map",
        "[v_out]",
        "-map",
        "4:a",
        "-c:v",
        "libx264",
        "-preset",
        "veryfast",
        "-crf",
        "20",
        "-pix_fmt",
        "yuv420p",
        "-r",
        str(FPS),
        "-c:a",
        "aac",
        "-b:a",
        "128k",
        "-ar",
        str(SAMPLE_RATE),
        "-movflags",
        "+faststart",
        "-shortest",
        str(tmp_mp4),
    ]

    print(f"[compose] Đang dựng {output_mp4.name} ({out_w}x{out_h}, {total_dur:.1f}s)...", flush=True)
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"FFmpeg dựng video lỗi:\n{result.stderr}")

    tmp_mp4.replace(output_mp4)
    actual_duration = round(probe_media_duration(output_mp4), 2)

    meta_payload: dict[str, Any] = {
        **asdict(session),
        "slug": loaded.slug,
        "module_name": loaded.module_name,
        "filename": output_mp4.name,
        "width": out_w,
        "height": out_h,
        "duration_sec": actual_duration,
        "step_count": len(recording.steps),
        "updated_at": dt.datetime.now(dt.timezone.utc).isoformat(),
    }
    (meta_dir / f"{loaded.output_stem}.json").write_text(
        json.dumps(meta_payload, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return output_mp4
