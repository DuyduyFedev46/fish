#!/usr/bin/env python3
"""E2E EI-1: cài trang quản lý ERP thành app (AC1–AC8, 02c-giao-viec.md lô E1).

Chạy trên bản build MOCK bật cờ staging:
  cd erp-console && rm -rf out .next && NEXT_PUBLIC_USE_MOCK=1 NEXT_PUBLIC_PWA_MODE=staging npm run build
  SHOTS=<thư mục ảnh> python3 e2e/erp_install_app.py            # tự mở cổng 3101 (cổng bận thì dừng, không kill)
  PORT=0 SHOTS=<thư mục ảnh> python3 e2e/erp_install_app.py     # cổng ngẫu nhiên rảnh, tránh đụng tiến trình khác
"""

import http.server
import json
import os
import re
import socket
import sys
import threading
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from e2e_support import finish  # noqa: E402

ERP_ROOT = HERE.parent
OUT_DIR = Path(os.environ.get("OUT_DIR", str(ERP_ROOT / "out"))).resolve()
SHOTS = Path(os.environ.get("SHOTS", "/tmp/erp-install-shots")).resolve()
OWNER_USER = os.environ.get("ERP_OWNER_USER", "loc")
OWNER_PASSWORD = os.environ.get("ERP_OWNER_PASSWORD", "demo1234")

UA_IOS_SAFARI = (
    "Mozilla/5.0 (iPhone; CPU iPhone OS 17_5 like Mac OS X) AppleWebKit/605.1.15 "
    "(KHTML, like Gecko) Version/17.5 Mobile/15E148 Safari/604.1"
)
UA_ANDROID_CHROME = (
    "Mozilla/5.0 (Linux; Android 14; Pixel 7) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/126.0.0.0 Mobile Safari/537.36"
)
UA_DESKTOP_CHROME = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
)
UA_DESKTOP_FIREFOX = "Mozilla/5.0 (X11; Ubuntu; Linux x86_64; rv:127.0) Gecko/20100101 Firefox/127.0"

BEFORE_INSTALL_PROMPT_INIT_SCRIPT = """
(() => {
  window.__testInstallPromptCalls = 0;
  const origAdd = window.addEventListener.bind(window);
  let fired = false;
  const fire = () => {
    if (fired) return;
    fired = true;
    const ev = new Event("beforeinstallprompt", { cancelable: true });
    ev.prompt = () => {
      window.__testInstallPromptCalls = (window.__testInstallPromptCalls || 0) + 1;
      return Promise.resolve();
    };
    ev.userChoice = Promise.resolve({ outcome: "accepted", platform: "web" });
    window.dispatchEvent(ev);
  };
  window.addEventListener = function (type, listener, options) {
    const res = origAdd(type, listener, options);
    if (type === "beforeinstallprompt") {
      setTimeout(fire, 0);
    }
    return res;
  };
})();
"""

STANDALONE_INIT_SCRIPT = """
(() => {
  const orig = window.matchMedia ? window.matchMedia.bind(window) : null;
  window.matchMedia = (query) => {
    if (typeof query === "string" && query.includes("display-mode") && query.includes("standalone")) {
      return {
        matches: true,
        media: query,
        onchange: null,
        addListener: () => {},
        removeListener: () => {},
        addEventListener: () => {},
        removeEventListener: () => {},
        dispatchEvent: () => false,
      };
    }
    return orig ? orig(query) : {
      matches: false,
      media: query,
      onchange: null,
      addListener: () => {},
      removeListener: () => {},
      addEventListener: () => {},
      removeEventListener: () => {},
      dispatchEvent: () => false,
    };
  };
  try {
    Object.defineProperty(window.navigator, "standalone", { value: true, configurable: true });
  } catch {}
})();
"""


def compile_firebase_glob(pattern: str):
    out = []
    idx = 0
    while idx < len(pattern):
        if pattern.startswith("**", idx):
            out.append(".*")
            idx += 2
        elif pattern[idx] == "*":
            out.append("[^/]*")
            idx += 1
        else:
            out.append(re.escape(pattern[idx]))
            idx += 1
    return re.compile("^" + "".join(out) + "$")


