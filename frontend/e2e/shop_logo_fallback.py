#!/usr/bin/env python3
"""
Kiểm chứng độc lập ca ngoài đường thuận của logo thật (LOGO-AC5, B1, B2):

- Phục vụ bản build tĩnh `frontend/out` trên cổng riêng 3300 (tự build nếu chưa có `out/index.html` hoặc truyền `--build`).
- Kiểm đường thuận: HTML tĩnh có sẵn `<img src="/brand/logo-mark-160.png">` và khi không chặn mạng thì ảnh nạp đủ 160x160.
- Kiểm ngoài đường thuận: chặn `route("**/brand/**", abort)`, lặp 25 lần trên `/`, `/about/`, `/shop/cart/`, `/shop/checkout/`
  ở hai cỡ màn 1280 và 360. Yêu cầu 0 thẻ `<img>` `/brand/` còn sót, 0 ảnh vỡ, giữ nguyên chữ "Cá Về", 0 lỗi JS runtime.
- Tuỳ chọn `--include-erp`: kiểm thêm ERP `erp-console/out` (`/login/`) trên cổng 3301 (25 lượt × 1280/360).
"""
import argparse
import http.server
import os
import socket
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
FRONTEND_DIR = ROOT / "frontend"
ERP_DIR = ROOT / "erp-console"

DEFAULT_PORT = 3300
DEFAULT_ERP_PORT = 3301
DEFAULT_ITERATIONS = 25
SHOP_ROUTES = ("/", "/about/", "/shop/cart/", "/shop/checkout/")
VIEWPORTS = (
    ("1280", {"width": 1280, "height": 800}),
    ("360", {"width": 360, "height": 800}),
)
EXPECTED_MARK_SRC = "/brand/logo-mark-160.png"


class StaticExportHandler(http.server.SimpleHTTPRequestHandler):
    """Phục vụ thư mục static export của Next.js; đường dẫn không tồn tại trả 404.html."""

    static_root = "."

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=self.static_root, **kwargs)

    def log_message(self, *args):
        pass

    def do_GET(self):
        parsed_path = urllib.parse.urlparse(self.path).path
        target = os.path.join(self.static_root, parsed_path.lstrip("/"))
        if os.path.isfile(target) or os.path.isfile(os.path.join(target, "index.html")) or os.path.isfile(target + ".html"):
            return super().do_GET()
        not_found_file = Path(self.static_root, "404.html")
        payload = not_found_file.read_bytes() if not_found_file.exists() else b"404"
        self.send_response(404)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)


class QueuedStaticServer(http.server.ThreadingHTTPServer):
    """Nâng hàng đợi kết nối để tránh hệ điều hành reset kết nối khi trình duyệt tải nhiều chunk JS cùng lúc."""

    request_queue_size = 512
    daemon_threads = True


def is_port_in_use(port: int) -> bool:
    for host, family in (("127.0.0.1", socket.AF_INET), ("::1", socket.AF_INET6)):
        try:
            with socket.socket(family, socket.SOCK_STREAM) as sock:
                sock.settimeout(0.5)
                if sock.connect_ex((host, port)) == 0:
                    return True
        except OSError:
            pass
    return False


def start_static_server(static_dir: Path, port: int) -> QueuedStaticServer:
    handler_cls = type("BoundStaticHandler", (StaticExportHandler,), {"static_root": str(static_dir)})
    server = QueuedStaticServer(("127.0.0.1", port), handler_cls)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


def wait_until_ready(url: str, retries: int = 30) -> None:
    for _ in range(retries):
        try:
            urllib.request.urlopen(url, timeout=2)
            return
        except urllib.error.HTTPError:
            return
        except Exception:
            time.sleep(0.2)
    sys.exit(f"Không kết nối được máy chủ tĩnh tại {url}")


def ensure_static_build(app_dir: Path, force_build: bool, use_mock: str = "0") -> Path:
    out_dir = app_dir / "out"
    if force_build or not (out_dir / "index.html").is_file():
        print(f"$ Xây bản tĩnh tại {app_dir.name} (NEXT_PUBLIC_USE_MOCK={use_mock})...", flush=True)
        env = {
            **os.environ,
            "NEXT_PUBLIC_USE_MOCK": use_mock,
            "NEXT_PUBLIC_API_BASE": "http://localhost:8000",
        }
        completed = subprocess.run(["npm", "run", "build"], cwd=app_dir, env=env, capture_output=True, text=True)
        if completed.returncode != 0:
            print(completed.stdout[-2000:], completed.stderr[-3000:], file=sys.stderr)
            sys.exit(f"Build thất bại ở {app_dir}")
    return out_dir


def route_to_html_file(out_dir: Path, route_path: str) -> Path:
    stripped = route_path.strip("/")
    return out_dir / "index.html" if not stripped else out_dir / stripped / "index.html"


