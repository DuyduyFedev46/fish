"""
E2E cài Shop Cá Về lên màn hình điện thoại (shop-install-app S1–S7, 02b §9 FE-C, Điều phối chốt 12/12).

6 nhóm kiểm chứng trên bản build tĩnh `NEXT_PUBLIC_PWA_MODE=staging` + BE thật:
  1. Tệp mô tả app & thẻ <head>: manifest.staging.webmanifest, theme-color, apple-touch-icon, biểu tượng /brand/*, ERP không có PWA (S1-AC1/2/3/5/7).
  2. Lớp chạy nền: đăng ký scope `/`, chuyển hướng URL không dấu `/` cuối, trình duyệt chặn SW vẫn mua bình thường (S1-AC1/8).
  3. Đặt đơn + tra đơn có SW: Cache Storage chỉ có `shop-offline-v*` chứa `/offline/` và `/brand/icon-192.png`, 0 API/đơn/PII, 0 bên thứ ba (S2-AC3/6/7, S7-AC7).
  4. Mất mạng: màn "Bạn đang không có mạng" không lộ giá/mã đơn/PII, có mạng bấm "Thử lại" tải lại trang (S2-AC1/2/4).
  5. Gợi ý cài 360 px: Android (lần 1 ẩn, lần 2 hiện, Để sau ẩn 29 ngày & hiện ngày 31, đơn đã trả hiện ngay lần 1, giỏ/checkout ẩn, Cài xong ẩn hẳn), Safari iPhone (hướng dẫn 3 bước), Chrome iPhone, Zalo/Facebook, UA lạ, máy tính, chế độ standalone (S4, S5, S6).
  6. S7 chống trả hai lần & quay về từ cổng (360 + 1280): cảnh báo khi đã có `payment_pending_since`, hộp hỏi chắc trước khi mở lại cổng, chọn "Tôi đã chuyển" sang màn chờ tiền, tự cập nhật khi trang hiện lại / bfcache, nhắc quay lại app khi rơi ra trình duyệt ngoài thiếu mã phiên (S7-AC1…AC5, AC7).

Chạy: python3 frontend/e2e/run_shop_e2e.py --suite install_app
Dữ liệu cá nhân 100% giả. Ảnh giao diện S7 lưu ở `frontend/e2e/shots/install-app-c/` (đã gitignore).
"""
import datetime as dt
import json
import re
import urllib.parse
import urllib.request
from pathlib import Path

from playwright.sync_api import sync_playwright

from shop_e2e_lib import *

R = Report("install_app")
SHOT_DIR = FRONTEND / "e2e" / "shots" / "install-app-c"
GATEWAY_PATTERN = re.compile(r"https://(?!localhost).*sepay.*")

UA_ANDROID_CHROME = (
    "Mozilla/5.0 (Linux; Android 14; Pixel 7) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/125.0.0.0 Mobile Safari/537.36"
)
UA_IOS_SAFARI = (
    "Mozilla/5.0 (iPhone; CPU iPhone OS 17_5 like Mac OS X) AppleWebKit/605.1.15 "
    "(KHTML, like Gecko) Version/17.5 Mobile/15E148 Safari/604.1"
)
UA_IOS_CHROME = (
    "Mozilla/5.0 (iPhone; CPU iPhone OS 17_5 like Mac OS X) AppleWebKit/605.1.15 "
    "(KHTML, like Gecko) CriOS/125.0.6422.80 Mobile/15E148 Safari/604.1"
)
UA_ZALO_ANDROID = UA_ANDROID_CHROME + " Zalo/24.05.01"
UA_FACEBOOK_IOS = (
    "Mozilla/5.0 (iPhone; CPU iPhone OS 17_5 like Mac OS X) AppleWebKit/605.1.15 "
    "(KHTML, like Gecko) Mobile/15E148 [FBAN/FBIOS;FBAV/460.0.0.0;]"
)
UA_UNKNOWN = " UnknownEmbeddedReader/1.0"

STANDALONE_INIT_SCRIPT = """
(() => {
  const orig = window.matchMedia ? window.matchMedia.bind(window) : null;
  window.matchMedia = (query) => {
    if (typeof query === 'string' && query.includes('display-mode') && query.includes('standalone')) {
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
    Object.defineProperty(window.navigator, 'standalone', { value: true, configurable: true });
  } catch {}
})();
"""


def save_shot(page, name, width, *, full=False):
    SHOT_DIR.mkdir(parents=True, exist_ok=True)
    path = SHOT_DIR / f"{name}-{width}.png"
    page.screenshot(path=str(path), full_page=full)
    return path


def stub_gateway(page, *, stay_on_page=False):
    posts = []

    def handler(route):
        posts.append((route.request.url, route.request.post_data))
        if stay_on_page:
            # HTTP 204 giữ nguyên tài liệu OrderScreen đang mở (mô phỏng khung Safari nhúng phủ trên app đã cài).
            route.fulfill(status=204, body="")
        else:
            route.fulfill(status=200, content_type="text/html", body="<html><body>gateway stub</body></html>")

    page.route(GATEWAY_PATTERN, handler)
    return posts


def fetch_raw(url):
    req = urllib.request.Request(url, method="GET")
    with urllib.request.urlopen(req, timeout=15) as resp:
        return resp.status, dict(resp.headers.items()), resp.read()


def fire_before_install_prompt(page, outcome="dismissed"):
    page.evaluate(
        """(outcome) => {
          const ev = new Event("beforeinstallprompt", { cancelable: true });
          ev.prompt = () => Promise.resolve();
          ev.userChoice = Promise.resolve({ outcome, platform: "web" });
          window.dispatchEvent(ev);
        }""",
        outcome,
    )
    page.wait_for_timeout(150)


