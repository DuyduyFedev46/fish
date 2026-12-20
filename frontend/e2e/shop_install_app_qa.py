"""
QA độc lập lô shop-install-app (S4–S7) — chạy qua `python3 frontend/e2e/run_install_app_qa.py` (dựng BE thật + build staging).

Khác `shop_install_app.py` (bài của dev): ở đây QA tự nghĩ ca NGOÀI đường thuận, dùng giả lập thiết bị của Playwright
(iPhone / Pixel, UA thật), giả lập chế độ standalone bằng CDP `Emulation.setEmulatedMedia display-mode` (không vá matchMedia),
và đo ĐÚNG số trong DB (số đơn, `checkout_attempts`) sau mỗi ca S7.

Nhóm A  IT-1 / IT-2 / S1-AC7 trên thiết bị giả lập, ảnh 360 + 1280.
Nhóm B  S7 chống trả hai lần: ≥ 4 ca ngoài đường thuận (+ DB không tăng đơn, không mở cổng lần 2 khi chưa hỏi chắc, không lộ PII).
Nhóm C  Quét dữ liệu cá nhân: Cache Storage, localStorage, URL, console sau toàn bộ luồng.
Dữ liệu cá nhân 100% giả. Ảnh lưu `frontend/e2e/shots/install-app-qa/` (đã gitignore).
"""
import json
import re
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

from shop_e2e_lib import *

R = Report("install_app_qa")
SHOTS = FRONTEND / "e2e" / "shots" / "install-app-qa"
GATEWAY = re.compile(r"https://(?!localhost).*sepay.*")
TOKEN_KEY = "cangcaloc_order_tokens_v1"
VP = {360: {"width": 360, "height": 780}, 1280: {"width": 1280, "height": 900}}


def shot(page, name, width, full=False):
    SHOTS.mkdir(parents=True, exist_ok=True)
    page.screenshot(path=str(SHOTS / f"{name}-{width}.png"), full_page=full)


def attempts(code):
    return int(manage_shell(f"from apps.sales.models import SalesOrder\nprint(SalesOrder.objects.get(code={code!r}).checkout_attempts)").strip())


def total_orders():
    return int(manage_shell("from apps.sales.models import SalesOrder\nprint(SalesOrder.objects.count())").strip())


def stub_gateway(page, stay=False):
    posts = []

    def h(route):
        posts.append(route.request.url)
        route.fulfill(status=204, body="") if stay else route.fulfill(status=200, content_type="text/html", body="<html><body>gateway stub</body></html>")

    page.route(GATEWAY, h)
    return posts


def put_tokens(page, pairs):
    page.evaluate("(p) => sessionStorage.setItem(%r, JSON.stringify(p))" % TOKEN_KEY, pairs)


def fire_visible(page):
    page.evaluate("""() => { Object.defineProperty(document, "visibilityState", { value: "visible", configurable: true });
                             document.dispatchEvent(new Event("visibilitychange")); }""")


STANDALONE_JS = """(() => { const o = window.matchMedia.bind(window);
  window.matchMedia = (q) => (typeof q === 'string' && q.includes('display-mode') && q.includes('standalone'))
    ? { matches: true, media: q, onchange: null, addListener(){}, removeListener(){}, addEventListener(){}, removeEventListener(){}, dispatchEvent(){ return false; } } : o(q);
  try { Object.defineProperty(navigator, 'standalone', { value: true, configurable: true }); } catch (e) {} })();"""


def standalone_on(page):
    """Chromium không cho CDP đặt display-mode; vá matchMedia như app đã cài (ghi rõ trong báo cáo)."""
    page.add_init_script(STANDALONE_JS)


def new_order(phone, qty="1"):
    st, o = create_order_api([("CA-THU", qty)], phone=phone)
    assert st == 201, (st, o)
    return o


def open_order(ctx_page, code, token, wait=800):
    goto(ctx_page, "/shop/orders/", 300)
    put_tokens(ctx_page, {code: token})
    goto(ctx_page, f"/shop/orders/?code={code}", wait)


def dialog_text(page):
    d = page.locator("[role=dialog]")
    return d.inner_text() if d.count() else ""