def verify_static_html(out_dir: Path, routes: tuple[str, ...]) -> list[str]:
    failures = []
    for route_path in routes:
        html_file = route_to_html_file(out_dir, route_path)
        if not html_file.is_file():
            failures.append(f"Thiếu tệp HTML tĩnh cho {route_path}: {html_file}")
            continue
        content = html_file.read_text(encoding="utf-8")
        if f'src="{EXPECTED_MARK_SRC}"' not in content:
            failures.append(f"HTML tĩnh {route_path} không có sẵn thẻ img src=\"{EXPECTED_MARK_SRC}\"")
        if 'src="/brand/logo-mark.png"' in content:
            failures.append(f"HTML tĩnh {route_path} vẫn còn tham chiếu bản nặng /brand/logo-mark.png")
    return failures


def verify_happy_path(browser, base_url: str, routes: tuple[str, ...]) -> list[str]:
    failures = []
    for vp_label, viewport in VIEWPORTS:
        context = browser.new_context(viewport=viewport)
        page = context.new_page()
        page_errors = []
        page.on("pageerror", lambda err, sink=page_errors: sink.append(str(err)))
        for route_path in routes:
            page_errors.clear()
            page.goto(f"{base_url}{route_path}", wait_until="load")
            page.wait_for_timeout(150)
            stats = page.evaluate(
                """(expectedSrc) => {
                    const imgs = Array.from(document.querySelectorAll('img[src*="/brand/"]'));
                    return {
                        count: imgs.length,
                        allExpected: imgs.every((el) => el.getAttribute("src") === expectedSrc),
                        allLoaded160: imgs.every((el) => el.complete && el.naturalWidth === 160 && el.naturalHeight === 160),
                    };
                }""",
                EXPECTED_MARK_SRC,
            )
            if stats["count"] < 1 or not stats["allExpected"] or not stats["allLoaded160"]:
                failures.append(f"Đường thuận {route_path} ({vp_label}): {stats}")
            if page_errors:
                failures.append(f"Đường thuận {route_path} ({vp_label}) lỗi JS: {page_errors}")
        context.close()
    return failures


def run_blocked_matrix(
    browser,
    base_url: str,
    routes: tuple[str, ...],
    iterations: int,
    wait_ms: int,
    check_shop_link: bool = True,
) -> tuple[list[dict], list[str]]:
    summary_rows = []
    failures = []

    for route_path in routes:
        for vp_label, viewport in VIEWPORTS:
            context = browser.new_context(viewport=viewport)
            page = context.new_page()
            page_errors = []
            page.on("pageerror", lambda err, sink=page_errors: sink.append(str(err)))
            page.route("**/brand/**", lambda intercepted: intercepted.abort())

            broken_runs = 0
            max_remaining_imgs = 0
            js_error_runs = 0
            missing_wordmark_runs = 0

            for attempt in range(1, iterations + 1):
                page_errors.clear()
                # Xen kẽ tải mới và tải trên phiên ấm để bao phủ cả lúc chunk JS chưa cache lẫn đã cache.
                if attempt % 5 == 1 and attempt > 1:
                    page.close()
                    context.close()
                    context = browser.new_context(viewport=viewport)
                    page = context.new_page()
                    page.on("pageerror", lambda err, sink=page_errors: sink.append(str(err)))
                    page.route("**/brand/**", lambda intercepted: intercepted.abort())

                page.goto(f"{base_url}{route_path}", wait_until="domcontentloaded")
                page.wait_for_timeout(wait_ms)

                probe = page.evaluate(
                    """(requireShopLink) => {
                        const brandImgs = Array.from(document.querySelectorAll('img[src*="/brand/"]'));
                        const brokenAny = Array.from(document.querySelectorAll("img")).filter(
                            (el) => el.complete && el.naturalWidth === 0
                        );
                        if (requireShopLink) {
                            const links = Array.from(document.querySelectorAll('a[aria-label="Cá Về — trang chủ"]'));
                            const hasBrandWord = links.length > 0 && links.every((a) => (a.textContent || "").includes("Cá Về"));
                            return {
                                brandImgCount: brandImgs.length,
                                brokenImgCount: brokenAny.length,
                                hasBrandWord,
                            };
                        }
                        const textOk = (document.body?.innerText || "").includes("Cá Về");
                        return {
                            brandImgCount: brandImgs.length,
                            brokenImgCount: brokenAny.length,
                            hasBrandWord: textOk,
                        };
                    }""",
                    check_shop_link,
                )

                remaining = probe["brandImgCount"] + probe["brokenImgCount"]
                if remaining > 0:
                    broken_runs += 1
                    max_remaining_imgs = max(max_remaining_imgs, remaining)
                    failures.append(
                        f"{route_path} @{vp_label} lượt {attempt}/{iterations}: còn brandImgs={probe['brandImgCount']}, "
                        f"brokenImgs={probe['brokenImgCount']}"
                    )
                if not probe["hasBrandWord"]:
                    missing_wordmark_runs += 1
                    failures.append(f"{route_path} @{vp_label} lượt {attempt}/{iterations}: mất chữ thương hiệu 'Cá Về'")
                if page_errors:
                    js_error_runs += 1
                    failures.append(f"{route_path} @{vp_label} lượt {attempt}/{iterations}: lỗi JS {page_errors}")

            context.close()
            passed_runs = iterations - broken_runs - missing_wordmark_runs - js_error_runs
            summary_rows.append(
                {
                    "route": route_path,
                    "viewport": vp_label,
                    "iterations": iterations,
                    "passed": max(0, passed_runs),
                    "broken_runs": broken_runs,
                    "max_remaining": max_remaining_imgs,
                    "missing_text": missing_wordmark_runs,
                    "js_errors": js_error_runs,
                }
            )
    return summary_rows, failures


