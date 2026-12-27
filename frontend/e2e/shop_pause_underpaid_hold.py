#!/usr/bin/env python3
"""
E2E OS-1 & OS-2 trên Shop (2026-12-27-shop-pause-underpaid-hold):
  - OS-1-AC1, AC3, AC4, AC8: màn tạm ngưng nhận đơn (`SHOP_PAUSED` và mở sẵn khi `ordering-status` trả `paused: true`),
    hiện hotline từ cấu hình cửa hàng, giữ nguyên giỏ, nút "Thử lại" gọi lại `/api/shop/ordering-status/` không cache và
    quay về form ngay khi đã mở lại; tách 503 không mã / 500 / 502 ra banner lỗi hệ thống (không chứa chữ "tạm ngưng");
    giữ nguyên màn `SHOP_CLOSED` khi thiếu chính sách quyền riêng tư.
  - OS-2 (02b §4.6, §6.4 C): trang đơn `payment_short` hiện tiêu đề "Cá Về đã nhận một phần tiền", số tiền còn thiếu,
    hotline, khối tóm tắt (đúng một chữ "Tổng tiền đơn", Đã nhận, Còn thiếu), danh sách món (vẫn hiện dòng "Mã giảm giá (…)"
    khi đơn có mã); không có đồng hồ đếm ngược, không có mã QR hay nút mở cổng thanh toán, không lộ dữ liệu cá nhân người nhận
    hay tên nhà cung cấp cổng.

Hỗ trợ 2 chế độ:
  1. Mặc định: tự phục vụ `frontend/out` (`USE_MOCK=0`) trên cổng ngẫu nhiên `127.0.0.1:0` (không đụng 8000/3000/3100)
     và giả lập API công khai đúng contract 02b qua Playwright `route`.
  2. `--shop-url http://localhost:3201 --mock-server`: kiểm trực tiếp trên dev server `NEXT_PUBLIC_USE_MOCK=1` (cổng riêng
     3201) bằng `window.__caveMock.setShopPaused(...)`, `#server503`, `#paused`, và đơn mẫu `SO000000-MOCKB5`.

Ảnh chụp 360 px và 1280 px chỉ ghi khi truyền `--shots-dir <thư-mục-ngoài-git>` để không để file ảnh trong worktree git.
Dữ liệu cá nhân 100% giả (bất biến 9).
"""
import argparse
import http.server
import json
import os
import re
import sys
import threading
import urllib.parse
from pathlib import Path
from typing import Optional

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
FRONTEND = ROOT / "frontend"
OUT_DIR = FRONTEND / "out"

FAKE_NAME = "Lê Thị Mẫu"
FAKE_PHONE = "0900000001"
FAKE_STREET = "1 Đường Thử"
PII_STRINGS = [FAKE_NAME, FAKE_PHONE, FAKE_STREET, "+84900000001", "900000001"]
MOCK_HOTLINE_ROUTE = "0900000999"
MOCK_HOTLINE_DEV = "0900000000"

CART_SAMPLE = [
    {
        "item_code": "MUC-ONG",
        "name": "Mực ống",
        "unit": "kg",
        "price": "180000",
        "qty": 1.5,
    }
]
GATEWAY_RE = re.compile(r"https://(?!localhost|127\.0\.0\.1).*")
FORBIDDEN_GATEWAY_NAMES_RE = re.compile(r"sepay|vietqr|payos|momo|vnpay", re.I)


class MiniReport:
    def __init__(self, name: str):
        self.name = name
        self.rows = []

    def ok(self, label: str, cond: bool, extra: object = "") -> bool:
        passed = bool(cond)
        self.rows.append({"name": label, "pass": passed, "note": "" if passed else str(extra)[:400]})
        suffix = "" if passed else f"  <{str(extra)[:300]}>"
        print(("PASS " if passed else "FAIL ") + label + suffix, flush=True)
        return passed

    def finish(self) -> None:
        passed = sum(1 for r in self.rows if r["pass"])
        failed = sum(1 for r in self.rows if not r["pass"])
        print(f"== {self.name}: {passed} PASS, {failed} FAIL", flush=True)
        sys.exit(1 if failed or not self.rows else 0)


class EphemeralStaticHandler(http.server.SimpleHTTPRequestHandler):
    root = str(OUT_DIR)
    extensions_map = {
        **http.server.SimpleHTTPRequestHandler.extensions_map,
        ".webmanifest": "application/manifest+json; charset=utf-8",
    }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=self.root, **kwargs)

    def log_message(self, *args):
        pass

    def do_GET(self):
        parsed_path = urllib.parse.urlparse(self.path).path
        candidate = os.path.join(self.root, parsed_path.lstrip("/"))
        if (
            os.path.isfile(candidate)
            or os.path.isfile(os.path.join(candidate, "index.html"))
            or os.path.isfile(candidate + ".html")
        ):
            return super().do_GET()
        not_found = Path(self.root, "404.html").read_bytes() if Path(self.root, "404.html").exists() else b"404"
        self.send_response(404)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(not_found)))
        self.end_headers()
        self.wfile.write(not_found)


