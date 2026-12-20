"""Quay màn hình trình duyệt bằng Playwright Python kèm con trỏ giả, vòng sáng bấm và mốc thời gian."""

from __future__ import annotations

import json
import re
import subprocess
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from playwright.sync_api import BrowserContext, Locator, Page, sync_playwright

from . import FFPROBE_BIN
from .dsl import LoadedSession, Session, collect_static_narrations
from .stack import (
    StackConfig,
    VIDEO_QA_PASSWORD,
    api_request,
    create_demo_order,
    simulate_customer_payment,
)
from .tts import VoiceClip, prewarm_narrations, synthesize_text

OVERLAY_INIT_SCRIPT = r"""
(() => {
  const CURSOR_SVG = `
    <svg width="30" height="30" viewBox="0 0 30 30" fill="none" xmlns="http://www.w3.org/2000/svg">
      <path d="M5.5 3.5L24.5 13.2L15.6 15.8L12.2 24.8L5.5 3.5Z"
            fill="#FFFFFF" stroke="#0B192C" stroke-width="2.2" stroke-linejoin="round"/>
      <circle cx="7.5" cy="5.5" r="2.5" fill="#F97316"/>
    </svg>
  `;

  function ensureOverlay() {
    let root = document.getElementById("__cave_video_overlay");
    if (root) return root;
    if (!document.documentElement) return null;

    const style = document.createElement("style");
    style.id = "__cave_video_style";
    style.textContent = `
      #__cave_video_overlay {
        position: fixed;
        inset: 0;
        pointer-events: none;
        z-index: 2147483647;
        overflow: hidden;
      }
      #__cave_video_cursor {
        position: fixed;
        left: 0;
        top: 0;
        width: 30px;
        height: 30px;
        transform: translate(-100px, -100px);
        transition: transform 260ms cubic-bezier(0.22, 1, 0.36, 1), opacity 160ms ease;
        filter: drop-shadow(0 3px 8px rgba(11, 25, 44, 0.42));
        opacity: 0;
        will-change: transform;
      }
      .__cave_video_ripple {
        position: fixed;
        width: 48px;
        height: 48px;
        margin-left: -24px;
        margin-top: -24px;
        border-radius: 999px;
        border: 3px solid #F97316;
        background: rgba(249, 115, 22, 0.22);
        animation: __cave_ripple_anim 520ms cubic-bezier(0.16, 1, 0.3, 1) forwards;
      }
      @keyframes __cave_ripple_anim {
        0% { transform: scale(0.25); opacity: 0.98; }
        100% { transform: scale(1.85); opacity: 0; }
      }
      #__cave_video_highlight {
        position: fixed;
        border: 3px solid #F97316;
        border-radius: 12px;
        box-shadow: 0 0 0 5px rgba(249, 115, 22, 0.24), 0 8px 24px rgba(11, 25, 44, 0.18);
        transition: all 220ms cubic-bezier(0.22, 1, 0.36, 1);
        opacity: 0;
      }
    `;
    (document.head || document.documentElement).appendChild(style);

    root = document.createElement("div");
    root.id = "__cave_video_overlay";

    const highlight = document.createElement("div");
    highlight.id = "__cave_video_highlight";
    root.appendChild(highlight);

    const cursor = document.createElement("div");
    cursor.id = "__cave_video_cursor";
    cursor.innerHTML = CURSOR_SVG;
    root.appendChild(cursor);

    (document.body || document.documentElement).appendChild(root);
    return root;
  }

  window.__caveMoveCursor = (x, y) => {
    if (!ensureOverlay()) return;
    const cursor = document.getElementById("__cave_video_cursor");
    if (!cursor) return;
    cursor.style.opacity = "1";
    cursor.style.transform = `translate(${Math.round(x - 5)}px, ${Math.round(y - 3)}px)`;
  };

  window.__caveClickRipple = (x, y) => {
    const root = ensureOverlay();
    if (!root) return;
    window.__caveMoveCursor(x, y);
    const ring = document.createElement("div");
    ring.className = "__cave_video_ripple";
    ring.style.left = `${Math.round(x)}px`;
    ring.style.top = `${Math.round(y)}px`;
    root.appendChild(ring);
    setTimeout(() => ring.remove(), 560);
  };

  window.__caveShowHighlight = (rect) => {
    if (!ensureOverlay() || !rect) return;
    const box = document.getElementById("__cave_video_highlight");
    if (!box) return;
    const pad = 6;
    box.style.left = `${Math.max(2, Math.round(rect.x - pad))}px`;
    box.style.top = `${Math.max(2, Math.round(rect.y - pad))}px`;
    box.style.width = `${Math.round(rect.width + pad * 2)}px`;
    box.style.height = `${Math.round(rect.height + pad * 2)}px`;
    box.style.opacity = "1";
  };

  window.__caveClearHighlight = () => {
    const box = document.getElementById("__cave_video_highlight");
    if (box) box.style.opacity = "0";
  };

  document.addEventListener("DOMContentLoaded", ensureOverlay);
})();
"""