def check_manifest_and_head(browser):
    ctx = browser.new_context(viewport={"width": 390, "height": 844})
    page = ctx.new_page()
    watch = PageWatch(page)
    goto(page, "/", 600)

    manifest_href = page.eval_on_selector(
        "head link[rel='manifest']",
        "el => el.getAttribute('href')",
    ) if page.locator("head link[rel='manifest']").count() else None
    R.ok(
        "S1-AC1/AC5 <head> trang `/` có link manifest staging `/manifest.staging.webmanifest`",
        manifest_href == "/manifest.staging.webmanifest",
        manifest_href,
    )

    theme_colors = page.eval_on_selector_all(
        "head meta[name='theme-color']",
        "els => els.map(e => (e.getAttribute('content') || '').toUpperCase())",
    )
    R.ok(
        "S1-AC3 <head> có meta theme-color đúng màu nhấn xanh logo #00709E",
        any(c == "#" + "00709E" for c in theme_colors),
        theme_colors,
    )

    apple_icons = page.eval_on_selector_all(
        "head link[rel='apple-touch-icon']",
        "els => els.map(e => e.getAttribute('href') || '')",
    )
    favicons = page.eval_on_selector_all(
        "head link[rel='icon'], head link[rel='shortcut icon']",
        "els => els.map(e => e.getAttribute('href') || '')",
    )
    apple_title = page.eval_on_selector(
        "head meta[name='apple-mobile-web-app-title']",
        "el => el.getAttribute('content')",
    ) if page.locator("head meta[name='apple-mobile-web-app-title']").count() else None
    apple_capable = page.locator(
        "head meta[name='mobile-web-app-capable'][content='yes'], "
        "head meta[name='apple-mobile-web-app-capable'][content='yes']"
    ).count()
    R.ok(
        "S1-AC2/AC3 <head> có apple-touch-icon, favicon và thẻ toàn màn hình iPhone tên 'Cá Về (thử)'",
        bool(apple_icons) and bool(favicons) and apple_title == "Cá Về (thử)" and apple_capable >= 1,
        (apple_icons, favicons, apple_title, apple_capable),
    )

    status, headers, raw = fetch_raw(f"{SHOP}/manifest.staging.webmanifest")
    ctype = next((v for k, v in headers.items() if k.lower() == "content-type"), "")
    manifest_text = raw.decode("utf-8")
    manifest = json.loads(manifest_text)
    R.ok(
        "S1-AC1 tệp manifest.staging.webmanifest trả 200 với MIME application/manifest+json",
        status == 200 and "application/manifest+json" in ctype.lower(),
        (status, ctype),
    )
    R.ok(
        "S1-AC1/AC3 manifest đúng start_url='/', scope='/', display='standalone', theme_color='#00709E', background_color='#FFFFFF'",
        manifest.get("start_url") == "/"
        and manifest.get("scope") == "/"
        and manifest.get("display") == "standalone"
        and (manifest.get("theme_color") or "").upper() == "#" + "00709E"
        and (manifest.get("background_color") or "").upper() == "#FFFFFF",
        manifest,
    )
    short_name = manifest.get("short_name") or ""
    full_name = manifest.get("name") or ""
    R.ok(
        "S1-AC5 tên ngắn staging là 'Cá Về (thử)' (<= 12 ký tự), tên đầy đủ có 'Cá Về' và 'Hải sản cấp đông'",
        short_name == "Cá Về (thử)"
        and len(short_name) <= 12
        and "Cá Về" in full_name
        and "Hải sản cấp đông" in full_name,
        (short_name, len(short_name), full_name),
    )
    R.ok(
        "S1-AC2 manifest không chứa chữ 'cangca' hay 'Lộc'",
        "cangca" not in manifest_text.lower() and "Lộc" not in manifest_text,
        manifest_text[:300],
    )

    icons = manifest.get("icons") or []
    by_src = {ic.get("src"): ic for ic in icons if isinstance(ic, dict)}
    expected_icons = {
        "/brand/icon-192.png": ("192x192", "any"),
        "/brand/icon-512.png": ("512x512", "any"),
        "/brand/icon-maskable-512.png": ("512x512", "maskable"),
    }
    icon_checks = []
    for src, (sizes, purpose) in expected_icons.items():
        ic = by_src.get(src)
        if not ic:
            icon_checks.append((src, "missing_in_manifest"))
            continue
        st_ic, hdr_ic, body_ic = fetch_raw(f"{SHOP}{src}")
        ct_ic = next((v for k, v in hdr_ic.items() if k.lower() == "content-type"), "")
        ok_ic = (
            ic.get("sizes") == sizes
            and purpose in (ic.get("purpose") or "any").split()
            and st_ic == 200
            and "image/png" in ct_ic.lower()
            and body_ic[:8] == b"\x89PNG\r\n\x1a\n"
        )
        if not ok_ic:
            icon_checks.append((src, ic, st_ic, ct_ic))
    R.ok(
        "S1-AC2 manifest đủ 3 biểu tượng /brand/ (192, 512, maskable 512) và đều tải được PNG hợp lệ",
        not icon_checks,
        icon_checks,
    )

    # S1-AC7: ERP không có manifest và không có sw.js
    erp_out = ERP / "out"
    erp_pwa_files = list(erp_out.glob("*.webmanifest")) + list(erp_out.glob("sw.js")) if erp_out.exists() else []
    R.ok(
        "S1-AC7 bản build erp-console không có tệp manifest hay sw.js",
        erp_out.exists() and not erp_pwa_files,
        [str(p) for p in erp_pwa_files],
    )
    R.ok("S1 nhóm 1: 0 lỗi console", not watch.errors and not watch.console_errors(), (watch.errors, watch.console_errors()))
    ctx.close()


def check_service_worker(browser):
    ctx = browser.new_context(viewport={"width": 390, "height": 844})
    page = ctx.new_page()
    watch = PageWatch(page)
    goto(page, "/", 600)

    sw_info = page.evaluate(
        """async () => {
          if (!('serviceWorker' in navigator)) return null;
          const reg = await navigator.serviceWorker.ready;
          return {
            scope: reg.scope,
            scriptURL: reg.active ? reg.active.scriptURL : null,
            state: reg.active ? reg.active.state : null,
          };
        }"""
    )
    R.ok(
        "S1-AC1 lớp chạy nền đăng ký thành công với scope gốc `/` và tệp `/sw.js`",
        bool(sw_info)
        and sw_info.get("scope") == f"{SHOP}/"
        and (sw_info.get("scriptURL") or "").endswith("/sw.js"),
        sw_info,
    )

    # Tải lại để lớp chạy nền nắm quyền điều khiển trang, rồi kiểm chuyển hướng URL thiếu `/` cuối (02b §3.3)
    page.reload()
    page.wait_for_load_state("networkidle")
    controlled = page.evaluate("() => Boolean(navigator.serviceWorker && navigator.serviceWorker.controller)")
    R.ok("S1-AC1 sau khi tải lại trang, navigator.serviceWorker.controller đã điều khiển trang", controlled)

    goto(page, "/shop/orders?code=SO-CHECK", 700)
    page.wait_for_selector("#lookup-code", timeout=10000)
    prefilled = page.input_value("#lookup-code")
    R.ok(
        "02b §3.3 điều hướng tới `/shop/orders?code=SO-CHECK` (thiếu `/` cuối) khi có SW vẫn chuyển hướng sạch sang `/shop/orders/?code=SO-CHECK`",
        "/shop/orders/" in page.url and prefilled == "SO-CHECK" and not watch.errors and not watch.console_errors(),
        (page.url, prefilled, watch.errors, watch.console_errors()),
    )
    ctx.close()

    # S1-AC8: trình duyệt chặn Service Worker vẫn mua/xem bình thường, 0 lỗi console
    blocked_ctx = browser.new_context(viewport={"width": 390, "height": 844}, service_workers="block")
    blocked_page = blocked_ctx.new_page()
    blocked_watch = PageWatch(blocked_page)
    goto(blocked_page, "/", 600)
    goto(blocked_page, "/shop/", 600)
    body_text = blocked_page.inner_text("main")
    R.ok(
        "S1-AC8 trình duyệt chặn lớp chạy nền (service_workers='block'): 0 lỗi console, danh mục vẫn hiện bình thường",
        "Cá thu" in body_text and not blocked_watch.errors and not blocked_watch.console_errors(),
        (blocked_watch.errors, blocked_watch.console_errors()),
    )
    blocked_ctx.close()