class EphemeralStaticServer(http.server.ThreadingHTTPServer):
    request_queue_size = 256
    daemon_threads = True

    def handle_error(self, request, client_address):
        pass


def cors_headers() -> dict:
    return {
        "Access-Control-Allow-Origin": "*",
        "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
        "Access-Control-Allow-Headers": "Content-Type, Authorization",
    }


def no_horizontal_scroll(page, width: int) -> bool:
    return page.evaluate("document.documentElement.scrollWidth") <= width


def storage_dump(page) -> str:
    return page.evaluate(
        "() => JSON.stringify({l: Object.entries(localStorage), s: Object.entries(sessionStorage), c: document.cookie})"
    )


def contains_pii(text: str) -> list:
    return [item for item in PII_STRINGS if item in text]


def save_shot(page, shots_dir: Optional[Path], name: str, width: int, full_page: bool = True) -> None:
    if shots_dir is None:
        return
    shots_dir.mkdir(parents=True, exist_ok=True)
    page.screenshot(path=str(shots_dir / f"{name}-{width}.png"), full_page=full_page)


def seed_cart(page, origin: str) -> None:
    page.goto(origin + "/shop/orders/", wait_until="networkidle")
    page.evaluate("(lines) => localStorage.setItem('cangcaloc_cart_v1', JSON.stringify(lines))", CART_SAMPLE)


def pick_unit(page, field_id: str, label_text: str) -> None:
    page.click(f"#{field_id}")
    combobox = page.locator("dialog[open] input[role=combobox]")
    combobox.wait_for(state="visible")
    combobox.fill(label_text)
    page.locator("dialog[open] [role=option]", has_text=label_text).first.click()
    page.locator("dialog[open]").wait_for(state="detached", timeout=3000)


def fill_checkout_form(page, customer_name: str = FAKE_NAME, customer_phone: str = FAKE_PHONE) -> None:
    page.fill("#f-name", customer_name)
    page.fill("#f-phone", customer_phone)
    pick_unit(page, "f-addr-province", "Lâm Đồng")
    pick_unit(page, "f-addr-ward", "Phường Phan Thiết")
    page.fill("#f-addr", FAKE_STREET)
    consent_box = page.locator("#f-consent")
    if consent_box.count() and not consent_box.is_checked():
        consent_box.check()