GATEWAY_SIMULATION_HTML = """<!doctype html>
<html lang="vi">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Chuyển khoản ngân hàng (quét mã QR) — Cá Về</title>
  <style>
    body { margin: 0; font-family: -apple-system, BlinkMacSystemFont, sans-serif; background: #F8FAFC; color: #0F172A; display: flex; align-items: center; justify-content: center; min-height: 100vh; padding: 20px; box-sizing: border-box; }
    .card { background: #FFFFFF; border-radius: 20px; padding: 28px 24px; max-width: 360px; width: 100%; box-shadow: 0 12px 32px rgba(15, 23, 42, 0.08); text-align: center; border: 1px solid #E2E8F0; }
    .tag { display: inline-block; background: #E0F2FE; color: #0369A1; font-weight: 700; font-size: 13px; padding: 5px 12px; border-radius: 999px; margin-bottom: 12px; }
    h1 { font-size: 20px; margin: 0 0 8px; }
    p { font-size: 14px; color: #475569; margin: 0 0 18px; line-height: 1.45; }
    .qr { width: 180px; height: 180px; margin: 0 auto 16px; border-radius: 16px; border: 2px dashed #0284C7; background: repeating-linear-gradient(45deg, #F0F9FF, #F0F9FF 10px, #E0F2FE 10px, #E0F2FE 20px); display: flex; align-items: center; justify-content: center; font-weight: 700; color: #0369A1; }
  </style>
</head>
<body>
  <div class="card">
    <span class="tag">Môi trường hướng dẫn</span>
    <h1>Quét mã QR ngân hàng</h1>
    <p>Mở ứng dụng ngân hàng và quét mã QR để hoàn tất thanh toán đơn hàng Cá Về.</p>
    <div class="qr">MÃ VIETQR MẪU</div>
    <p style="margin-bottom:0;font-size:13px;color:#64748B;">Hệ thống tự động cập nhật trạng thái đơn ngay khi nhận thanh toán.</p>
  </div>
</body>
</html>
"""


@dataclass
class RecordedStep:
    """Dữ liệu mốc thời gian, lời thoại và khung phần tử của một bước đã quay."""

    index: int
    action: str
    say: str | None
    start_sec: float
    end_sec: float
    audio_path: str | None
    audio_duration_sec: float
    zoom: bool
    bbox: dict[str, float] | None


@dataclass
class RecordingResult:
    """Kết quả quay thô của một kịch bản, dùng làm đầu vào cho ``compose.py``."""

    raw_video_path: Path
    metadata_path: Path
    trim_start_sec: float
    main_duration_sec: float
    viewport: tuple[int, int]
    record_size: tuple[int, int]
    scale_factor: int
    steps: list[RecordedStep]


def probe_media_duration(media_path: Path) -> float:
    """Đo thời lượng thực (giây) của tệp video/âm thanh bằng ``ffprobe``."""
    output = subprocess.check_output(
        [
            FFPROBE_BIN,
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "default=noprint_wrappers=1:nokey=1",
            str(media_path),
        ],
        text=True,
    ).strip()
    return float(output)


def _attach_gateway_stub(context: BrowserContext) -> None:
    def _fulfill_gateway(route: Any) -> None:
        route.fulfill(status=200, content_type="text/html; charset=utf-8", body=GATEWAY_SIMULATION_HTML)

    context.route(re.compile(r"https://(?!localhost).*sepay.*"), _fulfill_gateway)


def _prepare_login_storage_state(browser: Any, config: StackConfig, username: str) -> dict[str, Any]:
    """Đăng nhập sẵn ở context phụ không quay để video ERP mở thẳng màn hình đã đăng nhập."""
    pre_ctx = browser.new_context(viewport={"width": 1440, "height": 900})
    try:
        page = pre_ctx.new_page()
        page.goto(f"{config.erp_url}/login/", wait_until="networkidle")
        page.locator("#u").fill(username)
        page.locator("#p").fill(VIDEO_QA_PASSWORD)
        page.get_by_role("button", name="Đăng nhập").click()
        page.wait_for_function("() => !window.location.href.includes('/login/')", timeout=15000)
        page.wait_for_load_state("networkidle")
        page.wait_for_timeout(350)
        return pre_ctx.storage_state()
    finally:
        pre_ctx.close()