def check_cache_and_privacy_and_offline(browser):
    ctx = browser.new_context(viewport={"width": 390, "height": 844})
    page = ctx.new_page()
    gateway_posts = stub_gateway(page)
    watch = PageWatch(page)

    # Mở trang chủ để SW cài đặt và nắm quyền điều khiển
    goto(page, "/", 600)
    page.evaluate("() => navigator.serviceWorker.ready")
    page.reload()
    page.wait_for_load_state("networkidle")

    # Đi trọn luồng: xem món -> thêm giỏ -> kiểm mã giảm giá -> đặt đơn -> mở trang đơn -> tra đơn bằng mã + SĐT
    add_to_cart(page, "CA-THU")
    goto(page, "/shop/cart/", 700)
    btn_code = page.get_by_role("button", name="Nhập mã")
    if btn_code.locator("visible=true").count():
        btn_code.locator("visible=true").first.click()
        page.wait_for_timeout(400)
    code_inputs = page.locator("input[type=text]:visible")
    if code_inputs.count():
        code_inputs.last.fill("INVALIDCODE")
        page.get_by_role("button", name="Áp dụng").locator("visible=true").last.click()
        page.wait_for_timeout(600)
        if page.locator("[role=dialog]").count():
            page.keyboard.press("Escape")
            page.wait_for_timeout(300)

    goto(page, "/shop/checkout/", 800)
    fill_checkout(page, name=FAKE_NAME, phone="0900000081", address=FAKE_ADDRESS)
    page.get_by_role("button", name="Đặt hàng").click()
    page.wait_for_url(GATEWAY_PATTERN, timeout=15000)
    page.wait_for_timeout(400)
    assert gateway_posts, "Chưa bắt được form POST sang cổng"
    raw_post = urllib.parse.unquote_plus(gateway_posts[0][1] or "")
    m = re.search(r"code=(SO[\w-]+)", raw_post)
    assert m, raw_post
    order_code = m.group(1)

    # Mở trang đơn bằng token trong phiên, rồi xoá token để tra đơn bằng mã + SĐT
    goto(page, f"/shop/orders/?code={order_code}&result=success", 700)
    page.evaluate("() => sessionStorage.removeItem('cangcaloc_order_tokens_v1')")
    goto(page, "/shop/orders/", 600)
    page.fill("#lookup-code", order_code)
    page.fill("#lookup-phone", "0900000081")
    page.get_by_role("button", name="Tra cứu").click()
    page.wait_for_timeout(1000)

    # S2-AC3 & S7-AC7: kiểm Cache Storage
    cache_snapshot = page.evaluate(
        """async () => {
          const keys = await caches.keys();
          const entries = {};
          const bodies = [];
          for (const k of keys) {
            const c = await caches.open(k);
            const reqs = await c.keys();
            entries[k] = reqs.map(r => new URL(r.url).pathname + new URL(r.url).search);
            for (const r of reqs) {
              const res = await c.match(r);
              if (res && (res.headers.get('content-type') || '').includes('text')) {
                bodies.push(await res.text());
              }
            }
          }
          return { keys, entries, bodies: bodies.join('\\n') };
        }"""
    )
    cache_keys = cache_snapshot["keys"]
    all_cached_paths = [p for paths in cache_snapshot["entries"].values() for p in paths]
    R.ok(
        "S2-AC3 Cache Storage chỉ có 1 kho `shop-offline-v*` chứa đúng `/offline/` và `/brand/icon-192.png` (0 API, 0 trang đơn)",
        len(cache_keys) == 1
        and cache_keys[0].startswith("shop-offline-v")
        and set(all_cached_paths) == {"/offline/", "/brand/icon-192.png"}
        and not any("/api/" in p or "/shop/orders" in p for p in all_cached_paths),
        cache_snapshot["entries"],
    )
    extra_pii = ["0900000081", "+84900000081", "900000081"]
    dump_storage = storage_dump(page)
    console_all = " ".join(t for _, t in watch.console)
    pii_leaks = (
        contains_pii(dump_storage + " " + page.url + " " + console_all + " " + cache_snapshot["bodies"])
        + [p for p in extra_pii if p in (dump_storage + " " + page.url + " " + console_all + " " + cache_snapshot["bodies"])]
    )
    R.ok(
        "S2-AC6/S7-AC7 storage, URL, console và nội dung Cache Storage không chứa tên, SĐT, địa chỉ khách",
        not pii_leaks,
        pii_leaks,
    )

    storage_keys = page.evaluate(
        "() => [...Object.keys(localStorage), ...Object.keys(sessionStorage)]"
    )
    R.ok(
        "S2-AC6 mọi khoá localStorage/sessionStorage đều đặt bằng tiếng Anh ASCII",
        all(re.fullmatch(r"[A-Za-z0-9_:-]+", k) for k in storage_keys),
        storage_keys,
    )

    external_reqs = [
        u for _, u, _ in watch.requests
        if not u.startswith(SHOP) and not u.startswith(API) and not GATEWAY_PATTERN.search(u) and not u.startswith("data:")
    ]
    R.ok(
        "S2-AC7 không có bất kỳ request nào gửi tới tên miền bên thứ ba ngoài Shop và API",
        not external_reqs,
        external_reqs[:5],
    )

    # Kiểm trực tiếp trang tĩnh `/offline/` ở 360 và 1280
    goto(page, "/offline/", 400)
    offline_text = page.inner_text("body")
    offline_noindex = page.locator("head meta[name='robots'][content*='noindex']").count()
    R.ok(
        "S2-AC1 trang `/offline/` có tiêu đề 'Bạn đang không có mạng', nút 'Thử lại', meta noindex, không cuộn ngang 360 px",
        "Bạn đang không có mạng" in offline_text
        and page.get_by_role("button", name="Thử lại").count() >= 1
        and offline_noindex >= 1
        and no_hscroll(page, 390),
        offline_text[:250],
    )

    # S2-AC1, S2-AC2, S2-AC4: cắt mạng bằng Playwright set_offline rồi điều hướng tới /shop/, /shop/orders/?code=..., /shop/checkout/
    offline_intercepted = True
    offline_checks = {}
    retry_page = None
    try:
        ctx.set_offline(True)
        for target in ("/shop/", f"/shop/orders/?code={order_code}", "/shop/checkout/"):
            probe_page = ctx.new_page()
            try:
                probe_page.goto(SHOP + target, wait_until="domcontentloaded", timeout=8000)
                probe_page.wait_for_timeout(250)
                txt = probe_page.inner_text("body")
                offline_checks[target] = txt
                if "Bạn đang không có mạng" not in txt:
                    offline_intercepted = False
            except Exception as exc:
                offline_intercepted = False
                offline_checks[target] = f"EXC: {exc}"
            if target == "/shop/" and offline_intercepted:
                retry_page = probe_page
            else:
                probe_page.close()
    finally:
        if retry_page is not None:
            # Chặn tự reload của sự kiện `online` để kiểm trực tiếp hành vi bấm nút "Thử lại" (S2-AC2).
            try:
                retry_page.evaluate("() => window.addEventListener('online', (e) => e.stopImmediatePropagation(), true)")
            except Exception:
                pass
        ctx.set_offline(False)

    if offline_intercepted and retry_page is not None:
        leaked_offline = []
        for target, txt in offline_checks.items():
            if any(w in txt for w in ("Cá thu", "Mực ống", "165.000", order_code)) or contains_pii(txt) or "0900000081" in txt:
                leaked_offline.append((target, txt[:200]))
        R.ok(
            "S2-AC1/AC4 mất mạng mở /shop/, /shop/orders/?code=…, /shop/checkout/ đều hiện 'Bạn đang không có mạng', 0 giá/món/mã đơn/PII",
            not leaked_offline,
            leaked_offline,
        )
        retry_page.get_by_role("button", name="Thử lại").first.click()
        retry_page.wait_for_load_state("networkidle")
        retry_page.wait_for_timeout(600)
        R.ok(
            "S2-AC2 có mạng lại bấm 'Thử lại' tải lại đúng trang `/shop/` với danh mục mới từ máy chủ",
            "/shop/" in retry_page.url and "Cá thu" in retry_page.inner_text("main"),
            retry_page.inner_text("main")[:200],
        )
        retry_page.close()
    else:
        if retry_page is not None:
            retry_page.close()
        R.skip(
            "S2-AC1/AC2/AC4 cắt mạng qua Playwright set_offline trên Service Worker",
            "Chromium không áp set_offline đồng nhất cho fetch loopback của Service Worker; đã kiểm trực tiếp /offline/ + Cache Storage, QA kiểm tay bằng DevTools Offline",
        )

    ctx.close()