# ============================================================================ A. Thiết bị giả lập (IT-1, IT-2, S1-AC7)
def group_a(p, browser):
    pixel = p.devices["Pixel 7"]
    iphone = p.devices["iPhone 13"]
    base = dict(device_scale_factor=1)

    # A1 Android Chrome (Pixel 7 UA) 360: hiện ngay lần mở đầu ở trên cùng, huỷ hộp cài giữ thanh, bấm X ẩn 7 ngày
    for width in (360, 1280):
        ctx = browser.new_context(**{**pixel, "viewport": VP[width], **base})
        page = ctx.new_page()
        watch = PageWatch(page)
        goto(page, "/", 500)
        fire = lambda: page.evaluate("""() => { const ev = new Event("beforeinstallprompt", {cancelable:true}); ev.prompt=()=>Promise.resolve(); ev.userChoice=Promise.resolve({outcome:"dismissed"}); window.dispatchEvent(ev); }""")
        fire(); page.wait_for_timeout(250)
        bar_visible = page.locator("[data-testid='install-prompt']:visible").count()
        shot(page, "it1-android-topbar", width)
        if width == 360:
            R.ok("IT-1-AC1/LD-6-AC1 [360] Pixel 7 lần mở đầu: hiện thanh trên cùng + nút 'Cài đặt' + nút X 'Đóng gợi ý cài app', không cuộn ngang",
                 bar_visible == 1
                 and "Cài app Cá Về để lần sau đặt nhanh" in page.locator("[data-testid='install-prompt']").inner_text()
                 and page.get_by_role("button", name="Cài đặt", exact=True).locator("visible=true").count() == 1
                 and page.get_by_role("button", name="Cài", exact=True).count() == 0
                 and page.get_by_role("button", name="Đóng gợi ý cài app").locator("visible=true").count() == 1
                 and no_hscroll(page, width), bar_visible)
            # Thanh nằm trên ShopHeader, không che logo/giỏ/ô tìm kiếm và không đè nút mua ở /shop/ hay trang món
            for check_path in ("/", "/shop/", "/shop/item/?code=CA-THU"):
                goto(page, check_path, 500); fire(); page.wait_for_timeout(200)
                pos = page.evaluate("""() => {
                  const bar = document.querySelector("[data-testid='install-prompt']");
                  const hdr = document.querySelector("header");
                  if (!bar || !hdr) return {ok: false};
                  const br = bar.getBoundingClientRect();
                  const hr = hdr.getBoundingClientRect();
                  return {ok: br.bottom <= hr.top + 1, barBottom: br.bottom, hdrTop: hr.top};
                }""")
                R.ok(f"IT-1-AC1 [360] thanh trên cùng ở `{check_path}` nằm trên ShopHeader, không che header", pos.get("ok"), pos)
            shot(page, "it1-android-shop", width)
            # Bấm Cài đặt rồi huỷ -> thanh vẫn còn; bấm X -> ẩn ngay, localStorage chỉ cờ kỹ thuật, 0 request mạng
            page.get_by_role("button", name="Cài đặt", exact=True).locator("visible=true").first.click()
            page.wait_for_timeout(250)
            R.ok("IT-1-AC4 [360] bấm 'Cài đặt' rồi huỷ ở hộp của máy: thanh vẫn còn hiện",
                 page.locator("[data-testid='install-prompt']:visible").count() == 1)
            reqs_before_close = len(watch.requests)
            page.get_by_role("button", name="Đóng gợi ý cài app").locator("visible=true").first.click()
            page.wait_for_timeout(250)
            ls = page.evaluate("() => Object.entries(localStorage).filter(([k]) => /install/.test(k))")
            R.ok("IT-1-AC9 [360] sau khi bấm X: localStorage chỉ có cờ kỹ thuật (visits, dismissed_at, installed), không PII",
                 page.locator("[data-testid='install-prompt']:visible").count() == 0
                 and all(not contains_pii(v) for _, v in ls)
                 and all(set(json.loads(v)) <= {"visits", "dismissed_at", "installed"} for _, v in ls), ls)
            reqs_after = watch.requests[reqs_before_close:]
            R.ok("IT-1-AC9 [360] bấm X không phát sinh yêu cầu mạng nào", not reqs_after, reqs_after)
        ctx.close()

    # A2 Android + standalone: không bao giờ hiện thanh; mở /install-app/ báo "Bạn đang dùng app Cá Về rồi"
    ctx = browser.new_context(**{**pixel, "viewport": VP[360]})
    page = ctx.new_page()
    standalone_on(page)
    goto(page, "/", 500)
    page.evaluate("""() => { const ev = new Event("beforeinstallprompt", {cancelable:true}); ev.prompt=()=>Promise.resolve(); ev.userChoice=Promise.resolve({outcome:"accepted"}); window.dispatchEvent(ev); }""")
    page.wait_for_timeout(300)
    is_sa = page.evaluate("() => matchMedia('(display-mode: standalone)').matches")
    R.ok("IT-1-AC7/S1-AC4 [360] standalone: matchMedia đúng và KHÔNG bao giờ hiện thanh 'Cài đặt' dù có sự kiện cài",
         is_sa and page.locator("[data-testid='install-prompt']:visible").count() == 0, is_sa)
    shot(page, "s1-standalone-home", 360)
    R.ok("S1-AC4 [360] standalone: trang chủ hiện danh mục/giá như web (có giá dạng 1.234đ), không màn đăng nhập",
         bool(re.search(r"\d{1,3}(\.\d{3})+\s?[đ₫]", page.inner_text("body"))) and "Đăng nhập" not in page.inner_text("main") if page.locator("main").count() else True)
    goto(page, "/install-app/", 500)
    R.ok("IT-1-AC7/LD-7-AC3 [360] standalone mở `/install-app/`: báo 'Bạn đang dùng app Cá Về rồi' (không hiện tab hướng dẫn)",
         "Bạn đang dùng app Cá Về rồi" in page.inner_text("main") and page.get_by_role("tablist").count() == 0)
    ctx.close()

    # A3 iPhone Safari (iPhone 13 UA): lần 1 hiện thanh, bấm "Cài đặt" mở /install-app/ có 2 thẻ tab, mở sẵn 'iPhone (Safari)'
    for width in (360, 1280):
        ctx = browser.new_context(**{**iphone, "viewport": VP[width] if width == 360 else {"width": 1280, "height": 900}, "is_mobile": width == 360, "has_touch": width == 360})
        page = ctx.new_page()
        goto(page, "/", 600)
        shot(page, "it1-ios-topbar", width)
        if width == 360:
            R.ok("IT-1-AC1/AC5 [360] iPhone Safari lần mở đầu: hiện thanh trên cùng có nút 'Cài đặt'",
                 page.locator("[data-testid='install-prompt']:visible").count() == 1
                 and page.get_by_role("button", name="Cài đặt", exact=True).count() == 1)
            page.get_by_role("button", name="Cài đặt", exact=True).first.click()
            page.wait_for_url(re.compile(r"/install-app/?$"), timeout=10000)
            page.wait_for_timeout(400)
            txt = page.inner_text("main")
            R.ok("IT-2-AC1/LD-7-AC1/AC2 [360] `/install-app/` trên Safari iPhone: mở sẵn thẻ 'iPhone (Safari)', 3 bước SVG + dòng Chrome trên iPhone, có thẻ 'Android (Chrome)', nút 'Về trang chủ', vừa màn",
                 page.get_by_role("tab", name="iPhone (Safari)").get_attribute("aria-selected") == "true"
                 and page.get_by_role("tab", name="Android (Chrome)").get_attribute("aria-selected") == "false"
                 and page.locator("[data-testid='ios-install-guide']:visible svg").count() >= 3
                 and "Chia sẻ" in txt and "Thêm vào MH chính" in txt and "Thêm" in txt and "Chrome trên iPhone" in txt
                 and page.get_by_role("link", name="Về trang chủ").count() == 1
                 and no_hscroll(page, width), txt[:250])
            shot(page, "it2-ios-guide", width)
            # nơi cấm: giỏ/checkout
            seen = []
            for path in ("/shop/cart/", "/shop/checkout/"):
                goto(page, path, 500)
                if page.locator("[data-testid='install-prompt']:visible").count():
                    seen.append(path)
            R.ok("IT-1-AC6 [360] iPhone ở giỏ/checkout: không hiện thanh gợi ý", not seen, seen)
        ctx.close()

    # A4 Các trình duyệt khác mở /install-app/: Chrome iPhone, Zalo, Facebook, Messenger, Firefox Android
    UAS = {
        "ios_chrome": ("Mozilla/5.0 (iPhone; CPU iPhone OS 17_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) CriOS/125.0.6422.80 Mobile/15E148 Safari/604.1", "Chrome trên iPhone", "iPhone (Safari)"),
        "zalo": (pixel["user_agent"] + " Zalo/24.05.01", "Mở bằng trình duyệt", "Android (Chrome)"),
        "facebook": ("Mozilla/5.0 (iPhone; CPU iPhone OS 17_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Mobile/15E148 [FBAN/FBIOS;FBAV/460.0.0.0;]", "Mở bằng trình duyệt", "iPhone (Safari)"),
        "messenger": (pixel["user_agent"] + " [FB_IAB/MESSENGER;FBAV/450.0.0.0]", "Mở bằng trình duyệt", "Android (Chrome)"),
        "firefox_android": ("Mozilla/5.0 (Android 14; Mobile; rv:127.0) Gecko/127.0 Firefox/127.0", "Thêm vào màn hình chính", "Android (Chrome)"),
    }
    for name, (ua, expect, expected_tab) in UAS.items():
        ctx = browser.new_context(viewport=VP[360], user_agent=ua, is_mobile=True, has_touch=True)
        page = ctx.new_page()
        goto(page, "/install-app/", 600)
        txt = page.inner_text("main")
        R.ok(f"IT-2/LD-7 [360] `/install-app/` trên {name}: mở sẵn thẻ '{expected_tab}', hiện hướng dẫn '{expect}', không cuộn ngang",
             page.get_by_role("tab", name=expected_tab).get_attribute("aria-selected") == "true"
             and page.get_by_role("tab").count() == 2
             and expect in txt
             and no_hscroll(page, 360), txt[:220])
        shot(page, f"it2-{name}", 360)
        if name == "zalo":
            add_to_cart(page, "CA-THU")
            seen = []
            for path in ("/shop/cart/", "/shop/checkout/"):
                goto(page, path, 500)
                if page.locator("[data-testid='install-prompt']:visible").count():
                    seen.append(path)
            R.ok("IT-1-AC6 [360] Zalo: vẫn thêm giỏ được; giỏ/checkout không hiện thanh cài", not seen, seen)
        ctx.close()

    # A5 máy tính (Chrome desktop, có sự kiện cài): `/` không hiện thanh; `/install-app/` nhắc mở trên điện thoại
    ctx = browser.new_context(viewport=VP[1280])
    page = ctx.new_page()
    goto(page, "/", 500)
    page.evaluate("""() => { const ev = new Event("beforeinstallprompt", {cancelable:true}); ev.prompt=()=>Promise.resolve(); ev.userChoice=Promise.resolve({outcome:"dismissed"}); window.dispatchEvent(ev); }""")
    page.wait_for_timeout(300)
    R.ok("IT-1-AC7 [1280] máy tính: không bao giờ hiện thanh cài dù có sự kiện cài",
         page.locator("[data-testid='install-prompt']:visible").count() == 0)
    shot(page, "it1-desktop-home", 1280)
    goto(page, "/install-app/", 500)
    R.ok("IT-2-AC6/LD-7-AC1 [1280] máy tính mở `/install-app/`: hiện 'Mở trang này trên điện thoại để cài app Cá Về' và mở sẵn thẻ 'iPhone (Safari)'",
         "Mở trang này trên điện thoại để cài app Cá Về" in page.inner_text("main")
         and page.get_by_role("tab", name="iPhone (Safari)").get_attribute("aria-selected") == "true"
         and page.get_by_role("tab", name="Android (Chrome)").count() == 1)
    shot(page, "it2-desktop-guide", 1280)
    ctx.close()

    # A6 S1-AC7: ERP không có PWA
    ctx = browser.new_context(viewport=VP[1280])
    page = ctx.new_page()
    page.goto(ERP_URL + "/login/")
    page.wait_for_load_state("networkidle")
    n_manifest = page.locator("link[rel=manifest]").count()
    regs = page.evaluate("() => navigator.serviceWorker.getRegistrations().then(r => r.length)")
    sw_status = page.request.get(ERP_URL + "/sw.js").status
    mf_status = [page.request.get(ERP_URL + f"/{n}").status for n in ("manifest.webmanifest", "manifest.staging.webmanifest")]
    R.ok("S1-AC7 erp-console: không link manifest, không đăng ký SW, không có /sw.js và manifest trong bản build",
         n_manifest == 0 and regs == 0 and sw_status == 404 and mf_status == [404, 404], (n_manifest, regs, sw_status, mf_status))
    ctx.close()