class LiveStepRunner:
    """Đối tượng ``s`` truyền vào ``steps(s)`` khi chạy thật trên Playwright."""

    def __init__(
        self,
        *,
        page: Page,
        session: Session,
        config: StackConfig,
        draft: bool,
    ) -> None:
        self.page = page
        self.session = session
        self.config = config
        self.draft = draft
        self.base_url = config.app_base_url(session.app)
        self._wall_steps: list[dict[str, Any]] = []

    @property
    def recorded_wall_steps(self) -> list[dict[str, Any]]:
        return self._wall_steps

    # ------------------------------------------------------------------ tiện ích API dữ liệu giả
    def simulate_payment(self, order_code: str, amount: str | int | None = None) -> dict[str, Any]:
        """Giả lập khách đã thanh toán đơn hàng ngay trong kịch bản."""
        return simulate_customer_payment(self.config, order_code, amount)

    def create_demo_order(
        self,
        items: list[tuple[str, str]],
        *,
        paid: bool = False,
        voucher_code: str | None = None,
    ) -> dict[str, Any]:
        """Tạo nhanh một đơn hàng dữ liệu giả để trình diễn trên Shop hoặc ERP."""
        return create_demo_order(self.config, items, paid=paid, voucher_code=voucher_code)

    def api(
        self,
        method: str,
        path: str,
        *,
        body: dict[str, Any] | None = None,
        token: str | None = None,
    ) -> tuple[int, Any]:
        return api_request(self.config, method, path, body=body, token=token)

    # ------------------------------------------------------------------ bộ chọn phần tử hiển thị
    def _build_raw_locator(
        self,
        *,
        role: tuple[str, str] | str | None = None,
        label: str | None = None,
        text: str | None = None,
        placeholder: str | None = None,
        test_id: str | None = None,
        css: str | None = None,
        exact: bool = False,
    ) -> tuple[Locator, str]:
        if role is not None:
            if isinstance(role, (tuple, list)):
                role_kind, role_name = role[0], role[1]
                use_exact = False if isinstance(role_name, re.Pattern) else exact
                return self.page.get_by_role(role_kind, name=role_name, exact=use_exact), f"role={role!r}"
            return self.page.get_by_role(role), f"role={role!r}"
        if label is not None:
            use_exact = False if isinstance(label, re.Pattern) else exact
            return self.page.get_by_label(label, exact=use_exact), f"label={label!r}"
        if placeholder is not None:
            use_exact = False if isinstance(placeholder, re.Pattern) else exact
            return self.page.get_by_placeholder(placeholder, exact=use_exact), f"placeholder={placeholder!r}"
        if test_id is not None:
            return self.page.get_by_test_id(test_id), f"test_id={test_id!r}"
        if text is not None:
            use_exact = False if isinstance(text, re.Pattern) else exact
            return self.page.get_by_text(text, exact=use_exact), f"text={text!r}"
        if css is not None:
            return self.page.locator(css), f"css={css!r}"
        raise ValueError("Phải cung cấp ít nhất một bộ chọn: role, label, placeholder, test_id, text hoặc css.")

    def _pick_visible(
        self,
        locator: Locator,
        nth: int,
        timeout_ms: int,
        *,
        editable_only: bool = False,
    ) -> Locator:
        deadline = time.monotonic() + timeout_ms / 1000.0
        while time.monotonic() < deadline:
            count = locator.count()
            visible_matches: list[Locator] = []
            for idx in range(count):
                candidate = locator.nth(idx)
                try:
                    if not candidate.is_visible():
                        continue
                    if editable_only:
                        is_editable_tag = candidate.evaluate(
                            "el => el.matches('input, textarea, select') || el.isContentEditable"
                        )
                        if not is_editable_tag:
                            continue
                    visible_matches.append(candidate)
                except Exception:
                    continue
            if len(visible_matches) > nth:
                return visible_matches[nth]
            self.page.wait_for_timeout(80)
        raise TimeoutError(f"Không tìm thấy phần tử hiển thị ở vị trí nth={nth} sau {timeout_ms}ms.")

    def _resolve_locator(
        self,
        *,
        role: tuple[str, Any] | str | None = None,
        label: Any = None,
        text: Any = None,
        placeholder: Any = None,
        test_id: str | None = None,
        css: str | None = None,
        nth: int = 0,
        exact: bool = False,
        timeout_ms: int = 10000,
        editable_only: bool = False,
    ) -> Locator:
        raw_loc, desc = self._build_raw_locator(
            role=role,
            label=label,
            text=text,
            placeholder=placeholder,
            test_id=test_id,
            css=css,
            exact=exact,
        )
        try:
            return self._pick_visible(raw_loc, nth, timeout_ms, editable_only=editable_only)
        except TimeoutError:
            # Nhánh dự phòng thân thiện khi kịch bản ghi label="Tìm món" cho ô search trên Shop/ERP.
            if label is not None:
                placeholder_loc = self.page.get_by_placeholder(label, exact=False)
                try:
                    return self._pick_visible(placeholder_loc, nth, 800, editable_only=editable_only)
                except TimeoutError:
                    pass
                if "tìm" in str(label).lower():
                    search_loc = self.page.locator("input[type='search'], input[role='combobox']")
                    try:
                        return self._pick_visible(search_loc, nth, 800, editable_only=True)
                    except TimeoutError:
                        pass
            raise TimeoutError(f"Không tìm thấy phần tử hiển thị khớp {desc} tại URL {self.page.url}") from None

    def _scroll_and_measure(self, target: Locator) -> dict[str, float] | None:
        vp_width, vp_height = self.session.viewport
        box = target.bounding_box()
        if box is not None:
            out_of_comfort = box["y"] < 64 or (box["y"] + box["height"]) > (vp_height - 84)
            out_horizontally = box["x"] < 0 or (box["x"] + box["width"]) > vp_width
            if out_of_comfort or out_horizontally:
                try:
                    target.evaluate(
                        "el => el.scrollIntoView({behavior: 'smooth', block: 'center', inline: 'center'})"
                    )
                    self.page.wait_for_timeout(340)
                except Exception:
                    target.scroll_into_view_if_needed()
                    self.page.wait_for_timeout(180)
                box = target.bounding_box()
        if box is None:
            return None
        return {
            "x": round(float(box["x"]), 2),
            "y": round(float(box["y"]), 2),
            "width": round(float(box["width"]), 2),
            "height": round(float(box["height"]), 2),
        }

    def _glide_cursor_to(self, bbox: dict[str, float] | None) -> tuple[float, float] | None:
        if not bbox:
            return None
        vp_width, vp_height = self.session.viewport
        cx = max(6.0, min(vp_width - 6.0, bbox["x"] + min(bbox["width"] * 0.45, 90.0)))
        cy = max(6.0, min(vp_height - 6.0, bbox["y"] + bbox["height"] * 0.5))
        self.page.evaluate("([x, y]) => window.__caveMoveCursor && window.__caveMoveCursor(x, y)", [cx, cy])
        self.page.wait_for_timeout(280)
        return cx, cy

    def _prepare_clip(self, say: str | None) -> VoiceClip | None:
        if not say or not say.strip():
            return None
        return synthesize_text(say, draft=self.draft)

    def _finish_step(
        self,
        *,
        action: str,
        step_start_wall: float,
        clip: VoiceClip | None,
        zoom: bool,
        bbox: dict[str, float] | None,
        min_silent_sec: float = 0.65,
        tail_pad_sec: float = 0.35,
    ) -> None:
        if clip is not None:
            min_total = max(clip.duration_sec + tail_pad_sec, 1.45 if zoom else 0.85)
        else:
            min_total = max(min_silent_sec, 1.35 if zoom else min_silent_sec)

        elapsed = time.monotonic() - step_start_wall
        remain_ms = int(round(max(0.0, min_total - elapsed) * 1000))
        if remain_ms > 0:
            self.page.wait_for_timeout(remain_ms)

        step_end_wall = time.monotonic()
        self._wall_steps.append(
            {
                "index": len(self._wall_steps) + 1,
                "action": action,
                "say": clip.text if clip else None,
                "start_wall": step_start_wall,
                "end_wall": step_end_wall,
                "audio_path": str(clip.wav_path) if clip else None,
                "audio_duration_sec": round(clip.duration_sec, 3) if clip else 0.0,
                "zoom": bool(zoom and bbox is not None),
                "bbox": bbox,
            }
        )

    # ------------------------------------------------------------------ các lệnh DSL công khai
    def say(self, text: str, *, pause: float = 0.35) -> None:
        """Chỉ đọc lời thoại, giữ nguyên khung hình hiện tại."""
        clip = self._prepare_clip(text)
        start_wall = time.monotonic()
        self._finish_step(
            action="say",
            step_start_wall=start_wall,
            clip=clip,
            zoom=False,
            bbox=None,
            tail_pad_sec=pause,
        )

    def goto(
        self,
        path: str,
        *,
        say: str | None = None,
        wait_ms: int = 450,
        wait: int | float | None = None,
        **_extra: Any,
    ) -> None:
        """Điều hướng tới đường dẫn tương đối trên ứng dụng của kịch bản."""
        clip = self._prepare_clip(say)
        start_wall = time.monotonic()
        full_url = path if path.startswith("http") else f"{self.base_url}/{path.lstrip('/')}"
        self.page.goto(full_url, wait_until="networkidle")
        effective_wait = wait_ms
        if wait is not None:
            effective_wait = int(wait * 1000) if isinstance(wait, float) and wait < 20 else int(wait)
        if effective_wait > 0:
            self.page.wait_for_timeout(effective_wait)
        self._finish_step(
            action="goto",
            step_start_wall=start_wall,
            clip=clip,
            zoom=False,
            bbox=None,
            min_silent_sec=0.8,
        )

    def click(
        self,
        selector: str | None = None,
        *,
        role: tuple[str, Any] | str | None = None,
        label: Any = None,
        text: Any = None,
        placeholder: Any = None,
        test_id: str | None = None,
        css: str | None = None,
        nth: int = 0,
        exact: bool = False,
        say: str | None = None,
        zoom: bool = False,
    ) -> None:
        """Di con trỏ tới phần tử, hiển thị vòng sáng bấm, click thật và tùy chọn phóng cận cảnh."""
        clip = self._prepare_clip(say)
        target = self._resolve_locator(
            role=role,
            label=label,
            text=text,
            placeholder=placeholder,
            test_id=test_id,
            css=css or selector,
            nth=nth,
            exact=exact,
        )
        bbox = self._scroll_and_measure(target)
        start_wall = time.monotonic()
        point = self._glide_cursor_to(bbox)
        if point is not None:
            self.page.evaluate(
                "([x, y]) => window.__caveClickRipple && window.__caveClickRipple(x, y)",
                [point[0], point[1]],
            )
            self.page.wait_for_timeout(120)
        target.click()
        try:
            self.page.wait_for_load_state("networkidle", timeout=4000)
        except Exception:
            pass
        self.page.wait_for_timeout(250)
        self._finish_step(
            action="click",
            step_start_wall=start_wall,
            clip=clip,
            zoom=zoom,
            bbox=bbox,
        )

    def type(
        self,
        selector: str | None = None,
        *,
        text: str,
        role: tuple[str, Any] | str | None = None,
        label: Any = None,
        placeholder: Any = None,
        test_id: str | None = None,
        css: str | None = None,
        nth: int = 0,
        exact: bool = False,
        clear: bool = True,
        press_enter: bool = False,
        enter: bool = False,
        delay_ms: int = 75,
        delay: int | None = None,
        say: str | None = None,
        zoom: bool = False,
    ) -> None:
        """Bấm vào ô nhập liệu rồi gõ chậm từng ký tự để người xem theo dõi kịp."""
        clip = self._prepare_clip(say)
        target = self._resolve_locator(
            role=role,
            label=label,
            placeholder=placeholder,
            test_id=test_id,
            css=css or selector,
            nth=nth,
            exact=exact,
            editable_only=True,
        )
        bbox = self._scroll_and_measure(target)
        start_wall = time.monotonic()
        point = self._glide_cursor_to(bbox)
        if point is not None:
            self.page.evaluate(
                "([x, y]) => window.__caveClickRipple && window.__caveClickRipple(x, y)",
                [point[0], point[1]],
            )
        target.click()
        if clear:
            target.fill("")
        target.press_sequentially(text, delay=delay if delay is not None else delay_ms)
        self.page.wait_for_timeout(260)
        if press_enter or enter:
            target.press("Enter")
            try:
                self.page.wait_for_load_state("networkidle", timeout=4000)
            except Exception:
                pass
            self.page.wait_for_timeout(250)
        # Đo lại khung bao gồm bảng gợi ý nếu ô tìm kiếm vừa mở danh sách gợi ý bên dưới.
        updated_bbox = target.bounding_box()
        if updated_bbox is not None:
            bbox = {
                "x": round(float(updated_bbox["x"]), 2),
                "y": round(float(updated_bbox["y"]), 2),
                "width": round(float(updated_bbox["width"]), 2),
                "height": round(float(updated_bbox["height"]), 2),
            }
        self._finish_step(
            action="type",
            step_start_wall=start_wall,
            clip=clip,
            zoom=zoom,
            bbox=bbox,
        )

    def press(
        self,
        key: str,
        *,
        role: tuple[str, str] | str | None = None,
        label: str | None = None,
        text: str | None = None,
        placeholder: str | None = None,
        test_id: str | None = None,
        css: str | None = None,
        nth: int = 0,
        exact: bool = False,
        say: str | None = None,
        zoom: bool = False,
    ) -> None:
        """Nhấn phím bàn phím (ví dụ ``Enter``, ``Escape``) trên phần tử hoặc toàn trang."""
        clip = self._prepare_clip(say)
        bbox: dict[str, float] | None = None
        if any(v is not None for v in (role, label, text, placeholder, test_id, css)):
            target = self._resolve_locator(
                role=role,
                label=label,
                text=text,
                placeholder=placeholder,
                test_id=test_id,
                css=css,
                nth=nth,
                exact=exact,
                editable_only=(label is not None and text is None and role is None),
            )
            bbox = self._scroll_and_measure(target)
            start_wall = time.monotonic()
            target.press(key)
        else:
            start_wall = time.monotonic()
            self.page.keyboard.press(key)
        try:
            self.page.wait_for_load_state("networkidle", timeout=4000)
        except Exception:
            pass
        self.page.wait_for_timeout(250)
        self._finish_step(
            action="press",
            step_start_wall=start_wall,
            clip=clip,
            zoom=zoom,
            bbox=bbox,
        )

    def select(
        self,
        *,
        value: str | None = None,
        option_label: str | None = None,
        role: tuple[str, str] | str | None = None,
        label: str | None = None,
        css: str | None = None,
        nth: int = 0,
        exact: bool = False,
        say: str | None = None,
        zoom: bool = False,
    ) -> None:
        """Chọn giá trị trong thẻ ``<select>``."""
        clip = self._prepare_clip(say)
        target = self._resolve_locator(role=role, label=label, css=css, nth=nth, exact=exact)
        bbox = self._scroll_and_measure(target)
        start_wall = time.monotonic()
        self._glide_cursor_to(bbox)
        if option_label is not None:
            target.select_option(label=option_label)
        elif value is not None:
            target.select_option(value=value)
        else:
            raise ValueError("select() cần truyền value= hoặc option_label=.")
        self.page.wait_for_timeout(250)
        self._finish_step(
            action="select",
            step_start_wall=start_wall,
            clip=clip,
            zoom=zoom,
            bbox=bbox,
        )

    def check(
        self,
        *,
        checked: bool = True,
        role: tuple[str, str] | str | None = None,
        label: str | None = None,
        css: str | None = None,
        nth: int = 0,
        exact: bool = False,
        say: str | None = None,
        zoom: bool = False,
    ) -> None:
        """Đánh dấu hoặc bỏ đánh dấu ô kiểm (checkbox)."""
        clip = self._prepare_clip(say)
        target = self._resolve_locator(role=role, label=label, css=css, nth=nth, exact=exact)
        bbox = self._scroll_and_measure(target)
        start_wall = time.monotonic()
        point = self._glide_cursor_to(bbox)
        if point is not None:
            self.page.evaluate(
                "([x, y]) => window.__caveClickRipple && window.__caveClickRipple(x, y)",
                [point[0], point[1]],
            )
        if checked:
            target.check()
        else:
            target.uncheck()
        self.page.wait_for_timeout(220)
        self._finish_step(
            action="check",
            step_start_wall=start_wall,
            clip=clip,
            zoom=zoom,
            bbox=bbox,
        )

    def scroll(
        self,
        target_or_y: str | int | None = None,
        *,
        role: tuple[str, Any] | str | None = None,
        label: Any = None,
        text: Any = None,
        placeholder: Any = None,
        test_id: str | None = None,
        css: str | None = None,
        delta_y: int = 420,
        y: int | None = None,
        amount: int | None = None,
        direction: str | None = None,
        nth: int = 0,
        exact: bool = False,
        say: str | None = None,
        zoom: bool = False,
    ) -> None:
        """Cuộn mượt tới phần tử chỉ định hoặc cuộn trang theo ``delta_y``."""
        clip = self._prepare_clip(say)
        start_wall = time.monotonic()
        bbox: dict[str, float] | None = None
        resolved_css = css or (target_or_y if isinstance(target_or_y, str) else None)
        if any(v is not None for v in (role, label, text, placeholder, test_id, resolved_css)):
            target = self._resolve_locator(
                role=role,
                label=label,
                text=text,
                placeholder=placeholder,
                test_id=test_id,
                css=resolved_css,
                nth=nth,
                exact=exact,
            )
            try:
                target.evaluate("el => el.scrollIntoView({behavior: 'smooth', block: 'center'})")
            except Exception:
                target.scroll_into_view_if_needed()
            self.page.wait_for_timeout(480)
            raw_box = target.bounding_box()
            if raw_box:
                bbox = {
                    "x": round(float(raw_box["x"]), 2),
                    "y": round(float(raw_box["y"]), 2),
                    "width": round(float(raw_box["width"]), 2),
                    "height": round(float(raw_box["height"]), 2),
                }
        else:
            dy = delta_y
            if isinstance(target_or_y, int):
                dy = target_or_y
            elif y is not None:
                dy = y
            elif amount is not None:
                dy = amount
            elif direction == "up":
                dy = -abs(delta_y)
            elif direction == "top":
                dy = -20000
            elif direction == "bottom":
                dy = 20000
            self.page.evaluate("(offset) => window.scrollBy({top: offset, behavior: 'smooth'})", dy)
            self.page.wait_for_timeout(480)

        self._finish_step(
            action="scroll",
            step_start_wall=start_wall,
            clip=clip,
            zoom=zoom,
            bbox=bbox,
        )

    def wait_for(
        self,
        selector: str | None = None,
        *,
        role: tuple[str, Any] | str | None = None,
        label: Any = None,
        text: Any = None,
        placeholder: Any = None,
        test_id: str | None = None,
        css: str | None = None,
        url: str | None = None,
        seconds: float | None = None,
        ms: int | None = None,
        nth: int = 0,
        exact: bool = False,
        timeout_ms: int = 10000,
        timeout: int | None = None,
        say: str | None = None,
    ) -> None:
        """Chờ tới khi phần tử xuất hiện trên màn hình (hoặc URL / khoảng thời gian ngắn)."""
        clip = self._prepare_clip(say)
        start_wall = time.monotonic()
        effective_timeout = timeout if timeout is not None else timeout_ms
        resolved_css = css or selector
        if any(v is not None for v in (role, label, text, placeholder, test_id, resolved_css)):
            self._resolve_locator(
                role=role,
                label=label,
                text=text,
                placeholder=placeholder,
                test_id=test_id,
                css=resolved_css,
                nth=nth,
                exact=exact,
                timeout_ms=effective_timeout,
            )
        elif url is not None:
            self.page.wait_for_url(f"**{url}**", timeout=effective_timeout)
        elif seconds is not None:
            self.page.wait_for_timeout(int(round(seconds * 1000)))
        elif ms is not None:
            self.page.wait_for_timeout(ms)
        self._finish_step(
            action="wait_for",
            step_start_wall=start_wall,
            clip=clip,
            zoom=False,
            bbox=None,
            min_silent_sec=0.25,
        )

    def highlight(
        self,
        selector: str | None = None,
        *,
        role: tuple[str, Any] | str | None = None,
        label: Any = None,
        text: Any = None,
        placeholder: Any = None,
        test_id: str | None = None,
        css: str | None = None,
        nth: int = 0,
        exact: bool = False,
        say: str | None = None,
        zoom: bool = False,
    ) -> None:
        """Khoanh khung sáng quanh phần tử và trỏ chuột tới đó mà không bấm."""
        clip = self._prepare_clip(say)
        target = self._resolve_locator(
            role=role,
            label=label,
            text=text,
            placeholder=placeholder,
            test_id=test_id,
            css=css or selector,
            nth=nth,
            exact=exact,
        )
        bbox = self._scroll_and_measure(target)
        start_wall = time.monotonic()
        self._glide_cursor_to(bbox)
        if bbox is not None:
            self.page.evaluate("(rect) => window.__caveShowHighlight && window.__caveShowHighlight(rect)", bbox)
        try:
            self._finish_step(
                action="highlight",
                step_start_wall=start_wall,
                clip=clip,
                zoom=zoom,
                bbox=bbox,
            )
        finally:
            try:
                self.page.evaluate("() => window.__caveClearHighlight && window.__caveClearHighlight()")
            except Exception:
                pass

    def pause(self, seconds: float = 0.6, *, say: str | None = None) -> None:
        """Dừng giữ khung hình trong ``seconds`` giây."""
        clip = self._prepare_clip(say)
        start_wall = time.monotonic()
        self._finish_step(
            action="pause",
            step_start_wall=start_wall,
            clip=clip,
            zoom=False,
            bbox=None,
            min_silent_sec=seconds,
        )


