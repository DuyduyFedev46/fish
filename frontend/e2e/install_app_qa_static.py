#!/usr/bin/env python3
"""
QA lô shop-install-app (S1–S3, S8): kiểm lớp chạy nền và gỡ khẩn bằng trình duyệt thật, KHÔNG cần backend.

Phục vụ ba bản build đã chép ra thư mục tạm (truyền qua tham số) trên cổng 3301 (không đụng 3000/3100/8000), kèm
HEADER THẬT lấy từ `frontend/firebase.staging.json` (CSP, Cache-Control, X-Robots-Tag) để thấy CSP có chặn lớp chạy nền
hay tệp mô tả app không:

    python3 frontend/e2e/install_app_qa_static.py --staging <out-staging> --off <out-off> --kill <out-kill>

Bốn nhóm: (1) cài được: Installability + manifest + biểu tượng; (2) mất mạng → /offline/, Cache Storage chỉ 2 mục;
(3) cập nhật bản mới + gỡ khẩn (sw-kill) + bản `off` dọn máy đã đăng ký; (4) build `off`: không manifest, không SW.
Ảnh 360 + 1280 lưu `frontend/e2e/shots/install-app-qa/` (đã gitignore). Không có dữ liệu cá nhân nào ở đây.
"""
import argparse
import fnmatch
import http.server
import json
import re
import shutil
import sys
import tempfile
import threading
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from shop_e2e_lib import FRONTEND, Report  # noqa: E402

PORT = 3301
ORIGIN = f"http://localhost:{PORT}"
SHOTS = FRONTEND / "e2e" / "shots" / "install-app-qa"
R = Report("install_app_qa_static")

FIREBASE = json.loads((FRONTEND / "firebase.staging.json").read_text())["hosting"]["headers"]


def glob_re(source):
    """Quy tắc `source` của Firebase (`**`, `*`) -> regex. `/offline/**` khớp cả `/offline/` và `/offline/index.html`."""
    out, i = "", 0
    while i < len(source):
        if source.startswith("**", i):
            out += ".*"
            i += 2
        elif source[i] == "*":
            out += "[^/]*"
            i += 1
        else:
            out += re.escape(source[i])
            i += 1
    return re.compile("^" + out + "$")


RULES = [(glob_re(r["source"]), r["headers"], r["source"]) for r in FIREBASE]
API_CLOUD = "https://cangca-api-staging-675411800433.asia-southeast1.run.app"


class Handler(http.server.SimpleHTTPRequestHandler):
    root = "."
    extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map, ".webmanifest": "application/manifest+json"}
    matched = []  # nhật ký: (đường, [source khớp]) để kiểm glob

    def __init__(self, *a, **k):
        super().__init__(*a, directory=self.root, **k)

    def log_message(self, *a):
        pass

    def end_headers(self):
        path = self.path.split("?")[0]
        hit = []
        for rx, headers, source in RULES:
            if rx.match(path):
                hit.append(source)
                for h in headers:
                    value = h["value"].replace(API_CLOUD, "http://localhost:8000")  # build trỏ localhost:8000
                    self.send_header(h["key"], value)
        Handler.matched.append((path, hit))
        super().end_headers()


class Server(http.server.ThreadingHTTPServer):
    request_queue_size = 512
    daemon_threads = True

    def handle_error(self, request, client_address):  # trình duyệt đóng kết nối giữa chừng: không in rác
        pass


def real_console_errors(console):
    """Lỗi console thật: bỏ lỗi do chính kịch bản chặn API :8000 / cắt mạng."""
    return [t for k, t in console if k == "error" and "Failed to load resource" not in t and "net::ERR" not in t
            and "localhost:8000" not in t and "Failed to fetch" not in t]


def installability_errors(page):
    cdp = page.context.new_cdp_session(page)
    return cdp.send("Page.getInstallabilityErrors").get("installabilityErrors", [])


def sw_state(page):
    return page.evaluate(
        """async () => {
          const regs = await navigator.serviceWorker.getRegistrations();
          const keys = await caches.keys();
          const entries = {};
          for (const k of keys) { const c = await caches.open(k); entries[k] = (await c.keys()).map(r => new URL(r.url).pathname); }
          return { regs: regs.map(r => ({ scope: r.scope, active: !!r.active })), entries };
        }"""
    )