def attach_mock_api(context, state: dict) -> None:
    """Giả lập API công khai cho bản build tĩnh `USE_MOCK=0` đúng contract 02b §2.3, §3.4, §4.6."""

    def fulfill_json(route, status: int, payload: object, extra_headers: Optional[dict] = None):
        headers = {"Content-Type": "application/json; charset=utf-8", **cors_headers()}
        if extra_headers:
            headers.update(extra_headers)
        route.fulfill(status=status, headers=headers, body=json.dumps(payload, ensure_ascii=False))

    def handle_api(route):
        req = route.request
        if req.method == "OPTIONS":
            route.fulfill(status=204, headers=cors_headers(), body="")
            return

        parsed = urllib.parse.urlparse(req.url)
        path = parsed.path
        query = urllib.parse.parse_qs(parsed.query)
        state["requests"].append((req.method, path))

        if path == "/api/public/site-info/":
            paused = bool(state.get("site_info_paused", False))
            fulfill_json(
                route,
                200,
                {
                    "privacy_consent_required": True,
                    "address_search_enabled": False,
                    "confirm_call_notice": False,
                    "confirm_call_hours": "07:00-20:00",
                    "policies": {"min_qty_kg": "0.5", "qty_step_kg": "0.5", "hold_minutes": 30, "return_report_hours": None},
                    "seller": {
                        "name": "Cá Về (dữ liệu giả)",
                        "phone": MOCK_HOTLINE_ROUTE,
                        "address": "1 Đường Cảng Giả, Phan Thiết",
                        "business_type": "Hộ kinh doanh",
                        "registration_no": "00A-000000",
                        "tax_code": "0000000000",
                        "email": "gia@example.test",
                    },
                    "seller_complete": True,
                    "ordering": {
                        "paused": paused,
                        "paused_since": "2026-12-27T03:15:00Z" if paused else None,
                    },
                },
            )
            return

        if path == "/api/shop/ordering-status/":
            state["ordering_status_calls"] += 1
            if state.get("ordering_status_mode") == "error":
                fulfill_json(route, 503, {"detail": "Service unavailable"})
                return
            paused = bool(state.get("paused", False))
            fulfill_json(
                route,
                200,
                {
                    "paused": paused,
                    "paused_since": "2026-12-27T03:15:00Z" if paused else None,
                },
                extra_headers={"Cache-Control": "no-store"},
            )
            return

        if path == "/api/public/content/pages/by-role/privacy/":
            fulfill_json(
                route,
                200,
                {
                    "slug": "quyen-rieng-tu",  # naming: allow - slug trang CMS (dữ liệu)
                    "title": "Chính sách quyền riêng tư",
                    "version": 1,
                    "version_id": 101,
                    "effective_from": "2026-12-01T00:00:00Z",
                },
            )
            return

        if path == "/api/public/content/footer-links/":
            fulfill_json(
                route,
                200,
                [{"slug": "doi-tra", "title": "Chính sách đổi trả và hoàn tiền"}],  # naming: allow - slug dữ liệu
            )
            return

        if path == "/api/shop/catalog/":
            fulfill_json(
                route,
                200,
                {
                    "groups": [
                        {
                            "slug": "hai-san",  # naming: allow - slug dữ liệu
                            "name": "Hải sản",
                            "parent_slug": None,
                            "sort_order": 1,
                            "description": "",
                            "item_count": 1,
                        }
                    ],
                    "hot_deal_count": 0,
                    "items": [
                        {
                            "item_code": "MUC-ONG",
                            "name": "Mực ống",
                            "item_type": "SIMPLE",
                            "unit": "kg",
                            "price": "180000",
                            "compare_at_price": None,
                            "discount_percent": None,
                            "is_hot_deal": False,
                            "hot_deal_rank": None,
                            "promotion_ends_at": None,
                            "availability": "available",
                            "stock_level": "in",
                            "min_qty": "0.5",
                            "qty_step": "0.5",
                            "group": {"slug": "hai-san", "name": "Hải sản", "parent_slug": None},  # naming: allow
                            "short_note": "",
                            "image": None,
                        }
                    ],
                },
            )
            return

        if path == "/api/shop/administrative-units/":
            level = query.get("level", ["province"])[0]
            if level == "province":
                items = [{"code": "68", "name": "Tỉnh Lâm Đồng"}]
            else:
                items = [{"code": "22945", "name": "Phường Phan Thiết"}]
            fulfill_json(
                route,
                200,
                {
                    "scheme": query.get("scheme", ["current"])[0],
                    "level": level,
                    "parent_code": query.get("parent", [None])[0],
                    "items": items,
                },
            )
            return

        if path == "/api/shop/orders/" and req.method == "POST":
            mode = state.get("create_mode", "ok")
            if mode == "503_plain":
                fulfill_json(route, 503, {"detail": "Service temporarily unavailable"})
                return
            if mode == "502_html":
                route.fulfill(status=502, headers={"Content-Type": "text/html", **cors_headers()}, body="Bad Gateway")
                return
            if mode == "paused":
                fulfill_json(
                    route,
                    503,
                    {
                        "code": "SHOP_PAUSED",
                        "detail": "Cá Về tạm ngưng nhận đơn online.",
                        "paused_since": "2026-12-27T03:15:00Z",
                    },
                )
                return
            if mode == "closed":
                fulfill_json(route, 503, {"code": "SHOP_CLOSED", "detail": "Shop tạm chưa nhận đơn."})
                return
            state["created_count"] += 1
            fulfill_json(
                route,
                201,
                {
                    "order_code": "SO261227-TEST01",
                    "status": "BOOKED",
                    "subtotal": "270000",
                    "discount": {"source": None, "code": None, "amount": "0"},
                    "total_amount": "270000",
                    "booked_expires_at": "2026-12-27T05:00:00Z",
                    "server_now": "2026-12-27T04:30:00Z",
                    "hold_minutes": 30,
                    "lines": [
                        {
                            "item_code": "MUC-ONG",
                            "name": "Mực ống",
                            "unit": "kg",
                            "qty": "1.5",
                            "amount": "270000",
                            "rate": "180000",
                        }
                    ],
                    "lookup_token": "route-token-test01",
                },
            )
            return

        if path.startswith("/api/shop/orders/") and path.endswith("/checkout/") and req.method == "POST":
            fulfill_json(
                route,
                200,
                {
                    "checkout_url": "https://pay-sandbox.example.invalid/v1/checkout/init",
                    "environment": "SANDBOX",
                    "fields": [{"name": "order_invoice_number", "value": "SO261227-TEST01"}],
                },
            )
            return

        if path == "/api/shop/orders/lookup/" and req.method == "POST":
            body = json.loads(req.post_data or "{}")
            if body.get("order_code") == "SO261227-SHORT1":
                fulfill_json(
                    route,
                    200,
                    {
                        "order_code": "SO261227-SHORT1",
                        "status": "BOOKED",
                        "state": "payment_short",
                        "status_label": "Đã nhận một phần tiền",
                        "placed_at": "2026-12-27T02:00:00Z",
                        "paid_at": None,
                        "delivered_at": None,
                        "booked_expires_at": "2026-12-27T02:30:00Z",
                        "server_now": "2026-12-27T04:30:00Z",
                        "hold_minutes": 30,
                        "payment_pending_minutes": 5,
                        "payment_pending_since": None,
                        "delivery": None,
                        "lines": [
                            {
                                "item_code": "MUC-ONG",
                                "name": "Mực ống",
                                "unit": "kg",
                                "qty": "1.5",
                                "amount": "270000",
                                "rate": "180000",
                            },
                            {
                                "item_code": "COMBO-HAISAN-GD",
                                "name": "Combo hải sản gia đình",
                                "unit": "combo",
                                "qty": "1",
                                "amount": "450000",
                                "rate": "450000",
                            },
                        ],
                        "subtotal": "720000",
                        "discount": {"source": None, "code": None, "amount": "0"},
                        "total_amount": "720000",
                        "paid_total": "500000",
                        "missing": "220000",
                        "cancel_notice": None,
                        "late_payment": False,
                        "lookup_token": "route-token-short1",
                    },
                )
                return
            if body.get("order_code") == "SO261227-SHORT2":
                fulfill_json(
                    route,
                    200,
                    {
                        "order_code": "SO261227-SHORT2",
                        "status": "BOOKED",
                        "state": "payment_short",
                        "status_label": "Đã nhận một phần tiền",
                        "placed_at": "2026-12-27T02:10:00Z",
                        "paid_at": None,
                        "delivered_at": None,
                        "booked_expires_at": "2026-12-27T02:40:00Z",
                        "server_now": "2026-12-27T04:30:00Z",
                        "hold_minutes": 30,
                        "payment_pending_minutes": 5,
                        "payment_pending_since": None,
                        "delivery": None,
                        "lines": [
                            {
                                "item_code": "MUC-ONG",
                                "name": "Mực ống",
                                "unit": "kg",
                                "qty": "1.5",
                                "amount": "270000",
                                "rate": "180000",
                            },
                            {
                                "item_code": "COMBO-HAISAN-GD",
                                "name": "Combo hải sản gia đình",
                                "unit": "combo",
                                "qty": "1",
                                "amount": "450000",
                                "rate": "450000",
                            },
                        ],
                        "subtotal": "720000",
                        "discount": {"source": "voucher", "code": "CA50", "amount": "50000"},
                        "total_amount": "670000",
                        "paid_total": "400000",
                        "missing": "270000",
                        "cancel_notice": None,
                        "late_payment": False,
                        "lookup_token": "route-token-short2",
                    },
                )
                return
            fulfill_json(route, 404, {"detail": "Không tìm thấy đơn."})
            return

        fulfill_json(route, 404, {"detail": "Not mocked"})

    context.route("**/api/**", handle_api)
    context.route(
        GATEWAY_RE,
        lambda r: r.fulfill(status=200, content_type="text/html", body="<html><body>mock gateway</body></html>"),
    )