def load_firebase_rules():
    fb_path = ERP_ROOT / "firebase.staging.json"
    raw = json.loads(fb_path.read_text(encoding="utf-8"))
    blocks = raw.get("hosting", {}).get("headers", [])
    return [(compile_firebase_glob(b["source"]), b["headers"]) for b in blocks]


FIREBASE_RULES = load_firebase_rules()
STAGING_CLOUD_API = "https://cangca-api-staging-675411800433.asia-southeast1.run.app"


class StaticServerController:
    def __init__(self, directory: Path, port: int):
        self.directory = directory
        self.requested_port = port
        self.actual_port = port
        self.offline = False
        self._server = None

    def start(self):
        if self._server is not None:
            return
        controller = self

        class Handler(http.server.SimpleHTTPRequestHandler):
            extensions_map = {
                **http.server.SimpleHTTPRequestHandler.extensions_map,
                ".webmanifest": "application/manifest+json; charset=utf-8",
            }

            def __init__(self, *args, **kwargs):
                super().__init__(*args, directory=str(controller.directory), **kwargs)

            def log_message(self, *args):
                pass

            def do_GET(self):
                if controller.offline:
                    self.close_connection = True
                    return
                raw_path = self.path.split("?", 1)[0]
                candidate = controller.directory / raw_path.lstrip("/")
                if not raw_path.endswith("/") and candidate.is_dir() and (candidate / "index.html").is_file():
                    qs = ("?" + self.path.split("?", 1)[1]) if "?" in self.path else ""
                    self.send_response(308)
                    self.send_header("Location", raw_path + "/" + qs)
                    self.end_headers()
                    return
                super().do_GET()

            def end_headers(self):
                clean_path = self.path.split("?", 1)[0]
                for regex, hdrs in FIREBASE_RULES:
                    if regex.match(clean_path):
                        for h in hdrs:
                            val = h["value"].replace(STAGING_CLOUD_API, "http://localhost:8000")
                            if h["key"].lower() == "content-type":
                                continue
                            self.send_header(h["key"], val)
                super().end_headers()

        class QuietThreadingServer(http.server.ThreadingHTTPServer):
            request_queue_size = 256
            daemon_threads = True
            allow_reuse_address = True

            def handle_error(self, request, client_address):
                pass

        self._server = QuietThreadingServer(("127.0.0.1", self.requested_port), Handler)
        self.actual_port = self._server.server_address[1]
        threading.Thread(target=self._server.serve_forever, daemon=True).start()

    def stop(self):
        if self._server is not None:
            self._server.shutdown()
            self._server.server_close()
            self._server = None