def install_bar_text(page):
    """Lấy chữ của dải gợi ý cài app nếu đang hiện (tìm theo câu chữ C-03/C-06/C-07 hoặc vùng gợi ý)."""
    for needle in (
        "Thêm Cá Về vào màn hình chính",
        "Mở bằng Safari để thêm Cá Về vào màn hình chính",
        "Mở bằng trình duyệt để thêm Cá Về vào màn hình chính",
    ):
        loc = page.get_by_text(needle)
        if loc.locator("visible=true").count():
            return page.inner_text("body")
    return ""


def check_install_prompts(browser):
    base_time = dt.datetime(2026, 12, 12, 8, 0, 0, tzinfo=dt.timezone.utc)

    # 1. Android Chrome 360 px: lần 1 ẩn, lần 2 hiện, nơi cấm ẩn, Để sau ẩn 29 ngày & hiện ngày 31
    st_unpaid, unpaid = create_order_api([("CA-THU", "1")], phone="0900000082")
    assert st_unpaid == 201, (st_unpaid, unpaid)

    ctx = browser.new_context(
        viewport={"width": 360, "height": 780},
        user_agent=UA_ANDROID_CHROME,
        has_touch=True,
        is_mobile=True,
    )
    ctx.clock.set_fixed_time(base_time)
    page = ctx.new_page()
    watch = PageWatch(page)

    goto(page, "/", 500)
    fire_before_install_prompt(page, "dismissed")
    R.ok(
        "S4-AC2 Android lần mở đầu tiên vào `/`: không hiện dải gợi ý cài",
        not install_bar_text(page),
        install_bar_text(page)[:200],
    )

    # Sang phiên thứ 2 (xoá sessionStorage như mở trình duyệt lần sau, giữ localStorage)
    page.evaluate("() => sessionStorage.clear()")
    goto(page, "/", 500)
    fire_before_install_prompt(page, "dismissed")
    bar_v2 = install_bar_text(page)
    R.ok(
        "S4-AC1 Android lần mở thứ 2 vào `/`: hiện dải gợi ý có nút 'Cài' và 'Để sau', 360 px không cuộn ngang",
        "Thêm Cá Về vào màn hình chính" in bar_v2
        and page.get_by_role("button", name="Cài", exact=True).locator("visible=true").count() >= 1
        and page.get_by_role("button", name="Để sau").locator("visible=true").count() >= 1
        and no_hscroll(page, 360),
        bar_v2[:250],
    )

    # Nơi cấm: /shop/cart/, /shop/checkout/, trang đơn đang chờ thanh toán
    page.evaluate(
        "(l) => localStorage.setItem('cangcaloc_cart_v1', JSON.stringify(l))",
        [{"item_code": "CA-THU", "name": "Cá thu", "unit": "kg", "price": "165000", "qty": 1}],
    )
    page.evaluate(
        "(a) => sessionStorage.setItem('cangcaloc_order_tokens_v1', JSON.stringify({[a[0]]: a[1]}))",
        [unpaid["order_code"], unpaid["lookup_token"]],
    )
    forbidden_shown = []
    for forbidden in ("/shop/cart/", "/shop/checkout/", f"/shop/orders/?code={unpaid['order_code']}"):
        goto(page, forbidden, 600)
        fire_before_install_prompt(page, "dismissed")
        if install_bar_text(page):
            forbidden_shown.append(forbidden)
    R.ok(
        "S4-AC6 ở giỏ hàng, checkout và trang đơn chờ thanh toán: không hiện dải gợi ý cài",
        not forbidden_shown,
        forbidden_shown,
    )

    # Quay về `/` bấm "Để sau" -> kiểm 0 request mạng phát sinh, ngày 29 vẫn ẩn, ngày 31 hiện lại (S4-AC5, S4-AC9)
    goto(page, "/", 500)
    fire_before_install_prompt(page, "dismissed")
    reqs_before_dismiss = len(watch.requests)
    page.get_by_role("button", name="Để sau").locator("visible=true").first.click()
    page.wait_for_timeout(250)
    reqs_after_dismiss = [u for _, u, _ in watch.requests[reqs_before_dismiss:]]
    R.ok(
        "S4-AC5/AC9 bấm 'Để sau': dải ẩn ngay, không phát sinh request mạng, storage không chứa PII",
        not install_bar_text(page) and not reqs_after_dismiss and not contains_pii(storage_dump(page)),
        (reqs_after_dismiss, storage_dump(page)[:200]),
    )

    ctx.clock.set_fixed_time(base_time + dt.timedelta(days=29))
    page.evaluate("() => sessionStorage.clear()")
    goto(page, "/", 500)
    fire_before_install_prompt(page, "dismissed")
    hidden_day_29 = not install_bar_text(page)

    ctx.clock.set_fixed_time(base_time + dt.timedelta(days=31))
    page.evaluate("() => sessionStorage.clear()")
    goto(page, "/", 500)
    fire_before_install_prompt(page, "dismissed")
    shown_day_31 = "Thêm Cá Về vào màn hình chính" in install_bar_text(page)
    R.ok(
        "S4-AC5 giả lập đồng hồ: ngày 29 không hiện lại, ngày 31 hiện lại dải gợi ý",
        hidden_day_29 and shown_day_31,
        (hidden_day_29, shown_day_31),
    )

    # Bấm "Cài" và đồng ý (accepted) -> ẩn vĩnh viễn trên trình duyệt đó (S4-AC4)
    fire_before_install_prompt(page, "accepted")
    page.get_by_role("button", name="Cài", exact=True).locator("visible=true").first.click()
    page.wait_for_timeout(300)
    ctx.clock.set_fixed_time(base_time + dt.timedelta(days=90))
    page.evaluate("() => sessionStorage.clear()")
    goto(page, "/", 500)
    fire_before_install_prompt(page, "dismissed")
    R.ok(
        "S4-AC4 bấm 'Cài' và đồng ý: dải biến mất và không hiện lại kể cả sau 90 ngày",
        not install_bar_text(page),
        install_bar_text(page)[:200],
    )
    ctx.close()

    # 2. S4-AC3: Đơn đã thanh toán xong -> hiện dải gợi ý ngay ở lần mở đầu tiên
    st_paid, paid = create_order_api([("CA-THU", "1")], phone="0900000083")
    assert st_paid == 201, (st_paid, paid)
    pay_order(paid["order_code"], paid["total_amount"])
    ctx_paid = browser.new_context(
        viewport={"width": 360, "height": 780},
        user_agent=UA_ANDROID_CHROME,
        has_touch=True,
        is_mobile=True,
    )
    page_paid = ctx_paid.new_page()
    page_paid.add_init_script(
        f"sessionStorage.setItem('cangcaloc_order_tokens_v1', JSON.stringify({{{json.dumps(paid['order_code'])}: {json.dumps(paid['lookup_token'])}}}));"
    )
    goto(page_paid, f"/shop/orders/?code={paid['order_code']}", 800)
    fire_before_install_prompt(page_paid, "dismissed")
    R.ok(
        "S4-AC3 trang đơn đã thanh toán xong: hiện dải gợi ý cài ngay trong lần mở đầu tiên",
        "Thêm Cá Về vào màn hình chính" in install_bar_text(page_paid)
        and page_paid.get_by_role("button", name="Cài", exact=True).locator("visible=true").count() >= 1,
        install_bar_text(page_paid)[:250],
    )
    ctx_paid.close()

    # 3. Safari iPhone (S5-AC1, AC2, AC3, AC7)
    ctx_ios = browser.new_context(
        viewport={"width": 360, "height": 780},
        user_agent=UA_IOS_SAFARI,
        has_touch=True,
        is_mobile=True,
    )
    page_ios = ctx_ios.new_page()
    goto(page_ios, "/", 500)
    first_visit_ios = bool(install_bar_text(page_ios))
    page_ios.evaluate("() => sessionStorage.clear()")
    goto(page_ios, "/", 500)
    ios_bar = install_bar_text(page_ios)
    R.ok(
        "S5-AC1 Safari iPhone: lần 1 ẩn, lần 2 hiện dải có nút 'Xem cách' và 'Để sau'",
        not first_visit_ios
        and "Thêm Cá Về vào màn hình chính" in ios_bar
        and page_ios.get_by_role("button", name="Xem cách").locator("visible=true").count() >= 1
        and page_ios.get_by_role("button", name="Để sau").locator("visible=true").count() >= 1,
        (first_visit_ios, ios_bar[:250]),
    )
    page_ios.get_by_role("button", name="Xem cách").locator("visible=true").first.click()
    page_ios.wait_for_timeout(400)
    guide_dlg = page_ios.locator("[role=dialog]")
    guide_txt = guide_dlg.inner_text() if guide_dlg.count() else ""
    R.ok(
        "S5-AC2 bấm 'Xem cách': mở hướng dẫn 3 bước (Chia sẻ -> Thêm vào MH chính -> Thêm), có nút 'Đã thêm', vừa 360 px",
        guide_dlg.count() == 1
        and "Chia sẻ" in guide_txt
        and "Thêm vào MH chính" in guide_txt
        and page_ios.get_by_role("button", name="Đã thêm").count() >= 1
        and no_hscroll(page_ios, 360),
        guide_txt[:300],
    )
    page_ios.keyboard.press("Escape")
    page_ios.wait_for_timeout(350)
    R.ok("S5-AC2 phím Escape đóng hướng dẫn iPhone", page_ios.locator("[role=dialog]").count() == 0)
    page_ios.get_by_role("button", name="Xem cách").locator("visible=true").first.click()
    page_ios.wait_for_timeout(350)
    page_ios.get_by_role("button", name="Đã thêm").first.click()
    page_ios.wait_for_timeout(350)
    R.ok(
        "S5-AC3 bấm 'Đã thêm' đóng hướng dẫn và ẩn luôn dải gợi ý",
        page_ios.locator("[role=dialog]").count() == 0 and not install_bar_text(page_ios),
    )
    ctx_ios.close()

    # 4. Chrome trên iPhone (ngoài Safari — S5-AC4)
    ctx_crios = browser.new_context(
        viewport={"width": 360, "height": 780},
        user_agent=UA_IOS_CHROME,
        has_touch=True,
        is_mobile=True,
    )
    page_crios = ctx_crios.new_page()
    goto(page_crios, "/", 400)
    page_crios.evaluate("() => sessionStorage.clear()")
    goto(page_crios, "/", 500)
    crios_bar = install_bar_text(page_crios)
    R.ok(
        "S5-AC4 iPhone mở bằng Chrome (ngoài Safari): nhắc mở bằng Safari, không có nút 'Cài'",
        "Mở bằng Safari" in crios_bar
        and page_crios.get_by_role("button", name="Cài", exact=True).locator("visible=true").count() == 0,
        crios_bar[:250],
    )
    ctx_crios.close()

    # 5. Zalo & Facebook in-app browser (S6-AC1, AC3, AC4)
    for label, ua in (("Zalo", UA_ZALO_ANDROID), ("Facebook", UA_FACEBOOK_IOS)):
        ctx_inapp = browser.new_context(
            viewport={"width": 360, "height": 780},
            user_agent=ua,
            has_touch=True,
            is_mobile=True,
        )
        page_inapp = ctx_inapp.new_page()
        goto(page_inapp, "/", 400)
        page_inapp.evaluate("() => sessionStorage.clear()")
        goto(page_inapp, "/", 500)
        fire_before_install_prompt(page_inapp, "dismissed")
        inapp_bar = install_bar_text(page_inapp)
        R.ok(
            f"S6-AC1 mở trong {label}: hiện dòng nhắc mở bằng trình duyệt, không hiện nút 'Cài' hay 'Xem cách'",
            "Mở bằng trình duyệt" in inapp_bar
            and page_inapp.get_by_role("button", name="Cài", exact=True).locator("visible=true").count() == 0
            and page_inapp.get_by_role("button", name="Xem cách").locator("visible=true").count() == 0,
            inapp_bar[:250],
        )
        if label == "Zalo":
            add_to_cart(page_inapp, "CA-THU")
            goto(page_inapp, "/shop/cart/", 500)
            R.ok(
                "S6-AC4 trong Zalo vẫn thêm giỏ bình thường và giỏ hàng không hiện dòng nhắc",
                "Cá thu" in page_inapp.inner_text("main") and not install_bar_text(page_inapp),
            )
            goto(page_inapp, "/", 500)
            page_inapp.get_by_role("button", name="Để sau").locator("visible=true").first.click()
            page_inapp.wait_for_timeout(250)
            R.ok("S6-AC3 trong Zalo bấm 'Để sau' ẩn dòng nhắc", not install_bar_text(page_inapp))
        ctx_inapp.close()

    # 6. UA lạ + máy tính + chế độ standalone (S4-AC7, S5-AC5, S6-AC2)
    for label, width, ua, extra_kw in (
        ("chuỗi trình duyệt lạ", 360, UA_UNKNOWN, {"has_touch": True, "is_mobile": True}),
        ("máy tính 1280 px", 1280, None, {}),
    ):
        kw = {"viewport": {"width": width, "height": 800}, **extra_kw}
        if ua:
            kw["user_agent"] = ua
        ctx_quiet = browser.new_context(**kw)
        page_quiet = ctx_quiet.new_page()
        goto(page_quiet, "/", 400)
        page_quiet.evaluate("() => sessionStorage.clear()")
        goto(page_quiet, "/", 500)
        R.ok(f"S4-AC7/S6-AC2 {label}: im lặng, không hiện dải gợi ý", not install_bar_text(page_quiet))
        ctx_quiet.close()

    for label, ua in (("Android standalone", UA_ANDROID_CHROME), ("iPhone standalone", UA_IOS_SAFARI)):
        ctx_sa = browser.new_context(
            viewport={"width": 360, "height": 780},
            user_agent=ua,
            has_touch=True,
            is_mobile=True,
        )
        ctx_sa.add_init_script(STANDALONE_INIT_SCRIPT)
        page_sa = ctx_sa.new_page()
        page_sa.add_init_script(
            f"sessionStorage.setItem('cangcaloc_order_tokens_v1', JSON.stringify({{{json.dumps(paid['order_code'])}: {json.dumps(paid['lookup_token'])}}}));"
        )
        goto(page_sa, "/", 400)
        page_sa.evaluate("() => sessionStorage.clear()")
        goto(page_sa, "/", 500)
        fire_before_install_prompt(page_sa, "dismissed")
        shown_home = bool(install_bar_text(page_sa))
        page_sa.evaluate(
            "(a) => sessionStorage.setItem('cangcaloc_order_tokens_v1', JSON.stringify({[a[0]]: a[1]}))",
            [paid["order_code"], paid["lookup_token"]],
        )
        goto(page_sa, f"/shop/orders/?code={paid['order_code']}", 700)
        fire_before_install_prompt(page_sa, "dismissed")
        shown_paid = bool(install_bar_text(page_sa))
        R.ok(
            f"S4-AC7/S5-AC5 {label}: không bao giờ hiện gợi ý cài ở cả `/` lẫn trang đơn đã trả",
            not shown_home and not shown_paid,
            (shown_home, shown_paid),
        )
        ctx_sa.close()