def run_route_contract_checks(browser, report: MiniReport, origin: str, shots_dir: Optional[Path]) -> None:
    for width in (360, 1280):
        tag = f"[route/{width}]"
        state = {
            "paused": False,
            "site_info_paused": True,  # site-info cũ vẫn báo paused=True (cache 5 phút), nhưng ordering-status đã mở!
            "ordering_status_mode": "ok",
            "ordering_status_calls": 0,
            "create_mode": "503_plain",
            "created_count": 0,
            "requests": [],
        }
        ctx = browser.new_context(viewport={"width": width, "height": 844 if width < 600 else 900})
        attach_mock_api(ctx, state)
        page = ctx.new_page()
        console_logs = []
        page_errors = []
        page.on("console", lambda m: console_logs.append((m.type, m.text)))
        page.on("pageerror", lambda e: page_errors.append(str(e)))

        # 1. OS-1-AC4 + AC8: site-info còn cache paused=True nhưng ordering-status đã False -> mở thẳng form, không bị kẹt cache!
        seed_cart(page, origin)
        page.goto(origin + "/shop/checkout/", wait_until="networkidle")
        page.wait_for_selector("#f-name", timeout=10000)
        report.ok(
            f"{tag} OS-1-AC4 site-info cache cũ paused=true nhưng ordering-status paused=false -> mở form ngay, không kẹt cache",
            page.locator("#f-name").is_visible() and state["ordering_status_calls"] >= 1,
            state["ordering_status_calls"],
        )

        # 2. OS-1-AC8: 503 không mã -> banner lỗi hệ thống (câu B), KHÔNG có chữ "tạm ngưng", form giữ nguyên
        fill_checkout_form(page)
        page.get_by_role("button", name="Đặt hàng").click()
        banner = page.get_by_test_id("checkout-system-error-banner")
        banner.wait_for(state="visible", timeout=10000)
        banner_text = banner.inner_text()
        main_text = page.inner_text("main")
        report.ok(
            f"{tag} OS-1-AC8 503 không mã -> hiện banner lỗi hệ thống có hotline, KHÔNG chứa chữ 'tạm ngưng'",
            "Hệ thống đang bận nên chưa đặt được hàng" in banner_text
            and MOCK_HOTLINE_ROUTE in banner_text
            and "tạm ngưng" not in main_text.lower(),
            banner_text,
        )
        report.ok(
            f"{tag} OS-1-AC8 sau 503 không mã: form và giỏ hàng giữ nguyên, không cuộn ngang",
            page.input_value("#f-name") == FAKE_NAME
            and page.input_value("#f-phone") == FAKE_PHONE
            and "MUC-ONG" in storage_dump(page)
            and no_horizontal_scroll(page, width),
        )
        save_shot(page, shots_dir, "checkout-system-error", width)

        # 2b. 502 HTML từ proxy cũng ra banner lỗi hệ thống, không vỡ JSON
        state["create_mode"] = "502_html"
        page.get_by_role("button", name="Đặt hàng").click()
        page.wait_for_timeout(400)
        report.ok(
            f"{tag} OS-1-AC8 502 Bad Gateway -> vẫn hiện banner lỗi hệ thống, không hiện 'tạm ngưng'",
            banner.is_visible() and "tạm ngưng" not in page.inner_text("main").lower(),
        )

        # 3. OS-1-AC1 & AC3: bấm Đặt hàng đúng lúc Chủ vừa bật tạm ngưng -> 503 SHOP_PAUSED -> màn tạm ngưng có hotline, giỏ còn nguyên
        state["paused"] = True
        state["create_mode"] = "paused"
        page.get_by_role("button", name="Đặt hàng").click()
        paused_screen = page.get_by_test_id("shop-paused-screen")
        paused_screen.wait_for(state="visible", timeout=10000)
        paused_text = paused_screen.inner_text()
        cart_raw = page.evaluate("() => localStorage.getItem('cangcaloc_cart_v1') || ''")
        report.ok(
            f"{tag} OS-1-AC1/AC3 503 SHOP_PAUSED -> màn 'Cá Về tạm ngưng nhận đơn online' có hotline và đủ 3 nút, giỏ còn nguyên",
            "Cá Về tạm ngưng nhận đơn online" in paused_text
            and "Bạn vẫn xem hàng được, giỏ hàng vẫn được giữ." in paused_text
            and f"Gọi {MOCK_HOTLINE_ROUTE}" in paused_text
            and paused_screen.get_by_role("button", name="Thử lại").count() == 1
            and paused_screen.get_by_role("link", name="Xem giỏ").count() == 1
            and "MUC-ONG" in cart_raw
            and no_horizontal_scroll(page, width),
            paused_text,
        )
        save_shot(page, shots_dir, "checkout-paused", width)

        # 4. OS-1-AC4: bấm "Thử lại" khi vẫn đang tạm ngưng -> ở lại màn tạm ngưng; sau khi mở lại -> bấm "Thử lại" về form ngay và đặt được đơn
        calls_before = state["ordering_status_calls"]
        paused_screen.get_by_role("button", name="Thử lại").click()
        page.wait_for_timeout(400)
        report.ok(
            f"{tag} bấm 'Thử lại' khi vẫn đang tạm ngưng -> gọi lại /api/shop/ordering-status/, giữ màn tạm ngưng",
            state["ordering_status_calls"] == calls_before + 1 and paused_screen.is_visible(),
        )

        state["paused"] = False
        state["create_mode"] = "ok"
        paused_screen.get_by_role("button", name="Thử lại").click()
        page.wait_for_selector("#f-name", timeout=10000)
        report.ok(
            f"{tag} OS-1-AC4 Chủ mở lại -> bấm 'Thử lại' quay về form ngay, thông tin đã điền và giỏ còn nguyên",
            page.locator("#f-name").is_visible()
            and page.input_value("#f-name") == FAKE_NAME
            and "MUC-ONG" in (page.evaluate("() => localStorage.getItem('cangcaloc_cart_v1') || ''")),
        )
        page.get_by_role("button", name="Đặt hàng").click()
        page.wait_for_url(GATEWAY_RE, timeout=10000)
        report.ok(
            f"{tag} OS-1-AC4 sau khi mở lại -> đặt đơn thành công ngay (1 đơn)",
            state["created_count"] == 1,
        )

        # 5. Mở thẳng /shop/checkout/ khi đang tạm ngưng -> hiện màn tạm ngưng ngay, khỏi điền form
        seed_cart(page, origin)
        state["paused"] = True
        page.goto(origin + "/shop/checkout/", wait_until="networkidle")
        page.get_by_test_id("shop-paused-screen").wait_for(state="visible", timeout=10000)
        report.ok(
            f"{tag} OS-1-AC1 mở /shop/checkout/ khi đang tạm ngưng -> hiện ngay màn tạm ngưng, không hiện ô nhập form",
            page.locator("#f-name").count() == 0 and page.get_by_test_id("shop-paused-screen").is_visible(),
        )

        # 6. Lỗi gọi ordering-status lúc mở trang -> coi như đang mở (02b §3.5)
        state["ordering_status_mode"] = "error"
        page.goto(origin + "/shop/checkout/", wait_until="networkidle")
        page.wait_for_selector("#f-name", timeout=10000)
        report.ok(
            f"{tag} 02b §3.5 ordering-status lỗi 503 lúc mở -> coi như đang mở, vẫn hiện form",
            page.locator("#f-name").is_visible(),
        )

        # 6b. 503 SHOP_CLOSED (thiếu chính sách quyền riêng tư, 02b §3.4 & §6.4 A): giữ đúng màn EmptyState trước OS-1
        state["paused"] = False
        state["ordering_status_mode"] = "ok"
        state["create_mode"] = "closed"
        fill_checkout_form(page)
        page.get_by_role("button", name="Đặt hàng").click()
        page.locator("#empty-title").wait_for(state="visible", timeout=10000)
        closed_text = page.inner_text("main")
        cart_after_closed = page.evaluate("() => localStorage.getItem('cangcaloc_cart_v1') || ''")
        report.ok(
            f"{tag} 02b §3.4/§6.4A 503 SHOP_CLOSED -> giữ màn EmptyState trước OS-1 (hotline + giữ giỏ, không shop-paused-screen, không nút Thử lại)",
            page.locator("#empty-title").inner_text().strip() == "Cá Về tạm ngưng nhận đơn online"
            and f"Gọi {MOCK_HOTLINE_ROUTE} để đặt hàng." in closed_text
            and "Giỏ hàng vẫn được giữ." in closed_text
            and page.get_by_test_id("shop-paused-screen").count() == 0
            and page.get_by_role("button", name="Thử lại").count() == 0
            and page.get_by_role("link", name="Xem giỏ").count() == 1
            and "MUC-ONG" in cart_after_closed
            and no_horizontal_scroll(page, width),
            closed_text,
        )

        # 7. OS-2 trang đơn `payment_short` (02b §4.6, §6.4 C)
        page.goto(origin + "/shop/orders/", wait_until="networkidle")
        page.fill("#lookup-code", "SO261227-SHORT1")
        page.fill("#lookup-phone", FAKE_PHONE)
        page.get_by_role("button", name="Tra cứu").click()
        heading = page.get_by_role("heading", name="Cá Về đã nhận một phần tiền", level=1)
        heading.wait_for(state="visible", timeout=10000)
        order_text = page.inner_text("main")
        html_content = page.content()
        report.ok(
            f"{tag} OS-2 payment_short -> hiện tiêu đề 'Cá Về đã nhận một phần tiền', thiếu 220.000đ, đã nhận 500.000đ, hotline",
            "Cá Về đã nhận một phần tiền" in order_text
            and "Đơn còn thiếu 220.000đ." in order_text
            and "Hàng vẫn được giữ cho bạn." in order_text
            and "720.000đ" in order_text
            and "500.000đ" in order_text
            and MOCK_HOTLINE_ROUTE in order_text,
            order_text[:350],
        )
        total_label_count = order_text.count("Tổng tiền đơn")
        report.ok(
            f"{tag} OS-2 N5 payment_short -> có đúng 1 chữ 'Tổng tiền đơn' (không lặp ở OrderLines), khối tóm tắt giữ đủ 720.000đ / 500.000đ / 220.000đ",
            total_label_count == 1
            and page.locator("main dt", has_text="Tổng tiền đơn").count() == 1
            and "720.000đ" in order_text
            and "500.000đ" in order_text
            and "220.000đ" in order_text,
            (total_label_count, order_text[:350]),
        )
        report.ok(
            f"{tag} OS-2 payment_short -> KHÔNG đồng hồ đếm ngược, KHÔNG mã QR/nút Thanh toán, KHÔNG tên cổng, KHÔNG lộ PII",
            page.locator("[role=timer]").count() == 0
            and page.locator("#hold-title").count() == 0
            and page.locator("#payment-method-title").count() == 0
            and "quét mã qr" not in order_text.lower()
            and page.get_by_role("button", name=re.compile(r"^Thanh toán")).count() == 0
            and not FORBIDDEN_GATEWAY_NAMES_RE.search(html_content)
            and not contains_pii(page.url + storage_dump(page) + order_text)
            and no_horizontal_scroll(page, width),
            order_text[:250],
        )
        save_shot(page, shots_dir, "order-payment-short", width)

        # 7b. OS-2 N5: đơn `payment_short` có mã giảm giá -> vẫn hiện dòng "Mã giảm giá (…)" và đúng 1 chữ "Tổng tiền đơn"
        page.fill("#other-code", "SO261227-SHORT2")
        page.fill("#other-phone", FAKE_PHONE)
        page.get_by_role("button", name="Tra cứu").click()
        page.get_by_text("SO261227-SHORT2", exact=True).wait_for(state="visible", timeout=10000)
        discount_order_text = page.inner_text("main")
        discount_total_label_count = discount_order_text.count("Tổng tiền đơn")
        report.ok(
            f"{tag} OS-2 N5 payment_short có mã giảm giá -> đúng 1 chữ 'Tổng tiền đơn', hiện dòng 'Mã giảm giá (CA50)' −50.000đ và tóm tắt 670.000đ / 400.000đ / 270.000đ",
            discount_total_label_count == 1
            and "Mã giảm giá (CA50)" in discount_order_text
            and "−50.000đ" in discount_order_text
            and "670.000đ" in discount_order_text
            and "400.000đ" in discount_order_text
            and "270.000đ" in discount_order_text
            and no_horizontal_scroll(page, width),
            (discount_total_label_count, discount_order_text[:350]),
        )

        real_console_errors = [
            text
            for kind, text in console_logs
            if kind == "error" and "Failed to load resource" not in text and "net::ERR" not in text
        ]
        report.ok(
            f"{tag} 0 lỗi JS console / pageerror",
            not real_console_errors and not page_errors,
            (real_console_errors, page_errors),
        )
        ctx.close()