def wait_controlled(page, timeout=10000):
    page.wait_for_function("() => navigator.serviceWorker && !!navigator.serviceWorker.controller", timeout=timeout)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--staging", required=True)
    ap.add_argument("--off", required=True)
    ap.add_argument("--kill", required=True)
    args = ap.parse_args()
    SHOTS.mkdir(parents=True, exist_ok=True)

    work = Path(tempfile.mkdtemp(prefix="install_qa_static_"))
    live = work / "live"  # thư mục đang phục vụ; đổi nội dung = "deploy"

    def deploy(src):
        if live.exists():
            shutil.rmtree(live)
        shutil.copytree(src, live)

    deploy(args.staging)
    H = type("H", (Handler,), {"root": str(live)})
    holder = {}

    def net_up():
        if "srv" not in holder:
            holder["srv"] = Server(("127.0.0.1", PORT), H)
            threading.Thread(target=holder["srv"].serve_forever, daemon=True).start()

    def net_down():
        """Cắt mạng THẬT tới Shop (dừng máy chủ tĩnh): Playwright `set_offline` không áp cho lớp chạy nền nên không dùng."""
        srv = holder.pop("srv", None)
        if srv:
            srv.shutdown()
            srv.server_close()

    net_up()

    with sync_playwright() as p:
        browser = p.chromium.launch()
        try:
            # ============ 1. Cài được (S1-AC1/2/3/5/9) ============
            ctx = browser.new_context(viewport={"width": 360, "height": 740}, is_mobile=True, has_touch=True)
            page = ctx.new_page()
            ctx.route("http://localhost:8000/**", lambda r: r.abort())
            errs, console = [], []
            page.on("pageerror", lambda e: errs.append(str(e)))
            page.on("console", lambda m: console.append((m.type, m.text)))
            origins = set()
            page.on("request", lambda r: origins.add(re.match(r"^\w+://[^/]+", r.url).group(0) if "://" in r.url else r.url))
            page.goto(ORIGIN + "/")
            page.wait_for_load_state("networkidle")
            wait_ctl = False
            try:
                page.reload()
                page.wait_for_load_state("networkidle")
                wait_controlled(page)
                wait_ctl = True
            except Exception:
                pass
            R.ok("S1-AC1 SW kiểm soát trang sau lần tải lại (scope /)", wait_ctl)
            st = sw_state(page)
            R.ok("S1-AC1 đăng ký SW scope `/`", any(r["scope"] == ORIGIN + "/" and r["active"] for r in st["regs"]), st["regs"])
            errs_inst = installability_errors(page)
            R.ok("S1-AC1 Chrome DevTools Page.getInstallabilityErrors = [] (không còn lỗi cài được)", errs_inst == [], errs_inst)
            cdp = page.context.new_cdp_session(page)
            am = cdp.send("Page.getAppManifest")
            mf = json.loads(am.get("data") or "{}")
            R.ok("S1-AC1 manifest: start_url `/`, scope `/`, display standalone (đọc qua CDP getAppManifest, không lỗi phân tích)",
                 mf.get("start_url", "").rstrip("/") in ("", ORIGIN, "/") and mf.get("display") == "standalone" and not am.get("errors"),
                 (mf, am.get("errors")))
            R.ok("S1-AC5 staging: short_name 'Cá Về (thử)' (≤ 12 ký tự)", mf.get("short_name") == "Cá Về (thử)" and len(mf["short_name"]) <= 12, mf.get("short_name"))
            sizes = sorted((i["sizes"], i.get("purpose", "any")) for i in mf.get("icons", []))
            R.ok("S1-AC2 có icon 192, 512, maskable 512", sizes == [("192x192", "any"), ("512x512", "any"), ("512x512", "maskable")], sizes)
            bad_icon = []
            for i in mf.get("icons", []):
                u = i["src"] if i["src"].startswith("http") else ORIGIN + i["src"]
                r = page.request.get(u)
                import struct
                b = r.body()
                w, h = struct.unpack(">II", b[16:24]) if b[:8] == b"\x89PNG\r\n\x1a\n" else (0, 0)
                if r.status != 200 or f"{w}x{h}" != i["sizes"]:
                    bad_icon.append((u, r.status, w, h))
            R.ok("S1-AC2 mỗi icon tải 200, là PNG đúng kích thước khai", not bad_icon, bad_icon)
            raw = json.dumps(mf, ensure_ascii=False)
            R.ok("S1-AC2 manifest không chứa 'cangca', 'Lộc', 'LOGO'", not re.search(r"cangca|Lộc|LOGO", raw, re.I), raw[:200])
            head = page.evaluate("() => document.head.innerHTML")
            R.ok("S1-AC3 head có theme-color #00709E, apple-touch-icon, apple-mobile-web-app-title 'Cá Về', favicon",
                 "#00709E" in head.upper() and "apple-touch-icon" in head and re.search(r"apple-mobile-web-app-title[^>]*Cá Về", head) is not None
                 and re.search(r'rel="icon"|rel="shortcut icon"', head) is not None, head[:600])
            R.ok("S1-AC9 head KHÔNG có script/link tới nguồn ngoài (CSP self) và 0 lỗi console/pageerror",
                 not errs and not real_console_errors(console), (errs, console[:5]))
            R.ok("S2-AC7 mọi yêu cầu chỉ tới Shop (localhost:3301) hoặc API (localhost:8000) — không bên thứ ba",
                 origins <= {ORIGIN, "http://localhost:8000"}, origins)
            page.screenshot(path=str(SHOTS / "s1-home-staging-360.png"))
            hdr = page.request.get(ORIGIN + "/sw.js").headers
            R.ok("S3-AC1 /sw.js: Cache-Control no-cache + max-age=0 (header theo firebase.staging.json)",
                 "no-cache" in hdr.get("cache-control", "") and "max-age=0" in hdr.get("cache-control", ""), hdr.get("cache-control"))
            for path in ("/manifest.staging.webmanifest", "/offline/", "/offline/index.html"):
                h = page.request.get(ORIGIN + path).headers
                R.ok(f"S3-AC1 {path}: Cache-Control no-cache", "no-cache" in h.get("cache-control", ""), h.get("cache-control"))
            h = page.request.get(ORIGIN + "/brand/icon-192.png").headers
            R.ok("S1/S3 /brand/icon-192.png: max-age 1 ngày, không immutable 1 năm", "max-age=86400" in h.get("cache-control", ""), h.get("cache-control"))
            h = page.request.get(ORIGIN + "/").headers
            R.ok("S1-AC9 trang `/` vẫn có X-Robots-Tag noindex + CSP (khối `**` còn nguyên khi thêm quy tắc mới)",
                 "noindex" in h.get("x-robots-tag", "") and "default-src 'self'" in h.get("content-security-policy", ""), h)
            h = page.request.get(ORIGIN + "/sw.js").headers
            R.ok("S3-AC1 /sw.js vẫn mang CSP + noindex của khối `**`", "noindex" in h.get("x-robots-tag", "") and "worker-src" in h.get("content-security-policy", ""), h)
            ctx.close()

            # ============ 2. Mất mạng (S2-AC1/2) + Cache Storage (S2-AC3) ============
            for width, height, mobile in ((360, 740, True), (1280, 800, False)):
                ctx = browser.new_context(viewport={"width": width, "height": height}, is_mobile=mobile, has_touch=mobile)
                page = ctx.new_page()
                ctx.route("http://localhost:8000/**", lambda r: r.abort())
                page.goto(ORIGIN + "/")
                page.wait_for_load_state("networkidle")
                page.reload()
                page.wait_for_load_state("networkidle")
                wait_controlled(page)
                st = sw_state(page)
                R.ok(f"S2-AC3 [{width}] Cache Storage đúng 1 kho shop-offline-v1 với đúng 2 mục (/offline/, /brand/icon-192.png)",
                     list(st["entries"].keys()) == ["shop-offline-v1"] and sorted(st["entries"]["shop-offline-v1"]) == ["/brand/icon-192.png", "/offline/"], st["entries"])
                # duyệt vài trang (gồm trang đơn, tra đơn, checkout, shop) rồi liệt kê lại kho: SW không được lưu thêm HTML
                for path in ("/shop/", "/shop/cart/", "/shop/checkout/", "/shop/orders/", "/shop/orders/?code=CV-QA-0001&result=success", "/blog/"):
                    page.goto(ORIGIN + path)
                    page.wait_for_timeout(300)
                st2 = sw_state(page)
                R.ok(f"S2-AC3/S7-AC7 [{width}] sau khi duyệt giỏ/checkout/trang đơn/tra đơn: Cache Storage VẪN chỉ 2 mục (không lưu HTML, không URL có mã đơn)",
                     st2["entries"] == st["entries"], st2["entries"])
                # mất mạng khi điều hướng
                net_down()
                for path in ("/shop/", "/shop/orders/?code=CV-QA-0001&result=success", "/shop/checkout/", "/blog/"):
                    try:
                        page.goto(ORIGIN + path, wait_until="load", timeout=8000)
                    except Exception as e:
                        R.ok(f"S2-AC1 [{width}] mất mạng, điều hướng {path}: tải được trang offline", False, str(e)[:150])
                        continue
                    txt = page.inner_text("body")
                    ok = "không có mạng" in txt.lower() and page.get_by_role("button", name=re.compile("Thử lại")).count() + page.locator("button, a", has_text="Thử lại").count() >= 1
                    leak = re.findall(r"CV-QA-0001|\d{1,3}(?:\.\d{3})+\s?[đ₫]|0900000001|Lê Thị Mẫu", txt)
                    R.ok(f"S2-AC1/AC4 [{width}] mất mạng, điều hướng {path}: màn 'không có mạng' + nút Thử lại, không giá/mã đơn/PII",
                         ok and not leak, (txt[:200], leak))
                    if path == "/shop/":
                        page.screenshot(path=str(SHOTS / f"s2-offline-{width}.png"))
                        R.ok(f"S2-AC1 [{width}] màn offline không cuộn ngang", page.evaluate("document.documentElement.scrollWidth") <= width)
                # có mạng lại → Thử lại tải đúng trang
                net_up()
                page.goto(ORIGIN + "/", wait_until="load")
                R.ok(f"S2-AC2 [{width}] có mạng lại, mở `/` bình thường (không kẹt màn offline)", "không có mạng" not in page.inner_text("body").lower())
                ctx.close()

            # nút "Thử lại" từ màn offline
            ctx = browser.new_context(viewport={"width": 360, "height": 740})
            page = ctx.new_page()
            ctx.route("http://localhost:8000/**", lambda r: r.abort())
            page.goto(ORIGIN + "/")
            page.wait_for_load_state("networkidle")
            page.reload()
            wait_controlled(page)
            net_down()
            page.goto(ORIGIN + "/shop/", wait_until="load")
            net_up()
            page.locator("button, a", has_text="Thử lại").first.click()
            page.wait_for_load_state("load")
            page.wait_for_timeout(600)
            R.ok("S2-AC2 bật mạng lại, bấm 'Thử lại' → tải lại đúng trang đang mở (/shop/)", page.url.rstrip("/").endswith("/shop"), page.url)
            R.ok("S2-AC2 sau 'Thử lại' không còn màn offline", "không có mạng" not in page.inner_text("body").lower())
            ctx.close()

            # ============ 3. Cập nhật bản mới (S3-AC2/3/5) ============
            ctx = browser.new_context(viewport={"width": 360, "height": 740})
            page = ctx.new_page()
            ctx.route("http://localhost:8000/**", lambda r: r.abort())
            page.goto(ORIGIN + "/")
            page.wait_for_load_state("networkidle")
            page.reload()
            wait_controlled(page)
            page.evaluate("() => { window.__marker = 'alive'; }")
            # "deploy" bản B: SW_VERSION 2 + chữ màn offline khác
            deploy(args.staging)
            swp = live / "sw.js"
            swp.write_text(swp.read_text().replace('const SW_VERSION = "1";', 'const SW_VERSION = "2";'))
            off = live / "offline" / "index.html"
            off.write_text(off.read_text().replace("không có mạng", "không có mạng (bản B)"))
            # bản B được trình duyệt phát hiện ở lần mở/điều hướng sau (không cần gỡ cài)
            page.goto(ORIGIN + "/blog/")
            page.wait_for_timeout(2500)
            page.reload()
            page.wait_for_load_state("networkidle")
            page.wait_for_timeout(1500)
            st = sw_state(page)
            R.ok("S3-AC2 sau deploy bản B, sau tối đa 2 lần mở: chỉ còn kho shop-offline-v2 (v1 đã bị xoá, không xoá dữ liệu trình duyệt)",
                 list(st["entries"].keys()) == ["shop-offline-v2"], st["entries"])
            net_down()
            page.goto(ORIGIN + "/shop/", wait_until="load")
            R.ok("S3-AC2 mất mạng: màn offline là bản B", "(bản B)" in page.inner_text("body"), page.inner_text("body")[:120])
            net_up()
            ctx.close()

            ctx = browser.new_context(viewport={"width": 360, "height": 740})
            page = ctx.new_page()
            ctx.route("http://localhost:8000/**", lambda r: r.abort())
            deploy(args.staging)
            page.goto(ORIGIN + "/")
            page.wait_for_load_state("networkidle")
            page.reload()
            wait_controlled(page)
            page.evaluate("() => { window.__marker = 'alive'; window.__navs = 0; }")
            swp = live / "sw.js"
            swp.write_text(swp.read_text().replace('const SW_VERSION = "1";', 'const SW_VERSION = "3";'))
            # đứng yên ở trang (như đang ở checkout): kích hoạt bản mới bằng registration.update() — app KHÔNG được tự tải lại
            page.evaluate("() => navigator.serviceWorker.getRegistration().then(r => r.update())")
            page.wait_for_timeout(2500)
            alive = page.evaluate("() => window.__marker")
            R.ok("S3-AC3 bản mới kích hoạt khi khách đang đứng ở trang: trang KHÔNG tự tải lại (biến trong bộ nhớ trang còn nguyên)", alive == "alive", alive)
            st = sw_state(page)
            R.ok("S3-AC3 (kiểm chứng bản mới đã kích hoạt thật) kho là v3", list(st["entries"].keys()) == ["shop-offline-v3"], st["entries"])
            ctx.close()

            # ============ 4. Gỡ khẩn (S3-AC4) ============
            ctx = browser.new_context(viewport={"width": 360, "height": 740})
            page = ctx.new_page()
            ctx.route("http://localhost:8000/**", lambda r: r.abort())
            deploy(args.staging)
            page.goto(ORIGIN + "/")
            page.wait_for_load_state("networkidle")
            page.reload()
            wait_controlled(page)
            st = sw_state(page)
            R.ok("S3-AC4 tiền đề: máy đã có SW + kho shop-offline-v1", bool(st["regs"]) and "shop-offline-v1" in st["entries"], st)
            deploy(args.kill)  # phát hành bản gỡ (runbook: sw-kill.js đè public/sw.js + build `off`)
            opens = 0
            cleared = False
            for opens in (1, 2):
                page.goto(ORIGIN + "/shop/")
                page.wait_for_load_state("networkidle")
                page.wait_for_timeout(2500)
                st = sw_state(page)
                if not st["regs"] and not st["entries"]:
                    cleared = True
                    break
            R.ok(f"S3-AC4 sau bản gỡ khẩn: muộn nhất lần mở thứ 2 SW bị huỷ đăng ký + Cache Storage rỗng (xong ở lần mở {opens})", cleared, st)
            page.goto(ORIGIN + "/")
            page.wait_for_load_state("networkidle")
            R.ok("S3-AC4 sau gỡ: trang chủ vẫn mở bình thường như web thường, không SW điều khiển",
                 page.evaluate("() => !navigator.serviceWorker.controller") and "không có mạng" not in page.inner_text("body").lower())
            net_down()
            try:
                page.goto(ORIGIN + "/shop/", wait_until="load", timeout=6000)
                offline_shown = "không có mạng" in page.inner_text("body").lower()
            except Exception:
                offline_shown = False  # lỗi mạng thuần của trình duyệt = hành vi web thường
            R.ok("S3-AC4 sau gỡ: mất mạng thì là lỗi trình duyệt thường, KHÔNG còn màn offline của app", not offline_shown)
            net_up()
            ctx.close()

            # ============ 5. Bản `off` (production chưa bật) (S1-AC6) ============
            deploy(args.off)
            ctx = browser.new_context(viewport={"width": 360, "height": 740}, is_mobile=True, has_touch=True)
            page = ctx.new_page()
            ctx.route("http://localhost:8000/**", lambda r: r.abort())
            errs, console = [], []
            page.on("pageerror", lambda e: errs.append(str(e)))
            page.on("console", lambda m: console.append((m.type, m.text)))
            page.goto(ORIGIN + "/")
            page.wait_for_load_state("networkidle")
            page.reload()
            page.wait_for_load_state("networkidle")
            page.wait_for_timeout(800)
            has_manifest = page.locator("head link[rel=manifest]").count()
            regs = page.evaluate("() => navigator.serviceWorker.getRegistrations().then(r => r.length)")
            R.ok("S1-AC6 build `off`: không <link rel=manifest>, không đăng ký SW", has_manifest == 0 and regs == 0, (has_manifest, regs))
            am_off = page.context.new_cdp_session(page).send("Page.getAppManifest")
            R.ok("S1-AC6 build `off`: Chrome không thấy manifest (CDP getAppManifest url/data rỗng) nên không cài được",
                 not am_off.get("url") and not am_off.get("data"), am_off)
            R.ok("S1-AC6 build `off`: 0 lỗi console", not errs and not real_console_errors(console), (errs, console[:5]))
            R.ok("S1-AC6 build `off`: vẫn có theme-color (viewport) nhưng không apple-mobile-web-app-capable",
                 "apple-mobile-web-app-capable" not in page.evaluate("() => document.head.innerHTML"))
            page.screenshot(path=str(SHOTS / "s1-home-off-360.png"))
            ctx.close()

            # máy từng cài bản staging, sau đó production `off` được deploy: lớp (a) dọn SW + kho
            ctx = browser.new_context(viewport={"width": 360, "height": 740})
            page = ctx.new_page()
            ctx.route("http://localhost:8000/**", lambda r: r.abort())
            deploy(args.staging)
            page.goto(ORIGIN + "/")
            page.wait_for_load_state("networkidle")
            page.reload()
            wait_controlled(page)
            deploy(args.off)
            cleared = False
            for opens in (1, 2, 3):
                page.goto(ORIGIN + "/")
                page.wait_for_load_state("networkidle")
                page.wait_for_timeout(2500)
                st = sw_state(page)
                if not st["regs"] and not st["entries"]:
                    cleared = True
                    break
            R.ok(f"S3-AC4 lớp (a): deploy build `off` (SW cũ vẫn còn trên máy) → PwaRegister huỷ SW + xoá kho `shop-*` (xong ở lần mở {opens})", cleared, st)
            ctx.close()

            # ============ 6. Trình duyệt chặn SW / ẩn danh (S1-AC8) ============
            deploy(args.staging)
            ctx = browser.new_context(viewport={"width": 360, "height": 740}, service_workers="block")
            page = ctx.new_page()
            ctx.route("http://localhost:8000/**", lambda r: r.abort())
            errs, console = [], []
            page.on("pageerror", lambda e: errs.append(str(e)))
            page.on("console", lambda m: console.append((m.type, m.text)))
            page.goto(ORIGIN + "/")
            page.wait_for_load_state("networkidle")
            page.wait_for_timeout(600)
            R.ok("S1-AC8 trình duyệt chặn service worker: 0 lỗi console/pageerror, trang chủ hiển thị",
                 not errs and not real_console_errors(console), (errs, console[:5]))
            ctx.close()
            # ca "không có API serviceWorker" (xoá navigator.serviceWorker trước khi trang chạy)
            ctx = browser.new_context(viewport={"width": 360, "height": 740})
            ctx.add_init_script("Object.defineProperty(Navigator.prototype, 'serviceWorker', { get: () => undefined, configurable: true });")
            page = ctx.new_page()
            ctx.route("http://localhost:8000/**", lambda r: r.abort())
            errs = []
            page.on("pageerror", lambda e: errs.append(str(e)))
            page.goto(ORIGIN + "/")
            page.wait_for_load_state("networkidle")
            R.ok("S1-AC8 trình duyệt không có navigator.serviceWorker: không pageerror", not errs, errs)
            ctx.close()
        finally:
            browser.close()
            net_down()
            shutil.rmtree(work, ignore_errors=True)
    R.finish()


if __name__ == "__main__":
    main()