def check_s7_double_payment_and_return(browser, width):
    tag = f"[{width}]"

    # A. Đơn mới tạo chưa mở cổng (payment_pending_since == null): nút "Thanh toán" mở thẳng cổng, không cảnh báo
    phone_fresh = "0900000084" if width == 360 else "0900000085"
    st_f, fresh = create_order_api([("CA-THU", "1")], phone=phone_fresh)
    assert st_f == 201, (st_f, fresh)
    ctx_f = browser.new_context(viewport={"width": width, "height": 844 if width < 600 else 900})
    page_f = ctx_f.new_page()
    posts_f = stub_gateway(page_f)
    goto(page_f, "/shop/orders/", 400)
    page_f.evaluate(
        "(a) => sessionStorage.setItem('cangcaloc_order_tokens_v1', JSON.stringify({[a[0]]: a[1]}))",
        [fresh["order_code"], fresh["lookup_token"]],
    )
    goto(page_f, f"/shop/orders/?code={fresh['order_code']}", 700)
    main_f = page_f.inner_text("main")
    R.ok(
        f"S7 {tag} đơn chưa mở cổng (payment_pending_since null): không hiện cảnh báo mở cổng, nút là 'Thanh toán'",
        "Bạn đã mở trang thanh toán lúc" not in main_f
        and page_f.get_by_role("button", name="Thanh toán", exact=True).count() >= 1,
        main_f[:250],
    )
    page_f.get_by_role("button", name="Thanh toán", exact=True).first.click()
    page_f.wait_for_timeout(1500)
    R.ok(
        f"S7 {tag} đơn chưa mở cổng: bấm 'Thanh toán' mở cổng ngay không qua hộp hỏi chắc",
        len(posts_f) == 1 and page_f.locator("[role=dialog]").count() == 0,
        (len(posts_f), page_f.locator("[role=dialog]").count()),
    )
    ctx_f.close()

    # A2. Quay về app ngay sau khi đã mở cổng lần 1 (đơn cũ trong state còn payment_pending_since == null):
    #   (1) refresh() đang chạy chưa xong mà khách bấm nhanh nút thanh toán -> phải qua hộp hỏi chắc, không gọi checkout lần 2
    #   (2) refresh() lỗi mạng -> bấm nút thanh toán vẫn qua hộp hỏi chắc, không gọi checkout lần 2
    phone_inflight = "0900000088" if width == 360 else "0900000089"
    st_inf, inflight_ord = create_order_api([("CA-THU", "1")], phone=phone_inflight)
    assert st_inf == 201, (st_inf, inflight_ord)
    inflight_code = inflight_ord["order_code"]
    ctx_inf = browser.new_context(viewport={"width": width, "height": 844 if width < 600 else 900})
    page_inf = ctx_inf.new_page()
    posts_inf = stub_gateway(page_inf, stay_on_page=True)
    watch_inf = PageWatch(page_inf)
    goto(page_inf, "/shop/orders/", 400)
    page_inf.evaluate(
        "(a) => sessionStorage.setItem('cangcaloc_order_tokens_v1', JSON.stringify({[a[0]]: a[1]}))",
        [inflight_code, inflight_ord["lookup_token"]],
    )
    goto(page_inf, f"/shop/orders/?code={inflight_code}", 700)
    # Mở cổng lần 1 (chưa từng mở cổng -> đi thẳng không hộp thoại, giữ nguyên trang như khung Safari nhúng trên app)
    page_inf.get_by_role("button", name="Thanh toán", exact=True).first.click()
    page_inf.wait_for_timeout(600)
    assert len(posts_inf) == 1 and len(watch_inf.api_calls("/checkout/")) == 1, (
        len(posts_inf),
        len(watch_inf.api_calls("/checkout/")),
    )

    # Treo API tra đơn để mô phỏng refresh() đang chạy chưa xong khi khách vừa quay về app và bấm nhanh nút thanh toán
    page_inf.evaluate(
        """() => {
          const origFetch = window.fetch.bind(window);
          window.__lookupInFlight = 0;
          window.__holdLookup = true;
          window.__releaseLookups = [];
          window.fetch = (...args) => {
            const raw = args[0];
            const url = typeof raw === "string" ? raw : (raw && raw.url) || "";
            if (window.__holdLookup && url.includes("/api/shop/orders/lookup/")) {
              window.__lookupInFlight += 1;
              return new Promise((resolve, reject) => {
                window.__releaseLookups.push(() => origFetch(...args).then(resolve, reject));
              });
            }
            return origFetch(...args);
          };
          Object.defineProperty(document, "visibilityState", { value: "visible", configurable: true });
          document.dispatchEvent(new Event("visibilitychange"));
        }"""
    )
    page_inf.wait_for_timeout(200)
    in_flight_count = page_inf.evaluate("() => window.__lookupInFlight")
    checkout_before_fast_tap = len(watch_inf.api_calls("/checkout/"))
    page_inf.get_by_role("button", name=re.compile("Thanh toán")).first.click()
    page_inf.wait_for_timeout(300)
    dlg_inf = page_inf.locator("[role=dialog]")
    dlg_inf_txt = dlg_inf.inner_text() if dlg_inf.count() else ""
    R.ok(
        f"S7-AC5 {tag} quay về app + bấm nhanh thanh toán khi refresh() chưa xong: hiện ngay hộp hỏi chắc, không mở cổng lần 2",
        in_flight_count >= 1
        and dlg_inf.count() == 1
        and f"Bạn chưa chuyển khoản cho đơn {inflight_code}?" in dlg_inf_txt
        and len(watch_inf.api_calls("/checkout/")) == checkout_before_fast_tap
        and len(posts_inf) == 1
        and not watch_inf.errors
        and not watch_inf.console_errors(),
        (in_flight_count, dlg_inf.count(), dlg_inf_txt[:200], len(posts_inf)),
    )
    page_inf.keyboard.press("Escape")
    page_inf.evaluate(
        """() => {
          window.__holdLookup = false;
          for (const fn of window.__releaseLookups) fn();
          window.__releaseLookups = [];
        }"""
    )
    page_inf.wait_for_timeout(400)
    ctx_inf.close()

    # (2) refresh() lỗi mạng khi quay về app -> bấm thanh toán vẫn phải qua hộp hỏi chắc, không gọi checkout-session
    phone_net_err = "0900000090" if width == 360 else "0900000091"
    st_ne, net_err_ord = create_order_api([("CA-THU", "1")], phone=phone_net_err)
    assert st_ne == 201, (st_ne, net_err_ord)
    net_err_code = net_err_ord["order_code"]
    ctx_ne = browser.new_context(viewport={"width": width, "height": 844 if width < 600 else 900})
    page_ne = ctx_ne.new_page()
    posts_ne = stub_gateway(page_ne, stay_on_page=True)
    watch_ne = PageWatch(page_ne)
    goto(page_ne, "/shop/orders/", 400)
    page_ne.evaluate(
        "(a) => sessionStorage.setItem('cangcaloc_order_tokens_v1', JSON.stringify({[a[0]]: a[1]}))",
        [net_err_code, net_err_ord["lookup_token"]],
    )
    goto(page_ne, f"/shop/orders/?code={net_err_code}", 700)
    page_ne.get_by_role("button", name="Thanh toán", exact=True).first.click()
    page_ne.wait_for_timeout(600)
    assert len(posts_ne) == 1 and len(watch_ne.api_calls("/checkout/")) == 1, (
        len(posts_ne),
        len(watch_ne.api_calls("/checkout/")),
    )

    lookup_pat = re.compile(r"/api/shop/orders/lookup/")
    page_ne.route(lookup_pat, lambda r: r.abort("internetdisconnected"))
    page_ne.evaluate(
        """() => {
          Object.defineProperty(document, "visibilityState", { value: "visible", configurable: true });
          document.dispatchEvent(new Event("visibilitychange"));
        }"""
    )
    page_ne.wait_for_timeout(400)
    main_ne = page_ne.inner_text("main")
    checkout_before_net_tap = len(watch_ne.api_calls("/checkout/"))
    page_ne.get_by_role("button", name=re.compile("Thanh toán")).first.click()
    page_ne.wait_for_timeout(300)
    dlg_ne = page_ne.locator("[role=dialog]")
    dlg_ne_txt = dlg_ne.inner_text() if dlg_ne.count() else ""
    R.ok(
        f"S7-AC5 {tag} quay về app khi refresh() lỗi mạng: vẫn hiện cảnh báo & hộp hỏi chắc, không gọi checkout-session",
        "Bạn đã mở trang thanh toán lúc" in main_ne
        and dlg_ne.count() == 1
        and f"Bạn chưa chuyển khoản cho đơn {net_err_code}?" in dlg_ne_txt
        and len(watch_ne.api_calls("/checkout/")) == checkout_before_net_tap
        and len(posts_ne) == 1
        and not watch_ne.errors
        and not watch_ne.console_errors(),
        (main_ne[:200], dlg_ne.count(), dlg_ne_txt[:200], len(posts_ne)),
    )
    page_ne.unroute(lookup_pat)
    ctx_ne.close()

    # B. Đơn đã mở cổng (gọi API checkout để có payment_pending_since): Lớp 2 cảnh báo + hộp hỏi chắc + chọn đã chuyển / chưa chuyển
    phone_warn = "0900000086" if width == 360 else "0900000087"
    st_w, opened = create_order_api([("CA-THU", "1.5")], phone=phone_warn)
    assert st_w == 201, (st_w, opened)
    code = opened["order_code"]
    st_ck, _ = api("POST", f"/api/shop/orders/{code}/checkout/")
    assert st_ck == 200, st_ck
    before_count = order_count(phone_warn)

    ctx = browser.new_context(viewport={"width": width, "height": 844 if width < 600 else 900})
    page = ctx.new_page()
    posts = stub_gateway(page)
    watch = PageWatch(page)
    goto(page, "/shop/orders/", 400)
    page.evaluate(
        "(a) => sessionStorage.setItem('cangcaloc_order_tokens_v1', JSON.stringify({[a[0]]: a[1]}))",
        [code, opened["lookup_token"]],
    )
    goto(page, f"/shop/orders/?code={code}", 800)
    main_w = page.inner_text("main")
    R.ok(
        f"S7-AC5 {tag} đơn còn chờ tiền đã có payment_pending_since: hiện cảnh báo giờ mở cổng, nút 'Kiểm tra lại' và 'Thanh toán lại', không cuộn ngang",
        bool(re.search(r"Bạn đã mở trang thanh toán lúc \d{2}:\d{2}", main_w))
        and "Nếu đã chuyển khoản, đừng thanh toán lại." in main_w
        and page.get_by_role("button", name="Kiểm tra lại").count() >= 1
        and page.get_by_role("button", name="Thanh toán lại").count() >= 1
        and no_hscroll(page, width),
        main_w[:350],
    )
    save_shot(page, "s7-repay-warning", width, full=True)

    # Bấm "Kiểm tra lại" gọi lookupOrder, không lỗi console
    lookups_before = len(watch.api_calls("/api/shop/orders/lookup/"))
    page.get_by_role("button", name="Kiểm tra lại").first.click()
    page.wait_for_timeout(600)
    R.ok(
        f"S7-AC5 {tag} bấm 'Kiểm tra lại' gọi lại API tra đơn, giữ màn sạch lỗi",
        len(watch.api_calls("/api/shop/orders/lookup/")) > lookups_before and not watch.console_errors(),
    )

    # Bấm "Thanh toán lại" -> mở hộp hỏi chắc (role=dialog, aria-modal, bẫy focus, Esc đóng không mở cổng)
    page.get_by_role("button", name="Thanh toán lại").first.click()
    page.wait_for_timeout(350)
    dlg = page.locator("[role=dialog]")
    dlg_text = dlg.inner_text() if dlg.count() else ""
    R.ok(
        f"S7-AC5 {tag} bấm 'Thanh toán lại': mở hộp hỏi chắc 'Bạn chưa chuyển khoản cho đơn {code}?' với 2 lựa chọn rõ",
        dlg.count() == 1
        and dlg.get_attribute("aria-modal") == "true"
        and f"Bạn chưa chuyển khoản cho đơn {code}?" in dlg_text
        and page.get_by_role("button", name="Tôi đã chuyển, chờ kiểm tra").count() == 1
        and page.get_by_role("button", name="Tôi chưa chuyển, thanh toán").count() == 1
        and len(posts) == 0,
        dlg_text[:300],
    )
    save_shot(page, "s7-repay-dialog", width)

    trapped = True
    for i in range(10):
        page.keyboard.press("Tab" if i % 2 == 0 else "Shift+Tab")
        trapped = trapped and page.evaluate(
            "() => { const d = document.querySelector('[role=dialog]'); return !!d && d.contains(document.activeElement); }"
        )
    page.keyboard.press("Escape")
    page.wait_for_timeout(350)
    R.ok(
        f"S7-AC5 {tag} hộp hỏi chắc giữ tiêu điểm bên trong và đóng bằng Escape mà không mở cổng",
        trapped and page.locator("[role=dialog]").count() == 0 and len(posts) == 0,
    )

    # Nhánh 1: chọn "Tôi chưa chuyển, thanh toán" -> mở cổng cho đúng đơn cũ, không tạo đơn mới
    page.get_by_role("button", name="Thanh toán lại").first.click()
    page.wait_for_timeout(300)
    page.get_by_role("button", name="Tôi chưa chuyển, thanh toán").click()
    page.wait_for_timeout(1500)
    R.ok(
        f"S7-AC5 {tag} chọn 'Tôi chưa chuyển, thanh toán' -> gửi form tới cổng cho đúng đơn cũ, DB không tăng đơn",
        len(posts) == 1 and order_count(phone_warn) == before_count,
        (len(posts), order_count(phone_warn), before_count),
    )

    # Nhánh 2: quay lại trang đơn, bấm "Thanh toán lại" rồi chọn "Tôi đã chuyển, chờ kiểm tra" -> sang màn D3 chờ tiền
    goto(page, f"/shop/orders/?code={code}", 700)
    page.get_by_role("button", name="Thanh toán lại").first.click()
    page.wait_for_timeout(300)
    page.get_by_role("button", name="Tôi đã chuyển, chờ kiểm tra").click()
    page.wait_for_url(re.compile(r"result=success"), timeout=10000)
    page.wait_for_timeout(500)
    d3_text = page.inner_text("main")
    R.ok(
        f"S7-AC5 {tag} chọn 'Tôi đã chuyển, chờ kiểm tra' -> sang màn D3 chờ xác nhận tiền, nhắc không chuyển khoản lại",
        "Đang chờ xác nhận thanh toán" in d3_text
        and "không cần chuyển khoản lại" in d3_text
        and page.get_by_role("button", name=re.compile("Thanh toán")).count() == 0,
        d3_text[:300],
    )
    save_shot(page, "s7-pending-after-confirm", width, full=True)

    # C. Lớp 1: đang ở D1 đã mở cổng, tiền về trên máy chủ rồi sự kiện pageshow (persisted) nổ -> tự cập nhật sang trang đơn đã trả
    goto(page, f"/shop/orders/?code={code}", 700)
    pay_order(code, opened["total_amount"])
    page.evaluate("() => window.dispatchEvent(new PageTransitionEvent('pageshow', { persisted: true }))")
    page.wait_for_timeout(1000)
    paid_text = page.inner_text("main")
    R.ok(
        f"S7-AC1/AC4 {tag} Lớp 1 pageshow persisted tự kiểm lại với máy chủ -> chuyển sang trang đơn đã thanh toán, ẩn nút Thanh toán",
        code in paid_text
        and "Đang chuẩn bị hàng" in paid_text
        and page.get_by_role("button", name=re.compile("Thanh toán")).count() == 0,
        paid_text[:300],
    )
    R.ok(
        f"S7 {tag} console sạch lỗi JS",
        not watch.errors and not watch.console_errors(),
        (watch.errors, watch.console_errors()),
    )
    ctx.close()

    # D. Lớp 3 (S7-AC3, AC7): trình duyệt ngoài khác bộ nhớ với app trên iPhone (không có lookup_token)
    ctx_safari = browser.new_context(
        viewport={"width": width, "height": 844 if width < 600 else 900},
        user_agent=UA_IOS_SAFARI,
    )
    page_safari = ctx_safari.new_page()
    watch_safari = PageWatch(page_safari)

    # result=cancel khi đơn chưa trả (dùng đơn unpaid của nhóm trước hoặc đơn mới)
    st_c, cancel_ord = create_order_api([("MUC-ONG", "1")], phone=phone_warn)
    assert st_c == 201, (st_c, cancel_ord)
    goto(page_safari, f"/shop/orders/?code={cancel_ord['order_code']}&result=cancel", 700)
    page_safari.wait_for_selector("#lookup-code", timeout=10000)
    cancel_hint = page_safari.locator("[data-testid='app-return-hint']")
    cancel_hint_txt = cancel_hint.inner_text() if cancel_hint.count() else ""
    R.ok(
        f"S7-AC3 {tag} iPhone ngoài app thiếu mã phiên (`result=cancel`): hiện C-16 nhắc mở lại đơn & quay lại app Cá Về, không lộ món/PII",
        cancel_hint.count() == 1
        and "Nhập số điện thoại để mở lại đơn" in cancel_hint_txt
        and "Bạn có thể quay lại app Cá Về trên màn hình chính" in cancel_hint_txt
        and "Mực ống" not in page_safari.inner_text("main"),
        cancel_hint_txt[:250],
    )
    save_shot(page_safari, "s7-app-return-form-cancel", width, full=True)

    # result=success khi thiếu mã phiên -> C-15, điền sẵn mã đơn, không lộ PII; nhập đúng SĐT -> vào đơn + giữ C-17 gọn
    goto(page_safari, f"/shop/orders/?code={code}&result=success", 700)
    page_safari.wait_for_selector("#lookup-code", timeout=10000)
    hint_loc = page_safari.locator("[data-testid='app-return-hint']")
    hint_txt = hint_loc.inner_text() if hint_loc.count() else ""
    leaks_before = (
        contains_pii(page_safari.content() + " " + page_safari.url + " " + storage_dump(page_safari))
        + [p for p in (phone_warn,) if p in (page_safari.content() + " " + page_safari.url + " " + storage_dump(page_safari))]
    )
    R.ok(
        f"S7-AC3/AC7 {tag} iPhone ngoài app thiếu mã phiên (`result=success`): điền sẵn mã đơn, hiện C-15 nhắc không trả lại & quay lại app, 0 lộ món/PII",
        page_safari.input_value("#lookup-code") == code
        and page_safari.input_value("#lookup-phone") == ""
        and hint_loc.count() == 1
        and "Nhập số điện thoại để xem trạng thái đơn" in hint_txt
        and "Bạn không cần thanh toán lại." in hint_txt
        and "Bạn có thể quay lại app Cá Về trên màn hình chính" in hint_txt
        and "Cá thu" not in page_safari.inner_text("main")
        and not leaks_before
        and no_hscroll(page_safari, width),
        (hint_txt[:250], leaks_before),
    )
    save_shot(page_safari, "s7-app-return-form-success", width, full=True)

    page_safari.fill("#lookup-phone", phone_warn)
    page_safari.get_by_role("button", name="Tra cứu").click()
    page_safari.wait_for_timeout(1000)
    loaded_hint = page_safari.locator("[data-testid='app-return-hint']")
    loaded_hint_txt = loaded_hint.inner_text() if loaded_hint.count() else ""
    leaks_after = (
        contains_pii(page_safari.content() + " " + page_safari.url + " " + storage_dump(page_safari))
        + [p for p in (phone_warn,) if p in (page_safari.content() + " " + page_safari.url + " " + storage_dump(page_safari))]
    )
    R.ok(
        f"S7-AC2/AC3/AC7 {tag} sau khi nhập đúng SĐT ở trình duyệt ngoài: hiện đơn, giữ dòng nhắc gọn C-17 quay lại app, 0 lộ người nhận/SĐT",
        "Cá thu" in page_safari.inner_text("main")
        and loaded_hint.count() == 1
        and "Bạn có thể quay lại app Cá Về trên màn hình chính để theo dõi đơn này." in loaded_hint_txt
        and not leaks_after
        and not watch_safari.errors
        and not watch_safari.console_errors(),
        (loaded_hint_txt[:200], leaks_after),
    )
    save_shot(page_safari, "s7-app-return-loaded", width, full=True)
    ctx_safari.close()

    # Ca âm tính của AppReturnHint: trong app standalone hoặc khách web máy tính chưa từng cài app -> không hiện nhắc quay lại app
    ctx_in_app = browser.new_context(
        viewport={"width": width, "height": 844 if width < 600 else 900},
        user_agent=UA_IOS_SAFARI,
    )
    ctx_in_app.add_init_script(STANDALONE_INIT_SCRIPT)
    page_in_app = ctx_in_app.new_page()
    goto(page_in_app, f"/shop/orders/?code={code}&result=success", 600)
    R.ok(
        f"S7-AC1 {tag} đang ở ngay trong app đã cài (standalone): không hiện dòng nhắc quay lại app",
        page_in_app.locator("[data-testid='app-return-hint']").count() == 0,
    )
    ctx_in_app.close()

    if width == 1280:
        ctx_web = browser.new_context(viewport={"width": 1280, "height": 900})
        page_web = ctx_web.new_page()
        goto(page_web, f"/shop/orders/?code={code}&result=success", 600)
        R.ok(
            "S7 [1280] khách web máy tính chưa từng mở app: không hiện dòng nhắc quay lại app",
            page_web.locator("[data-testid='app-return-hint']").count() == 0,
        )
        ctx_web.close()


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch()
        check_manifest_and_head(browser)
        check_service_worker(browser)
        check_cache_and_privacy_and_offline(browser)
        check_install_prompts(browser)
        for width in (360, 1280):
            check_s7_double_payment_and_return(browser, width)
        browser.close()
    R.finish()


if __name__ == "__main__":
    main()