def print_table(title: str, rows: list[dict]) -> None:
    print(f"\n=== {title} ===")
    print("| Đường dẫn | Cỡ màn | Số lượt | Đạt | Lượt còn ảnh vỡ | Ảnh vỡ tối đa | Mất chữ Cá Về | Lỗi JS |")
    print("|---|---|---:|---:|---:|---:|---:|---:|")
    for row in rows:
        print(
            f"| `{row['route']}` | {row['viewport']} px | {row['iterations']} | "
            f"{row['passed']}/{row['iterations']} | {row['broken_runs']} | "
            f"{row['max_remaining']} | {row['missing_text']} | {row['js_errors']} |"
        )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--port", type=int, default=DEFAULT_PORT, help="Cổng máy chủ tĩnh Shop (mặc định: 3300)")
    parser.add_argument("--erp-port", type=int, default=DEFAULT_ERP_PORT, help="Cổng máy chủ tĩnh ERP (mặc định: 3301)")
    parser.add_argument("--iterations", type=int, default=DEFAULT_ITERATIONS, help="Số lượt lặp mỗi trang × cỡ màn (mặc định: 25)")
    parser.add_argument("--wait-ms", type=int, default=350, help="Thời gian chờ sau domcontentloaded mỗi lượt (ms)")
    parser.add_argument("--build", action="store_true", help="Ép chạy lại npm run build trước khi kiểm")
    parser.add_argument("--include-erp", action="store_true", help="Kiểm thêm ERP /login/ 25 lượt ở 1280 và 360")
    args = parser.parse_args()

    if is_port_in_use(args.port):
        sys.exit(f"Cổng {args.port} đang bận; dừng lại theo luật không kill tiến trình khác.")
    if args.include_erp and is_port_in_use(args.erp_port):
        sys.exit(f"Cổng {args.erp_port} đang bận; dừng lại theo luật không kill tiến trình khác.")

    shop_out = ensure_static_build(FRONTEND_DIR, force_build=args.build, use_mock="0")
    all_failures = verify_static_html(shop_out, SHOP_ROUTES)

    servers = []
    try:
        shop_server = start_static_server(shop_out, args.port)
        servers.append(shop_server)
        shop_base = f"http://127.0.0.1:{args.port}"
        wait_until_ready(f"{shop_base}/")

        erp_base = None
        if args.include_erp:
            erp_out = ensure_static_build(ERP_DIR, force_build=args.build, use_mock="0")
            erp_server = start_static_server(erp_out, args.erp_port)
            servers.append(erp_server)
            erp_base = f"http://127.0.0.1:{args.erp_port}"
            wait_until_ready(f"{erp_base}/login/")

        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(headless=True)
            try:
                all_failures.extend(verify_happy_path(browser, shop_base, SHOP_ROUTES))
                shop_rows, shop_failures = run_blocked_matrix(
                    browser,
                    shop_base,
                    SHOP_ROUTES,
                    iterations=args.iterations,
                    wait_ms=args.wait_ms,
                    check_shop_link=True,
                )
                all_failures.extend(shop_failures)
                print_table("Shop — Chặn **/brand/** (LOGO-AC5, B1, B2)", shop_rows)

                if erp_base is not None:
                    erp_rows, erp_failures = run_blocked_matrix(
                        browser,
                        erp_base,
                        ("/login/",),
                        iterations=args.iterations,
                        wait_ms=args.wait_ms,
                        check_shop_link=False,
                    )
                    all_failures.extend(erp_failures)
                    print_table("ERP — Chặn **/brand/** trên /login/ (LOGO-AC4, LOGO-AC5)", erp_rows)
            finally:
                browser.close()
    finally:
        for srv in servers:
            srv.shutdown()

    if all_failures:
        print("\nTHẤT BẠI:", file=sys.stderr)
        for item in all_failures[:30]:
            print(f" - {item}", file=sys.stderr)
        sys.exit(1)

    print("\nKẾT LUẬN: PASS — HTML tĩnh có sẵn logo-mark-160.png (160x160) và 0 ảnh vỡ trên mọi lượt chặn /brand/*.")


if __name__ == "__main__":
    main()