def run_mock_server_checks(browser, report: MiniReport, origin: str, shots_dir: Optional[Path]) -> None:
    """Kiểm trực tiếp trên dev server `NEXT_PUBLIC_USE_MOCK=1` (vd cổng 3201) không dùng route chặn API."""
    for width in (360, 1280):
        tag = f"[mock-dev/{width}]"
        ctx = browser.new_context(viewport={"width": width, "height": 844 if width < 600 else 900})
        page = ctx.new_page()
        console_logs = []
        page_errors = []
        page.on("console", lambda m: console_logs.append((m.type, m.text)))
        page.on("pageerror", lambda e: page_errors.append(str(e)))

        # Bơm giỏ và đảm bảo trạng thái nhận đơn đang mở
        seed_cart(page, origin)
        page.wait_for_function("() => Boolean(window.__caveMock && window.__caveMock.setShopPaused)", timeout=10000)
        page.evaluate("() => window.__caveMock.setShopPaused(false)")

        # 1. Banner lỗi hệ thống qua `#server503` của mock
        page.goto(origin + "/shop/checkout/", wait_until="networkidle")
        page.wait_for_selector("#f-name", timeout=10000)
        fill_checkout_form(page, customer_name=f"{FAKE_NAME} #server503")
        page.get_by_role("button", name="Đặt hàng").click()
        banner = page.get_by_test_id("checkout-system-error-banner")
        banner.wait_for(state="visible", timeout=10000)
        report.ok(
            f"{tag} mock #server503 -> banner lỗi hệ thống có hotline {MOCK_HOTLINE_DEV}, không có 'tạm ngưng', không cuộn ngang",
            "Hệ thống đang bận nên chưa đặt được hàng" in banner.inner_text()
            and MOCK_HOTLINE_DEV in banner.inner_text()
            and "tạm ngưng" not in page.inner_text("main").lower()
            and no_horizontal_scroll(page, width),
        )
        save_shot(page, shots_dir, "mock-checkout-system-error", width)

        # 2. Màn tạm ngưng qua `window.__caveMock.setShopPaused(true)` + nút "Thử lại" sau khi mở lại
        page.evaluate("() => window.__caveMock.setShopPaused(true)")
        page.goto(origin + "/shop/checkout/", wait_until="networkidle")
        paused_screen = page.get_by_test_id("shop-paused-screen")
        paused_screen.wait_for(state="visible", timeout=10000)
        report.ok(
            f"{tag} mock __caveMock.setShopPaused(true) -> mở /shop/checkout/ hiện màn tạm ngưng có hotline {MOCK_HOTLINE_DEV}",
            "Cá Về tạm ngưng nhận đơn online" in paused_screen.inner_text()
            and f"Gọi {MOCK_HOTLINE_DEV}" in paused_screen.inner_text()
            and no_horizontal_scroll(page, width),
        )
        save_shot(page, shots_dir, "mock-checkout-paused", width)

        page.evaluate("() => window.__caveMock.setShopPaused(false)")
        paused_screen.get_by_role("button", name="Thử lại").click()
        page.wait_for_selector("#f-name", timeout=10000)
        report.ok(
            f"{tag} mock __caveMock.setShopPaused(false) rồi bấm 'Thử lại' -> về lại form đặt hàng, giỏ còn nguyên",
            page.locator("#f-name").is_visible()
            and "MUC-ONG" in (page.evaluate("() => localStorage.getItem('cangcaloc_cart_v1') || ''")),
        )

        # 3. Đơn mẫu thiếu tiền quá giờ `SO000000-MOCKB5`
        page.goto(origin + "/shop/orders/", wait_until="networkidle")
        page.fill("#lookup-code", "SO000000-MOCKB5")
        page.fill("#lookup-phone", FAKE_PHONE)
        page.get_by_role("button", name="Tra cứu").click()
        page.get_by_role("heading", name="Cá Về đã nhận một phần tiền", level=1).wait_for(state="visible", timeout=10000)
        main_text = page.inner_text("main")
        report.ok(
            f"{tag} mock đơn SO000000-MOCKB5 -> màn payment_short thiếu 220.000đ, đúng 1 chữ 'Tổng tiền đơn', không đồng hồ, không QR, không cuộn ngang",
            "Cá Về đã nhận một phần tiền" in main_text
            and "Đơn còn thiếu 220.000đ." in main_text
            and main_text.count("Tổng tiền đơn") == 1
            and page.locator("[role=timer]").count() == 0
            and page.locator("#hold-title").count() == 0
            and page.locator("#payment-method-title").count() == 0
            and "quét mã qr" not in main_text.lower()
            and page.get_by_role("button", name=re.compile(r"^Thanh toán")).count() == 0
            and no_horizontal_scroll(page, width),
        )
        save_shot(page, shots_dir, "mock-order-payment-short", width)

        real_console_errors = [
            text
            for kind, text in console_logs
            if kind == "error" and "Failed to load resource" not in text and "net::ERR" not in text
        ]
        report.ok(
            f"{tag} 0 lỗi JS console / pageerror",
            not real_console_errors and not page_errors,
            (real_console_errors, page_errors),
        )
        ctx.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="E2E OS-1 & OS-2 trên Shop: tạm ngưng nhận đơn và đơn thiếu tiền quá giờ")
    parser.add_argument("--shop-url", default="", help="URL Shop đang chạy; bỏ trống thì tự phục vụ frontend/out trên cổng ngẫu nhiên")
    parser.add_argument("--mock-server", action="store_true", help="Chạy kịch bản dành cho dev server NEXT_PUBLIC_USE_MOCK=1")
    parser.add_argument("--shots-dir", default="", help="Thư mục lưu ảnh chụp 360/1280 (đặt ngoài git)")
    args = parser.parse_args()

    shots_dir = Path(args.shots_dir).resolve() if args.shots_dir else None
    report = MiniReport("shop_pause_underpaid_hold")
    server = None
    origin = args.shop_url.rstrip("/")

    if not origin:
        if args.mock_server:
            sys.exit("--mock-server cần truyền kèm --shop-url (ví dụ http://localhost:3201).")
        if not OUT_DIR.is_dir():
            sys.exit(f"Chưa có thư mục build tĩnh {OUT_DIR}. Hãy chạy npm run build ở frontend/ trước.")
        server = EphemeralStaticServer(("127.0.0.1", 0), EphemeralStaticHandler)
        port = server.server_address[1]
        origin = f"http://127.0.0.1:{port}"
        threading.Thread(target=server.serve_forever, daemon=True).start()

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch()
            try:
                if args.mock_server:
                    run_mock_server_checks(browser, report, origin, shots_dir)
                else:
                    run_route_contract_checks(browser, report, origin, shots_dir)
            finally:
                browser.close()
    finally:
        if server is not None:
            server.shutdown()
            server.server_close()

    report.finish()


if __name__ == "__main__":
    main()
