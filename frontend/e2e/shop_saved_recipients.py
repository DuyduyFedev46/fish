#!/usr/bin/env python3
"""
E2E RC-1 (2026-12-20-checkout-remember-customer): nhớ và điền sẵn người nhận ngay trên trình duyệt khách.

Kiểm đủ RC-1-AC1…AC10 và 4 điều kiện memo pháp lý (05-phap-ly.md mục 2) ở cả 360 px và 1280 px:
  - AC1 + pháp lý 2.1/2.2: ô tick tách riêng dưới khối người nhận & địa chỉ (trước phương thức thanh toán, cách xa ô đồng ý
    chính sách), mặc định chưa tick, có dòng giải thích pháp lý; không tick không báo lỗi và vẫn đặt đơn bình thường.
  - AC2: đơn lỗi (OUT_OF_STOCK) không lưu; tạo đơn thành công khi đã tick mới lưu vào đúng 1 khoá `shop_saved_recipients_v1`
    (có version, consentVersion, SĐT chuẩn hoá; không lưu mã đơn, giỏ, mã giảm giá, toạ độ, ghi chú).
  - AC3 + AC9 + AC10: mở trang chủ, giỏ, tra đơn không lộ người nhận đã lưu; không có request mạng mới chở PII, không rò URL,
    console, sessionStorage; mở lại `/shop/checkout/` tự điền người gần nhất (gồm tỉnh/phường), ô tick đang chọn, hiện banner
    "Đã điền thông tin lần trước · Xoá thông tin đã lưu".
  - AC4 + AC5: đặt lần 2 với SĐT thứ hai, gõ vài số đầu không gợi ý, gõ đủ 10 số đổi sang người nhận khớp SĐT; sửa tên/địa chỉ
    cập nhật bản lưu; tối đa 3 người nhận, thêm người thứ 4 bỏ người dùng lâu nhất.
  - AC6 + AC7: bỏ tick rồi đặt thành công thì xoá bản của SĐT đó; bấm "Xoá thông tin đã lưu" xoá khoá ngay, form về trống,
    ô tick bỏ chọn, hiện Toast "Đã xoá thông tin đã lưu trên máy này".
  - AC8 + pháp lý 2.3/2.4: dữ liệu hỏng hoặc khác `consentVersion` bị xoá và ô về chưa tick; mã phường không còn trong danh mục
    thì chỉ điền tên, SĐT, số nhà; trình duyệt chặn `localStorage` vẫn mở form và đặt đơn không lỗi console.

Mặc định phục vụ `frontend/out` trên cổng ngẫu nhiên của hệ điều hành (`127.0.0.1:0`, KHÔNG đụng cổng cố định 8000/3000/3100)
và giả lập API công khai qua Playwright `route`. Cũng nhận `--shop-url` khi QA chạy trên máy chủ có sẵn.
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

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
FRONTEND = ROOT / "frontend"
OUT_DIR = FRONTEND / "out"
SHOT_DIR = ROOT / "doc/features/2026-12-20-checkout-remember-customer/shots"

REMEMBER_LABEL = "Nhớ thông tin người nhận trên máy này cho lần đặt sau"
REMEMBER_HINT = (
    'Họ tên, số điện thoại, địa chỉ chỉ lưu trên trình duyệt này, Cá Về không nhận về. '
    'Bạn bỏ tick hoặc bấm "Xoá thông tin đã lưu" bất cứ lúc nào; không tick vẫn đặt hàng bình thường.'
)
PREFILLED_TEXT = "Đã điền thông tin lần trước"
CLEAR_ACTION_TEXT = "Xoá thông tin đã lưu"
CLEARED_TOAST_TEXT = "Đã xoá thông tin đã lưu trên máy này"
STORAGE_KEY = "shop_saved_recipients_v1"

# Dữ liệu cá nhân 100% giả (bất biến 9)
RECIPIENT_1 = {
    "name": "Lê Thị Mẫu",
    "phone": "0900000001",
    "street": "1 Đường Thử",
    "province_name": "Lâm Đồng",
    "ward_name": "Phường Phan Thiết",
}
RECIPIENT_2 = {
    "name": "Trần Văn Giả",
    "phone": "0900000002",
    "street": "2 Đường Mẫu",
    "province_name": "Bình Thuận",
    "district_name": "Phan Thiết",
    "ward_name": "Hàm Tiến",
}
RECIPIENT_3 = {"name": "Phạm Thị Thử", "phone": "0900000003", "street": "3 Đường Giả"}
RECIPIENT_4 = {"name": "Hoàng Văn Bốn", "phone": "0900000004", "street": "4 Đường Thử"}

CART_SAMPLE = [{"item_code": "CA-THU", "name": "Cá thu", "unit": "kg", "price": "165000", "qty": 1}]
GATEWAY_RE = re.compile(r"https://(?!localhost|127\.0\.0\.1).*sepay.*")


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
        if os.path.isfile(candidate) or os.path.isfile(os.path.join(candidate, "index.html")) or os.path.isfile(candidate + ".html"):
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


def attach_mock_api(context, state: dict) -> None:
    """Giả lập toàn bộ API Shop công khai trên localhost:8000 để không cần chạy cổng cố định."""

    def fulfill_json(route, status: int, payload: object):
        route.fulfill(
            status=status,
            headers={"Content-Type": "application/json; charset=utf-8", **cors_headers()},
            body=json.dumps(payload, ensure_ascii=False),
        )

    def handle_api(route):
        req = route.request
        if req.method == "OPTIONS":
            route.fulfill(status=204, headers=cors_headers(), body="")
            return

        parsed = urllib.parse.urlparse(req.url)
        path = parsed.path
        query = urllib.parse.parse_qs(parsed.query)
        state["api_requests"].append((req.method, req.url, req.post_data))

        if path == "/api/public/site-info/":
            fulfill_json(
                route,
                200,
                {
                    "privacy_consent_required": True,
                    "address_search_enabled": False,
                    "policies": {"min_qty_kg": "0.5"},
                    "seller": {
                        "name": "Cá Về (dữ liệu giả)",
                        "phone": "0900000999",
                        "address": "1 Đường Cảng Giả, Phan Thiết",
                    },
                },
            )
            return

        if path == "/api/public/content/pages/by-role/privacy/":
            fulfill_json(
                route,
                200,
                {
                    "slug": "privacy-policy",
                    "title": "Chính sách quyền riêng tư",
                    "version": 1,
                    "version_id": 101,
                    "effective_from": "2026-12-01",
                    "body": "Nội dung chính sách giả lập phục vụ kiểm thử.",
                },
            )
            return

        if path == "/api/public/content/footer-links/":
            fulfill_json(route, 200, [{"slug": "privacy-policy", "title": "Chính sách quyền riêng tư"}])
            return

        if path.startswith("/api/public/content/entries/"):
            fulfill_json(route, 404, {"detail": "Không tìm thấy"})
            return

        if path == "/api/shop/catalog/":
            fulfill_json(
                route,
                200,
                {
                    "groups": [{"slug": "fish", "name": "Cá", "item_count": 1}],
                    "items": [
                        {
                            "item_code": "CA-THU",
                            "name": "Cá thu",
                            "item_type": "SIMPLE",
                            "unit": "kg",
                            "price": "165000",
                            "stock_level": "in",
                            "min_qty": "0.5",
                            "qty_step": "0.5",
                            "group": {"slug": "fish", "name": "Cá"},
                            "short_note": "Cắt khúc cấp đông",
                            "image": None,
                        }
                    ],
                },
            )
            return

        if path == "/api/shop/administrative-units/":
            scheme = (query.get("scheme") or [""])[0]
            level = (query.get("level") or [""])[0]
            parent = (query.get("parent") or [""])[0]
            units = []
            if scheme == "current" and level == "province":
                units = [{"code": "68", "name": "Tỉnh Lâm Đồng"}]
            elif scheme == "current" and level == "ward" and parent == "68":
                units = [] if state.get("drop_current_ward") else [{"code": "22945", "name": "Phường Phan Thiết"}]
            elif scheme == "legacy" and level == "province":
                units = [{"code": "60", "name": "Tỉnh Bình Thuận"}]
            elif scheme == "legacy" and level == "district" and parent == "60":
                units = [{"code": "593", "name": "Thành phố Phan Thiết"}]
            elif scheme == "legacy" and level == "ward" and parent == "593":
                units = [{"code": "22915", "name": "Phường Hàm Tiến"}]
            fulfill_json(route, 200, {"scheme": scheme, "level": level, "parent_code": parent or None, "items": units})
            return

        if path == "/api/shop/vouchers/check/" and req.method == "POST":
            fulfill_json(
                route,
                200,
                {
                    "code": None,
                    "valid": None,
                    "reason_code": None,
                    "subtotal": "165000",
                    "auto_discount_amount": "0",
                    "discount_amount": "0",
                    "missing_amount": None,
                    "applied": {"source": None, "amount": "0"},
                    "total_after": "165000",
                    "terms": None,
                },
            )
            return

        if path == "/api/shop/orders/" and req.method == "POST":
            if state.get("fail_next_order"):
                state["fail_next_order"] = False
                fulfill_json(
                    route,
                    400,
                    {
                        "code": "OUT_OF_STOCK",
                        "detail": "Một số món vừa hết hàng.",
                        "lines": [{"item_code": "CA-THU", "stock_level": "out"}],
                    },
                )
                return
            state["order_seq"] += 1
            order_code = f"SO261220-TEST{state['order_seq']:02d}"
            state["created_orders"].append((order_code, json.loads(req.post_data or "{}")))
            fulfill_json(
                route,
                201,
                {
                    "order_code": order_code,
                    "status": "BOOKED",
                    "subtotal": "165000",
                    "discount": None,
                    "total_amount": "165000",
                    "booked_expires_at": "2026-12-20T12:30:00Z",
                    "server_now": "2026-12-20T12:00:00Z",
                    "hold_minutes": 30,
                    "lines": [{"item_code": "CA-THU", "name": "Cá thu", "unit": "kg", "qty": "1", "rate": "165000", "amount": "165000"}],
                    "lookup_token": f"tok-{order_code}",
                },
            )
            return

        checkout_match = re.fullmatch(r"/api/shop/orders/(SO[\w-]+)/checkout/", path)
        if checkout_match and req.method == "POST":
            order_code = checkout_match.group(1)
            fulfill_json(
                route,
                200,
                {
                    "checkout_url": "https://pay-sandbox.sepay.test/v1/checkout/init",
                    "environment": "SANDBOX",
                    "fields": [
                        {"name": "order_invoice_number", "value": order_code},
                        {"name": "success_url", "value": f"{state['origin']}/shop/orders/?code={order_code}&result=success"},
                        {"name": "cancel_url", "value": f"{state['origin']}/shop/orders/?code={order_code}&result=cancel"},
                        {"name": "error_url", "value": f"{state['origin']}/shop/orders/?code={order_code}&result=error"},
                    ],
                },
            )
            return

        fulfill_json(route, 404, {"detail": "Không tìm thấy"})

    context.route("http://localhost:8000/**", handle_api)
    context.route(
        GATEWAY_RE,
        lambda route: route.fulfill(status=200, content_type="text/html; charset=utf-8", body="<html><body>gateway stub</body></html>"),
    )


def seed_cart(page, origin: str) -> None:
    page.goto(origin + "/shop/orders/", wait_until="networkidle")
    page.evaluate("(items) => localStorage.setItem('cangcaloc_cart_v1', JSON.stringify(items))", CART_SAMPLE)


def open_checkout(page, origin: str) -> None:
    seed_cart(page, origin)
    page.goto(origin + "/shop/checkout/", wait_until="networkidle")
    page.wait_for_selector("#f-name", timeout=10000)
    page.wait_for_timeout(350)


def pick_unit_option(page, field_id: str, label_part: str) -> None:
    page.click(f"#{field_id}")
    combo = page.locator("dialog[open] input[role=combobox]")
    combo.wait_for(state="visible", timeout=5000)
    page.locator("dialog[open] [role=option]", has_text=label_part).first.click()
    page.locator("dialog[open]").wait_for(state="detached", timeout=3000)


def fill_recipient_form(page, recipient: dict, *, legacy: bool = False, check_remember: bool = False) -> None:
    page.fill("#f-name", recipient["name"])
    page.fill("#f-phone", recipient["phone"])
    if legacy:
        page.get_by_label("Địa chỉ cũ (trước sắp xếp)").check()
        pick_unit_option(page, "f-addr-province", recipient["province_name"])
        pick_unit_option(page, "f-addr-district", recipient["district_name"])
        pick_unit_option(page, "f-addr-ward", recipient["ward_name"])
    else:
        page.get_by_label("Địa chỉ mới (sau sắp xếp 01/07/2025)").check()
        pick_unit_option(page, "f-addr-province", recipient.get("province_name", "Lâm Đồng"))
        pick_unit_option(page, "f-addr-ward", recipient.get("ward_name", "Phường Phan Thiết"))
    page.fill("#f-addr", recipient["street"])
    remember_box = page.locator("#f-remember-recipient")
    if check_remember:
        remember_box.check()
    elif remember_box.is_checked():
        remember_box.uncheck()
    page.locator("#f-consent").check()


def no_hscroll(page, width: int) -> bool:
    return page.evaluate("document.documentElement.scrollWidth") <= width


def save_shot(page, name: str, width: int) -> Path:
    SHOT_DIR.mkdir(parents=True, exist_ok=True)
    target = SHOT_DIR / f"{name}-{width}.png"
    page.screenshot(path=str(target), full_page=True)
    return target


def run_viewport_flow(browser, report: MiniReport, origin: str, width: int) -> None:
    tag = f"[{width}]"
    state = {"origin": origin, "order_seq": 0, "created_orders": [], "api_requests": [], "fail_next_order": False, "drop_current_ward": False}
    ctx = browser.new_context(viewport={"width": width, "height": 844 if width < 600 else 900})
    attach_mock_api(ctx, state)
    page = ctx.new_page()
    console_logs = []
    page_errors = []
    page.on("console", lambda m: console_logs.append((m.type, m.text)))
    page.on("pageerror", lambda e: page_errors.append(str(e)))

    # 1. AC1 + Memo pháp lý 2.1, 2.2: ô tick tách riêng, mặc định chưa tick, không tick không báo lỗi và vẫn đặt được
    open_checkout(page, origin)
    remember_box = page.locator("#f-remember-recipient")
    consent_box = page.locator("#f-consent")
    hint_el = page.locator("#f-remember-recipient-hint")
    report.ok(
        f"{tag} RC-1-AC1 có ô tick '{REMEMBER_LABEL}' mặc định chưa tick",
        remember_box.count() == 1
        and not remember_box.is_checked()
        and page.get_by_label(REMEMBER_LABEL, exact=True).count() == 1,
    )
    report.ok(
        f"{tag} RC-1-AC1/LD-5-AC1 ô nhớ có aria-describedby trỏ câu gợi ý ngay khi chưa lỗi; ô đồng ý khác chưa có aria-describedby",
        hint_el.count() == 1
        and hint_el.inner_text().strip() == REMEMBER_HINT
        and remember_box.get_attribute("aria-describedby") == "f-remember-recipient-hint"
        and consent_box.get_attribute("aria-describedby") is None,
        (
            hint_el.inner_text() if hint_el.count() else "",
            remember_box.get_attribute("aria-describedby"),
            consent_box.get_attribute("aria-describedby"),
        ),
    )
    addr_y = page.locator("#f-addr").bounding_box()["y"]
    rem_y = remember_box.bounding_box()["y"]
    pay_y = page.locator("fieldset", has=page.locator("legend", has_text="Phương thức thanh toán")).bounding_box()["y"]
    consent_y = page.locator("#f-consent").bounding_box()["y"]
    report.ok(
        f"{tag} Pháp lý 2.1 ô tick nằm dưới khối địa chỉ và tách khỏi ô đồng ý chính sách bởi khối thanh toán",
        addr_y < rem_y < pay_y < consent_y,
        (addr_y, rem_y, pay_y, consent_y),
    )
    report.ok(f"{tag} RC-1-AC1 không cuộn ngang khi mở form", no_hscroll(page, width))

    # Để trống bấm Đặt hàng -> khối lỗi không liệt kê ô nhớ thông tin; ô đồng ý có lỗi vẫn gắn aria-describedby như cũ (LD-5-AC1)
    page.get_by_role("button", name="Đặt hàng").click()
    page.wait_for_timeout(250)
    alert_text = " ".join(page.locator("[role=alert]").all_inner_texts())
    report.ok(
        f"{tag} Pháp lý 2.1 + LD-5-AC1 không tick ô nhớ không vào khối lỗi; ô đồng ý khi lỗi vẫn trỏ f-consent-error",
        "Còn" in alert_text
        and "Nhớ thông tin" not in alert_text
        and consent_box.get_attribute("aria-describedby") == "f-consent-error"
        and remember_box.get_attribute("aria-describedby") == "f-remember-recipient-hint",
        (alert_text, consent_box.get_attribute("aria-describedby")),
    )

    # Không tick vẫn đặt đơn bình thường và không lưu localStorage
    fill_recipient_form(page, RECIPIENT_1, check_remember=False)
    page.get_by_role("button", name="Đặt hàng").click()
    page.wait_for_url(GATEWAY_RE, timeout=10000)
    page.goto(origin + "/shop/orders/", wait_until="networkidle")
    report.ok(
        f"{tag} Pháp lý 2.1 không tick đặt đơn thành công -> không ghi khoá {STORAGE_KEY}",
        page.evaluate(f"() => localStorage.getItem({STORAGE_KEY!r})") is None,
    )

    # 2. AC2: đã tick nhưng đơn lỗi (OUT_OF_STOCK) -> không lưu; đặt thành công -> lưu đúng 1 khoá chuẩn
    open_checkout(page, origin)
    fill_recipient_form(
        page,
        {**RECIPIENT_1, "phone": "+84 900 000 001"},
        check_remember=True,
    )
    state["fail_next_order"] = True
    page.get_by_role("button", name="Đặt hàng").click()
    page.wait_for_timeout(500)
    report.ok(
        f"{tag} RC-1-AC2 đơn lỗi (hết hàng) -> không lưu người nhận vào localStorage",
        page.locator("[role=dialog]").count() == 1
        and page.evaluate(f"() => localStorage.getItem({STORAGE_KEY!r})") is None,
    )

    # Mở lại form và đặt thành công lần 1
    open_checkout(page, origin)
    fill_recipient_form(
        page,
        {**RECIPIENT_1, "phone": "+84 900 000 001"},
        check_remember=True,
    )
    page.get_by_role("button", name="Đặt hàng").click()
    page.wait_for_url(GATEWAY_RE, timeout=10000)
    page.goto(origin + "/shop/orders/", wait_until="networkidle")
    stored_raw = page.evaluate(f"() => localStorage.getItem({STORAGE_KEY!r})")
    stored = json.loads(stored_raw or "{}")
    forbidden_fields = {"order_code", "items", "voucher_code", "lat", "lng", "note", "notes"}
    rec_keys = set(stored.get("recipients", [{}])[0].keys()) if stored.get("recipients") else set()
    report.ok(
        f"{tag} RC-1-AC2 tạo đơn thành công -> lưu 1 khoá {STORAGE_KEY} có version=1, consentVersion, SĐT chuẩn hoá, không trường cấm",
        stored.get("version") == 1
        and len(stored.get("recipients", [])) == 1
        and stored["recipients"][0]["phone"] == "0900000001"
        and stored["recipients"][0]["consentVersion"] == "2026-12-20"
        and not (rec_keys & forbidden_fields),
        stored,
    )

    # 3. AC9 + AC10: trang chủ, giỏ, tra đơn không hiện thông tin đã lưu; không gửi PII qua mạng hay sessionStorage/URL/console
    leaked_pages = []
    for public_route in ("/", "/shop/cart/", "/shop/orders/"):
        if public_route == "/shop/cart/":
            page.evaluate("(items) => localStorage.setItem('cangcaloc_cart_v1', JSON.stringify(items))", CART_SAMPLE)
        page.goto(origin + public_route, wait_until="networkidle")
        page.wait_for_timeout(250)
        visible_text = page.inner_text("body")
        if any(pii in visible_text for pii in (RECIPIENT_1["name"], RECIPIENT_1["phone"], RECIPIENT_1["street"])):
            leaked_pages.append(public_route)
    report.ok(
        f"{tag} RC-1-AC10 trang chủ, giỏ hàng và tra đơn không hiện người nhận đã lưu",
        not leaked_pages,
        leaked_pages,
    )

    # 4. AC3: mở lại /shop/checkout/ -> tự điền người nhận gần nhất (gồm tỉnh/phường), ô tick đang chọn, có banner
    state["api_requests"].clear()
    open_checkout(page, origin)
    page.wait_for_function(
        "() => document.querySelector('#f-addr-ward')?.innerText.includes('Phường Phan Thiết')",
        timeout=5000,
    )
    clear_btn = page.get_by_role("button", name=CLEAR_ACTION_TEXT)
    clear_box = clear_btn.bounding_box()
    dot_visible = page.evaluate(
        """() => {
          const btn = Array.from(document.querySelectorAll('button')).find((b) => b.textContent?.trim() === 'Xoá thông tin đã lưu');
          const dot = btn?.parentElement?.querySelector('[aria-hidden="true"]');
          if (!dot) return false;
          return window.getComputedStyle(dot).display !== 'none';
        }"""
    )
    main_text = page.inner_text("main")
    report.ok(
        f"{tag} RC-1-AC3 mở lại checkout: tự điền tên, SĐT, tỉnh, phường, số nhà; ô tick đang tick; hiện banner + nút xoá >= 44px",
        page.input_value("#f-name") == RECIPIENT_1["name"]
        and page.input_value("#f-phone") == RECIPIENT_1["phone"]
        and "Tỉnh Lâm Đồng" in page.locator("#f-addr-province").inner_text()
        and "Phường Phan Thiết" in page.locator("#f-addr-ward").inner_text()
        and page.input_value("#f-addr") == RECIPIENT_1["street"]
        and page.locator("#f-remember-recipient").is_checked()
        and PREFILLED_TEXT in main_text
        and clear_btn.count() == 1
        and clear_box is not None
        and clear_box["height"] >= 44
        and (not dot_visible if width < 560 else dot_visible)
        and no_hscroll(page, width),
        (page.input_value("#f-name"), page.input_value("#f-phone"), clear_box, dot_visible),
    )
    save_shot(page, "rc1-prefilled", width)

    reqs_on_open = " ".join(f"{u} {body or ''}" for _, u, body in state["api_requests"])
    session_dump = page.evaluate("() => JSON.stringify(Object.entries(sessionStorage))")
    console_dump = " ".join(t for _, t in console_logs)
    pii_check_blob = " ".join([reqs_on_open, page.url, session_dump, console_dump])
    report.ok(
        f"{tag} RC-1-AC9 khi mở lại form: 0 request mạng, URL, sessionStorage hay console chứa tên/SĐT/địa chỉ đã lưu",
        not any(pii in pii_check_blob for pii in (RECIPIENT_1["name"], RECIPIENT_1["phone"], RECIPIENT_1["street"])),
    )

    # 5. AC4 + AC5: đặt lần 2 với người thứ hai (legacy), rồi thử gõ SĐT đổi người nhận & giới hạn tối đa 3
    fill_recipient_form(page, RECIPIENT_2, legacy=True, check_remember=True)
    page.get_by_role("button", name="Đặt hàng").click()
    page.wait_for_url(GATEWAY_RE, timeout=10000)

    open_checkout(page, origin)
    page.wait_for_function(
        "() => document.querySelector('#f-addr-ward')?.innerText.includes('Phường Hàm Tiến')",
        timeout=5000,
    )
    report.ok(
        f"{tag} RC-1-AC3/AC5 sau lần đặt 2: tự điền người gần nhất (Trần Văn Giả, kiểu Địa chỉ cũ)",
        page.input_value("#f-name") == RECIPIENT_2["name"] and page.input_value("#f-phone") == RECIPIENT_2["phone"],
    )

    # Gõ 9 số đầu của người 1 -> chưa đổi
    page.fill("#f-phone", "090000000")
    page.wait_for_timeout(150)
    unchanged_on_partial = page.input_value("#f-name") == RECIPIENT_2["name"]

    # Gõ đủ 10 số của người 1 -> tự đổi sang người 1
    page.fill("#f-phone", RECIPIENT_1["phone"])
    page.wait_for_function(
        "() => document.querySelector('#f-addr-ward')?.innerText.includes('Phường Phan Thiết')",
        timeout=5000,
    )
    report.ok(
        f"{tag} RC-1-AC4 gõ vài số đầu không gợi ý; gõ đủ 10 số đổi tên và địa chỉ sang người nhận thứ nhất",
        unchanged_on_partial
        and page.input_value("#f-name") == RECIPIENT_1["name"]
        and page.input_value("#f-addr") == RECIPIENT_1["street"]
        and "Tỉnh Lâm Đồng" in page.locator("#f-addr-province").inner_text(),
    )

    # AC5 + tái hiện QA B1 (nhánh giữ tick): sửa tên và số nhà, xoá rồi gõ lại số cuối SĐT đang điền -> không mất phần vừa sửa
    page.fill("#f-name", "Lê Thị Mẫu Đổi")
    page.fill("#f-addr", "1B Đường Thử Mới")
    page.fill("#f-phone", RECIPIENT_1["phone"][:-1])
    page.wait_for_timeout(100)
    page.fill("#f-phone", RECIPIENT_1["phone"])
    page.wait_for_timeout(200)
    report.ok(
        f"{tag} QA-B1 (giữ tick): sửa tên/số nhà rồi xoá và gõ lại số cuối SĐT đang điền -> giữ nguyên tên, số nhà, tỉnh/phường",
        page.input_value("#f-name") == "Lê Thị Mẫu Đổi"
        and page.input_value("#f-addr") == "1B Đường Thử Mới"
        and "Tỉnh Lâm Đồng" in page.locator("#f-addr-province").inner_text()
        and "Phường Phan Thiết" in page.locator("#f-addr-ward").inner_text(),
        (page.input_value("#f-name"), page.input_value("#f-addr")),
    )
    page.locator("#f-consent").check()
    page.get_by_role("button", name="Đặt hàng").click()
    page.wait_for_url(GATEWAY_RE, timeout=10000)
    _, sent_b1_keep = state["created_orders"][-1]
    report.ok(
        f"{tag} QA-B1 (giữ tick): payload gửi đơn mang tên và địa chỉ mới khách vừa sửa",
        sent_b1_keep.get("customer", {}).get("name") == "Lê Thị Mẫu Đổi"
        and sent_b1_keep.get("delivery_address_parts", {}).get("street") == "1B Đường Thử Mới",
        sent_b1_keep,
    )

    for extra_rec in (RECIPIENT_3, RECIPIENT_4):
        open_checkout(page, origin)
        fill_recipient_form(page, extra_rec, check_remember=True)
        page.get_by_role("button", name="Đặt hàng").click()
        page.wait_for_url(GATEWAY_RE, timeout=10000)

    page.goto(origin + "/shop/orders/", wait_until="networkidle")
    saved_after_four = json.loads(page.evaluate(f"() => localStorage.getItem({STORAGE_KEY!r})") or "{}").get("recipients", [])
    report.ok(
        f"{tag} RC-1-AC5 cập nhật đúng bản trùng SĐT và giữ tối đa 3 người nhận (bỏ SĐT dùng lâu nhất 0900000002)",
        [r["phone"] for r in saved_after_four] == ["0900000004", "0900000003", "0900000001"]
        and saved_after_four[2]["name"] == "Lê Thị Mẫu Đổi"
        and saved_after_four[2]["street"] == "1B Đường Thử Mới",
        saved_after_four,
    )

    # 6. AC7 + tái hiện QA B1 (nhánh bỏ tick): sửa tên và số nhà, bỏ tick, xoá rồi gõ lại số cuối SĐT -> ô vẫn bỏ tick, đơn gửi bản mới, xoá bản lưu SĐT đó
    open_checkout(page, origin)
    page.wait_for_function(
        "() => document.querySelector('#f-addr-ward')?.innerText.includes('Phường Phan Thiết')",
        timeout=5000,
    )
    page.fill("#f-name", "Người Nhận Mới B1")
    page.fill("#f-addr", "99 Ngõ Địa Chỉ Mới")
    page.locator("#f-remember-recipient").uncheck()
    # Xoá số cuối SĐT (0900000004 -> 090000000) rồi gõ lại đúng số 4
    page.fill("#f-phone", "090000000")
    page.wait_for_timeout(100)
    page.fill("#f-phone", "0900000004")
    page.wait_for_timeout(200)
    report.ok(
        f"{tag} QA-B1 (đã bỏ tick): xoá rồi gõ lại số cuối SĐT -> không đè tên/địa chỉ mới và KHÔNG tự bật lại ô tick",
        page.input_value("#f-name") == "Người Nhận Mới B1"
        and page.input_value("#f-addr") == "99 Ngõ Địa Chỉ Mới"
        and not page.locator("#f-remember-recipient").is_checked(),
        (page.input_value("#f-name"), page.input_value("#f-addr"), page.locator("#f-remember-recipient").is_checked()),
    )
    page.locator("#f-consent").check()
    page.get_by_role("button", name="Đặt hàng").click()
    page.wait_for_url(GATEWAY_RE, timeout=10000)
    _, sent_b1_uncheck = state["created_orders"][-1]
    page.goto(origin + "/shop/orders/", wait_until="networkidle")
    saved_after_uncheck = json.loads(page.evaluate(f"() => localStorage.getItem({STORAGE_KEY!r})") or "{}").get("recipients", [])
    report.ok(
        f"{tag} RC-1-AC7 + QA-B1: payload gửi đúng tên/địa chỉ mới và bản lưu của SĐT 0900000004 đã bị xoá",
        sent_b1_uncheck.get("customer", {}).get("name") == "Người Nhận Mới B1"
        and sent_b1_uncheck.get("delivery_address_parts", {}).get("street") == "99 Ngõ Địa Chỉ Mới"
        and [r["phone"] for r in saved_after_uncheck] == ["0900000003", "0900000001"],
        (sent_b1_uncheck, saved_after_uncheck),
    )

    # 6b. LD-4-AC1 & LD-4-AC2: gõ SĐT lạ khi form còn nguyên vs đã sửa sau khi điền sẵn (danh sách đang lưu: 003, 001)
    open_checkout(page, origin)
    page.wait_for_function(
        "() => document.querySelector('#f-addr-ward')?.innerText.includes('Phường Phan Thiết')",
        timeout=5000,
    )
    # Đang gõ dở 9 chữ số chưa đủ SĐT -> chưa xoá sớm
    page.fill("#f-phone", "090000009")
    page.wait_for_timeout(120)
    kept_while_partial = page.input_value("#f-name") == RECIPIENT_3["name"]
    # Gõ đủ 10 chữ số SĐT lạ chưa lưu khi chưa sửa ô nào -> xoá tên, địa chỉ, số nhà, ẩn banner, ô nhớ về chưa tick
    page.fill("#f-phone", "0900000099")
    page.wait_for_timeout(200)
    report.ok(
        f"{tag} LD-4-AC1 form còn nguyên sau điền sẵn + gõ đủ SĐT lạ -> xoá tên/địa chỉ/số nhà, ẩn banner, bỏ tick ô nhớ",
        kept_while_partial
        and page.input_value("#f-phone") == "0900000099"
        and page.input_value("#f-name") == ""
        and page.input_value("#f-addr") == ""
        and "Chọn tỉnh/thành phố" in page.locator("#f-addr-province").inner_text()
        and page.locator("#f-addr-ward").is_disabled()
        and PREFILLED_TEXT not in page.inner_text("main")
        and page.get_by_role("button", name=CLEAR_ACTION_TEXT).count() == 0
        and not page.locator("#f-remember-recipient").is_checked(),
        (
            kept_while_partial,
            page.input_value("#f-name"),
            page.input_value("#f-addr"),
            page.locator("#f-addr-province").inner_text(),
            page.locator("#f-remember-recipient").is_checked(),
        ),
    )
    # Khách tự tick lại ô nhớ sau khi form đã xoá -> được giữ tick; gõ lại SĐT người A (003) -> điền lại vì lastAppliedPhone đã về null
    page.locator("#f-remember-recipient").check()
    checked_manually_after_clear = page.locator("#f-remember-recipient").is_checked()
    page.fill("#f-phone", "0900000003")
    page.wait_for_function(
        "() => document.querySelector('#f-addr-ward')?.innerText.includes('Phường Phan Thiết')",
        timeout=5000,
    )
    # Khách chủ động tick lại ô nhớ sau khi điền sẵn rồi gõ SĐT lạ khác -> xoá thông tin A nhưng tôn trọng tick khách vừa chọn
    page.locator("#f-remember-recipient").uncheck()
    page.locator("#f-remember-recipient").check()
    page.fill("#f-phone", "0900000098")
    page.wait_for_timeout(200)
    report.ok(
        f"{tag} LD-4-AC1 tôn trọng khi khách chủ động tự tick ô nhớ (cả sau khi xoá lẫn sau khi điền sẵn)",
        checked_manually_after_clear
        and page.input_value("#f-name") == ""
        and page.input_value("#f-addr") == ""
        and page.locator("#f-remember-recipient").is_checked(),
        (checked_manually_after_clear, page.input_value("#f-name"), page.locator("#f-remember-recipient").is_checked()),
    )

    # LD-4-AC2: khách đã sửa bất kỳ ô nào sau khi điền sẵn -> gõ SĐT lạ vẫn giữ nội dung đang gõ; gõ SĐT bản lưu khác (B) -> điền B
    open_checkout(page, origin)
    page.wait_for_function(
        "() => document.querySelector('#f-addr-ward')?.innerText.includes('Phường Phan Thiết')",
        timeout=5000,
    )
    page.fill("#f-name", "Khách Đang Sửa Dở")
    page.fill("#f-phone", "0900000099")
    page.wait_for_timeout(200)
    kept_after_edit = (
        page.input_value("#f-name") == "Khách Đang Sửa Dở"
        and page.input_value("#f-addr") == RECIPIENT_3["street"]
        and "Tỉnh Lâm Đồng" in page.locator("#f-addr-province").inner_text()
        and "Phường Phan Thiết" in page.locator("#f-addr-ward").inner_text()
    )
    page.fill("#f-phone", "0900000001")
    page.wait_for_timeout(250)
    switched_to_other_saved = (
        page.input_value("#f-name") == "Lê Thị Mẫu Đổi"
        and page.input_value("#f-addr") == "1B Đường Thử Mới"
        and PREFILLED_TEXT in page.inner_text("main")
    )
    report.ok(
        f"{tag} LD-4-AC2 đã sửa ô sau điền sẵn: gõ SĐT lạ vẫn giữ nội dung đang gõ; gõ SĐT bản lưu khác (B) thì điền B",
        kept_after_edit and switched_to_other_saved,
        (kept_after_edit, switched_to_other_saved, page.input_value("#f-name"), page.input_value("#f-addr")),
    )

    # Kiểm thêm: khách đã chủ động bỏ tick rồi gõ SĐT của người đã lưu KHÁC (003 -> 001) -> đổi thông tin sang 001 nhưng ô vẫn KHÔNG tự tick lại
    open_checkout(page, origin)
    page.wait_for_function(
        "() => document.querySelector('#f-addr-ward')?.innerText.includes('Phường Phan Thiết')",
        timeout=5000,
    )
    page.locator("#f-remember-recipient").uncheck()
    page.fill("#f-phone", "0900000001")
    page.wait_for_timeout(200)
    report.ok(
        f"{tag} QA-B1: khách đã bỏ tick rồi gõ SĐT bản lưu khác -> điền người kia nhưng ô nhớ vẫn giữ bỏ tick",
        page.input_value("#f-name") == "Lê Thị Mẫu Đổi" and not page.locator("#f-remember-recipient").is_checked(),
        (page.input_value("#f-name"), page.locator("#f-remember-recipient").is_checked()),
    )

    # 7. AC6 + LD-5-AC2: bấm "Xoá thông tin đã lưu" -> xoá khoá ngay, form về trống, ô tick bỏ chọn, Toast không che nút Đặt hàng
    page.get_by_role("button", name=CLEAR_ACTION_TEXT).click()
    page.wait_for_timeout(350)
    toast_text = " ".join(page.locator("[role=status]").all_inner_texts())
    toast_clear_of_cta = True
    toast_box = page.locator("body > div[role=status]").bounding_box()
    cta_box = page.get_by_role("button", name="Đặt hàng").bounding_box()
    if toast_box and cta_box:
        if width < 768:
            toast_clear_of_cta = (toast_box["y"] + toast_box["height"]) <= cta_box["y"]
        else:
            horizontal_overlap = not (
                (toast_box["x"] + toast_box["width"]) <= cta_box["x"]
                or toast_box["x"] >= (cta_box["x"] + cta_box["width"])
            )
            vertical_overlap = not (
                (toast_box["y"] + toast_box["height"]) <= cta_box["y"]
                or toast_box["y"] >= (cta_box["y"] + cta_box["height"])
            )
            toast_clear_of_cta = not (horizontal_overlap and vertical_overlap)
    report.ok(
        f"{tag} RC-1-AC6 bấm '{CLEAR_ACTION_TEXT}': xoá khoá ngay, form trống, ô tick bỏ chọn, hiện Toast (360 px không che nút Đặt hàng)",
        page.evaluate(f"() => localStorage.getItem({STORAGE_KEY!r})") is None
        and page.input_value("#f-name") == ""
        and page.input_value("#f-phone") == ""
        and page.input_value("#f-addr") == ""
        and "Chọn tỉnh/thành phố" in page.locator("#f-addr-province").inner_text()
        and not page.locator("#f-remember-recipient").is_checked()
        and page.get_by_role("button", name=CLEAR_ACTION_TEXT).count() == 0
        and CLEARED_TOAST_TEXT in toast_text
        and toast_clear_of_cta
        and no_hscroll(page, width),
        (toast_text, toast_clear_of_cta),
    )
    save_shot(page, "rc1-after-clear", width)

    # 8. AC8 + Pháp lý 2.3/2.4: dữ liệu hỏng, sai consentVersion, mã phường không còn trong danh mục
    page.goto(origin + "/shop/orders/", wait_until="networkidle")
    page.evaluate(f"() => localStorage.setItem({STORAGE_KEY!r}, '{{corrupted-json')")
    open_checkout(page, origin)
    report.ok(
        f"{tag} RC-1-AC8/Pháp lý 2.3 dữ liệu hỏng: tự xoá khoá, không vỡ form, ô tick giữ chưa chọn",
        page.evaluate(f"() => localStorage.getItem({STORAGE_KEY!r})") is None
        and not page.locator("#f-remember-recipient").is_checked()
        and page.input_value("#f-name") == "",
    )

    # consentVersion cũ -> bỏ bản lưu, ô tick về chưa chọn
    page.goto(origin + "/shop/orders/", wait_until="networkidle")
    page.evaluate(
        f"""() => localStorage.setItem({STORAGE_KEY!r}, JSON.stringify({{
          version: 1,
          recipients: [{{
            name: "Người Bản Cũ",
            phone: "0900000015",
            scheme: "current",
            provinceCode: "68",
            districtCode: "",
            wardCode: "22945",
            street: "15 Đường Cũ",
            savedAt: "2026-12-20T08:00:00.000Z",
            consentVersion: "2025-01-01"
          }}]
        }}))"""
    )
    open_checkout(page, origin)
    report.ok(
        f"{tag} Pháp lý 2.4 bản lưu khác consentVersion hiện tại -> tự bỏ và ô tick về chưa chọn",
        page.evaluate(f"() => localStorage.getItem({STORAGE_KEY!r})") is None
        and not page.locator("#f-remember-recipient").is_checked()
        and page.input_value("#f-name") == "",
    )

    # Mã phường không còn trong danh mục -> chỉ điền tên, SĐT, số nhà
    state["drop_current_ward"] = True
    page.goto(origin + "/shop/orders/", wait_until="networkidle")
    page.evaluate(
        f"""() => localStorage.setItem({STORAGE_KEY!r}, JSON.stringify({{
          version: 1,
          recipients: [{{
            name: "Lê Thị Mẫu",
            phone: "0900000001",
            scheme: "current",
            provinceCode: "68",
            districtCode: "",
            wardCode: "22945",
            street: "1 Đường Thử",
            savedAt: "2026-12-20T08:00:00.000Z",
            consentVersion: "2026-12-20"
          }}]
        }}))"""
    )
    open_checkout(page, origin)
    page.wait_for_timeout(450)
    report.ok(
        f"{tag} RC-1-AC8 mã phường không còn trong danh mục -> chỉ điền tên, SĐT, số nhà; tỉnh/phường để trống",
        page.input_value("#f-name") == "Lê Thị Mẫu"
        and page.input_value("#f-phone") == "0900000001"
        and page.input_value("#f-addr") == "1 Đường Thử"
        and "Chọn tỉnh/thành phố" in page.locator("#f-addr-province").inner_text()
        and page.locator("#f-addr-ward").is_disabled(),
    )
    state["drop_current_ward"] = False

    real_console_errors = [
        text
        for kind, text in console_logs
        if kind == "error" and "Failed to load resource" not in text and "net::ERR" not in text
    ]
    report.ok(f"{tag} 0 lỗi console/pageerror suốt luồng", not real_console_errors and not page_errors, (real_console_errors, page_errors))
    ctx.close()


def run_blocked_storage_check(browser, report: MiniReport, origin: str) -> None:
    """RC-1-AC8: trình duyệt chặn truy cập `shop_saved_recipients_v1` (ném SecurityError) vẫn mở form và đặt đơn êm."""
    state = {"origin": origin, "order_seq": 90, "created_orders": [], "api_requests": [], "fail_next_order": False, "drop_current_ward": False}
    ctx = browser.new_context(viewport={"width": 360, "height": 844})
    attach_mock_api(ctx, state)
    page = ctx.new_page()
    console_logs = []
    page_errors = []
    page.on("console", lambda m: console_logs.append((m.type, m.text)))
    page.on("pageerror", lambda e: page_errors.append(str(e)))

    seed_cart(page, origin)
    # Chặn riêng đọc/ghi/xoá khoá nhớ người nhận (ném SecurityError như chế độ ẩn danh khoá ghi) sau khi giỏ đã có món.
    page.add_init_script(
        f"""(() => {{
          const origGet = Storage.prototype.getItem;
          const origSet = Storage.prototype.setItem;
          const origRemove = Storage.prototype.removeItem;
          Storage.prototype.getItem = function(k) {{
            if (k === {STORAGE_KEY!r}) throw new DOMException("Blocked", "SecurityError");
            return origGet.call(this, k);
          }};
          Storage.prototype.setItem = function(k, v) {{
            if (k === {STORAGE_KEY!r}) throw new DOMException("Blocked", "SecurityError");
            return origSet.call(this, k, v);
          }};
          Storage.prototype.removeItem = function(k) {{
            if (k === {STORAGE_KEY!r}) throw new DOMException("Blocked", "SecurityError");
            return origRemove.call(this, k);
          }};
        }})();"""
    )
    page.goto(origin + "/shop/checkout/", wait_until="networkidle")
    page.wait_for_selector("#f-name", timeout=10000)
    fill_recipient_form(page, RECIPIENT_1, check_remember=True)
    page.get_by_role("button", name="Đặt hàng").click()
    page.wait_for_url(GATEWAY_RE, timeout=10000)
    real_console_errors = [
        text
        for kind, text in console_logs
        if kind == "error" and "Failed to load resource" not in text and "net::ERR" not in text
    ]
    report.ok(
        "[360] RC-1-AC8 localStorage ném SecurityError: không lỗi console, không vỡ form, vẫn đặt đơn thành công",
        len(state["created_orders"]) == 1 and not real_console_errors and not page_errors,
        (real_console_errors, page_errors),
    )
    ctx.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="E2E RC-1: nhớ thông tin người nhận trên máy khách")
    parser.add_argument("--shop-url", default="", help="URL Shop có sẵn; bỏ trống thì tự phục vụ frontend/out trên cổng ngẫu nhiên")
    args = parser.parse_args()

    report = MiniReport("saved_recipients")
    server = None
    origin = args.shop_url.rstrip("/")
    if not origin:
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
                for width in (360, 1280):
                    run_viewport_flow(browser, report, origin, width)
                run_blocked_storage_check(browser, report, origin)
            finally:
                browser.close()
    finally:
        if server is not None:
            server.shutdown()
            server.server_close()

    report.finish()


if __name__ == "__main__":
    main()