def record_session(
    loaded: LoadedSession,
    config: StackConfig,
    scratch_dir: Path,
    *,
    draft: bool = False,
) -> RecordingResult:
    """Sinh trước giọng đọc rồi quay toàn bộ kịch bản bằng Playwright Chromium."""
    scratch_dir.mkdir(parents=True, exist_ok=True)
    raw_video_dir = scratch_dir / "raw_video"
    raw_video_dir.mkdir(parents=True, exist_ok=True)

    static_texts = collect_static_narrations(loaded.steps_fn)
    if static_texts:
        print(
            f"[tts] Đang chuẩn bị {len(static_texts)} câu thoại ({'nháp' if draft else 'HoaiMyNeural'})...",
            flush=True,
        )
        prewarm_narrations(static_texts, draft=draft)

    session = loaded.session
    vp_width, vp_height = session.viewport
    rec_width, rec_height = session.record_size

    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True)
        storage_state = None
        if session.login:
            print(f"[recorder] Đang chuẩn bị phiên đăng nhập giả {session.login!r}...", flush=True)
            storage_state = _prepare_login_storage_state(browser, config, session.login)

        ctx_kwargs: dict[str, Any] = {
            "viewport": {"width": vp_width, "height": vp_height},
            "device_scale_factor": session.scale_factor,
            "locale": "vi-VN",
            "timezone_id": "Asia/Ho_Chi_Minh",
            "record_video_dir": str(raw_video_dir),
            "record_video_size": {"width": rec_width, "height": rec_height},
        }
        if session.device == "mobile":
            ctx_kwargs["is_mobile"] = True
            ctx_kwargs["has_touch"] = True
        if storage_state is not None:
            ctx_kwargs["storage_state"] = storage_state

        context = browser.new_context(**ctx_kwargs)
        context.add_init_script(OVERLAY_INIT_SCRIPT)
        _attach_gateway_stub(context)

        page = context.new_page()
        page_errors: list[str] = []
        page.on("pageerror", lambda err: page_errors.append(str(err)))

        # Mở sẵn màn hình gốc của ứng dụng trước khi bấm máy bước 1 để không bị khung trắng about:blank.
        initial_path = "/" if (session.app == "shop" or session.login) else "/login/"
        base_url = config.app_base_url(session.app)
        page.goto(f"{base_url}{initial_path}", wait_until="networkidle")
        page.wait_for_timeout(300)

        steps_start_wall = time.monotonic()
        runner = LiveStepRunner(page=page, session=session, config=config, draft=draft)
        print(f"[recorder] Đang quay {session.code} — {session.title} ({vp_width}x{vp_height})...", flush=True)
        loaded.steps_fn(runner)

        if not session.internal:
            html_snapshot = page.content()
            for forbidden_field in ("landed_unit_cost", "purchase_rate"):
                if forbidden_field in html_snapshot:
                    raise RuntimeError(
                        f"Phát hiện trường giá vốn {forbidden_field!r} trên DOM video công khai {session.code}!"
                    )

        page.wait_for_timeout(350)
        close_wall = time.monotonic()
        video_obj = page.video
        if video_obj is None:
            raise RuntimeError("Playwright không trả đối tượng video.")
        context.close()
        raw_webm = Path(video_obj.path())
        browser.close()

    if page_errors:
        print(f"[recorder] Cảnh báo lỗi JS trên trang (không chặn xuất): {page_errors[:2]}", flush=True)

    webm_duration = probe_media_duration(raw_webm)

    def _to_raw_video_sec(wall_ts: float) -> float:
        return max(0.0, webm_duration - (close_wall - wall_ts))

    trim_start_sec = round(_to_raw_video_sec(steps_start_wall), 3)
    main_duration_sec = round(max(0.5, webm_duration - trim_start_sec), 3)

    final_steps: list[RecordedStep] = []
    for item in runner.recorded_wall_steps:
        start_sec = round(max(0.0, _to_raw_video_sec(item["start_wall"]) - trim_start_sec), 3)
        end_sec = round(max(start_sec + 0.15, _to_raw_video_sec(item["end_wall"]) - trim_start_sec), 3)
        end_sec = min(end_sec, main_duration_sec)
        final_steps.append(
            RecordedStep(
                index=item["index"],
                action=item["action"],
                say=item["say"],
                start_sec=start_sec,
                end_sec=end_sec,
                audio_path=item["audio_path"],
                audio_duration_sec=item["audio_duration_sec"],
                zoom=item["zoom"],
                bbox=item["bbox"],
            )
        )

    metadata_path = scratch_dir / "recording.json"
    metadata_payload = {
        "session": asdict(session),
        "raw_video_path": str(raw_webm),
        "webm_duration_sec": round(webm_duration, 3),
        "trim_start_sec": trim_start_sec,
        "main_duration_sec": main_duration_sec,
        "viewport": [vp_width, vp_height],
        "record_size": [rec_width, rec_height],
        "scale_factor": session.scale_factor,
        "steps": [asdict(st) for st in final_steps],
    }
    metadata_path.write_text(json.dumps(metadata_payload, ensure_ascii=False, indent=2), encoding="utf-8")

    return RecordingResult(
        raw_video_path=raw_webm,
        metadata_path=metadata_path,
        trim_start_sec=trim_start_sec,
        main_duration_sec=main_duration_sec,
        viewport=session.viewport,
        record_size=session.record_size,
        scale_factor=session.scale_factor,
        steps=final_steps,
    )