def is_port_in_use(port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.settimeout(0.5)
        return sock.connect_ex(("127.0.0.1", port)) == 0


def wait_fonts(page):
    page.wait_for_function("() => document.fonts.status === 'loaded'")


def sign_in(page, base_url: str, username: str = OWNER_USER, password: str = OWNER_PASSWORD):
    page.goto(base_url + "/login/")
    page.wait_for_load_state("networkidle")
    page.get_by_label("Tài khoản").fill(username)
    page.get_by_label("Mật khẩu").fill(password)
    page.get_by_role("button", name="Đăng nhập").click()


def read_cache_state(page):
    return page.evaluate(
        """async () => {
          const keys = await caches.keys();
          const map = {};
          for (const key of keys) {
            const cache = await caches.open(key);
            const reqs = await cache.keys();
            map[key] = reqs.map((r) => new URL(r.url).pathname).sort();
          }
          return map;
        }"""
    )


def check_tap_targets_360(page):
    return page.evaluate(
        """() => [...document.querySelectorAll('[data-testid="install-prompt"] button, [data-testid="install-prompt"] a, [data-testid="install-app-screen"] button, [data-testid="install-app-screen"] a')]
          .filter((el) => {
            const rect = el.getBoundingClientRect();
            const style = getComputedStyle(el);
            return rect.width > 0 && rect.height > 0 && style.visibility !== 'hidden' && (rect.width < 44 || rect.height < 44);
          })
          .map((el) => `${(el.getAttribute('aria-label') || el.textContent || '').trim()}:${Math.round(el.getBoundingClientRect().width)}x${Math.round(el.getBoundingClientRect().height)}`)"""
    )


def main():
    if not (OUT_DIR / "index.html").is_file():
        print(f"Không thấy bản build tĩnh tại {OUT_DIR} — chạy npm run build trước.", file=sys.stderr)
        sys.exit(2)

    SHOTS.mkdir(parents=True, exist_ok=True)
    explicit_base = os.environ.get("BASE", "").strip()
    server_ctrl = None

    if explicit_base:
        base_url = explicit_base.rstrip("/")
    else:
        port = int(os.environ.get("PORT", "3101"))
        if port != 0 and is_port_in_use(port):
            print(
                f"Cổng {port} đang bận bởi tiến trình khác — dừng kịch bản (không kill tiến trình theo AGENTS.md).",
                file=sys.stderr,
            )
            sys.exit(2)
        server_ctrl = StaticServerController(OUT_DIR, port)
        server_ctrl.start()
        base_url = f"http://localhost:{server_ctrl.actual_port}"

    results = []
    console_errors = []

    def record(label: str, passed: bool, detail: str = ""):
        results.append((label, bool(passed), detail))

    def attach_error_watch(page):
        page.on("console", lambda msg: msg.type == "error" and console_errors.append(msg.text))
        page.on("pageerror", lambda exc: console_errors.append(str(exc)))

    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(headless=True)

            # 1. 360 px, UA iPhone Safari: /login/ có thanh "Cài đặt", bấm -> /install-app/ mở thẻ iPhone (Safari) khi chưa đăng nhập.
            ctx1 = browser.new_context(
                viewport={"width": 360, "height": 740},
                user_agent=UA_IOS_SAFARI,
                is_mobile=True,
                has_touch=True,
                device_scale_factor=2,
                reduced_motion="reduce",
            )
            page1 = ctx1.new_page()
            attach_error_watch(page1)
            page1.goto(base_url + "/login/")
            page1.wait_for_load_state("networkidle")
            bar1 = page1.get_by_test_id("install-prompt")
            expect(bar1).to_be_visible()
            install_btn1 = bar1.get_by_role("button", name="Cài đặt", exact=True)
            expect(install_btn1).to_be_visible()
            sw_login_360 = page1.evaluate("() => document.documentElement.scrollWidth")
            small_360_bar = check_tap_targets_360(page1)
            wait_fonts(page1)
            page1.screenshot(path=str(SHOTS / "ei1-login-install-bar-360.png"))
            record(
                "Ca 1a: 360px iPhone Safari /login/ hiện thanh Cài đặt, vùng bấm >= 44px, không cuộn ngang",
                sw_login_360 <= 360 and not small_360_bar,
                f"scrollWidth={sw_login_360}, small={small_360_bar}",
            )
            install_btn1.click()
            page1.wait_for_url("**/install-app/")
            ios_tab = page1.get_by_role("tab", name="iPhone (Safari)")
            android_tab = page1.get_by_role("tab", name="Android (Chrome)")
            expect(ios_tab).to_have_attribute("aria-selected", "true")
            expect(android_tab).to_have_attribute("aria-selected", "false")
            expect(page1.get_by_test_id("ios-install-guide")).to_be_visible()
            sw_guide_360 = page1.evaluate("() => document.documentElement.scrollWidth")
            small_360_guide = check_tap_targets_360(page1)
            wait_fonts(page1)
            page1.screenshot(path=str(SHOTS / "ei1-install-guide-ios-360.png"))
            record(
                "Ca 1b: bấm Cài đặt trên iPhone mở /install-app/ khi chưa đăng nhập, thẻ 'iPhone (Safari)' đang chọn, không cuộn ngang",
                "/install-app/" in page1.url and sw_guide_360 <= 360 and not small_360_guide,
                f"url={page1.url}, scrollWidth={sw_guide_360}, small={small_360_guide}",
            )
            ctx1.close()

            # 2. 360 px, UA Android Chrome + beforeinstallprompt giả: bấm "Cài đặt" gọi prompt(); /install-app/ mở thẻ Android (Chrome).
            ctx2 = browser.new_context(
                viewport={"width": 360, "height": 740},
                user_agent=UA_ANDROID_CHROME,
                is_mobile=True,
                has_touch=True,
                device_scale_factor=2,
                reduced_motion="reduce",
            )
            ctx2.add_init_script(BEFORE_INSTALL_PROMPT_INIT_SCRIPT)
            page2 = ctx2.new_page()
            attach_error_watch(page2)
            page2.goto(base_url + "/login/")
            page2.wait_for_load_state("networkidle")
            bar2 = page2.get_by_test_id("install-prompt")
            expect(bar2).to_have_attribute("data-variant", "native_install")
            bar2.get_by_role("button", name="Cài đặt", exact=True).click()
            page2.wait_for_function("() => window.__testInstallPromptCalls === 1")
            calls_android = page2.evaluate("() => window.__testInstallPromptCalls")
            record("Ca 2a: 360px Android Chrome bấm Cài đặt gọi prompt()", calls_android == 1, str(calls_android))

            page2.goto(base_url + "/install-app/")
            page2.wait_for_load_state("networkidle")
            expect(page2.get_by_role("tab", name="Android (Chrome)")).to_have_attribute("aria-selected", "true")
            expect(page2.get_by_test_id("android-install-guide")).to_be_visible()
            wait_fonts(page2)
            page2.screenshot(path=str(SHOTS / "ei1-install-guide-android-360.png"))
            record(
                "Ca 2b: 360px Android Chrome mở /install-app/ chọn sẵn thẻ 'Android (Chrome)'",
                page2.get_by_role("tab", name="Android (Chrome)").get_attribute("aria-selected") == "true",
            )
            ctx2.close()

            # 3. 1280 px, UA Chrome máy tính + sự kiện giả: đăng nhập Chủ -> thanh nằm trên Topbar, không đè menu trái; bấm Cài đặt -> prompt().
            ctx3 = browser.new_context(
                viewport={"width": 1280, "height": 800},
                user_agent=UA_DESKTOP_CHROME,
                reduced_motion="reduce",
            )
            ctx3.add_init_script(BEFORE_INSTALL_PROMPT_INIT_SCRIPT)
            page3 = ctx3.new_page()
            attach_error_watch(page3)
            sign_in(page3, base_url)
            page3.wait_for_url("**/overview/")
            page3.wait_for_load_state("networkidle")
            expect(page3.locator(".tile[data-kpi=revenue]")).to_be_visible()
            bar3 = page3.get_by_test_id("install-prompt")
            expect(bar3).to_be_visible()
            expect(bar3).to_have_attribute("data-variant", "native_install")
            wait_fonts(page3)
            page3.screenshot(path=str(SHOTS / "ei1-shell-install-bar-1280.png"))
            geom = page3.evaluate(
                """() => {
                  const bar = document.querySelector('[data-testid="install-prompt"]').getBoundingClientRect();
                  const topbar = document.querySelector('.topbar').getBoundingClientRect();
                  const sidebar = document.querySelector('#rail-left').getBoundingClientRect();
                  return {
                    barBottom: Math.round(bar.bottom),
                    topbarTop: Math.round(topbar.top),
                    barLeft: Math.round(bar.left),
                    sidebarRight: Math.round(sidebar.right),
                    barHeight: Math.round(bar.height),
                    scrollWidth: document.documentElement.scrollWidth,
                  };
                }"""
            )
            record(
                "Ca 3a: 1280px Chrome máy tính sau đăng nhập: thanh nằm trên Topbar, bên phải Sidebar (không đè menu trái), không cuộn ngang",
                geom["barBottom"] <= geom["topbarTop"] + 1
                and geom["barLeft"] >= geom["sidebarRight"] - 1
                and geom["scrollWidth"] <= 1280,
                str(geom),
            )
            bar3.get_by_role("button", name="Cài đặt", exact=True).click()
            page3.wait_for_function("() => window.__testInstallPromptCalls === 1")
            calls_desktop = page3.evaluate("() => window.__testInstallPromptCalls")
            record("Ca 3b: 1280px Chrome máy tính bấm Cài đặt gọi prompt()", calls_desktop == 1, str(calls_desktop))
            ctx3.close()

            # 4 & 5 & 7. 1280 px, UA Firefox máy tính (không sự kiện): không có nút "Cài đặt", có liên kết "Xem cách cài" tới /install-app/;
            # kiểm trang /install-app/ 1280px, kiểm ẩn khi in, và bấm X nhớ mãi qua tải lại & đăng nhập lại.
            ctx4 = browser.new_context(
                viewport={"width": 1280, "height": 800},
                user_agent=UA_DESKTOP_FIREFOX,
                reduced_motion="reduce",
            )
            ctx4.add_init_script("window.print = () => {};")
            page4 = ctx4.new_page()
            attach_error_watch(page4)
            page4.goto(base_url + "/login/")
            page4.wait_for_load_state("networkidle")
            bar4 = page4.get_by_test_id("install-prompt")
            expect(bar4).to_be_visible()
            expect(bar4).to_have_attribute("data-variant", "guide_text")
            no_install_btn = bar4.get_by_role("button", name="Cài đặt").count() == 0
            guide_link = bar4.get_by_role("link", name="Xem cách cài")
            expect(guide_link).to_be_visible()
            wait_fonts(page4)
            page4.screenshot(path=str(SHOTS / "ei1-login-firefox-1280.png"))
            record(
                "Ca 4a: 1280px Firefox máy tính không hiện nút 'Cài đặt', hiện liên kết 'Xem cách cài' tới /install-app/",
                no_install_btn and guide_link.get_attribute("href") == "/install-app/",
            )
            guide_link.click()
            page4.wait_for_url("**/install-app/")
            expect(page4.get_by_test_id("desktop-install-note")).to_be_visible()
            expect(page4.get_by_role("tab", name="iPhone (Safari)")).to_be_visible()
            expect(page4.get_by_role("tab", name="Android (Chrome)")).to_be_visible()
            sw_guide_1280 = page4.evaluate("() => document.documentElement.scrollWidth")
            wait_fonts(page4)
            page4.screenshot(path=str(SHOTS / "ei1-install-guide-1280.png"))
            record(
                "Ca 4b: 1280px /install-app/ hiện ghi chú máy tính và đủ 2 thẻ hướng dẫn, không cuộn ngang",
                sw_guide_1280 <= 1280,
                f"scrollWidth={sw_guide_1280}",
            )

            # Ca 7: đăng nhập -> /print/label/?note=32 không có thanh; emulate_media(media="print") ở trang console -> thanh ẩn.
            sign_in(page4, base_url)
            page4.wait_for_url("**/overview/")
            page4.wait_for_load_state("networkidle")
            expect(page4.get_by_test_id("install-prompt")).to_be_visible()
            page4.emulate_media(media="print")
            hidden_on_print = not page4.get_by_test_id("install-prompt").is_visible()
            page4.emulate_media(media="screen")
            expect(page4.get_by_test_id("install-prompt")).to_be_visible()

            page4.goto(base_url + "/print/label/?note=32")
            page4.wait_for_load_state("networkidle")
            no_bar_on_label = page4.get_by_test_id("install-prompt").count() == 0
            record(
                "Ca 7: /print/label/?note=32 không có thanh Cài đặt; emulate_media('print') ở trang console ẩn thanh",
                no_bar_on_label and hidden_on_print,
                f"no_bar_on_label={no_bar_on_label}, hidden_on_print={hidden_on_print}",
            )

            # Ca 5: bấm X -> thanh mất, tải lại và đăng xuất / đăng nhập lại vẫn mất (nhớ theo máy).
            page4.goto(base_url + "/overview/")
            page4.wait_for_load_state("networkidle")
            bar4_ov = page4.get_by_test_id("install-prompt")
            expect(bar4_ov).to_be_visible()
            bar4_ov.get_by_role("button", name="Đóng gợi ý cài app").click()
            expect(bar4_ov).to_have_count(0)
            page4.reload()
            page4.wait_for_load_state("networkidle")
            gone_after_reload = page4.get_by_test_id("install-prompt").count() == 0
            page4.locator(".avatar-btn").click()
            page4.get_by_role("menuitem", name="Đăng xuất").click()
            page4.wait_for_url("**/login/")
            gone_on_login = page4.get_by_test_id("install-prompt").count() == 0
            sign_in(page4, base_url)
            page4.wait_for_url("**/overview/")
            page4.wait_for_load_state("networkidle")
            gone_after_relogin = page4.get_by_test_id("install-prompt").count() == 0
            stored_keys = page4.evaluate(
                "() => Object.keys(JSON.parse(localStorage.getItem('erp_install_prompt_v1') || '{}')).sort()"
            )
            record(
                "Ca 5: bấm X ẩn thanh ngay, tải lại / đăng xuất / đăng nhập lại vẫn ẩn, khoá lưu chỉ có dismissed_at & installed",
                gone_after_reload and gone_on_login and gone_after_relogin and stored_keys == ["dismissed_at", "installed"],
                f"reload={gone_after_reload}, login={gone_on_login}, relogin={gone_after_relogin}, keys={stored_keys}",
            )
            ctx4.close()

            # 6. Giả display-mode: standalone -> không có thanh; /install-app/ báo đang mở trong app.
            ctx6 = browser.new_context(
                viewport={"width": 360, "height": 740},
                user_agent=UA_IOS_SAFARI,
                is_mobile=True,
                has_touch=True,
                reduced_motion="reduce",
            )
            ctx6.add_init_script(STANDALONE_INIT_SCRIPT)
            page6 = ctx6.new_page()
            attach_error_watch(page6)
            page6.goto(base_url + "/login/")
            page6.wait_for_load_state("networkidle")
            no_bar_standalone = page6.get_by_test_id("install-prompt").count() == 0
            launched_flag = page6.evaluate("() => localStorage.getItem('erp_app_launched_v1')")
            page6.goto(base_url + "/install-app/")
            page6.wait_for_load_state("networkidle")
            expect(page6.get_by_role("heading", name="Bạn đang mở trong app")).to_be_visible()
            record(
                "Ca 6: display-mode standalone ẩn thanh Cài đặt, ghi erp_app_launched_v1='1' và /install-app/ báo 'Bạn đang mở trong app'",
                no_bar_standalone and launched_flag == "1",
                f"no_bar={no_bar_standalone}, launched={launched_flag}",
            )
            ctx6.close()

            # 6b. Kiểm giao diện tối (dark mode) ở 360 px và 1280 px: không cuộn ngang, màu chữ/nền đọc từ token dark.
            ctx_dark = browser.new_context(
                viewport={"width": 360, "height": 740},
                user_agent=UA_IOS_SAFARI,
                color_scheme="dark",
                is_mobile=True,
                has_touch=True,
                reduced_motion="reduce",
            )
            page_dark = ctx_dark.new_page()
            attach_error_watch(page_dark)
            page_dark.goto(base_url + "/login/")
            page_dark.wait_for_load_state("networkidle")
            expect(page_dark.get_by_test_id("install-prompt")).to_be_visible()
            dark_scheme = page_dark.evaluate("() => getComputedStyle(document.documentElement).colorScheme")
            sw_dark_360 = page_dark.evaluate("() => document.documentElement.scrollWidth")
            wait_fonts(page_dark)
            page_dark.screenshot(path=str(SHOTS / "ei1-login-dark-360.png"))
            record(
                "Ca 6b: chế độ tối (dark mode) 360px hiển thị thanh Cài đặt đúng token dark, không cuộn ngang",
                "dark" in dark_scheme and sw_dark_360 <= 360,
                f"colorScheme={dark_scheme}, scrollWidth={sw_dark_360}",
            )
            ctx_dark.close()

            # 8, 9, 10. Lớp chạy nền (Cache Storage sau khi duyệt Tổng quan, Đơn, Kho & sau Đăng xuất), Mất mạng -> "Mất kết nối", và CDP Installability.
            ctx8 = browser.new_context(
                viewport={"width": 1280, "height": 800},
                user_agent=UA_DESKTOP_CHROME,
                reduced_motion="reduce",
            )
            page8 = ctx8.new_page()
            attach_error_watch(page8)
            page8.goto(base_url + "/login/")
            page8.wait_for_load_state("networkidle")
            page8.wait_for_function("() => navigator.serviceWorker && navigator.serviceWorker.ready")
            page8.reload()
            page8.wait_for_load_state("networkidle")
            page8.wait_for_function("() => Boolean(navigator.serviceWorker && navigator.serviceWorker.controller)")

            cdp = ctx8.new_cdp_session(page8)
            install_errors = cdp.send("Page.getInstallabilityErrors").get("installabilityErrors", [])
            record(
                "Ca 10: CDP Page.getInstallabilityErrors trả rỗng ở /login/ (Installable, AC8)",
                install_errors == [],
                str(install_errors),
            )

            sign_in(page8, base_url)
            page8.wait_for_url("**/overview/")
            for nav_path in ("/overview/", "/orders/", "/inventory/"):
                page8.goto(base_url + nav_path)
                page8.wait_for_load_state("networkidle")

            caches_before_logout = read_cache_state(page8)
            expected_caches = {"erp-offline-v1": ["/brand/icon-192.png", "/offline/"]}
            record(
                "Ca 8a: sau khi duyệt Tổng quan, Đơn, Kho: Cache Storage chỉ có erp-offline-v1 với đúng /offline/ và /brand/icon-192.png",
                caches_before_logout == expected_caches,
                str(caches_before_logout),
            )

            # Bấm Đăng xuất -> endSession() gọi clearAppCaches() -> reprecache đúng 2 mục, không có kho lạ.
            page8.locator(".avatar-btn").click()
            page8.get_by_role("menuitem", name="Đăng xuất").click()
            page8.wait_for_url("**/login/")
            page8.wait_for_function(
                """async () => {
                  const keys = await caches.keys();
                  if (keys.length !== 1 || keys[0] !== 'erp-offline-v1') return false;
                  const c = await caches.open('erp-offline-v1');
                  return (await c.keys()).length === 2;
                }"""
            )
            caches_after_logout = read_cache_state(page8)
            record(
                "Ca 8b: sau khi Đăng xuất: Cache Storage được xoá và chỉ nạp lại đúng 2 tệp tĩnh, không còn dữ liệu phiên",
                caches_after_logout == expected_caches,
                str(caches_after_logout),
            )

            # Ca 9: mất mạng rồi điều hướng /orders/ -> hiện "Mất kết nối", không trắng trang.
            ctx8.set_offline(True)
            if server_ctrl is not None:
                server_ctrl.offline = True
            try:
                page8.goto(base_url + "/orders/", wait_until="load", timeout=10000)
                offline_body = page8.inner_text("body")
                wait_fonts_ok = True
            except Exception as exc:
                offline_body = f"ERROR:{exc}"
                wait_fonts_ok = False
            page8.screenshot(path=str(SHOTS / "ei1-offline-1280.png"))
            if server_ctrl is not None:
                server_ctrl.offline = False
            ctx8.set_offline(False)
            record(
                "Ca 9: mất mạng điều hướng /orders/ hiện trang 'Mất kết nối', không trắng trang",
                wait_fonts_ok and "Mất kết nối" in offline_body,
                offline_body[:200],
            )
            ctx8.close()

            browser.close()
    finally:
        if server_ctrl is not None:
            server_ctrl.stop()

    relevant_errors = [
        err
        for err in console_errors
        if "net::ERR" not in err
        and "Failed to load resource" not in err
        and "Failed to fetch RSC payload" not in err
    ]
    record("Không có lỗi console/pageerror ngoài ca cắt mạng cố ý", not relevant_errors, str(relevant_errors[:5]))

    for label, passed, detail in results:
        prefix = "PASS " if passed else "FAIL "
        suffix = "" if passed or not detail else f" -> {detail}"
        print(f"{prefix}{label}{suffix}", flush=True)
    finish(results)


if __name__ == "__main__":
    main()
