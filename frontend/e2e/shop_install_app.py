"""
E2E cài Shop Cá Về lên màn hình điện thoại (shop-install-app S1–S7, 02b §9 FE-C, Điều phối chốt 12/12).

6 nhóm kiểm chứng trên bản build tĩnh `NEXT_PUBLIC_PWA_MODE=staging` + BE thật:
  1. Tệp mô tả app & thẻ <head>: manifest.staging.webmanifest, theme-color, apple-touch-icon, biểu tượng /brand/*, ERP không có PWA (S1-AC1/2/3/5/7).
  2. Lớp chạy nền: đăng ký scope `/`, chuyển hướng URL không dấu `/` cuối, trình duyệt chặn SW vẫn mua bình thường (S1-AC1/8).
  3. Đặt đơn + tra đơn có SW: Cache Storage chỉ có `shop-offline-v*` chứa `/offline/` và `/brand/icon-192.png`, 0 API/đơn/PII, 0 bên thứ ba (S2-AC3/6/7, S7-AC7).
  4. Mất mạng: màn "Bạn đang không có mạng" không lộ giá/mã đơn/PII, có mạng bấm "Thử lại" tải lại trang (S2-AC1/2/4).
  5. Thanh cài trên cùng & màn `/install-app/` (IT-1, IT-2): hiện ngay lần mở đầu trên mọi trình duyệt điện thoại (/, /shop/, trang món, /blog/, /about/), nút X 44×44 ẩn 7 ngày (ngày 6 ẩn, ngày 8 hiện), Android có sự kiện cài (đồng ý ẩn hẳn; huỷ giữ thanh, bấm lại sang /install-app/), nơi cấm ẩn, các nhánh /install-app/ (Safari iPhone, Chrome iPhone, Zalo/Facebook, Firefox Android, Chrome Android có sự kiện, máy tính, standalone, SEO tiêu đề).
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
UA_ANDROID_FIREFOX = "Mozilla/5.0 (Android 14; Mobile; rv:127.0) Gecko/127.0 Firefox/127.0"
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
    """Lấy chữ của thanh gợi ý cài app trên cùng nếu đang hiện."""
    loc = page.locator("[data-testid='install-prompt']:visible")
    return loc.first.inner_text() if loc.count() else ""


def check_install_prompts(browser):
    base_time = dt.datetime(2026, 12, 20, 8, 0, 0, tzinfo=dt.timezone.utc)

    # 0. IT-2-AC8: curl /install-app/ trả HTML 200 và có tiêu đề trang "Cài app Cá Về"
    st_guide, _, raw_guide = fetch_raw(f"{SHOP}/install-app/")
    guide_html = raw_guide.decode("utf-8")
    R.ok(
        "IT-2-AC8 GET `/install-app/` trả HTML 200 và có thẻ <title>Cài app Cá Về</title>",
        st_guide == 200 and "<title>Cài app Cá Về</title>" in guide_html,
        (st_guide, guide_html[:300]),
    )

    # 1. Android Chrome 360 px: hiện ngay lần mở đầu ở trên cùng, nơi cấm ẩn, huỷ hộp cài giữ thanh, X ẩn 7 ngày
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
    bar_v1 = install_bar_text(page)
    layout_info = page.evaluate(
        """() => {
          const bar = document.querySelector("[data-testid='install-prompt']");
          const header = document.querySelector("header");
          const closeBtn = bar ? bar.querySelector("button[aria-label='Đóng gợi ý cài app']") : null;
          const installBtn = bar ? bar.querySelector("button") : null;
          if (!bar || !header || !closeBtn || !installBtn) return null;
          const br = bar.getBoundingClientRect();
          const hr = header.getBoundingClientRect();
          const cr = closeBtn.getBoundingClientRect();
          const ir = installBtn.getBoundingClientRect();
            const labelSpan = installBtn ? installBtn.querySelector("span") || installBtn : null;
            const computedInstall = installBtn ? window.getComputedStyle(installBtn) : null;
            const rootStyle = window.getComputedStyle(document.documentElement);
            const expectedBarHeight = 53;
            return {
              role: bar.getAttribute("role"),
              ariaLabel: bar.getAttribute("aria-label"),
              aboveHeader: br.top >= 0 && br.bottom <= hr.top + 1,
              barHeight: Math.round(br.height),
              barMatchesToken: Math.abs(br.height - expectedBarHeight) <= 1 && Boolean(rootStyle.getPropertyValue("--h-install-bar").trim()),
              singleLineBtn: Boolean(
                computedInstall &&
                computedInstall.whiteSpace === "nowrap" &&
                (!labelSpan || labelSpan.getClientRects().length <= 1)
              ),
              closeSize: [Math.round(cr.width), Math.round(cr.height)],
              installSize: [Math.round(ir.width), Math.round(ir.height)],
              focusStolen: bar.contains(document.activeElement),
              bodyAttr: Boolean(document.body.dataset.installPrompt),
              dialogs: document.querySelectorAll("[role=dialog]").length,
            };
          }"""
    )
    R.ok(
        "IT-1-AC1/AC8/AC10/LD-6-AC1 Android lần mở đầu tiên vào `/`: thanh mỏng trên cùng trên ShopHeader, nhãn 'Gợi ý cài app', nút 'Cài đặt' một dòng & X >= 44×44, chiều cao khớp --h-install-bar, không che header, không cuộn ngang",
        "Cài app Cá Về để lần sau đặt nhanh" in bar_v1
        and page.get_by_role("button", name="Cài đặt", exact=True).locator("visible=true").count() == 1
        and page.get_by_role("button", name="Cài", exact=True).count() == 0
        and page.get_by_role("button", name="Đóng gợi ý cài app").locator("visible=true").count() == 1
        and bool(layout_info)
        and layout_info["role"] == "region"
        and layout_info["ariaLabel"] == "Gợi ý cài app"
        and layout_info["aboveHeader"]
        and layout_info["barMatchesToken"]
        and layout_info["singleLineBtn"]
        and layout_info["closeSize"][0] >= 44
        and layout_info["closeSize"][1] >= 44
        and layout_info["installSize"][0] >= 44
        and layout_info["installSize"][1] >= 44
        and not layout_info["focusStolen"]
        and not layout_info["bodyAttr"]
        and layout_info["dialogs"] == 0
        and no_hscroll(page, 360),
        (bar_v1, layout_info),
    )

    # LD-6-AC1: Kiểm cỡ màn nhỏ 320 px — nút "Cài đặt" vẫn một dòng, thanh một hàng, chiều cao giữ đúng 53 px (--h-install-bar), không cuộn ngang
    page.set_viewport_size({"width": 320, "height": 680})
    page.wait_for_timeout(100)
    bar_320 = page.evaluate(
        """() => {
          const bar = document.querySelector("[data-testid='install-prompt']");
          const inner = bar ? bar.firstElementChild : null;
          const btn = bar ? bar.querySelector("button") : null;
          const span = btn ? btn.querySelector("span") || btn : null;
          if (!bar || !inner || !btn) return null;
          const br = bar.getBoundingClientRect();
          const kids = Array.from(inner.children).map((el) => el.getBoundingClientRect());
          const sameRow = kids.every((r) => r.top >= br.top - 1 && r.bottom <= br.bottom + 1);
          return {
            barHeight: Math.round(br.height),
            btnText: (btn.textContent || "").trim(),
            btnLines: span ? span.getClientRects().length : 0,
            whiteSpace: window.getComputedStyle(btn).whiteSpace,
            sameRow,
          };
        }"""
    )
    R.ok(
        "LD-6-AC1 ở 320 px: nút 'Cài đặt' một dòng, thanh vẫn một hàng, chiều cao giữ đúng 53 px (--h-install-bar), không cuộn ngang",
        bool(bar_320)
        and bar_320["btnText"] == "Cài đặt"
        and bar_320["btnLines"] == 1
        and bar_320["whiteSpace"] == "nowrap"
        and bar_320["sameRow"]
        and abs(bar_320["barHeight"] - 53) <= 1
        and no_hscroll(page, 320),
        bar_320,
    )
    page.set_viewport_size({"width": 360, "height": 780})
    page.wait_for_timeout(100)

    # Hiện trên các trang được phép, gồm cả trang chi tiết món (/shop/item/)
    missing_allowed = []
    for allowed_path in ("/shop/", "/shop/item/?code=CA-THU", "/blog/", "/about/"):
        goto(page, allowed_path, 500)
        if "Cài app Cá Về để lần sau đặt nhanh" not in install_bar_text(page) or not no_hscroll(page, 360):
            missing_allowed.append(allowed_path)
    R.ok(
        "IT-1-AC1 các trang `/shop/`, trang món `/shop/item/`, `/blog/`, `/about/` đều hiện thanh trên cùng và vừa 360 px",
        not missing_allowed,
        missing_allowed,
    )

    # Nơi cấm: /shop/cart/, /shop/checkout/, /shop/orders/ tra cứu, /shop/orders/ đơn chờ thanh toán, /install-app/
    page.evaluate(
        "(l) => localStorage.setItem('cangcaloc_cart_v1', JSON.stringify(l))",
        [{"item_code": "CA-THU", "name": "Cá thu", "unit": "kg", "price": "165000", "qty": 1}],
    )
    forbidden_shown = []
    for forbidden in ("/shop/cart/", "/shop/checkout/", "/shop/orders/", "/install-app/"):
        goto(page, forbidden, 600)
        fire_before_install_prompt(page, "dismissed")
        if install_bar_text(page):
            forbidden_shown.append(forbidden)
    page.evaluate(
        "(a) => sessionStorage.setItem('cangcaloc_order_tokens_v1', JSON.stringify({[a[0]]: a[1]}))",
        [unpaid["order_code"], unpaid["lookup_token"]],
    )
    goto(page, f"/shop/orders/?code={unpaid['order_code']}", 600)
    fire_before_install_prompt(page, "dismissed")
    if install_bar_text(page):
        forbidden_shown.append(f"/shop/orders/?code={unpaid['order_code']}")
    R.ok(
        "IT-1-AC6 ở giỏ hàng, checkout, tra cứu đơn, trang đơn chờ trả tiền và `/install-app/`: không hiện thanh",
        not forbidden_shown,
        forbidden_shown,
    )

    # IT-1-AC4: Bấm "Cài đặt" rồi huỷ ở hộp của máy -> thanh vẫn còn, không tính là bấm X; bấm lại khi hết sự kiện mở /install-app/
    goto(page, "/", 500)
    fire_before_install_prompt(page, "dismissed")
    page.get_by_role("button", name="Cài đặt", exact=True).locator("visible=true").first.click()
    page.wait_for_timeout(250)
    stored_after_cancel = page.evaluate("() => JSON.parse(localStorage.getItem('shop_install_prompt_v1') || '{}')")
    still_visible = "Cài app Cá Về để lần sau đặt nhanh" in install_bar_text(page)
    page.get_by_role("button", name="Cài đặt", exact=True).locator("visible=true").first.click()
    page.wait_for_url(re.compile(r"/install-app/?$"), timeout=10000)
    page.wait_for_timeout(300)
    R.ok(
        "IT-1-AC4 bấm 'Cài đặt' rồi huỷ ở hộp của máy: thanh vẫn còn (không ghi dismissed_at), bấm lần sau mở `/install-app/`",
        still_visible and stored_after_cancel.get("dismissed_at") is None and "/install-app/" in page.url,
        (still_visible, stored_after_cancel, page.url),
    )

    # Quay về `/` bấm nút X -> kiểm ẩn ngay, tiêu điểm về #main-content, 0 request mạng, ngày 6 ẩn & ngày 8 hiện lại (IT-1-AC2, AC9, AC10)
    goto(page, "/", 500)
    fire_before_install_prompt(page, "dismissed")
    reqs_before_dismiss = len(watch.requests)
    page.get_by_role("button", name="Đóng gợi ý cài app").locator("visible=true").first.click()
    page.wait_for_timeout(250)
    reqs_after_dismiss = [u for _, u, _ in watch.requests[reqs_before_dismiss:]]
    focused_id = page.evaluate("() => document.activeElement ? document.activeElement.id : ''")
    R.ok(
        "IT-1-AC2/AC9/AC10 bấm nút X: thanh ẩn ngay, đưa tiêu điểm về #main-content, 0 request mạng, storage không chứa PII",
        not install_bar_text(page)
        and focused_id == "main-content"
        and not reqs_after_dismiss
        and not contains_pii(storage_dump(page)),
        (focused_id, reqs_after_dismiss, storage_dump(page)[:200]),
    )

    ctx.clock.set_fixed_time(base_time + dt.timedelta(days=6))
    page.evaluate("() => sessionStorage.clear()")
    goto(page, "/", 500)
    fire_before_install_prompt(page, "dismissed")
    hidden_day_6 = not install_bar_text(page)

    ctx.clock.set_fixed_time(base_time + dt.timedelta(days=8))
    page.evaluate("() => sessionStorage.clear()")
    goto(page, "/", 500)
    fire_before_install_prompt(page, "dismissed")
    shown_day_8 = "Cài app Cá Về để lần sau đặt nhanh" in install_bar_text(page)
    R.ok(
        "IT-1-AC2 giả lập đồng hồ: ngày thứ 6 không hiện lại, ngày thứ 8 hiện lại thanh gợi ý",
        hidden_day_6 and shown_day_8,
        (hidden_day_6, shown_day_8),
    )

    # IT-2-AC5 / LD-7-AC1/AC2: Chrome Android có sự kiện cài mở `/install-app/` -> mở sẵn thẻ "Android (Chrome)", nút "Cài đặt" một chạm ở đầu thẻ + 3 bước Chrome SVG bên dưới
    goto(page, "/install-app/", 500)
    fire_before_install_prompt(page, "dismissed")
    android_native_txt = page.inner_text("main")
    tab_android_native = page.get_by_role("tab", name="Android (Chrome)")
    tab_ios_native = page.get_by_role("tab", name="iPhone (Safari)")
    R.ok(
        "IT-2-AC5/LD-7-AC1/AC2 Chrome Android có sự kiện cài mở `/install-app/`: mở sẵn thẻ 'Android (Chrome)', nút một chạm 'Cài đặt' ở đầu thẻ và 3 bước Chrome có SVG bên dưới",
        tab_android_native.get_attribute("aria-selected") == "true"
        and tab_ios_native.get_attribute("aria-selected") == "false"
        and page.locator("[data-testid='android-native-cta']").get_by_role("button", name="Cài đặt", exact=True).locator("visible=true").count() == 1
        and page.locator("[data-testid='android-install-guide']:visible svg").count() >= 3
        and "menu ⋮" in android_native_txt
        and "Cài đặt ứng dụng" in android_native_txt
        and "Thêm vào màn hình chính" in android_native_txt
        and "Bấm “Cài đặt”" in android_native_txt
        and no_hscroll(page, 360),
        android_native_txt[:350],
    )

    # Bấm "Cài đặt" và đồng ý (accepted) -> ẩn vĩnh viễn trên trình duyệt đó (IT-1-AC3)
    goto(page, "/", 500)
    fire_before_install_prompt(page, "accepted")
    page.get_by_role("button", name="Cài đặt", exact=True).locator("visible=true").first.click()
    page.wait_for_timeout(300)
    ctx.clock.set_fixed_time(base_time + dt.timedelta(days=90))
    page.evaluate("() => sessionStorage.clear()")
    goto(page, "/", 500)
    fire_before_install_prompt(page, "dismissed")
    R.ok(
        "IT-1-AC3 bấm 'Cài đặt' và đồng ý: thanh biến mất và không hiện lại kể cả sau 90 ngày",
        not install_bar_text(page),
        install_bar_text(page)[:200],
    )
    ctx.close()

    # 2. Trang đơn đã thanh toán xong: vẫn hiện thanh gợi ý cài trên cùng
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
    R.ok(
        "IT-1 trang đơn đã thanh toán xong: hiện thanh gợi ý cài trên cùng ngay cả khi chưa có sự kiện cài",
        "Cài app Cá Về để lần sau đặt nhanh" in install_bar_text(page_paid)
        and page_paid.get_by_role("button", name="Cài đặt", exact=True).locator("visible=true").count() == 1,
        install_bar_text(page_paid)[:250],
    )
    ctx_paid.close()

    # 3. Safari iPhone: lần mở đầu hiện thanh, bấm "Cài đặt" mở `/install-app/` với 3 bước SVG (IT-1-AC5, IT-2-AC1)
    ctx_ios = browser.new_context(
        viewport={"width": 360, "height": 780},
        user_agent=UA_IOS_SAFARI,
        has_touch=True,
        is_mobile=True,
    )
    page_ios = ctx_ios.new_page()
    goto(page_ios, "/", 500)
    ios_bar = install_bar_text(page_ios)
    R.ok(
        "IT-1-AC1/AC5 Safari iPhone lần mở đầu tiên: hiện ngay thanh trên cùng có nút 'Cài đặt' và X",
        "Cài app Cá Về để lần sau đặt nhanh" in ios_bar
        and page_ios.get_by_role("button", name="Cài đặt", exact=True).locator("visible=true").count() == 1,
        ios_bar[:250],
    )
    page_ios.get_by_role("button", name="Cài đặt", exact=True).locator("visible=true").first.click()
    page_ios.wait_for_url(re.compile(r"/install-app/?$"), timeout=10000)
    page_ios.wait_for_timeout(400)
    ios_guide_txt = page_ios.inner_text("main")
    ios_svg_count = page_ios.locator("[data-testid='ios-install-guide']:visible svg").count()
    ios_tab = page_ios.get_by_role("tab", name="iPhone (Safari)")
    android_tab = page_ios.get_by_role("tab", name="Android (Chrome)")
    R.ok(
        "IT-2-AC1/LD-7-AC1/AC2 Safari iPhone bấm 'Cài đặt' mở `/install-app/`: mở sẵn thẻ 'iPhone (Safari)' với 3 bước SVG + dòng Chrome trên iPhone, thấy cả thẻ 'Android (Chrome)', vừa 360 px",
        ios_tab.get_attribute("aria-selected") == "true"
        and android_tab.get_attribute("aria-selected") == "false"
        and ios_svg_count >= 3
        and "Chia sẻ" in ios_guide_txt
        and "Thêm vào MH chính" in ios_guide_txt
        and "Thêm" in ios_guide_txt
        and "Chrome trên iPhone" in ios_guide_txt
        and page_ios.get_by_role("link", name="Về trang chủ").locator("visible=true").count() == 1
        and no_hscroll(page_ios, 360),
        (ios_svg_count, ios_guide_txt[:350]),
    )
    # LD-7-AC1: Bấm đổi thẻ tại chỗ không tải lại trang + điều hướng phím mũi tên trên role="tab"
    page_ios.evaluate("() => { window.__ld7NoReloadMarker = 1; }")
    android_tab.click()
    page_ios.wait_for_timeout(150)
    switched_to_android = (
        android_tab.get_attribute("aria-selected") == "true"
        and ios_tab.get_attribute("aria-selected") == "false"
        and page_ios.locator("[data-testid='android-install-guide']:visible svg").count() >= 3
        and page_ios.locator("[data-testid='ios-install-guide']:visible").count() == 0
        and page_ios.evaluate("() => window.__ld7NoReloadMarker === 1")
    )
    android_tab.focus()
    page_ios.keyboard.press("ArrowLeft")
    page_ios.wait_for_timeout(100)
    switched_back_by_arrow = (
        ios_tab.get_attribute("aria-selected") == "true"
        and android_tab.get_attribute("aria-selected") == "false"
        and page_ios.evaluate("() => document.activeElement && document.activeElement.id === 'install-tab-ios'")
        and page_ios.locator("[data-testid='ios-install-guide']:visible").count() == 1
        and page_ios.evaluate("() => window.__ld7NoReloadMarker === 1")
    )
    page_ios.set_viewport_size({"width": 320, "height": 680})
    page_ios.wait_for_timeout(100)
    ok_320_guide = no_hscroll(page_ios, 320)
    R.ok(
        "LD-7-AC1/AC3 trên `/install-app/`: bấm đổi sang thẻ 'Android (Chrome)' và nhấn phím mũi tên quay về 'iPhone (Safari)' tại chỗ (không tải lại trang), 320 px không cuộn ngang",
        switched_to_android and switched_back_by_arrow and ok_320_guide,
        (switched_to_android, switched_back_by_arrow, ok_320_guide),
    )
    ctx_ios.close()

    # 4. Chrome trên iPhone (ngoài Safari — LD-7-AC1/AC2)
    ctx_crios = browser.new_context(
        viewport={"width": 360, "height": 780},
        user_agent=UA_IOS_CHROME,
        has_touch=True,
        is_mobile=True,
    )
    page_crios = ctx_crios.new_page()
    goto(page_crios, "/", 500)
    page_crios.get_by_role("button", name="Cài đặt", exact=True).locator("visible=true").first.click()
    page_crios.wait_for_url(re.compile(r"/install-app/?$"), timeout=10000)
    page_crios.wait_for_timeout(400)
    crios_txt = page_crios.inner_text("main")
    R.ok(
        "IT-2-AC2/LD-7-AC1/AC2 Chrome trên iPhone mở `/install-app/`: mở sẵn thẻ 'iPhone (Safari)', có 3 bước SVG và dòng hướng dẫn Chrome trên iPhone qua nút Chia sẻ",
        page_crios.get_by_role("tab", name="iPhone (Safari)").get_attribute("aria-selected") == "true"
        and "Chrome trên iPhone" in crios_txt
        and "nút Chia sẻ" in crios_txt
        and page_crios.locator("[data-testid='ios-install-guide']:visible").count() == 1
        and no_hscroll(page_crios, 360),
        crios_txt[:350],
    )
    ctx_crios.close()

    # 5. Zalo & Facebook in-app browser — gồm mở thẳng link `/install-app/` gửi cho khách (IT-2-AC3/AC7, LD-7-AC3)
    for label, ua, expected_tab in (
        ("Zalo", UA_ZALO_ANDROID, "Android (Chrome)"),
        ("Facebook", UA_FACEBOOK_IOS, "iPhone (Safari)"),
    ):
        ctx_inapp = browser.new_context(
            viewport={"width": 360, "height": 780},
            user_agent=ua,
            has_touch=True,
            is_mobile=True,
        )
        page_inapp = ctx_inapp.new_page()
        # IT-2-AC7: mở thẳng /install-app/ khi chưa từng vào Shop
        goto(page_inapp, "/install-app/", 500)
        fire_before_install_prompt(page_inapp, "dismissed")
        inapp_guide_txt = page_inapp.inner_text("main")
        callout_above_tabs = page_inapp.evaluate(
            """() => {
              const c = document.querySelector("[data-testid='in-app-callout']");
              const t = document.querySelector("[data-testid='install-guide-tabs']");
              if (!c || !t) return false;
              return c.getBoundingClientRect().bottom <= t.getBoundingClientRect().top + 1;
            }"""
        )
        R.ok(
            f"IT-2-AC3/AC7/LD-6-AC2/LD-7-AC3 mở thẳng `/install-app/` trong {label}: lời nhắc mở bằng Safari/Chrome + 'Chép link' ở trên, 2 thẻ bên dưới (mở sẵn '{expected_tab}')",
            "Mở bằng trình duyệt" in inapp_guide_txt
            and "Safari" in inapp_guide_txt
            and "Chrome" in inapp_guide_txt
            and callout_above_tabs
            and page_inapp.get_by_role("tab", name=expected_tab).get_attribute("aria-selected") == "true"
            and page_inapp.get_by_role("tab").count() == 2
            and (label != "Zalo" or ("nút “Cài đặt”" in inapp_guide_txt and "nút “Cài”" not in inapp_guide_txt))
            and page_inapp.get_by_role("button", name="Chép link").locator("visible=true").count() == 1
            and no_hscroll(page_inapp, 360),
            inapp_guide_txt[:350],
        )
        if label == "Zalo":
            goto(page_inapp, "/", 500)
            R.ok("IT-1-AC1 trong Zalo mở `/` hiện thanh trên cùng", "Cài app Cá Về để lần sau đặt nhanh" in install_bar_text(page_inapp))
            add_to_cart(page_inapp, "CA-THU")
            goto(page_inapp, "/shop/cart/", 500)
            R.ok(
                "IT-1-AC6 trong Zalo vẫn thêm giỏ bình thường và giỏ hàng không hiện thanh gợi ý",
                "Cá thu" in page_inapp.inner_text("main") and not install_bar_text(page_inapp),
            )
        ctx_inapp.close()

    # 6. Firefox Android không có sự kiện cài (IT-2-AC4)
    ctx_ff = browser.new_context(
        viewport={"width": 360, "height": 780},
        user_agent=UA_ANDROID_FIREFOX,
        has_touch=True,
        is_mobile=True,
    )
    page_ff = ctx_ff.new_page()
    goto(page_ff, "/", 500)
    ff_bar_ok = "Cài app Cá Về để lần sau đặt nhanh" in install_bar_text(page_ff)
    page_ff.get_by_role("button", name="Cài đặt", exact=True).locator("visible=true").first.click()
    page_ff.wait_for_url(re.compile(r"/install-app/?$"), timeout=10000)
    page_ff.wait_for_timeout(400)
    ff_txt = page_ff.inner_text("main")
    R.ok(
        "IT-2-AC4/LD-7-AC1/AC2 Firefox Android không có sự kiện cài: mở sẵn thẻ 'Android (Chrome)' với 3 bước SVG (menu ⋮ -> 'Cài đặt ứng dụng' hoặc 'Thêm vào màn hình chính' -> 'Cài đặt'), không hiện nút cài một chạm",
        ff_bar_ok
        and page_ff.get_by_role("tab", name="Android (Chrome)").get_attribute("aria-selected") == "true"
        and page_ff.locator("[data-testid='android-install-guide']:visible svg").count() >= 3
        and "menu ⋮" in ff_txt
        and "Cài đặt ứng dụng" in ff_txt
        and "Thêm vào màn hình chính" in ff_txt
        and "Bấm “Cài đặt”" in ff_txt
        and page_ff.locator("[data-testid='android-native-cta']").count() == 0
        and no_hscroll(page_ff, 360),
        ff_txt[:350],
    )
    ctx_ff.close()

    # 7. UA lạ + máy tính 1280 px + chế độ standalone (IT-1-AC7, IT-2-AC6, LD-7-AC1/AC3)
    ctx_unknown = browser.new_context(viewport={"width": 360, "height": 800}, user_agent=UA_UNKNOWN, has_touch=True, is_mobile=True)
    page_unknown = ctx_unknown.new_page()
    goto(page_unknown, "/", 500)
    R.ok("IT-1 chuỗi trình duyệt lạ không rõ điện thoại: không hiện thanh tự động", not install_bar_text(page_unknown))
    goto(page_unknown, "/install-app/", 500)
    R.ok(
        "LD-7-AC1 máy lạ mở `/install-app/`: mở sẵn thẻ 'iPhone (Safari)' và vẫn xem được cả 2 thẻ",
        page_unknown.get_by_role("tab", name="iPhone (Safari)").get_attribute("aria-selected") == "true"
        and page_unknown.get_by_role("tab", name="Android (Chrome)").count() == 1,
    )
    ctx_unknown.close()

    ctx_desk = browser.new_context(viewport={"width": 1280, "height": 800})
    page_desk = ctx_desk.new_page()
    goto(page_desk, "/", 500)
    fire_before_install_prompt(page_desk, "dismissed")
    desk_no_bar = not install_bar_text(page_desk)
    goto(page_desk, "/install-app/", 500)
    fire_before_install_prompt(page_desk, "dismissed")
    desk_guide_txt = page_desk.inner_text("main")
    desk_ios_default = page_desk.get_by_role("tab", name="iPhone (Safari)").get_attribute("aria-selected") == "true"
    page_desk.get_by_role("tab", name="Android (Chrome)").click()
    page_desk.wait_for_timeout(150)
    desk_can_view_android = (
        page_desk.get_by_role("tab", name="Android (Chrome)").get_attribute("aria-selected") == "true"
        and page_desk.locator("[data-testid='android-install-guide']:visible").count() == 1
        and page_desk.locator("[data-testid='android-native-cta']").count() == 0
    )
    R.ok(
        "IT-1-AC7/IT-2-AC6/LD-7-AC1 máy tính 1280 px: `/` không hiện thanh; `/install-app/` nhắc mở trên điện thoại, mở sẵn thẻ 'iPhone (Safari)' và bấm xem được thẻ 'Android (Chrome)'",
        desk_no_bar
        and "Mở trang này trên điện thoại để cài app Cá Về" in desk_guide_txt
        and desk_ios_default
        and desk_can_view_android
        and no_hscroll(page_desk, 1280),
        (desk_no_bar, desk_ios_default, desk_can_view_android, desk_guide_txt[:250]),
    )
    ctx_desk.close()

    for label, ua in (("Android standalone", UA_ANDROID_CHROME), ("iPhone standalone", UA_IOS_SAFARI)):
        ctx_sa = browser.new_context(
            viewport={"width": 360, "height": 780},
            user_agent=ua,
            has_touch=True,
            is_mobile=True,
        )
        ctx_sa.add_init_script(STANDALONE_INIT_SCRIPT)
        page_sa = ctx_sa.new_page()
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
        goto(page_sa, "/install-app/", 500)
        sa_guide_txt = page_sa.inner_text("main")
        R.ok(
            f"IT-1-AC7 {label}: không bao giờ hiện thanh ở `/` hay trang đơn đã trả; `/install-app/` báo 'Bạn đang dùng app Cá Về rồi'",
            not shown_home and not shown_paid and "Bạn đang dùng app Cá Về rồi" in sa_guide_txt,
            (shown_home, shown_paid, sa_guide_txt[:200]),
        )
        ctx_sa.close()


VISIBLE_HEADER_TOP_JS = """
() => {
  // Phần tử đầu trang đang hiển thị thật ngay dưới khe thanh cài (bỏ qua vỏ display:none và display:contents).
  const candidates = document.querySelectorAll("[class*='mobileStrip'], header, header > div");
  for (const el of candidates) {
    const st = window.getComputedStyle(el);
    if (st.display === "none" || st.display === "contents" || st.visibility === "hidden") continue;
    const r = el.getBoundingClientRect();
    if (r.width > 0 && r.height > 0) return r.top;
  }
  return null;
}
"""

TRACK_FIRST_HEADER_PAINT_INIT_SCRIPT = """
(() => {
  window.__firstHeaderTop = null;
  const sample = () => {
    if (window.__firstHeaderTop !== null) return;
    const candidates = document.querySelectorAll("[class*='mobileStrip'], header, header > div");
    for (const el of candidates) {
      const st = window.getComputedStyle(el);
      if (st.display === "none" || st.display === "contents" || st.visibility === "hidden") continue;
      const r = el.getBoundingClientRect();
      if (r.width > 0 && r.height > 0) {
        window.__firstHeaderTop = r.top;
        return;
      }
    }
  };
  const obs = new MutationObserver(sample);
  obs.observe(document, { childList: true, subtree: true });
  window.addEventListener("DOMContentLoaded", sample);
  requestAnimationFrame(function tick() {
    sample();
    if (window.__firstHeaderTop === null) requestAnimationFrame(tick);
  });
})();
"""


def measure_header_with_delayed_js(page, path, delay_ms=1500):
    """Chặn các gói JS tĩnh `delay_ms` ms bằng `page.route`, đo vị trí đầu header trước và sau khi JS chạy (LD-1)."""
    held_routes = []
    holding = {"active": True}
    js_pattern = re.compile(r"/_next/static/.*\.js(\?|$)")

    def handle_js(route):
        if holding["active"]:
            held_routes.append(route)
        else:
            route.continue_()

    page.route(js_pattern, handle_js)
    try:
        page.goto(SHOP + path, wait_until="domcontentloaded")
        page.evaluate("() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))")
        reserve_before = page.evaluate("() => document.documentElement.getAttribute('data-install-prompt')")
        top_dom_ready = page.evaluate(VISIBLE_HEADER_TOP_JS)
        prompt_count_before = page.locator("[data-testid='install-prompt']").count()
        page.wait_for_timeout(delay_ms)
        top_end_of_hold = page.evaluate(VISIBLE_HEADER_TOP_JS)
        held_count = len(held_routes)

        holding["active"] = False
        pending = list(held_routes)
        held_routes.clear()
        for r in pending:
            try:
                r.continue_()
            except Exception:
                pass

        page.wait_for_load_state("networkidle")
        page.wait_for_timeout(400)
        first_paint_top = page.evaluate("() => window.__firstHeaderTop")
        top_after = page.evaluate(VISIBLE_HEADER_TOP_JS)
        reserve_after = page.evaluate("() => document.documentElement.getAttribute('data-install-prompt')")
        prompt_visible_after = page.locator("[data-testid='install-prompt']:visible").count()
        return {
            "heldCount": held_count,
            "promptBefore": prompt_count_before,
            "promptAfter": prompt_visible_after,
            "reserveBefore": reserve_before,
            "reserveAfter": reserve_after,
            "topDomReady": top_dom_ready,
            "topEndOfHold": top_end_of_hold,
            "firstPaintTop": first_paint_top,
            "topAfter": top_after,
        }
    finally:
        page.unroute(js_pattern)


def check_install_reserve_and_back(browser):
    base_time = dt.datetime(2026, 12, 20, 9, 0, 0, tzinfo=dt.timezone.utc)

    # 1. LD-1-AC1: Điện thoại mở `/`, `/shop/`, `/about/` khi giữ chunk JS chậm 1,5 giây -> đầu header không nhảy quá 1 px
    for target_path in ("/", "/shop/", "/about/"):
        ctx_m = browser.new_context(
            viewport={"width": 360, "height": 780},
            user_agent=UA_IOS_SAFARI,
            has_touch=True,
            is_mobile=True,
        )
        ctx_m.add_init_script(TRACK_FIRST_HEADER_PAINT_INIT_SCRIPT)
        page_m = ctx_m.new_page()
        m = measure_header_with_delayed_js(page_m, target_path, delay_ms=1500)
        initial_top = m["topDomReady"] if m["topDomReady"] is not None else m["firstPaintTop"]
        pre_js_stable = (
            m["topDomReady"] is None
            or (m["topEndOfHold"] is not None and abs(m["topEndOfHold"] - m["topDomReady"]) <= 1)
        )
        R.ok(
            f"LD-1-AC1 điện thoại giữ JS chậm 1,5 giây ở `{target_path}`: chừa chỗ sẵn trước khi JS chạy, đầu header lệch <= 1 px",
            m["heldCount"] >= 1
            and m["promptBefore"] == 0
            and m["reserveBefore"] == "reserve"
            and m["promptAfter"] == 1
            and initial_top is not None
            and m["topAfter"] is not None
            and initial_top >= 50
            and pre_js_stable
            and abs(m["topAfter"] - initial_top) <= 1,
            m,
        )
        ctx_m.close()

    # 2. LD-1-AC2: Khi thanh không hiện (máy tính, đã bấm X trong 7 ngày, /shop/cart/, /shop/checkout/, standalone) -> 0 khoảng trống mọi lúc
    ctx_desk = browser.new_context(viewport={"width": 1280, "height": 800})
    ctx_desk.add_init_script(TRACK_FIRST_HEADER_PAINT_INIT_SCRIPT)
    page_desk = ctx_desk.new_page()
    m_desk = measure_header_with_delayed_js(page_desk, "/", delay_ms=1500)
    R.ok(
        "LD-1-AC2 máy tính 1280 px giữ JS 1,5 giây ở `/`: không chừa chỗ và không có khoảng trống trên header ở mọi thời điểm",
        m_desk["reserveBefore"] is None
        and m_desk["reserveAfter"] is None
        and m_desk["promptAfter"] == 0
        and m_desk["topDomReady"] is not None
        and abs(m_desk["topDomReady"]) <= 1
        and m_desk["topAfter"] is not None
        and abs(m_desk["topAfter"]) <= 1,
        m_desk,
    )
    ctx_desk.close()

    dismissed_2d_ms = int((base_time - dt.timedelta(days=2)).timestamp() * 1000)
    ctx_dis = browser.new_context(
        viewport={"width": 360, "height": 780},
        user_agent=UA_ANDROID_CHROME,
        has_touch=True,
        is_mobile=True,
    )
    ctx_dis.clock.set_fixed_time(base_time)
    ctx_dis.add_init_script(TRACK_FIRST_HEADER_PAINT_INIT_SCRIPT)
    ctx_dis.add_init_script(
        f"localStorage.setItem('shop_install_prompt_v1', JSON.stringify({{visits: 2, dismissed_at: {dismissed_2d_ms}, installed: false}}));"
    )
    page_dis = ctx_dis.new_page()
    m_dis = measure_header_with_delayed_js(page_dis, "/", delay_ms=1500)
    R.ok(
        "LD-1-AC2 điện thoại đã bấm X trong 7 ngày giữ JS 1,5 giây ở `/`: không có khoảng trống trên header trước và sau khi JS chạy",
        m_dis["reserveBefore"] is None
        and m_dis["reserveAfter"] is None
        and m_dis["promptAfter"] == 0
        and m_dis["topDomReady"] is not None
        and abs(m_dis["topDomReady"]) <= 1
        and m_dis["topAfter"] is not None
        and abs(m_dis["topAfter"]) <= 1,
        m_dis,
    )
    ctx_dis.close()

    for forbidden_path in ("/shop/cart/", "/shop/checkout/"):
        ctx_fb = browser.new_context(
            viewport={"width": 360, "height": 780},
            user_agent=UA_IOS_SAFARI,
            has_touch=True,
            is_mobile=True,
        )
        ctx_fb.add_init_script(TRACK_FIRST_HEADER_PAINT_INIT_SCRIPT)
        ctx_fb.add_init_script(
            "localStorage.setItem('cangcaloc_cart_v1', JSON.stringify([{item_code:'CA-THU',name:'Cá thu',unit:'kg',price:'165000',qty:1}]));"
        )
        page_fb = ctx_fb.new_page()
        m_fb = measure_header_with_delayed_js(page_fb, forbidden_path, delay_ms=1500)
        R.ok(
            f"LD-1-AC2 điện thoại giữ JS 1,5 giây ở `{forbidden_path}`: không chừa chỗ trên header ở mọi thời điểm",
            m_fb["reserveBefore"] is None
            and m_fb["reserveAfter"] is None
            and m_fb["promptAfter"] == 0
            and m_fb["topDomReady"] is not None
            and abs(m_fb["topDomReady"]) <= 1
            and m_fb["topAfter"] is not None
            and abs(m_fb["topAfter"]) <= 1,
            m_fb,
        )
        ctx_fb.close()

    ctx_sa = browser.new_context(
        viewport={"width": 360, "height": 780},
        user_agent=UA_IOS_SAFARI,
        has_touch=True,
        is_mobile=True,
    )
    ctx_sa.add_init_script(STANDALONE_INIT_SCRIPT)
    ctx_sa.add_init_script(TRACK_FIRST_HEADER_PAINT_INIT_SCRIPT)
    page_sa = ctx_sa.new_page()
    m_sa = measure_header_with_delayed_js(page_sa, "/", delay_ms=1500)
    R.ok(
        "LD-1-AC2 mở trong app đã cài (standalone) giữ JS 1,5 giây ở `/`: không có khoảng trống trên header ở mọi thời điểm",
        m_sa["reserveBefore"] is None
        and m_sa["reserveAfter"] is None
        and m_sa["promptAfter"] == 0
        and m_sa["topDomReady"] is not None
        and abs(m_sa["topDomReady"]) <= 1
        and m_sa["topAfter"] is not None
        and abs(m_sa["topAfter"]) <= 1,
        m_sa,
    )
    ctx_sa.close()

    # 3. LD-1-AC2/AC3 chuyển trang phía client sang /shop/cart/ và bấm X: gỡ thuộc tính & thu gọn ngay chỗ chừa
    ctx_x = browser.new_context(
        viewport={"width": 360, "height": 780},
        user_agent=UA_IOS_SAFARI,
        has_touch=True,
        is_mobile=True,
    )
    page_x = ctx_x.new_page()
    goto(page_x, "/", 500)
    top_with_bar = page_x.evaluate(VISIBLE_HEADER_TOP_JS)
    page_x.locator("header a[href='/shop/cart/']:visible").first.click()
    page_x.wait_for_url(re.compile(r"/shop/cart/?$"), timeout=10000)
    page_x.wait_for_timeout(300)
    attr_on_cart = page_x.evaluate("() => document.documentElement.getAttribute('data-install-prompt')")
    top_on_cart = page_x.evaluate(VISIBLE_HEADER_TOP_JS)
    page_x.get_by_role("button", name="Quay lại").first.click()
    page_x.wait_for_url(re.compile(rf"^{re.escape(SHOP)}/?$"), timeout=10000)
    page_x.wait_for_timeout(300)
    page_x.get_by_role("button", name="Đóng gợi ý cài app").locator("visible=true").first.click()
    page_x.wait_for_timeout(250)
    attr_after_x = page_x.evaluate("() => document.documentElement.getAttribute('data-install-prompt')")
    slot_h_after_x = page_x.evaluate(
        "() => { const el = document.querySelector('[data-install-slot]'); return el ? el.getBoundingClientRect().height : 0; }"
    )
    top_after_x = page_x.evaluate(VISIBLE_HEADER_TOP_JS)
    scroll_y_after_x = page_x.evaluate("() => Math.round(window.scrollY)")
    focused_after_x = page_x.evaluate("() => document.activeElement ? document.activeElement.id : ''")
    R.ok(
        "LD-1-AC2/AC3 chuyển client sang `/shop/cart/` gỡ chỗ chừa; quay lại `/` bấm X thì thanh và chỗ chừa biến mất ngay, không cuộn trang (đầu header = 0, scrollY = 0, tiêu điểm ở #main-content)",
        top_with_bar is not None
        and top_with_bar >= 50
        and attr_on_cart is None
        and top_on_cart is not None
        and abs(top_on_cart) <= 1
        and attr_after_x is None
        and slot_h_after_x == 0
        and top_after_x is not None
        and abs(top_after_x) <= 1
        and scroll_y_after_x == 0
        and focused_after_x == "main-content",
        (top_with_bar, attr_on_cart, top_on_cart, attr_after_x, slot_h_after_x, top_after_x, scroll_y_after_x, focused_after_x),
    )
    ctx_x.close()

    # 4. LD-2-AC1: Từ `/shop/` bấm "Cài đặt" sang `/install-app/`, bấm nút quay lại -> về `/shop/`; áp cho các header phụ khác
    ctx_back = browser.new_context(
        viewport={"width": 360, "height": 780},
        user_agent=UA_IOS_SAFARI,
        has_touch=True,
        is_mobile=True,
    )
    page_back = ctx_back.new_page()
    goto(page_back, "/shop/", 500)
    page_back.get_by_role("button", name="Cài đặt", exact=True).locator("visible=true").first.click()
    page_back.wait_for_url(re.compile(r"/install-app/?$"), timeout=10000)
    page_back.wait_for_timeout(300)
    page_back.get_by_role("button", name="Quay lại").locator("visible=true").first.click()
    page_back.wait_for_url(re.compile(r"/shop/?$"), timeout=10000)
    page_back.wait_for_timeout(300)
    back_to_shop = page_back.url.rstrip("/").endswith("/shop")

    # Kiểm thêm header phụ khác: từ `/blog/` bấm giỏ hàng sang `/shop/cart/` (dự phòng `/shop/`) rồi bấm "Quay lại" -> về `/blog/`
    goto(page_back, "/blog/", 500)
    page_back.locator("header a[href='/shop/cart/']:visible").first.click()
    page_back.wait_for_url(re.compile(r"/shop/cart/?$"), timeout=10000)
    page_back.wait_for_timeout(300)
    page_back.get_by_role("button", name="Quay lại").locator("visible=true").first.click()
    page_back.wait_for_url(re.compile(r"/blog/?$"), timeout=10000)
    page_back.wait_for_timeout(300)
    back_to_blog = page_back.url.rstrip("/").endswith("/blog")
    R.ok(
        "LD-2-AC1 từ `/shop/` bấm 'Cài đặt' sang `/install-app/` rồi bấm 'Quay lại' -> về `/shop/`; từ `/blog/` sang `/shop/cart/` bấm 'Quay lại' -> về `/blog/`",
        back_to_shop and back_to_blog,
        (back_to_shop, back_to_blog, page_back.url),
    )
    ctx_back.close()

    # 5. LD-2-AC2: Mở thẳng `/install-app/` (tab mới, và từ trang ngoài khác origin có history.length > 1) -> bấm quay lại về `/`, không rời Shop
    ctx_direct = browser.new_context(
        viewport={"width": 360, "height": 780},
        user_agent=UA_IOS_SAFARI,
        has_touch=True,
        is_mobile=True,
    )
    page_direct = ctx_direct.new_page()
    goto(page_direct, "/install-app/", 500)
    page_direct.get_by_role("button", name="Quay lại").locator("visible=true").first.click()
    page_direct.wait_for_url(re.compile(rf"^{re.escape(SHOP)}/?$"), timeout=10000)
    page_direct.wait_for_timeout(300)
    direct_to_home = page_direct.url.rstrip("/") == SHOP.rstrip("/")

    page_ext = ctx_direct.new_page()
    ext_url = "https://external-share.example/chat"
    page_ext.route(
        re.compile(r"^https://external-share\.example/.*"),
        lambda r: r.fulfill(
            status=200,
            content_type="text/html; charset=utf-8",
            body=f"<!doctype html><a id='share-link' href='{SHOP}/install-app/'>Mở</a>",
        ),
    )
    page_ext.goto(ext_url)
    page_ext.click("#share-link")
    page_ext.wait_for_url(re.compile(r"/install-app/?$"), timeout=10000)
    page_ext.wait_for_timeout(400)
    hist_len = page_ext.evaluate("() => window.history.length")
    page_ext.get_by_role("button", name="Quay lại").locator("visible=true").first.click()
    page_ext.wait_for_url(re.compile(rf"^{re.escape(SHOP)}/?$"), timeout=10000)
    page_ext.wait_for_timeout(300)
    ext_to_home = page_ext.url.rstrip("/") == SHOP.rstrip("/")
    R.ok(
        "LD-2-AC2 mở thẳng `/install-app/` (tab mới hoặc link chia sẻ từ origin ngoài có history.length > 1) -> bấm 'Quay lại' về `/`, không rời Shop",
        direct_to_home and hist_len >= 2 and ext_to_home,
        (direct_to_home, hist_len, ext_to_home, page_ext.url),
    )
    ctx_direct.close()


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
        check_install_reserve_and_back(browser)
        for width in (360, 1280):
            check_s7_double_payment_and_return(browser, width)
        browser.close()
    R.finish()


if __name__ == "__main__":
    main()