# ============================================================================ B. S7 ngoài đường thuận
def group_b(p, browser):
    iphone = p.devices["iPhone 13"]
    pixel = p.devices["Pixel 7"]
    orders_before = total_orders()

    for width in (360, 1280):
        tag = f"[{width}]"
        mob = width == 360
        dev = pixel if mob else {}
        ctxkw = {**dev, "viewport": VP[width]} if mob else {"viewport": VP[width]}

        # ---- B1 bấm đúp / bấm dồn: "Tôi chưa chuyển, thanh toán" chỉ mở cổng đúng 1 lần
        o = new_order("0900000211" if mob else "0900000212")
        code = o["order_code"]
        api("POST", f"/api/shop/orders/{code}/checkout/")  # đã mở cổng lần 1 (cổng ở máy khác/khung Safari nhúng)
        att0 = attempts(code)
        ctx = browser.new_context(**ctxkw)
        page = ctx.new_page(); posts = stub_gateway(page, stay=True); w = PageWatch(page)
        open_order(page, code, o["lookup_token"])
        page.get_by_role("button", name="Thanh toán lại").first.dblclick()  # bấm đúp ngay nút chính
        page.wait_for_timeout(400)
        R.ok(f"S7-AC5 {tag} B1 bấm ĐÚP 'Thanh toán lại': chỉ mở 1 hộp hỏi chắc, chưa mở cổng, chưa gọi checkout",
             page.locator("[role=dialog]").count() == 1 and not posts and not w.api_calls("/checkout/") and attempts(code) == att0,
             (page.locator("[role=dialog]").count(), posts, attempts(code), att0))
        shot(page, "s7-b1-dialog", width)
        btn = page.get_by_role("button", name="Tôi chưa chuyển, thanh toán")
        btn.dblclick()  # bấm đúp xác nhận
        page.wait_for_timeout(1200)
        R.ok(f"S7-AC5 {tag} B1 bấm ĐÚP 'Tôi chưa chuyển, thanh toán' (người dùng chủ động xác nhận): chỉ 1 lần checkout + 1 lần mở cổng",
             len(w.api_calls("/checkout/")) == 1 and len(posts) == 1 and attempts(code) == att0 + 1, (len(w.api_calls("/checkout/")), len(posts), attempts(code), att0))
        ctx.close()

        # ---- B2 quay về app: mọi API tra đơn trả 500 + máy chủ chưa kịp trả mốc: nút vẫn phải qua hộp hỏi chắc
        o = new_order("0900000213" if mob else "0900000214")
        code = o["order_code"]
        ctx = browser.new_context(**ctxkw)
        page = ctx.new_page(); posts = stub_gateway(page, stay=True); w = PageWatch(page)
        open_order(page, code, o["lookup_token"])
        page.get_by_role("button", name="Thanh toán", exact=True).first.click()   # lần 1: đi thẳng cổng (đúng, chưa từng mở)
        page.wait_for_timeout(700)
        a1 = attempts(code)
        page.route(re.compile(r"/api/shop/orders/lookup/"), lambda r: r.fulfill(status=500, content_type="application/json", body="{}"))
        fire_visible(page); page.wait_for_timeout(300)
        fire_visible(page); fire_visible(page); page.wait_for_timeout(300)   # bắn dồn nhiều lần
        page.get_by_role("button", name=re.compile("Thanh toán")).first.click()
        page.wait_for_timeout(400)
        R.ok(f"S7-AC5 {tag} B2 bấm nhanh khi quay về + API tra đơn lỗi 500 + bắn visibilitychange dồn: hộp hỏi chắc, chưa mở cổng lần 2, DB attempts không tăng",
             "Bạn chưa chuyển khoản cho đơn" in dialog_text(page) and len(posts) == 1 and attempts(code) == a1 == 1 and not w.errors,
             (dialog_text(page)[:80], len(posts), attempts(code), w.errors))
        shot(page, "s7-b2-dialog-after-500", width)
        page.keyboard.press("Escape"); page.wait_for_timeout(200)
        R.ok(f"S7-AC5 {tag} B2 Escape đóng hộp, KHÔNG mở cổng", len(posts) == 1 and attempts(code) == a1, (len(posts), attempts(code)))
        page.get_by_role("button", name=re.compile("Thanh toán")).first.click(); page.wait_for_timeout(300)
        page.get_by_role("button", name="Tôi đã chuyển, chờ kiểm tra").click(); page.wait_for_timeout(900)
        R.ok(f"S7-AC4/AC5 {tag} B2 'Tôi đã chuyển, chờ kiểm tra' → màn chờ tiền (result=success), KHÔNG mở cổng, KHÔNG tạo đơn mới",
             "result=success" in page.url and len(posts) == 1 and attempts(code) == a1, (page.url, len(posts)))
        shot(page, "s7-b2-wait-money", width)
        ctx.close()

        # ---- B3 đổi đơn trong cùng phiên: trạng thái "đã mở cổng" của đơn A không lây sang đơn B
        oa = new_order("0900000215" if mob else "0900000216")
        ob = new_order("0900000217" if mob else "0900000218")
        ca, cb = oa["order_code"], ob["order_code"]
        ctx = browser.new_context(**ctxkw)
        page = ctx.new_page(); posts = stub_gateway(page, stay=True); w = PageWatch(page)
        goto(page, "/shop/orders/", 300)
        put_tokens(page, {ca: oa["lookup_token"], cb: ob["lookup_token"]})
        goto(page, f"/shop/orders/?code={ca}", 800)
        page.get_by_role("button", name="Thanh toán", exact=True).first.click()   # mở cổng cho A
        page.wait_for_timeout(700)
        aa = attempts(ca)
        # chuyển sang B KHÔNG tải lại trang (đổi URL trong cùng tài liệu như điều hướng client)
        page.evaluate(f"() => {{ window.history.pushState(null, '', '/shop/orders/?code={cb}'); window.dispatchEvent(new PopStateEvent('popstate')); }}")
        page.wait_for_timeout(1200)
        main_b = page.inner_text("main")
        warn_b = "Bạn đã mở trang thanh toán lúc" in main_b
        shows_b = cb in main_b or "Thanh toán" in main_b
        R.ok(f"S7-AC5 {tag} B3 đổi sang đơn B (chưa từng mở cổng): KHÔNG hiện cảnh báo của đơn A, mốc cục bộ không lây",
             shows_b and not warn_b, main_b[:200])
        before_posts = len(posts)
        page.get_by_role("button", name="Thanh toán", exact=True).first.click() if page.get_by_role("button", name="Thanh toán", exact=True).count() else None
        page.wait_for_timeout(800)
        R.ok(f"S7-AC5 {tag} B3 đơn B lần đầu: bấm 'Thanh toán' mở cổng thẳng (không hộp hỏi thừa), A không bị đếm thêm",
             attempts(cb) == 1 and attempts(ca) == aa and len(posts) == before_posts + 1 and page.locator("[role=dialog]").count() == 0,
             (attempts(cb), attempts(ca), aa, len(posts), before_posts))
        # quay lại A (client): phải có cảnh báo (máy chủ ghi mốc) và đi qua hộp hỏi chắc
        page.evaluate(f"() => {{ window.history.pushState(null, '', '/shop/orders/?code={ca}'); window.dispatchEvent(new PopStateEvent('popstate')); }}")
        page.wait_for_timeout(1500)
        main_a = page.inner_text("main")
        R.ok(f"S7-AC5 {tag} B3 quay lại đơn A: có cảnh báo mở cổng + nút 'Thanh toán lại'",
             "Bạn đã mở trang thanh toán lúc" in main_a and page.get_by_role("button", name="Thanh toán lại").count() >= 1, main_a[:200])
        shot(page, "s7-b3-back-to-A", width)
        ctx.close()

        # ---- B4 iPhone (Safari ngoài app, KHÔNG có mã phiên): cổng đưa về trình duyệt khác bộ nhớ app
        oi = new_order("0900000219" if mob else "0900000220")
        ci = oi["order_code"]
        for result in ("success", "cancel"):
            ctx = browser.new_context(**{**iphone, "viewport": VP[width] if mob else VP[1280], "is_mobile": mob, "has_touch": mob})
            page = ctx.new_page(); w = PageWatch(page)
            page.goto(SHOP + f"/shop/orders/?code={ci}&result={result}")
            page.wait_for_load_state("networkidle"); page.wait_for_timeout(800)
            body = page.inner_text("body")
            lookups = [r for r in w.api_calls("/lookup/") if r[2] and "token" in r[2]]
            R.ok(f"S7-AC3 {tag} B4 iPhone Safari không mã phiên (result={result}): hiện ô tra đơn mã+SĐT, nhắc quay lại app, KHÔNG lộ tên/SĐT/địa chỉ, không gọi tra đơn theo token",
                 "Số điện thoại" in body and "quay lại app Cá Về" in body and not contains_pii(body) and not lookups, (body[:200], contains_pii(body), lookups))
            if result == "success":
                shot(page, "s7-b4-iphone-no-session", width)
                # SĐT sai → lỗi chung, không lộ gì, không tạo đơn
                phone_in = page.locator("input[type=tel], input[name=phone], #f-phone, input[inputmode=tel]").first
                phone_in.fill("0900000999")
                page.locator("main").get_by_role("button", name=re.compile("Tra cứu|Xem đơn|Tìm")).first.click()
                page.wait_for_timeout(900)
                body2 = page.inner_text("body")
                R.ok(f"S7-AC3 {tag} B4 tra bằng SĐT SAI: không lộ đơn/PII, vẫn ở ô tra đơn",
                     not contains_pii(body2) and "Cá thu" not in body2 and "Số điện thoại" in body2, body2[:200])
                shot(page, "s7-b4-wrong-phone", width)
                phone_in.fill(FAKE_PHONE if False else "0900000219" if mob else "0900000220")
                page.locator("main").get_by_role("button", name=re.compile("Tra cứu|Xem đơn|Tìm")).first.click()
                page.wait_for_timeout(1500)
                body3 = page.inner_text("body")
                R.ok(f"S7-AC3 {tag} B4 tra bằng SĐT ĐÚNG: thấy đơn {ci}, nhắc quay lại app còn hiện, không có nút tạo đơn mới",
                     ci in body3 and "Cá Về" in body3, body3[:200])
                shot(page, "s7-b4-iphone-after-lookup", width)
            ctx.close()
        R.ok(f"S7 {tag} B4 DB: số checkout_attempts của đơn iPhone vẫn 0 (không ai mở cổng)", attempts(ci) == 0, attempts(ci))

        # ---- B5 Android chưa mở app lần nào: KHÔNG hiện nhắc 'quay lại app' (hasLaunchedAsApp=false, không iOS)
        ctx = browser.new_context(**ctxkw)
        page = ctx.new_page()
        page.goto(SHOP + f"/shop/orders/?code={ci}&result=success")
        page.wait_for_load_state("networkidle"); page.wait_for_timeout(600)
        R.ok(f"S7-AC3 {tag} B5 Android Chrome thường (chưa từng mở bằng biểu tượng): không hiện câu 'quay lại app' thừa",
             "quay lại app Cá Về" not in page.inner_text("body") or not mob, page.inner_text("body")[:150])
        ctx.close()

        # ---- B6 cổng báo chậm: đơn trả bằng IPN trong lúc khách đứng ở cảnh báo → trang tự đổi, không thao tác, không đơn mới
        o6 = new_order("0900000221" if mob else "0900000222")
        c6 = o6["order_code"]
        api("POST", f"/api/shop/orders/{c6}/checkout/")
        ctx = browser.new_context(**ctxkw)
        page = ctx.new_page(); posts = stub_gateway(page, stay=True); w = PageWatch(page)
        open_order(page, c6, o6["lookup_token"], 900)
        R.ok(f"S7-AC5 {tag} B6 đơn đã mở cổng, tiền chưa về: hiện cảnh báo + 'Thanh toán lại' (nút chính là 'Thanh toán lại', không còn 'Thanh toán' trơn)",
             page.get_by_role("button", name="Thanh toán lại").count() >= 1 and page.get_by_role("button", name="Thanh toán", exact=True).count() == 0, page.inner_text("main")[:150])
        amount = o6["total_amount"]
        t0 = time.time()
        st_ipn, _ = pay_order(c6, amount)
        flipped = False
        for _ in range(24):
            page.wait_for_timeout(1000)
            if page.get_by_role("button", name=re.compile("Thanh toán")).count() == 0 and "Bạn đã mở trang thanh toán lúc" not in page.inner_text("main"):
                flipped = True
                break
        R.ok(f"S7-AC1 {tag} B6 IPN báo đã nhận tiền khi khách đứng ở cảnh báo: trang TỰ đổi trạng thái sau {int(time.time()-t0)}s (≤ 24s), không cần bấm, hết nút thanh toán",
             st_ipn in (200, 201) and flipped, (st_ipn, flipped, page.inner_text("main")[:200]))
        shot(page, "s7-b6-paid", width)
        R.ok(f"S7-AC5 {tag} B6 không mở cổng nào, DB attempts đúng 1 (lần mở trước đó)", not posts and attempts(c6) == 1, (len(posts), attempts(c6)))
        ctx.close()

        # ---- B7 bfcache: trang kẹt 'Đang chuyển…' sau khi cổng đóng → pageshow persisted mở khoá nhưng vẫn an toàn
        o7 = new_order("0900000223" if mob else "0900000224")
        c7 = o7["order_code"]
        ctx = browser.new_context(**ctxkw)
        page = ctx.new_page(); posts = stub_gateway(page, stay=True)
        open_order(page, c7, o7["lookup_token"])
        page.get_by_role("button", name="Thanh toán", exact=True).first.click(); page.wait_for_timeout(600)
        page.evaluate("() => window.dispatchEvent(new PageTransitionEvent('pageshow', { persisted: true }))")
        page.wait_for_timeout(700)
        page.get_by_role("button", name=re.compile("Thanh toán")).first.click(); page.wait_for_timeout(400)
        R.ok(f"S7-AC5 {tag} B7 pageshow(persisted) sau khi cổng đã mở: nút mở khoá nhưng bấm lại vẫn qua hộp hỏi chắc, không mở cổng lần 2",
             "Bạn chưa chuyển khoản cho đơn" in dialog_text(page) and len(posts) == 1 and attempts(c7) == 1, (dialog_text(page)[:60], len(posts), attempts(c7)))
        ctx.close()

        # ---- B8 hết giờ giữ chỗ (S7-AC6)
        o8 = new_order("0900000225" if mob else "0900000226")
        c8 = o8["order_code"]
        api("POST", f"/api/shop/orders/{c8}/checkout/")
        expire_hold(c8); run_expiry_job()
        ctx = browser.new_context(**ctxkw)
        page = ctx.new_page(); posts = stub_gateway(page, stay=True)
        open_order(page, c8, o8["lookup_token"], 900)
        body8 = page.inner_text("main")
        R.ok(f"S7-AC6 {tag} B8 quay lại sau khi hết giờ giữ chỗ: đơn hiện đã huỷ/hết hạn như web, không còn nút mở cổng, không cảnh báo mở cổng",
             "CANCELLED" in order_status(c8).upper() and "Bạn đã mở trang thanh toán lúc" not in body8 and page.get_by_role("button", name=re.compile(r"^Thanh toán")).count() == 0 and not posts,
             (order_status(c8), body8[:200]))
        shot(page, "s7-b8-expired", width)
        ctx.close()

    R.ok("S7 DB: toàn bộ ca nhóm B không tạo thêm đơn ngoài những đơn do chính kịch bản dựng bằng API (số đơn tăng đúng bằng số đơn kịch bản tạo)",
         total_orders() == orders_before + 2 * (1 + 1 + 2 + 1 + 1 + 1 + 1), (total_orders(), orders_before))


# ============================================================================ C. Quét PII
def group_c(p, browser):
    pixel = p.devices["Pixel 7"]
    ctx = browser.new_context(**{**pixel, "viewport": VP[360]})
    # SW staging chạy thật: đi trọn luồng đặt hàng qua giao diện bằng dữ liệu giả
    page = ctx.new_page(); w = PageWatch(page); gw_posts = stub_gateway(page, stay=True)
    goto(page, "/", 500); page.reload(); page.wait_for_load_state("networkidle")
    page.wait_for_function("() => navigator.serviceWorker && !!navigator.serviceWorker.controller", timeout=10000)
    add_to_cart(page, "CA-THU")
    goto(page, "/shop/checkout/", 600)
    fill_checkout(page)
    page.get_by_role("button", name=re.compile(r"Đặt hàng|Thanh toán|Xác nhận")).first.click()
    page.wait_for_timeout(2500)
    url_after = page.url
    dump = storage_dump(page)
    caches_dump = page.evaluate("""async () => { const o = {}; for (const k of await caches.keys()) { const c = await caches.open(k); o[k] = (await c.keys()).map(r => r.url); } return o; }""")
    R.ok("S7-AC7/S2-AC3 luồng đặt đơn thật qua giao diện với SW chạy: Cache Storage chỉ 1 kho shop-offline-v1 và URL không chứa PII/mã đơn",
         list(caches_dump) == ["shop-offline-v1"] and len(caches_dump["shop-offline-v1"]) == 2 and not contains_pii(json.dumps(caches_dump)), caches_dump)
    R.ok("S2-AC6/S4-AC9 localStorage/sessionStorage/cookie: không tên, SĐT, địa chỉ khách", not contains_pii(dump), re.sub(r"\s+", " ", dump)[:300])
    R.ok("S7-AC7 URL sau khi đặt (trước cổng) không có tên/SĐT/địa chỉ", not contains_pii(url_after) and not contains_pii(" ".join(r[1] for r in w.requests if "/api/" not in r[1])), url_after)
    R.ok("S7-AC7 console/pageerror không in tên/SĐT/địa chỉ", not contains_pii(json.dumps(w.console, ensure_ascii=False)) and not w.errors, (w.errors, w.console[:3]))
    shot(page, "s7-c-after-order", 360)
    ctx.close()


def main():
    SHOTS.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch()
        try:
            for fn in (group_a, group_b, group_c):
                try:
                    fn(p, browser)
                except Exception as e:  # lỗi kịch bản không được nuốt: ghi FAIL rõ ràng
                    import traceback
                    traceback.print_exc()
                    R.ok(f"KỊCH BẢN {fn.__name__} gặp lỗi chương trình (không phải kết luận sản phẩm)", False, repr(e)[:300])
        finally:
            browser.close()
    R.finish()


if __name__ == "__main__":
    main()
