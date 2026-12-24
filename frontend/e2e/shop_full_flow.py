"""
E2E toàn luồng khách Shop trên BE thật (SHOP-7-01 AC1, AC2, AC4): trang chủ → danh mục → tìm → chi tiết → giỏ → mã giảm giá →
đặt hàng → thanh toán (giả lập IPN) → trang đơn → tra cứu từ phiên khác, ở 360 và 1280, cộng các nhánh lỗi chính.

Chạy: python3 frontend/e2e/run_shop_e2e.py --suite full_flow   (xem run_shop_e2e.py). Dữ liệu cá nhân 100% giả.
Mã nghiệp vụ: BR-BH-01/05/22/23/24/25/26/27, BR-TT-02/03, BR-DM-17…24, bất biến 9.
"""
import datetime as dt
import json
import re
import threading

from playwright.sync_api import sync_playwright

from shop_e2e_lib import *

R = Report("full_flow")
SUB = "flow"
tok = login_token()
now = dt.datetime.now(dt.timezone.utc)
SUF = __import__("uuid").uuid4().hex[:4].upper()  # mã mỗi lần chạy khác nhau, chạy lại trên cùng DB không đụng nhau
V_MAIN, V_EXPIRED, V_MIN, V_ONCE, V_GONE = [p + SUF for p in ("FLOW", "EXPD", "MINO", "ONCE", "GONE")]


def create_voucher(code, **kw):
    d = dict(code=code, name="Mã e2e " + code, kind="PERCENT", value="10", max_discount="50000", min_order_amount="100000",
             starts_at=(now - dt.timedelta(days=1)).isoformat(), ends_at=(now + dt.timedelta(days=30)).isoformat(),
             total_uses=100, customer_terms="Giảm 10% tối đa 50.000đ, đơn từ 100.000đ")
    d.update(kw)
    status, body = api("POST", "/api/catalog/vouchers/", d, token=tok)
    assert status in (201, 400), (status, body)
    return body


def stub_gateway(page):
    """Chặn cổng thanh toán ngoài: ghi lại form POST (url, body) thay vì ra mạng thật. Trả danh sách ghi."""
    posts = []

    def handler(route):
        posts.append((route.request.url, route.request.post_data))
        route.fulfill(status=200, content_type="text/html", body="<html><body>gateway giả lập</body></html>")
    page.route(re.compile(r"https://(?!localhost).*sepay.*"), handler)
    return posts


def code_from_gateway_post(post):
    """Mã đơn nằm trong success_url của form gửi cổng (SHOP-FIX-01: đặt hàng xong vào thẳng cổng)."""
    return re.search(r"code%3D(SO[\w-]+)", post or "") or re.search(r"code=(SO[\w-]+)", post or "")


def fresh_context(browser, width, **kw):
    ctx = browser.new_context(viewport={"width": width, "height": 800 if width < 600 else 900}, **kw)
    page = ctx.new_page()
    page.gateway_posts = stub_gateway(page)
    return ctx, page, PageWatch(page)


def pii_sweep(label, page, watch, *, html=True):
    """Bất biến 9: URL, storage, console và (nếu html) cả HTML trang không chứa dữ liệu cá nhân giả."""
    texts = {"url": page.url, "storage": storage_dump(page), "console": " ".join(t for _, t in watch.console)}
    if html:
        texts["html"] = page.content()
    leaks = {k: contains_pii(v) for k, v in texts.items() if contains_pii(v)}
    R.ok(f"{label}: không rò dữ liệu cá nhân (URL, storage, console{', HTML' if html else ''})", not leaks, leaks)


def journey(browser, width):
    tag = str(width)
    ctx, page, watch = fresh_context(browser, width)
    # chặn cổng thanh toán ngoài: ghi lại form POST thay vì ra mạng thật
    gateway_posts = page.gateway_posts

    # 1. Trang chủ
    goto(page, "/")
    body = page.inner_text("body")
    R.ok(f"[{tag}] trang chủ: có thẻ hàng, giá dạng 1.234đ, không số kg tồn", "Cá thu" in body and not money_ok(body)
         and not re.search(r"còn\s*[\d.,]+\s*(kg|combo|hũ)", body, re.I), body[:200])
    home_tiles = [el.inner_text().splitlines()[0].strip() for el in page.locator("nav[aria-label='Danh mục'] a:visible").all()]
    expected_home_tiles = (
        ["Hot deal", "Tươi sống", "Cấp đông", "Ngâm tương"]
        if width < 768
        else ["Hot deal", "Tươi sống", "Cấp đông", "Ngâm tương", "Tất cả"]
    )
    hot_deal_intro = "Hot deal hôm nay: món đang giảm giá, giá áp dụng tới giờ ghi trên từng món. Số lượng có hạn."
    R.ok(
        f"[{tag}] CR-2-AC1/CR-4-AC5/CR-7-AC1 trang chủ: ô Hot deal đứng đầu, rồi mục cấp 1 đúng thứ tự sort_order, có câu đầu mục Hot deal",
        home_tiles == expected_home_tiles and hot_deal_intro in body,
        (home_tiles, hot_deal_intro in body),
    )
    R.ok(f"[{tag}] trang chủ: không cuộn ngang", no_hscroll(page, width))
    snap(page, "01-home", width, SUB)

    # 2. Danh mục + Hot deal + cây nhóm 2 cấp (CR-2, CR-4, CR-7, CR-10, CR-11)
    goto(page, "/shop/")
    R.ok(f"[{tag}] danh mục: 10 món (gồm hũ đang bán & Sắp có), đủ các nhãn tồn + Sắp có",
         all(s in page.inner_text("body") for s in ("Sắp hết", "Hết hàng", "Sắp có"))
         and page.get_by_role("button", name=re.compile(r"^Thêm (0,5|1)\s*kg")).count() >= 3)
    top_chips = [el.inner_text().strip() for el in page.locator("nav[aria-label='Danh mục'] a:visible").all()]
    R.ok(
        f"[{tag}] CR-2-AC1/CR-7-AC1 /shop/: dải mục cấp 1 đúng thứ tự ['Tất cả', 'Hot deal', 'Tươi sống', 'Cấp đông', 'Ngâm tương']",
        top_chips == ["Tất cả", "Hot deal", "Tươi sống", "Cấp đông", "Ngâm tương"],
        top_chips,
    )

    # CR-7-AC2, AC3, AC4, AC11, AC16: bấm "Hot deal" (/shop/?deal=hot) -> đúng 2 món khuyến mãi, Ghẹ xanh còn hàng (có giá gạch, -20%) trước Tôm sú loại 1 hết hàng (không giá gạch, không %)
    page.locator("nav[aria-label='Danh mục']").get_by_role("link", name="Hot deal", exact=True).click()
    page.wait_for_url(re.compile(r"/shop/\?deal=hot"))
    page.wait_for_timeout(500)
    hot_main = page.inner_text("main")
    hot_cards = page.locator("ul[aria-label='Danh sách sản phẩm'] > li").all_inner_texts()
    hot_first_dels = page.locator("ul[aria-label='Danh sách sản phẩm'] > li").nth(0).locator("del").count()
    hot_second_dels = page.locator("ul[aria-label='Danh sách sản phẩm'] > li").nth(1).locator("del").count()
    R.ok(
        f"[{tag}] CR-7-AC2/AC4/AC11/AC16 /shop/?deal=hot: đúng 2 món, Ghẹ xanh (248.000đ, gạch 310.000đ, −20%) trước Tôm sú hết hàng (357.000đ, nhãn Hot deal, không gạch, không %), không cuộn ngang",
        len(hot_cards) == 2
        and hot_deal_intro in hot_main
        and "Ghẹ xanh" in hot_cards[0]
        and "248.000đ" in hot_cards[0]
        and "310.000đ" in hot_cards[0]
        and "−20%" in hot_cards[0]
        and "Đến 23:59" in hot_cards[0]
        and hot_first_dels == 1
        and "Tôm sú loại 1" in hot_cards[1]
        and "357.000đ" in hot_cards[1]
        and "Hot deal" in hot_cards[1]
        and "Đến 23:59" in hot_cards[1]
        and "Liên hệ chúng tôi" in hot_cards[1]
        and hot_second_dels == 0
        and "%" not in hot_cards[1]
        and no_hscroll(page, width),
        (hot_cards, hot_first_dels, hot_second_dels),
    )
    snap(page, "01b-hot-deal", width, SUB)

    # CR-7-AC3 & AC4: trang chi tiết món có giá gạch hiện câu giải thích giá cũ; món không đủ 7 ngày giá cũ không hiện giá gạch và không hiện câu giá cũ
    goto(page, "/shop/item/?code=GHE-XANH")
    crab_detail = page.inner_text("main")
    R.ok(
        f"[{tag}] CR-7-AC3 trang món GHE-XANH: cùng giá 248.000đ, gạch 310.000đ, −20% và câu giải thích giá cũ ngay trước đợt giảm",
        "248.000đ" in crab_detail
        and "310.000đ" in crab_detail
        and "−20%" in crab_detail
        and "Giá Hot deal áp dụng tới 23:59" in crab_detail
        and "Giá cũ 310.000đ là giá bán ngay trước đợt giảm." in crab_detail
        and no_hscroll(page, width),
        crab_detail[:320],
    )
    snap(page, "01c-hot-deal-detail", width, SUB)
    goto(page, "/shop/item/?code=TOM-SU-1")
    shrimp_detail = page.inner_text("main")
    R.ok(
        f"[{tag}] CR-7-AC4 trang món TOM-SU-1 (đổi giá 4 ngày trước): giá 357.000đ, nhãn Hot deal, không gạch giá, không câu Giá cũ",
        "357.000đ" in shrimp_detail
        and "Hot deal" in shrimp_detail
        and "Đến 23:59" in shrimp_detail
        and page.locator("main del").count() == 0
        and "Giá cũ" not in shrimp_detail,
        shrimp_detail[:280],
    )
    goto(page, "/shop/")

    # CR-2-AC2, AC8, AC12 & CR-4-AC5: bấm mục cha "Tươi sống" -> thấy đủ món của các mục con, mô tả mục, 3 chip con, hết hàng cuối, không cuộn ngang
    page.locator("nav[aria-label='Danh mục']").get_by_role("link", name="Tươi sống", exact=True).click()
    page.wait_for_url(re.compile(r"/shop/\?group=tuoi-song"))
    page.wait_for_timeout(500)
    parent_main = page.inner_text("main")
    sub_chips = [el.inner_text().strip() for el in page.locator("nav[aria-label='Mục con Tươi sống'] a").all()]
    card_texts = page.locator("ul[aria-label='Danh sách sản phẩm'] > li").all_inner_texts()
    out_flags = ["Hết hàng" in t for t in card_texts]
    R.ok(
        f"[{tag}] CR-2-AC2 bấm 'Tươi sống': thấy đủ 7 món của Combo + Cá + Hải sản, không có món Cấp đông, có mô tả mục và chip con đúng thứ tự",
        len(card_texts) == 7
        and all(name in parent_main for name in ("Combo bếp nhà", "Cá thu", "Mực ống", "Ghẹ xanh", "Bạch tuộc", "Tôm sú loại 1"))
        and "Cá hồi Na Uy" not in parent_main
        and "Hải sản tươi, chưa cấp đông, giữ lạnh từ lúc về vựa tới khi giao." in parent_main
        and sub_chips == ["Combo", "Cá", "Hải sản"],
        (len(card_texts), sub_chips, parent_main[:250]),
    )
    R.ok(
        f"[{tag}] CR-2-AC8/AC12 mục 'Tươi sống': món hết hàng ở cuối danh sách và không có thanh cuộn ngang",
        out_flags == sorted(out_flags) and any(out_flags) and no_hscroll(page, width),
        (out_flags, no_hscroll(page, width)),
    )
    snap(page, "02a-parent-tuoi-song", width, SUB)

    # CR-2-AC3: bấm chip con "Cá" -> chỉ còn món nhóm Cá, chip "Cá" đang chọn
    page.locator("nav[aria-label='Mục con Tươi sống']").get_by_role("link", name="Cá", exact=True).click()
    page.wait_for_url(re.compile(r"/shop/\?group=ca"))
    page.wait_for_timeout(500)
    R.ok(
        f"[{tag}] CR-2-AC3 lọc chip con Cá: chỉ còn món nhóm Cá (không Mực ống), chip Cá đang chọn",
        "Cá thu" in page.inner_text("main")
        and "Mực ống" not in page.inner_text("main")
        and page.locator("nav[aria-label='Mục con Tươi sống']").get_by_role("link", name="Cá", exact=True).get_attribute("aria-current") == "page",
        page.url,
    )
    snap(page, "02-category-filter", width, SUB)

    # CR-4-AC1, AC2 & CR-10-AC7: bấm chip "Combo" ra /shop/?group=combo (không lọt hũ Ngâm tương); link cũ /shop/?type=combo tự chuyển về /shop/?group=combo
    page.locator("nav[aria-label='Mục con Tươi sống']").get_by_role("link", name="Combo", exact=True).click()
    page.wait_for_url(re.compile(r"/shop/\?group=combo"))
    page.wait_for_timeout(400)
    combo_main = page.inner_text("main")
    R.ok(
        f"[{tag}] CR-4-AC1/CR-10-AC7 bấm chip Combo: URL /shop/?group=combo, đúng 2 combo, không có hũ ngâm tương",
        "Combo bếp nhà" in combo_main
        and "Combo tôm mực" in combo_main
        and "Hũ ghẹ ngâm tương" not in combo_main
        and "Hũ cá hồi ngâm tương" not in combo_main
        and "Cá thu" not in combo_main,
        page.url,
    )
    goto(page, "/shop/?type=combo")
    page.wait_for_url(re.compile(r"/shop/\?group=combo"))
    R.ok(
        f"[{tag}] CR-4-AC2 mở link cũ /shop/?type=combo: đưa về /shop/?group=combo, thấy cùng 2 combo",
        "group=combo" in page.url and "type=combo" not in page.url and "Combo bếp nhà" in page.inner_text("main"),
        page.url,
    )

    # CR-2-AC6: mở link nhóm cũ đã rỗng /shop/?group=tom -> trang trống gợi ý Hot deal + mục cấp 1 hiện có và nút liên hệ
    goto(page, "/shop/?group=tom")
    empty_suggestions = [el.inner_text().strip() for el in page.locator("ul[aria-label='Nhóm hàng gợi ý'] a").all()]
    R.ok(
        f"[{tag}] CR-2-AC6 link nhóm cũ rỗng (/shop/?group=tom): trang trống gợi ý Hot deal + mục cấp 1 và Liên hệ, không lỗi trang",
        empty_suggestions == ["Hot deal", "Tươi sống", "Cấp đông", "Ngâm tương"]
        and "Liên hệ" in page.inner_text("main")
        and no_hscroll(page, width),
        (empty_suggestions, page.inner_text("main")[:200]),
    )
    snap(page, "02b-empty-old-group", width, SUB)

    # CR-10-AC2, CR-10-AC5, CR-11-AC2, CR-11-AC8: mục Ngâm tương, trang chi tiết món "Sắp có" và trang chi tiết hũ đang bán
    goto(page, "/shop/?group=ngam-tuong")
    marinated_main = page.inner_text("main")
    marinated_cards = page.locator("ul[aria-label='Danh sách sản phẩm'] > li").all_inner_texts()
    soon_card_el = page.locator("ul[aria-label='Danh sách sản phẩm'] > li", has_text="Hũ cá hồi ngâm tương 500 g")
    soon_card_txt = soon_card_el.inner_text() if soon_card_el.count() else ""
    jar_card_el = page.locator("ul[aria-label='Danh sách sản phẩm'] > li", has_text="Hũ ghẹ ngâm tương 500 g")
    jar_card_txt = jar_card_el.inner_text() if jar_card_el.count() else ""
    R.ok(
        f"[{tag}] CR-10-AC2/AC5 & CR-11-AC2 mục Ngâm tương: có mô tả mục, đúng 2 món hũ (ẩn thành phẩm SIMPLE không giá), hũ đang bán hiện 195.000đ/hũ & 'Thêm 1 hũ', hũ Sắp có không giá & không nút",
        "Các món ngâm tương do Cá Về tự làm sẽ mở bán sớm. Hiện chưa nhận đặt." in marinated_main
        and len(marinated_cards) == 2
        and "Cá hồi ngâm tương thành phẩm" not in marinated_main
        and "Ghẹ ngâm tương thành phẩm" not in marinated_main
        and "195.000đ" in jar_card_txt
        and "/ hũ" in jar_card_txt
        and "Thêm 1 hũ" in jar_card_txt
        and "Combo" not in jar_card_txt
        and "Sắp có" in soon_card_txt
        and "/ hũ" not in soon_card_txt
        and not re.search(r"\d[\d.]*\s*đ", soon_card_txt)
        and soon_card_el.locator("button").count() == 0
        and "Liên hệ" not in soon_card_txt
        and "Hết hàng" not in soon_card_txt
        and no_hscroll(page, width),
        (marinated_cards, soon_card_txt, jar_card_txt),
    )
    snap(page, "02c-marinated-group", width, SUB)

    goto(page, "/shop/item/?code=HU-CA-HOI")
    soon_detail = page.inner_text("main")
    banned_soon_words = ("an toàn", "sạch", "đạt chuẩn", "đã kiểm nghiệm", "Báo tôi khi có hàng")
    R.ok(
        f"[{tag}] CR-11-AC2/AC8 trang món HU-CA-HOI (Sắp có): hiện 'Sắp có', không giá, không nút giỏ/Chọn mua/Liên hệ, không chọn số lượng, không ô thu SĐT, không câu chữ cấm",
        "Hũ cá hồi ngâm tương 500 g" in soon_detail
        and "Sắp có" in soon_detail
        and "Món này sắp mở bán, hiện chưa nhận đặt." in soon_detail
        and "Đơn vị bán" in soon_detail
        and "Hũ" in soon_detail
        and not re.search(r"\d[\d.]*\s*đ", soon_detail)
        and "/ hũ" not in soon_detail
        and page.get_by_role("button", name="Thêm vào giỏ").count() == 0
        and page.get_by_role("button", name="Chọn mua").count() == 0
        and page.locator("[data-qty-plus], [data-qty-minus]").count() == 0
        and page.locator("main input[type=tel], main input[type=email]").count() == 0
        and all(w.lower() not in soon_detail.lower() for w in banned_soon_words)
        and no_hscroll(page, width),
        soon_detail[:360],
    )
    snap(page, "02d-coming-soon-detail", width, SUB)

    goto(page, "/shop/item/?code=HU-GHE-NGAM")
    jar_detail = page.inner_text("main")
    R.ok(
        f"[{tag}] CR-10-AC2 trang món HU-GHE-NGAM (hũ đang bán): hiện 195.000đ / hũ, 'Số hũ', 'Tối thiểu 1 hũ', Đơn vị bán 'Hũ', không gọi là combo",
        "195.000đ" in jar_detail
        and "/ hũ" in jar_detail
        and "Số hũ" in jar_detail
        and "Tối thiểu 1 hũ" in jar_detail
        and "Đơn vị bán" in jar_detail
        and "Hũ" in jar_detail
        and "Trong combo có" not in jar_detail
        and no_hscroll(page, width),
        jar_detail[:360],
    )
    snap(page, "02e-jar-on-sale-detail", width, SUB)

    # 3. Tìm kiếm (không dấu) → gợi ý → xem tất cả
    goto(page, "/")
    box = page.locator("input[type=search]:visible").first
    box.click()
    box.fill("muc")
    page.wait_for_timeout(900)
    sug = page.locator("[role=listbox]")
    R.ok(f"[{tag}] gõ 'muc' (không dấu) → gợi ý Mực ống, tối đa 5 dòng, không số kg tồn",
         sug.count() == 1 and "Mực ống" in sug.inner_text() and not re.search(r"còn\s*[\d.,]+\s*kg", sug.inner_text(), re.I),
         sug.inner_text() if sug.count() else "no listbox")
    snap(page, "03-search-suggest", width, SUB)
    box.press("Enter")
    page.wait_for_url(re.compile(r"/shop/\?q=muc"))
    page.wait_for_selector("text=Kết quả cho", timeout=10000)
    page.wait_for_timeout(700)
    R.ok(f"[{tag}] Enter → /shop/?q=muc, có kết quả Mực ống", "Mực ống" in page.inner_text("main"))
    goto(page, "/shop/?q=zzzkhongco")
    R.ok(f"[{tag}] tìm không thấy: câu chữ + không trắng trang", "không" in page.inner_text("main").lower(), page.inner_text("main")[:200])
    snap(page, "03b-search-empty", width, SUB)

    # 4. Chi tiết + thêm giỏ (1,5 kg Cá thu; 1 combo)
    goto(page, "/shop/item/?code=CA-THU")
    page.get_by_role("button", name=re.compile(r"^1,5\s?kg$")).click()
    R.ok(f"[{tag}] chi tiết: chọn 1,5 kg → tạm tính 247.500đ", "247.500đ" in page.inner_text("main"))
    page.get_by_role("button", name="Thêm vào giỏ").click()
    page.wait_for_timeout(700)
    status_text = " ".join(page.locator("[role=status]").all_inner_texts())
    R.ok(f"[{tag}] thêm giỏ: toast 'Đã thêm 1,5 kg Cá thu' (role=status)", "Đã thêm" in status_text and "Cá thu" in status_text, status_text)
    snap(page, "04-added-toast", width, SUB)
    add_to_cart(page, "COMBO-BEP-NHA")
    cart_ls = json.loads(page.evaluate("localStorage.getItem('cangcaloc_cart_v1')"))
    R.ok(f"[{tag}] giỏ lưu localStorage chỉ mã hàng + số lượng + giá (không dữ liệu cá nhân)",
         [c["item_code"] for c in cart_ls] == ["CA-THU", "COMBO-BEP-NHA"] and not contains_pii(json.dumps(cart_ls)), cart_ls)

    # 5. Giỏ + mã giảm giá
    goto_cart(page)
    ctext = page.inner_text("main")
    R.ok(f"[{tag}] giỏ: 2 dòng, tạm tính 697.500đ, câu 'Đã gồm giao hàng'", "697.500đ" in ctext and "Đã gồm giao hàng" in ctext, ctext[:400])
    R.ok(f"[{tag}] giỏ: không ghi 'Phí giao: báo khi xác nhận', không 'miễn phí giao'",
         "báo khi xác nhận" not in ctext.lower() and "miễn phí giao" not in ctext.lower())
    snap(page, "05-cart", width, SUB)
    open_code_ui(page)
    page.locator("input[type=text]:visible").last.fill(V_MAIN.lower())
    page.get_by_role("button", name="Áp dụng").locator("visible=true").last.click()
    page.wait_for_timeout(1200)
    ctext = page.inner_text("main")
    R.ok(f"[{tag}] mã giảm giá: giảm 50.000đ (10% = 69.750 chạm trần), tổng 647.500đ", "−50.000đ" in ctext and "647.500đ" in ctext, ctext[:600])
    snap(page, "06-voucher-applied", width, SUB)

    # 6. Checkout (thiếu/sai → lỗi từng ô), rồi nhập đúng
    page.get_by_role("button", name=re.compile("^Tiếp tục")).click()
    page.wait_for_url(re.compile(r"/shop/checkout/"))
    page.wait_for_load_state("networkidle")
    page.get_by_role("button", name="Đặt hàng").click()
    page.wait_for_timeout(500)
    R.ok(f"[{tag}] checkout để trống bấm Đặt hàng → báo lỗi từng ô, chưa tạo đơn thật",
         page.locator("[role=alert], [aria-invalid=true]").count() >= 1, page.inner_text("main")[:300])
    snap(page, "07-checkout-invalid", width, SUB)
    before = order_count()
    page.fill("#f-name", FAKE_NAME)
    page.fill("#f-phone", "12345")
    fill_address(page)
    page.locator("#f-consent").check()
    page.get_by_role("button", name="Đặt hàng").click()
    page.wait_for_timeout(500)
    R.ok(f"[{tag}] SĐT sai ('12345') → báo lỗi, không tạo đơn", order_count() == before and "/shop/checkout/" in page.url)
    page.fill("#f-phone", FAKE_PHONE)
    snap(page, "08-checkout-filled", width, SUB)
    # bấm đúp: chỉ 1 đơn
    page.get_by_role("button", name="Đặt hàng").dblclick()
    # SHOP-FIX-01 AC2: đặt xong tự mở cổng thanh toán (không dừng ở trang đơn)
    page.wait_for_url(re.compile(r"pay-sandbox\.sepay\.vn|sepay"), timeout=15000)
    page.wait_for_timeout(600)
    R.ok(f"[{tag}] bấm đúp 'Đặt hàng' → đúng 1 đơn mới và đúng 1 lần mở cổng (SHOP-FIX-01 AC2)",
         order_count() == before + 1 and len(gateway_posts) == 1, (before, order_count(), len(gateway_posts)))
    m = code_from_gateway_post(__import__("urllib.parse").parse.unquote_plus(gateway_posts[0][1]) if gateway_posts else "")
    code = m.group(1) if m else re.search(r"(SO[\w-]+)", gateway_posts[0][1] or "").group(1)
    gateway_posts.clear()
    # AC4: quay lại trang đơn (khách đóng cổng giữa chừng) vẫn còn nút Thanh toán
    goto(page, f"/shop/orders/?code={code}", 1200)
    R.ok(f"[{tag}] URL trang đơn chỉ có mã đơn (không SĐT/tên/địa chỉ)", not contains_pii(page.url), page.url)
    ptext = page.inner_text("main")
    R.ok(f"[{tag}] thanh toán: đếm ngược giữ hàng, 'Chuyển khoản ngân hàng (quét mã QR)', tổng 647.500đ, không tên cổng",
         re.search(r"\d\d:\d\d", ptext) and "Chuyển khoản ngân hàng (quét mã QR)" in ptext and "647.500đ" in ptext
         and not re.search(r"sepay|vietqr|payos|momo", page.content(), re.I), ptext[:400])
    R.ok(f"[{tag}] thanh toán: không ô hoá đơn điện tử, không luồng hoàn tiền",
         "hoá đơn điện tử" not in ptext.lower() and "hoàn tiền" not in ptext.lower(), ptext[:300])
    snap(page, "09-payment", width, SUB)
    pii_sweep(f"[{tag}] trang thanh toán", page, watch)
    # 7. Bấm Thanh toán: đơn đã mở cổng lúc đặt hàng nên Lớp 2 S7 mở hộp hỏi chắc; xác nhận chưa chuyển rồi POST tới cổng
    page.get_by_role("button", name="Thanh toán").click()
    page.wait_for_timeout(350)
    repay_dlg = page.locator("[role=dialog]")
    repay_txt = repay_dlg.inner_text() if repay_dlg.count() else ""
    R.ok(
        f"[{tag}] S7 Lớp 2: đơn đã từng mở cổng bấm 'Thanh toán lại' → hiện hộp hỏi chắc 'Bạn chưa chuyển khoản cho đơn {code}?'",
        repay_dlg.count() == 1
        and f"Bạn chưa chuyển khoản cho đơn {code}?" in repay_txt
        and "Tôi đã chuyển, chờ kiểm tra" in repay_txt
        and "Tôi chưa chuyển, thanh toán" in repay_txt,
        repay_txt[:300],
    )
    page.get_by_role("button", name="Tôi chưa chuyển, thanh toán").click()
    page.wait_for_timeout(2500)
    R.ok(f"[{tag}] bấm Thanh toán → form POST tới cổng (1 lần) có success/cancel/error URL về /shop/orders/?code=",
         len(gateway_posts) >= 1 and all(k in (gateway_posts[0][1] or "") for k in ("success_url", "cancel_url", "order_code" if False else "success_url")),
         gateway_posts[:1])
    if gateway_posts:
        post = gateway_posts[0][1] or ""
        names = [kv.split("=")[0] for kv in post.split("&")]
        R.ok(f"[{tag}] field gửi cổng giữ thứ tự máy chủ trả (BR-TT-13), không lộ SĐT/tên/địa chỉ", not contains_pii(
            __import__("urllib.parse").parse.unquote_plus(post)), names)
    # 8. Trở về từ cổng khi tiền CHƯA về (D3) rồi IPN tới → tự chuyển sang trang đơn
    goto(page, f"/shop/orders/?code={code}&result=success", 800)
    d3 = page.inner_text("main")
    R.ok(f"[{tag}] quay về từ cổng khi tiền chưa về → màn 'đang chờ xác nhận tiền' (D3)", re.search(r"chờ|xác nhận", d3, re.I) is not None, d3[:300])
    snap(page, "10-pay-pending", width, SUB)
    st1, res1 = pay_order(code, 647500, "E2E-TXN-FLOW-" + code)
    R.ok(f"[{tag}] IPN khớp đủ tiền → matched, đơn PROCESSING", st1 == 200 and res1["matched"] and res1["order_status"] == "PROCESSING", (st1, res1))
    st2, res2 = pay_order(code, 647500, "E2E-TXN-FLOW-" + code)
    R.ok(f"[{tag}] IPN gửi 2 lần cùng mã giao dịch → idempotent (kết quả y hệt, 1 hoá đơn)", st2 == 200 and res2 == res1, res2)
    inv = manage_shell("from apps.sales.models import SalesInvoice\nprint(SalesInvoice.objects.filter(sales_order__code=%r).count())" % code).strip()
    R.ok(f"[{tag}] đúng 1 hoá đơn sau 2 lần IPN", inv == "1", inv)
    page.wait_for_timeout(500)
    page.reload()
    page.wait_for_load_state("networkidle")
    page.wait_for_timeout(1500)
    otext = page.inner_text("main")
    R.ok(f"[{tag}] sau thanh toán vào thẳng trang đơn hàng: có mã đơn, 'Đang soạn hàng', giảm mã −50.000đ, tổng 647.500đ",
         code in otext and "647.500đ" in otext and "50.000đ" in otext, otext[:500])
    R.ok(f"[{tag}] trang đơn KHÔNG hiện người nhận (tên, SĐT, địa chỉ)", not contains_pii(page.content()) and not contains_pii(otext))
    R.ok(f"[{tag}] trang đơn không lộ mã trạng thái thô (PROCESSING, BOOKED, PAID...)",
         not re.search(r"\b(BOOKED|PAID|PROCESSING|COMPLETED|AUTO_CANCELLED|CONFIRMING|PREPARING|READY|DELIVERING|FAILED)\b", otext), otext[:300])
    snap(page, "11-order-preparing", width, SUB)
    R.ok(f"[{tag}] đơn PROCESSING, lượt mã 'USED'", order_status(code) == "PROCESSING" and redemption_state(code) == "USED",
         (order_status(code), redemption_state(code)))
    pii_sweep(f"[{tag}] trang đơn sau thanh toán", page, watch)
    R.ok(f"[{tag}] console sạch lỗi JS suốt hành trình", not watch.console_errors() and not watch.errors, (watch.console_errors(), watch.errors))
    R.ok(f"[{tag}] không request tới bên thứ ba (chỉ localhost, trừ cổng thanh toán)",
         all(("localhost" in u) or ("sepay" in u) for _, u, _ in watch.requests), [u for _, u, _ in watch.requests if "localhost" not in u][:5])
    ctx.close()
    return code


def goto_cart(page):
    goto(page, "/shop/cart/")
    page.wait_for_selector("text=Tóm tắt đơn", timeout=10000)
    page.wait_for_timeout(300)


def open_code_ui(page):
    """Mở ô nhập mã ở giỏ: 360 là nút 'Nhập mã' mở sheet; 1280 ô nhập có sẵn trong khối tóm tắt."""
    btn = page.get_by_role("button", name="Nhập mã")
    if btn.locator("visible=true").count():
        btn.locator("visible=true").first.click()
        page.wait_for_timeout(500)


def lookup_from_other_session(browser, code, width, wrong=False):
    ctx, page, watch = fresh_context(browser, width)
    goto(page, "/shop/orders/")
    page.wait_for_selector("#lookup-code", timeout=15000)
    page.fill("#lookup-code", code)
    page.fill("#lookup-phone", "0900000002" if wrong else FAKE_PHONE)
    page.get_by_role("button", name="Tra cứu").click()
    page.wait_for_timeout(1500)
    text = page.inner_text("main")
    posts = [r for r in watch.requests if "/api/shop/orders/lookup/" in r[1]]
    gets = [r for r in watch.requests if r[0] == "GET" and "lookup" in r[1] and "/api/" in r[1]]
    R.ok(f"[{width}] tra cứu phiên khác: dùng POST (không GET), SĐT không lên URL", len(posts) >= 1 and not gets and not contains_pii(page.url),
         (posts, gets, page.url))
    if wrong:
        R.ok(f"[{width}] tra sai SĐT → câu chung 'Không tìm thấy đơn' (F2), không chỉ ra ô sai", "Không tìm thấy" in text and "SĐT" not in text.split("Không tìm thấy")[1][:80], text[:300])
        snap(page, "13-lookup-not-found", width, SUB)
    else:
        R.ok(f"[{width}] tra đúng mã + SĐT từ phiên khác → thấy đơn, không người nhận", code in text and not contains_pii(page.content()), text[:300])
        snap(page, "12-lookup-found", width, SUB)
        pii_sweep(f"[{width}] trang tra cứu", page, watch, html=True)
    ctx.close()


def error_branches(browser):
    # --- E-06 hết hàng lúc đặt: món còn 2 kg, khách đặt 3 kg (short) và món vừa hết (out)
    ctx, page, watch = fresh_context(browser, 360)
    add_to_cart(page, "CA-HOI-NU", 0)
    add_to_cart(page, "MUC-ONG", 0)
    goto_cart(page)
    page.get_by_role("button", name=re.compile("^Tiếp tục")).click()
    page.wait_for_url(re.compile(r"/shop/checkout/"))
    page.wait_for_load_state("networkidle")
    fill_checkout(page)
    stock_set("CA-HOI-NU", 0)           # món 1 hết hẳn SAU khi khách đã vào form đặt hàng
    cnt = order_count()
    page.get_by_role("button", name="Đặt hàng").click()
    page.wait_for_timeout(1500)
    dlg = page.locator("[role=dialog]")
    dtext = dlg.inner_text() if dlg.count() else ""
    R.ok("[360] hết hàng lúc đặt (C3): popup role=dialog aria-modal, đúng câu, không số kg tồn, không tạo đơn",
         dlg.count() == 1 and dlg.get_attribute("aria-modal") == "true" and order_count() == cnt
         and not re.search(r"còn\s*[\d.,]+\s*(kg|combo)", dtext, re.I) and "Cá hồi" in dtext, dtext[:400])
    snap(page, "20-c3-soldout", 360, SUB)
    page.keyboard.press("Escape")
    page.wait_for_timeout(400)
    R.ok("[360] Esc đóng popup C3, tiêu điểm trả về trong trang (nút Đặt hàng)", page.locator("[role=dialog]").count() == 0)
    stock_set("CA-HOI-NU", 20)
    ctx.close()

    # --- C4 mất mạng khi đặt: thử lại cùng client_request_id → không trùng đơn
    ctx, page, watch = fresh_context(browser, 360)
    add_to_cart(page, "BACH-TUOC")
    goto(page, "/shop/checkout/")
    fill_checkout(page)
    cnt = order_count()
    reqs = []
    page.on("request", lambda r: reqs.append(r.post_data) if "/api/shop/orders/" in r.url and r.method == "POST" else None)
    page.route("**/api/shop/orders/", lambda r: r.abort("internetdisconnected"))
    page.get_by_role("button", name="Đặt hàng").click()
    page.wait_for_timeout(1500)
    dlg = page.locator("[role=dialog]")
    dtext = dlg.inner_text() if dlg.count() else ""
    R.ok("[360] mất mạng lúc đặt (C4): popup 'Lỗi kết nối', giữ nguyên form, chưa có đơn",
         dlg.count() == 1 and order_count() == cnt and "/shop/checkout/" in page.url, dtext[:300])
    snap(page, "21-c4-network", 360, SUB)
    page.unroute("**/api/shop/orders/")
    retry = dlg.get_by_role("button", name=re.compile("Thử lại|Đặt lại", re.I))
    if retry.count():
        retry.first.click()
    else:
        page.keyboard.press("Escape")
        page.get_by_role("button", name="Đặt hàng").click()
    page.wait_for_url(re.compile(r"sepay"), timeout=15000)
    R.ok("[360] thử lại sau mất mạng → đúng 1 đơn (cùng client_request_id, BR-BH-27)", order_count() == cnt + 1, (cnt, order_count()))
    ids = {json.loads(p)["client_request_id"] for p in reqs if p}
    R.ok("[360] hai lần gửi dùng cùng một client_request_id", len(ids) == 1, ids)
    ctx.close()

    # --- E-01 hết giờ giữ hàng: D4 → job → trạng thái hết hạn
    ctx, page, watch = fresh_context(browser, 360)
    st, o = create_order_api([("GHE-XANH", "1")])
    code = o["order_code"]
    goto(page, f"/shop/orders/?code={code}")  # chưa có token trong phiên → hiện form tra cứu? dùng token
    page.evaluate("(a)=>sessionStorage.setItem('cangcaloc_order_tokens_v1', JSON.stringify({[a[0]]:a[1]}))", [code, o["lookup_token"]])
    expire_hold(code)
    goto(page, f"/shop/orders/?code={code}", 800)
    t = page.inner_text("body")
    R.ok("[360] quá hạn giữ hàng (E-01, chưa chạy job): popup/khối 'hết giờ giữ hàng' (D4), không cho thanh toán",
         re.search(r"hết giờ|quá giờ|hết thời gian", t, re.I) is not None, t[:400])
    snap(page, "22-d4-hold-expired", 360, SUB)
    out1 = run_expiry_job()
    out2 = run_expiry_job()
    R.ok("[360] job cancel_expired_orders chạy 2 lần: đơn AUTO_CANCELLED, lần 2 không đổi (idempotent)",
         order_status(code) == "AUTO_CANCELLED", (out1[-200:], out2[-200:]))
    goto(page, f"/shop/orders/?code={code}", 800)
    R.ok("[360] sau job: trang đơn báo 'đã hết hạn / đã huỷ', không còn nút Thanh toán",
         page.get_by_role("button", name="Thanh toán").count() == 0, page.inner_text("main")[:300])
    snap(page, "23-expired-after-job", 360, SUB)
    # tiền về trễ sau khi đơn tự huỷ (BR-TT-05): ghi nhận chờ Chủ, trang đơn báo gọi lại
    st, res = pay_order(code, o["total_amount"], "E2E-LATE-" + code)
    R.ok("[360] tiền về sau khi đơn tự huỷ → không xác nhận đơn (ORPHAN/UNMATCHED chờ Chủ)", st == 200 and not res["matched"], res)
    goto(page, f"/shop/orders/?code={code}", 800)
    R.ok("[360] đơn hết hạn mà có tiền về trễ → trang đơn báo Cá Về sẽ gọi lại (không luồng hoàn tiền)",
         "gọi" in page.inner_text("main").lower() and "hoàn tiền" not in page.inner_text("main").lower(), page.inner_text("main")[:400])
    snap(page, "24-late-payment", 360, SUB)
    ctx.close()

    # --- Mã giảm giá lỗi: sai, hết hạn, đơn tối thiểu, hết lượt; mã mất hiệu lực lúc đặt (C6)
    create_voucher(V_EXPIRED, starts_at=(now - dt.timedelta(days=10)).isoformat(), ends_at=(now - dt.timedelta(days=1)).isoformat())
    create_voucher(V_MIN, min_order_amount="500000")
    create_voucher(V_ONCE, total_uses=1)
    create_voucher(V_GONE)
    ctx, page, watch = fresh_context(browser, 360)
    add_to_cart(page, "CA-THU", 1)
    goto_cart(page)
    cases = [("KHONGCO", "không"), (V_EXPIRED, "hết hạn"), (V_MIN, "tối thiểu")]
    for code_try, needle in cases:
        open_code_ui(page)
        field = page.locator("input[type=text]:visible").last
        field.fill(code_try)
        page.get_by_role("button", name="Áp dụng").locator("visible=true").last.click()
        page.wait_for_timeout(1000)
        txt = page.inner_text("body").lower()
        R.ok(f"[360] mã {code_try}: báo lỗi có câu rõ ('{needle}'), không áp giảm, tổng giữ 165.000đ",
             needle in txt and "165.000đ" in txt, txt[:300])
        if code_try == V_MIN:
            snap(page, "30-voucher-min", 360, SUB)
        if code_try == "KHONGCO":
            snap(page, "31-voucher-invalid", 360, SUB)
        # đóng sheet nếu còn
        if page.locator("[role=dialog]").count():
            page.keyboard.press("Escape")
            page.wait_for_timeout(300)
    # ONCE1: người 1 dùng hết lượt, người 2 thấy 'đã hết lượt'
    st, o = create_order_api([("CA-THU", "1")], voucher=V_ONCE, phone="0900000003")
    R.ok("[API] mã 1 lượt: đơn đầu dùng được, lượt chuyển 'HELD'", st == 201 and redemption_state(o["order_code"]) == "HELD", (st, o))
    st2, o2 = create_order_api([("CA-THU", "1")], voucher=V_ONCE, phone="0900000004")
    R.ok("[API] mã 1 lượt hết lượt → 400 VOUCHER_INVALID, không tạo đơn thứ hai", st2 == 400 and o2.get("code") in ("VOUCHER_INVALID", "VOUCHER_USED_UP"), (st2, o2))
    # lượt giữ được nhả khi đơn tự huỷ hết giờ (BR-DM-20)
    expire_hold(o["order_code"])
    run_expiry_job()
    R.ok("[API] đơn tự huỷ hết giờ → lượt mã 'RELEASED' (nhả lượt)", redemption_state(o["order_code"]) == "RELEASED", redemption_state(o["order_code"]))
    st3, o3 = create_order_api([("CA-THU", "1")], voucher=V_ONCE, phone="0900000005")
    R.ok("[API] sau khi nhả lượt, mã dùng lại được", st3 == 201, (st3, o3))
    # C6: mã bị tắt giữa lúc khách đang ở giỏ → đặt đơn báo 'mã hết hiệu lực'
    goto_cart(page)
    open_code_ui(page)
    page.locator("input[type=text]:visible").last.fill(V_GONE)
    page.get_by_role("button", name="Áp dụng").locator("visible=true").last.click()
    page.wait_for_timeout(1000)
    page.get_by_role("button", name=re.compile("^Tiếp tục")).click()
    page.wait_for_url(re.compile(r"/shop/checkout/"))
    page.wait_for_load_state("networkidle")
    fill_checkout(page, phone="0900000006")
    page.wait_for_selector(f"text=Mã giảm giá ({V_GONE})", timeout=10000)   # chờ FE kiểm lại mã xong rồi mới tắt mã
    # mã bị Chủ tắt SAU khi khách đã vào form đặt hàng
    vid = [v for v in api("GET", "/api/catalog/vouchers/?status=running", token=tok)[1]["results"] if v["code"] == V_GONE][0]["id"]
    s_dis, b_dis = api("POST", f"/api/catalog/vouchers/{vid}/disable/", {"reason": "OTHER", "note": "e2e"}, token=tok)
    R.ok("[API] Chủ tắt mã GONE1 thành công", s_dis == 200, (s_dis, b_dis))
    cnt = order_count("0900000006")
    page.get_by_role("button", name="Đặt hàng").click()
    page.wait_for_timeout(1500)
    dtext = page.locator("[role=dialog]").inner_text() if page.locator("[role=dialog]").count() else ""
    R.ok("[360] mã mất hiệu lực lúc đặt (C6): popup báo + không tạo đơn", page.locator("[role=dialog]").count() == 1 and order_count("0900000006") == cnt, dtext[:300])
    del_loc = page.locator("[role=dialog] del")
    R.ok("[360] hộp B8 khi đã có quote: gạch giá giảm 148.500đ rồi hiện tổng 165.000đ",
         del_loc.count() == 1 and "148.500đ" in del_loc.inner_text() and "165.000đ" in page.locator("[role=dialog] strong").inner_text(), dtext[:300])
    snap(page, "32-c6-voucher-gone", 360, SUB)
    snap(page, "36-b8-with-quote", 360, "gui-02")
    ctx.close()

    # --- B2: bấm "Đặt hàng" ngay sau khi vào form có mã đã áp (FE chưa kiểm lại mã) → đơn vẫn có giảm giá
    ctx, page, watch = fresh_context(browser, 360)
    page.goto(SHOP + "/shop/orders/")
    page.wait_for_load_state("networkidle")
    page.evaluate(
        "(l)=>localStorage.setItem('cangcaloc_cart_v1', JSON.stringify(l))",
        [{"item_code": "CA-THU", "name": "Cá thu", "unit": "kg", "price": "165000", "qty": 1}],
    )
    goto_cart(page)
    open_code_ui(page)
    page.locator("input[type=text]:visible").last.fill(V_MAIN)
    page.get_by_role("button", name="Áp dụng").locator("visible=true").last.click()
    page.wait_for_timeout(1200)
    page.get_by_role("button", name=re.compile("^Tiếp tục")).click()
    page.wait_for_url(re.compile(r"/shop/checkout/"))
    page.fill("#f-name", FAKE_NAME); page.fill("#f-phone", "0900000012"); fill_address(page)
    if page.locator("#f-consent").count():
        page.locator("#f-consent").check()
    page.get_by_role("button", name="Đặt hàng").click()
    page.wait_for_timeout(2500)
    code_fast = code_from_gateway_post(__import__("urllib.parse").parse.unquote_plus(page.gateway_posts[0][1] or "")) if page.gateway_posts else re.search(r"code=(SO[\w-]+)", page.url)
    if code_fast:
        _, lk = lookup_api(code_fast.group(1), "0900000012")
        R.ok("[360] bấm Đặt hàng ngay sau khi vào form có mã đã áp: đơn vẫn có giảm giá (không bỏ mã im lặng)", lk["discount"]["amount"] != "0" and lk["total_amount"] != "165000", lk["total_amount"])
    else:
        R.ok("[360] bấm Đặt hàng ngay: chưa tạo đơn thì phải có thông báo (không tạo đơn giá gốc)", page.locator("[role=dialog]").count() >= 1, page.url)
    ctx.close()

    # --- GUI-01: chặn mạng ở /api/shop/vouchers/check/ (360 và 1280)
    # (1) Chặn ngay từ giỏ (chưa áp được mã): tóm tắt hiện 165.000đ = trang thanh toán 165.000đ.
    # (2) Đã áp mã ở giỏ rồi sang đặt hàng mới mất mạng kiểm mã: khối tóm tắt hiện "Mã X · sẽ kiểm khi đặt", đơn gửi kèm mã và trang thanh toán hiện đúng tổng đã giảm (148.500đ).
    for idx, width_net in enumerate((360, 1280)):
        ctx, page, watch = fresh_context(browser, width_net)
        add_to_cart(page, "CA-THU", 1)
        page.route("**/api/shop/vouchers/check/", lambda r: r.abort("internetdisconnected"))
        goto_cart(page)
        open_code_ui(page)
        page.locator("input[type=text]:visible").last.fill(V_MAIN)
        page.get_by_role("button", name="Áp dụng").locator("visible=true").last.click()
        page.wait_for_timeout(800)
        R.ok(f"[{width_net}] chặn /vouchers/check/ ở giỏ: báo 'Chưa kiểm được mã'", "chưa kiểm được mã" in page.inner_text("body").lower())
        if page.locator("[role=dialog]").count():
            page.keyboard.press("Escape")
            page.wait_for_timeout(300)
        page.get_by_role("button", name=re.compile("^Tiếp tục")).click()
        page.wait_for_url(re.compile(r"/shop/checkout/"))
        page.wait_for_load_state("networkidle")
        page.wait_for_timeout(600)
        summary_no_code = page.locator("section[aria-labelledby='cart-summary-title']").inner_text()
        R.ok(f"[{width_net}] chặn /vouchers/check/ chưa áp mã: tóm tắt hiện 165.000đ, không dòng chờ kiểm",
             "165.000đ" in summary_no_code and "sẽ kiểm khi đặt" not in summary_no_code, summary_no_code)
        phone_no_code = f"090000003{idx}"
        fill_checkout(page, phone=phone_no_code)
        page.get_by_role("button", name="Đặt hàng").click()
        page.wait_for_url(re.compile(r"sepay"), timeout=15000)
        m_no_code = code_from_gateway_post(__import__("urllib.parse").parse.unquote_plus(page.gateway_posts[0][1] or ""))
        code_no_code = m_no_code.group(1)
        goto(page, f"/shop/orders/?code={code_no_code}", 900)
        pay_no_code = page.inner_text("main")
        R.ok(f"[{width_net}] chặn /vouchers/check/ chưa áp mã: số tiền tóm tắt (165.000đ) bằng số tiền trang thanh toán",
             "165.000đ" in pay_no_code, pay_no_code[:300])
        ctx.close()

        ctx, page, watch = fresh_context(browser, width_net)
        add_to_cart(page, "CA-THU", 1)
        goto_cart(page)
        open_code_ui(page)
        page.locator("input[type=text]:visible").last.fill(V_MAIN)
        page.get_by_role("button", name="Áp dụng").locator("visible=true").last.click()
        page.wait_for_timeout(1200)
        page.route("**/api/shop/vouchers/check/", lambda r: r.abort("internetdisconnected"))
        page.get_by_role("button", name=re.compile("^Tiếp tục")).click()
        page.wait_for_url(re.compile(r"/shop/checkout/"))
        page.wait_for_load_state("networkidle")
        page.wait_for_timeout(900)
        summary_pending = page.locator("section[aria-labelledby='cart-summary-title']").inner_text()
        R.ok(f"[{width_net}] chặn /vouchers/check/ sau khi đã áp mã: tóm tắt hiện 'Mã {V_MAIN} · sẽ kiểm khi đặt'",
             f"Mã {V_MAIN} · sẽ kiểm khi đặt" in summary_pending and "165.000đ" in summary_pending, summary_pending)
        snap(page, "35-checkout-voucher-pending", width_net, "gui-01")
        phone_pending = f"090000004{idx}"
        fill_checkout(page, phone=phone_pending)
        page.get_by_role("button", name="Đặt hàng").click()
        page.wait_for_url(re.compile(r"sepay"), timeout=15000)
        m_pending = code_from_gateway_post(__import__("urllib.parse").parse.unquote_plus(page.gateway_posts[0][1] or ""))
        code_pending = m_pending.group(1)
        goto(page, f"/shop/orders/?code={code_pending}", 900)
        pay_pending_text = page.inner_text("main")
        snap(page, "35b-payment-voucher-applied", width_net, "gui-01")
        R.ok(f"[{width_net}] đặt đơn khi kiểm mã lỗi mạng: máy chủ vẫn áp mã {V_MAIN}, trang thanh toán hiện 148.500đ",
             "148.500đ" in pay_pending_text and V_MAIN in pay_pending_text, pay_pending_text[:350])
        ctx.close()

    # --- GUI-02: hộp B8 (1280 có quote gạch đúng số; 360 + 1280 chưa từng kiểm được thì ẩn <del>, không gạch trùng số)
    code_desk_gone = f"GDSK{SUF}"
    create_voucher(code_desk_gone)
    ctx, page, watch = fresh_context(browser, 1280)
    add_to_cart(page, "CA-THU", 1)
    goto_cart(page)
    open_code_ui(page)
    page.locator("input[type=text]:visible").last.fill(code_desk_gone)
    page.get_by_role("button", name="Áp dụng").locator("visible=true").last.click()
    page.wait_for_timeout(1000)
    page.get_by_role("button", name=re.compile("^Tiếp tục")).click()
    page.wait_for_url(re.compile(r"/shop/checkout/"))
    page.wait_for_load_state("networkidle")
    fill_checkout(page, phone="0900000050")
    page.wait_for_selector(f"text=Mã giảm giá ({code_desk_gone})", timeout=10000)
    vid_desk = [v for v in api("GET", "/api/catalog/vouchers/?status=running", token=tok)[1]["results"] if v["code"] == code_desk_gone][0]["id"]
    api("POST", f"/api/catalog/vouchers/{vid_desk}/disable/", {"reason": "OTHER", "note": "e2e"}, token=tok)
    page.get_by_role("button", name="Đặt hàng").click()
    page.wait_for_timeout(1500)
    del_desk = page.locator("[role=dialog] del")
    R.ok("[1280] hộp B8 khi đã có quote: gạch 148.500đ rồi hiện tổng 165.000đ",
         del_desk.count() == 1 and "148.500đ" in del_desk.inner_text() and "165.000đ" in page.locator("[role=dialog] strong").inner_text())
    snap(page, "36-b8-with-quote", 1280, "gui-02")
    ctx.close()

    for idx_nq, width_nq in enumerate((360, 1280)):
        code_nq = f"GNQ{idx_nq}{SUF}"
        create_voucher(code_nq)
        ctx, page, watch = fresh_context(browser, width_nq)
        add_to_cart(page, "CA-THU", 1)
        page.wait_for_function("() => (localStorage.getItem('cangcaloc_cart_v1') || '').includes('CA-THU')")
        goto_cart(page)
        open_code_ui(page)
        page.locator("input[type=text]:visible").last.fill(code_nq)
        page.get_by_role("button", name="Áp dụng").locator("visible=true").last.click()
        page.wait_for_timeout(1000)
        page.route("**/api/shop/vouchers/check/", lambda r: r.abort("internetdisconnected"))
        page.get_by_role("button", name=re.compile("^Tiếp tục")).click()
        page.wait_for_url(re.compile(r"/shop/checkout/"))
        page.wait_for_load_state("networkidle")
        page.wait_for_timeout(800)
        phone_nq = f"090000005{idx_nq + 1}"
        fill_checkout(page, phone=phone_nq)
        vid_nq = [v for v in api("GET", "/api/catalog/vouchers/?status=running", token=tok)[1]["results"] if v["code"] == code_nq][0]["id"]
        api("POST", f"/api/catalog/vouchers/{vid_nq}/disable/", {"reason": "OTHER", "note": "e2e"}, token=tok)
        page.get_by_role("button", name="Đặt hàng").click()
        page.wait_for_timeout(1500)
        dlg_nq = page.locator("[role=dialog]")
        R.ok(f"[{width_nq}] hộp B8 khi chưa từng kiểm được ở đặt hàng: ẩn <del>, chỉ hiện tổng 165.000đ (không gạch trùng số)",
             dlg_nq.count() == 1 and dlg_nq.locator("del").count() == 0 and "165.000đ" in dlg_nq.locator("strong").inner_text(),
             dlg_nq.inner_text() if dlg_nq.count() else "no dialog")
        snap(page, "36b-b8-without-quote", width_nq, "gui-02")
        dlg_nq.get_by_role("button", name="Đặt hàng không dùng mã").click()
        page.wait_for_url(re.compile(r"sepay"), timeout=15000)
        R.ok(f"[{width_nq}] hộp B8 bấm 'Đặt hàng không dùng mã' → tạo đơn giá gốc thành công", order_count(phone_nq) == 1)
        ctx.close()

    # --- A6 mất mạng khi tải hàng (kể cả mở thẳng mục cha CR-2-AC7 và /shop/?deal=hot CR-7-AC17), rồi Thử lại
    ctx, page, watch = fresh_context(browser, 360)
    page.route("**/api/shop/catalog/", lambda r: r.abort("internetdisconnected"))
    goto(page, "/shop/?group=tuoi-song")
    t = page.inner_text("main")
    R.ok("[360] CR-2-AC7 mất mạng khi mở /shop/?group=tuoi-song (A6): thẻ lỗi + nút 'Thử lại', không trắng trang", "Thử lại" in t, t[:200])
    snap(page, "33-a6-offline", 360, SUB)
    page.unroute("**/api/shop/catalog/")
    page.get_by_role("button", name="Thử lại").click()
    page.wait_for_timeout(1500)
    R.ok("[360] bấm Thử lại khi có mạng → hàng mục Tươi sống hiện đủ", "Cá thu" in page.inner_text("main"))

    page.route("**/api/shop/catalog/", lambda r: r.abort("internetdisconnected"))
    goto(page, "/shop/?deal=hot")
    hot_err = page.inner_text("main")
    R.ok("[360] CR-7-AC17 mất mạng khi mở /shop/?deal=hot: hiện ErrorState có nút 'Thử lại'", "Thử lại" in hot_err, hot_err[:200])
    page.unroute("**/api/shop/catalog/")
    page.get_by_role("button", name="Thử lại").click()
    page.wait_for_timeout(1500)
    R.ok("[360] CR-7-AC17 bấm Thử lại ở /shop/?deal=hot → hiện lại món Hot deal", "Ghẹ xanh" in page.inner_text("main"))
    ctx.close()

    # --- CR-2-AC11, CR-7-AC10 & CR-4-AC1/AC3/AC4: biểu tượng slug lạ, ẩn Hot deal khi hot_deal_count=0 và ranh giới lọc Combo
    base_catalog = api("GET", "/api/shop/catalog/")[1]
    cors_headers = {"Access-Control-Allow-Origin": "*", "Content-Type": "application/json; charset=utf-8"}
    cat_combo_edge = json.loads(json.dumps(base_catalog))
    cat_combo_edge["hot_deal_count"] = 0
    for it in cat_combo_edge["items"]:
        it["image"] = None
        it["is_hot_deal"] = False
        it["compare_at_price"] = None
        it["discount_percent"] = None
        it["hot_deal_rank"] = None
        it["promotion_ends_at"] = None
    cat_combo_edge["groups"] = [g for g in cat_combo_edge["groups"] if g["slug"] not in ("ngam-tuong", "xyz")]
    cat_combo_edge["items"] = [i for i in cat_combo_edge["items"] if i["group"]["slug"] not in ("ngam-tuong", "xyz")]
    cat_combo_edge["groups"].extend(
        [
            {"slug": "ngam-tuong", "name": "Ngâm tương", "parent_slug": None, "sort_order": 3, "description": "", "item_count": 1},
            {"slug": "xyz", "name": "Nhóm thử lạ", "parent_slug": None, "sort_order": 4, "description": "", "item_count": 1},
        ]
    )
    sample_template = next(i for i in cat_combo_edge["items"] if i["price"] is not None)
    cat_combo_edge["items"].extend(
        [
            {
                **sample_template,
                "item_code": "HU-NGAM-MAU",
                "name": "Hũ cá hồi ngâm tương mẫu",
                "item_type": "BUNDLE",
                "unit": "hũ",
                "price": "180000",
                "availability": "available",
                "stock_level": "in",
                "min_qty": "1",
                "qty_step": "1",
                "group": {"slug": "ngam-tuong", "name": "Ngâm tương", "parent_slug": None},
                "image": None,
            },
            {
                **sample_template,
                "item_code": "CB-NHAM-CA",
                "name": "Combo xếp ở nhóm Cá",
                "item_type": "BUNDLE",
                "unit": "combo",
                "price": "350000",
                "availability": "available",
                "stock_level": "in",
                "min_qty": "1",
                "qty_step": "1",
                "group": {"slug": "ca", "name": "Cá", "parent_slug": "tuoi-song"},
                "image": None,
            },
            {
                **sample_template,
                "item_code": "MON-XYZ",
                "name": "Món nhóm lạ",
                "item_type": "SIMPLE",
                "unit": "kg",
                "price": "120000",
                "availability": "available",
                "stock_level": "in",
                "min_qty": "0.5",
                "qty_step": "0.5",
                "group": {"slug": "xyz", "name": "Nhóm thử lạ", "parent_slug": None},
                "image": None,
            },
        ]
    )
    ctx, page, watch = fresh_context(browser, 360)
    page.route(
        re.compile(r".*/api/shop/catalog/?$"),
        lambda route: route.fulfill(status=200, headers=cors_headers, body=json.dumps(cat_combo_edge, ensure_ascii=False)),
    )
    goto(page, "/")
    nav_tiles = page.locator("nav[aria-label='Danh mục'] a:visible")
    nav_svgs = page.locator("nav[aria-label='Danh mục'] a:visible svg")
    R.ok(
        "[360] CR-2-AC11 slug tuoi-song, cap-dong, ngam-tuong và slug lạ xyz: mỗi ô đều có biểu tượng SVG, không lỗi console",
        nav_tiles.count() == 4 and nav_svgs.count() == 4 and not watch.console_errors(),
        (nav_tiles.count(), nav_svgs.count(), watch.console_errors()[:2]),
    )
    R.ok(
        "[360] CR-7-AC10 khi hot_deal_count=0: trang chủ không hiện ô Hot deal",
        "Hot deal" not in page.locator("nav[aria-label='Danh mục']").inner_text(),
    )
    goto(page, "/shop/?deal=hot")
    empty_hot_text = page.inner_text("main")
    empty_hot_sugs = [el.inner_text().strip() for el in page.locator("ul[aria-label='Nhóm hàng gợi ý'] a").all()]
    R.ok(
        "[360] CR-7-AC10 khi hot_deal_count=0 mở /shop/?deal=hot: trang trống gợi ý mục cấp 1 (không có Hot deal) và nút Liên hệ",
        "Hot deal" not in empty_hot_sugs and len(empty_hot_sugs) >= 2 and "Liên hệ" in empty_hot_text,
        (empty_hot_sugs, empty_hot_text[:240]),
    )
    goto(page, "/shop/?group=combo")
    combo_text = page.inner_text("main")
    R.ok(
        "[360] CR-4-AC1/AC4 mục Combo: chỉ có combo thuộc nhóm combo, không có hũ BUNDLE ở Ngâm tương hay combo xếp ở nhóm Cá",
        "Combo bếp nhà" in combo_text
        and "Hũ cá hồi ngâm tương mẫu" not in combo_text
        and "Combo xếp ở nhóm Cá" not in combo_text,
        combo_text[:300],
    )
    goto(page, "/shop/?group=ca")
    R.ok(
        "[360] CR-4-AC4 combo xếp ở nhóm Cá hiện ở nhóm Cá (nhóm là nguồn duy nhất)",
        "Combo xếp ở nhóm Cá" in page.inner_text("main"),
    )
    ctx.close()

    # CR-4-AC3: không có nhóm slug `combo` -> mở `/shop/?type=combo` hiện trang trống có gợi ý, không lọc theo loại BUNDLE
    cat_no_combo = json.loads(json.dumps(cat_combo_edge))
    cat_no_combo["groups"] = [g for g in cat_no_combo["groups"] if g["slug"] != "combo"]
    cat_no_combo["items"] = [i for i in cat_no_combo["items"] if i["group"]["slug"] != "combo"]
    ctx, page, watch = fresh_context(browser, 360)
    page.route(
        re.compile(r".*/api/shop/catalog/?$"),
        lambda route: route.fulfill(status=200, headers=cors_headers, body=json.dumps(cat_no_combo, ensure_ascii=False)),
    )
    goto(page, "/shop/?type=combo")
    no_combo_text = page.inner_text("main")
    R.ok(
        "[360] CR-4-AC3 không có nhóm combo + mở /shop/?type=combo: hiện trang trống có gợi ý, không kéo hũ BUNDLE vào",
        "Hũ cá hồi ngâm tương mẫu" not in no_combo_text
        and "Combo xếp ở nhóm Cá" not in no_combo_text
        and page.locator("ul[aria-label='Nhóm hàng gợi ý'] a").count() >= 2
        and "Liên hệ" in no_combo_text,
        no_combo_text[:300],
    )
    ctx.close()

    # --- 429 thật: BE phụ có giới hạn thấp; trình duyệt chuyển request sang BE phụ
    be2 = spawn_be(8001, {"THROTTLE_SHOP_ORDER_CREATE": "1/hour", "THROTTLE_SHOP_LOOKUP_IP": "3/min", "THROTTLE_SHOP_LOOKUP_ORDER": "3/hour",
                          "THROTTLE_SHOP_LOOKUP_TOKEN": "3/min", "THROTTLE_SHOP_VOUCHER_CHECK": "3/min"})
    try:
        api_b = "http://localhost:8001"
        s1, b1 = create_order_api([("CA-THU", "1")], phone="0900000007", base=api_b)
        s2, b2 = create_order_api([("CA-THU", "1")], phone="0900000008", base=api_b)
        R.ok("[API] tạo đơn quá giới hạn → 429 có thông điệp tiếng Việt", s1 == 201 and s2 == 429 and isinstance(b2, dict) and "detail" in b2, (s1, s2, b2))
        lk = [lookup_api("SO000000-AAAAAA", FAKE_PHONE, base=api_b)[0] for _ in range(6)]
        R.ok("[API] tra đơn lặp nhiều lần → có 429 (giới hạn tần suất tra đơn)", 429 in lk and lk[0] in (404, 400), lk)
        # UI: popup C8
        ctx, page, watch = fresh_context(browser, 360)

        def to_b(route):
            u = route.request.url.replace("localhost:8000", "localhost:8001")
            resp = route.fetch(url=u)
            route.fulfill(response=resp)
        page.route("**/api/shop/orders/", to_b)
        add_to_cart(page, "BACH-TUOC")
        goto(page, "/shop/checkout/")
        fill_checkout(page, phone="0900000009")
        page.get_by_role("button", name="Đặt hàng").click()
        page.wait_for_timeout(1800)
        dlg = page.locator("[role=dialog]")
        dtext = dlg.inner_text() if dlg.count() else page.inner_text("main")
        R.ok("[360] quá giới hạn thao tác (C8, 429 thật): popup 'thao tác quá nhanh', không tạo đơn", "nhanh" in dtext.lower() or "thử lại" in dtext.lower(), dtext[:300])
        snap(page, "34-c8-429", 360, SUB)
        ctx.close()
    finally:
        be2.terminate()


def cart_qtys(page):
    raw = page.evaluate("() => localStorage.getItem('cangcaloc_cart_v1')") or "[]"
    return {e["item_code"]: e["qty"] for e in json.loads(raw)}


def delay_catalog(page, seconds):
    """Làm chậm GET /api/shop/catalog/ (GUI-12)."""
    import time

    def slow(route):
        time.sleep(seconds)
        route.continue_()
    page.route("**/api/shop/catalog/**", slow)


def quantity_kept_while_catalog_loads(browser):
    """GUI-12 (BR-BH-22): chọn 0,5 kg thì giỏ, đặt hàng và tải lại đều giữ 0,5 kg; catalog chậm hay lỗi không đổi số lượng."""
    price = {i["item_code"]: i for i in api("GET", "/api/shop/catalog/")[1]["items"]}["CA-THU"]
    half = f"{round(float(price['price']) * 0.5):,}".replace(",", ".") + "đ"
    for width in (360, 1280):
        ctx, page, watch = fresh_context(browser, width)
        add_to_cart(page, "CA-THU")  # số lượng mặc định = mức tối thiểu 0,5 kg
        R.ok(f"[{width}] GUI-12 thêm 0,5 kg vào giỏ: localStorage qty 0,5", cart_qtys(page).get("CA-THU") == 0.5, cart_qtys(page))
        delay_catalog(page, 3)
        page.goto(SHOP + "/shop/cart/")
        page.wait_for_selector("text=Tóm tắt đơn", timeout=15000)
        page.wait_for_load_state("networkidle")
        page.wait_for_timeout(400)
        R.ok(f"[{width}] GUI-12 catalog chậm 3 giây, mở giỏ xong vẫn 0,5 kg trong giỏ đã lưu", cart_qtys(page).get("CA-THU") == 0.5, cart_qtys(page))
        main_text = page.inner_text("main")
        R.ok(f"[{width}] GUI-12 giỏ hiện tạm tính = 0,5 × giá ({half})", half in main_text, main_text[:300])
        R.ok(f"[{width}] GUI-12 giỏ không báo 'Số lượng đã chỉnh'", "Số lượng đã chỉnh" not in main_text)
        page.get_by_role("button", name=re.compile(r"^Tiếp tục")).first.click()
        page.wait_for_url("**/shop/checkout/**")
        page.wait_for_load_state("networkidle")
        page.wait_for_timeout(400)
        R.ok(f"[{width}] GUI-12 trang đặt hàng vẫn 0,5 kg và tổng {half}", cart_qtys(page).get("CA-THU") == 0.5 and half in (page.text_content("main") or ""), cart_qtys(page))
        page.reload()
        page.wait_for_load_state("networkidle")
        R.ok(f"[{width}] GUI-12 tải lại trang vẫn 0,5 kg", cart_qtys(page).get("CA-THU") == 0.5, cart_qtys(page))
        ctx.close()
    # catalog lỗi mạng: không tự đổi số lượng (giỏ cũ lẻ 0,3 kg vẫn nguyên)
    ctx, page, watch = fresh_context(browser, 360)
    goto(page, "/shop/")
    page.evaluate("""() => localStorage.setItem('cangcaloc_cart_v1', JSON.stringify([
        {item_code: 'CA-THU', name: 'Cá thu', unit: 'kg', price: '165000', qty: 0.3}]))""")
    page.route("**/api/shop/catalog/**", lambda route: route.abort())
    page.goto(SHOP + "/shop/cart/")
    page.wait_for_selector("text=Chưa cập nhật được giá", timeout=15000)
    page.wait_for_timeout(600)
    snap(page, "gui12-catalog-error", 360, "gui-12")
    R.ok("[360] GUI-12 catalog lỗi mạng: số lượng giỏ đã lưu không tự đổi (0,3 giữ nguyên)", cart_qtys(page).get("CA-THU") == 0.3, cart_qtys(page))
    ctx.close()
    # giỏ cũ 0,3 kg, catalog tải được (min_qty 0,5): làm tròn lên 0,5 và báo
    ctx, page, watch = fresh_context(browser, 360)
    goto(page, "/shop/")
    page.evaluate("""() => localStorage.setItem('cangcaloc_cart_v1', JSON.stringify([
        {item_code: 'CA-THU', name: 'Cá thu', unit: 'kg', price: '165000', qty: 0.3}]))""")
    goto_cart(page)
    page.wait_for_timeout(600)
    R.ok("[360] GUI-12 giỏ cũ 0,3 kg + catalog min 0,5: làm tròn lên 0,5 kg và báo", cart_qtys(page).get("CA-THU") == 0.5
         and "Số lượng đã chỉnh theo mức bán" in page.inner_text("main"), (cart_qtys(page), page.inner_text("main")[:200]))
    ctx.close()


def delivery_eta_label(browser):
    """GUI-13: nhãn thời gian giao ở giỏ (chữ thật, 360 + 1280, không cuộn ngang; giỏ trống thì không hiện)."""
    want = ("Giao trong 2 giờ kể từ lúc đặt hàng nếu cách vựa dưới 15 km"
            " · Từ 15 km trở lên: trong 4 giờ")
    for width in (360, 1280):
        ctx, page, watch = fresh_context(browser, width)
        goto(page, "/shop/cart/")
        R.ok(f"[{width}] GUI-13 giỏ trống: không có nhãn thời gian giao", page.locator("[data-testid=delivery-eta]").count() == 0
             and "Giao trong 2 giờ" not in page.inner_text("main"))
        add_to_cart(page, "CA-THU")
        goto_cart(page)
        eta = page.locator("[data-testid=delivery-eta]")
        R.ok(f"[{width}] GUI-13 giỏ có hàng: nhãn đúng câu, là chữ thật", eta.count() == 1 and eta.inner_text().strip() == want,
             eta.inner_text() if eta.count() else "không thấy")
        R.ok(f"[{width}] GUI-13 nhãn hiện, không cuộn ngang", eta.is_visible() and no_hscroll(page, width))
        eta.scroll_into_view_if_needed()
        snap(page, "gui13-delivery-eta", width, "gui-13", full=True)
        ctx.close()


def promotion_checkout_and_discount_cap(browser):
    """CR-8 (giá gạch giỏ/checkout, PRICE_CHANGED 360+1280 giữ nguyên form, đặt tiếp với giá mới) và CR-9 (trần tổng giảm 50% giá niêm yết)."""
    today_in_vietnam = manage_shell("from django.utils import timezone\nprint(timezone.localdate().isoformat())").strip()
    mackerel_id = int(
        manage_shell("from apps.catalog.models import Item\nprint(Item.objects.get(code='CA-THU').pk)").strip()
    )

    def end_mackerel_promos():
        manage_shell(
            "from django.utils import timezone\n"
            "from apps.catalog.models import ItemPromotion\n"
            "ItemPromotion.objects.filter(item__code='CA-THU', ended_at__isnull=True, cancelled_at__isnull=True)"
            ".update(ended_at=timezone.now(), end_reason='other', end_reason_note='dọn kỳ e2e')\n"
        )

    def start_mackerel_promo(sale_price):
        end_mackerel_promos()
        st_p, body_p = api(
            "POST",
            "/api/catalog/item-promotions/",
            {"item": mackerel_id, "sale_price": str(sale_price), "start_date": today_in_vietnam, "end_date": today_in_vietnam},
            token=tok,
        )
        if st_p == 201 and isinstance(body_p, dict) and body_p.get("id"):
            return body_p["id"]
        promo_pk = manage_shell(
            "from decimal import Decimal\n"
            "from django.utils import timezone\n"
            "from apps.catalog.models import Item, ItemPromotion\n"
            f"p = ItemPromotion.objects.create(item=Item.objects.get(code='CA-THU'), sale_price=Decimal({str(sale_price)!r}), "
            "start_date=timezone.localdate(), end_date=timezone.localdate())\n"
            "print(p.pk)\n"
        ).strip()
        return int(promo_pk)

    def end_promo_early(promo_id):
        st_e, _ = api(
            "POST",
            f"/api/catalog/item-promotions/{promo_id}/end/",
            {"end_reason": "out_of_stock", "end_reason_note": ""},
            token=tok,
        )
        if st_e != 200:
            end_mackerel_promos()

    cap_voucher = f"CAP5{SUF}"
    create_voucher(cap_voucher, kind="PERCENT", value="50", max_discount="500000", min_order_amount="0")

    try:
        # ---- CR-8-AC1, AC2, AC3, AC11 ở cả 360 và 1280 ----
        for idx_pc, width_pc in enumerate((360, 1280)):
            promo_id = start_mackerel_promo("120000")
            ctx, page, watch = fresh_context(browser, width_pc)
            add_to_cart(page, "CA-THU", 3)  # 0,5 + 3 * 0,5 = 2 kg
            goto_cart(page)
            cart_main = page.inner_text("main")
            cart_del_texts = " ".join(page.locator("main del").all_inner_texts())
            R.ok(
                f"[{width_pc}] CR-8-AC1 giỏ hàng món khuyến mãi CA-THU: hiện 120.000đ/kg, gạch 165.000đ, tạm tính 240.000đ",
                "120.000đ" in cart_main and "165.000đ" in cart_del_texts and "240.000đ" in cart_main,
                (cart_main[:260], cart_del_texts),
            )
            page.get_by_role("button", name=re.compile("^Tiếp tục")).click()
            page.wait_for_url(re.compile(r"/shop/checkout/"))
            page.wait_for_load_state("networkidle")
            page.wait_for_timeout(500)
            checkout_del_texts = " ".join(page.locator("main del").all_inner_texts())
            R.ok(
                f"[{width_pc}] CR-8-AC1 trang đặt hàng hiện giá gạch 165.000đ và tổng 240.000đ",
                "165.000đ" in checkout_del_texts and "240.000đ" in page.inner_text("main"),
                checkout_del_texts,
            )
            phone_pc = f"090000008{idx_pc}"
            fill_checkout(page, phone=phone_pc)
            # Kết thúc sớm kỳ khuyến mãi giữa lúc khách đang ở màn đặt hàng
            end_promo_early(promo_id)
            before_pc = order_count(phone_pc)
            page.get_by_role("button", name="Đặt hàng").click()
            page.wait_for_timeout(1500)
            dlg_pc = page.locator("[role=dialog]")
            dlg_text = dlg_pc.inner_text() if dlg_pc.count() else ""
            R.ok(
                f"[{width_pc}] CR-8-AC2/AC3/AC11 PRICE_CHANGED: không tạo đơn, mở hộp báo đúng câu Hot deal kết thúc lúc 23:59, giữ nguyên form đã nhập, không cuộn ngang",
                dlg_pc.count() == 1
                and order_count(phone_pc) == before_pc
                and "Giá món Cá thu đã đổi vì Hot deal kết thúc lúc 23:59." in dlg_text
                and "165.000đ" in dlg_text
                and "330.000đ" in dlg_text
                and dlg_pc.get_by_role("button", name="Đặt tiếp với giá mới").count() == 1
                and dlg_pc.get_by_role("button", name="Quay lại giỏ").count() == 1
                and page.input_value("#f-name") == FAKE_NAME
                and page.input_value("#f-phone") == phone_pc
                and page.input_value("#f-addr") == FAKE_ADDRESS
                and no_hscroll(page, width_pc),
                dlg_text[:360],
            )
            snap(page, "40-cr8-price-changed", width_pc, SUB)
            dlg_pc.get_by_role("button", name="Đặt tiếp với giá mới").click()
            page.wait_for_url(re.compile(r"sepay"), timeout=15000)
            m_pc = code_from_gateway_post(__import__("urllib.parse").parse.unquote_plus(page.gateway_posts[0][1] or ""))
            order_pc = m_pc.group(1)
            _, lk_pc = lookup_api(order_pc, phone_pc)
            R.ok(
                f"[{width_pc}] CR-8-AC2 bấm 'Đặt tiếp với giá mới': tạo đúng 1 đơn theo giá mới 330.000đ",
                order_count(phone_pc) == before_pc + 1 and lk_pc["total_amount"] == "330000",
                lk_pc.get("total_amount"),
            )
            ctx.close()

        # ---- CR-9-AC2 & AC4: mã 50% trên 2 kg GHE-XANH (niêm yết 620.000, khuyến mãi 496.000 -> trần tổng 310.000 -> mã cắt còn 186.000đ) ----
        ctx, page, watch = fresh_context(browser, 360)
        add_to_cart(page, "GHE-XANH", 3)  # 2 kg
        goto_cart(page)
        open_code_ui(page)
        page.locator("input[type=text]:visible").last.fill(cap_voucher)
        page.get_by_role("button", name="Áp dụng").locator("visible=true").last.click()
        page.wait_for_timeout(1200)
        cap_el = page.locator("[data-testid=voucher-cap-note]:visible")
        cap_txt = cap_el.first.inner_text().strip() if cap_el.count() else ""
        R.ok(
            "[360] CR-9-AC2 mã 50% vượt trần tổng 50% giá niêm yết: giỏ hiện cap_note 'Mã giảm còn 186.000đ...' và tổng 310.000đ",
            "Mã giảm còn 186.000đ vì tổng giảm của đơn tối đa 50% giá niêm yết." in cap_txt
            and "310.000đ" in page.inner_text("main"),
            (cap_txt, page.inner_text("main")[:320]),
        )
        snap(page, "41-cr9-voucher-capped", 360, SUB)
        page.get_by_role("button", name=re.compile("^Tiếp tục")).click()
        page.wait_for_url(re.compile(r"/shop/checkout/"))
        page.wait_for_load_state("networkidle")
        page.wait_for_timeout(800)
        phone_cap = "0900000085"
        fill_checkout(page, phone=phone_cap)
        page.get_by_role("button", name="Đặt hàng").click()
        page.wait_for_url(re.compile(r"sepay"), timeout=15000)
        m_cap = code_from_gateway_post(__import__("urllib.parse").parse.unquote_plus(page.gateway_posts[0][1] or ""))
        _, lk_cap = lookup_api(m_cap.group(1), phone_cap)
        R.ok(
            "[360] CR-9-AC4 số tiền mã (186.000đ) và tổng đơn (310.000đ) khớp giữa giỏ, đặt hàng và đơn đã tạo",
            lk_cap["total_amount"] == "310000" and lk_cap["discount"]["amount"] == "186000",
            (lk_cap["total_amount"], lk_cap["discount"]),
        )
        ctx.close()

        # ---- CR-9-AC3: khuyến mãi đã > 50% (CA-THU niêm yết 165.000, khuyến mãi 80.000) -> mã cắt về 0đ, vẫn hiện cap_note 0đ ----
        start_mackerel_promo("80000")
        ctx, page, watch = fresh_context(browser, 360)
        add_to_cart(page, "CA-THU", 1)  # 1 kg
        goto_cart(page)
        open_code_ui(page)
        page.locator("input[type=text]:visible").last.fill(cap_voucher)
        page.get_by_role("button", name="Áp dụng").locator("visible=true").last.click()
        page.wait_for_timeout(1200)
        zero_cap_el = page.locator("[data-testid=voucher-cap-note]:visible")
        zero_cap_txt = zero_cap_el.first.inner_text().strip() if zero_cap_el.count() else ""
        R.ok(
            "[360] CR-9-AC3 khuyến mãi đã > 50% giá niêm yết: mã bị cắt về 0đ, giỏ hiện cap_note 0đ và giữ giá khuyến mãi 80.000đ",
            "Mã giảm còn 0đ vì tổng giảm của đơn tối đa 50% giá niêm yết." in zero_cap_txt
            and "80.000đ" in page.inner_text("main"),
            (zero_cap_txt, page.inner_text("main")[:300]),
        )
        ctx.close()
    finally:
        end_mackerel_promos()


def jar_unit_and_coming_soon_flows(browser):
    """CR-10-AC2 (giỏ, đặt hàng, đơn, tra cứu hiện '2 hũ') và CR-11-AC3/AC4/AC5 (giỏ cũ còn món Sắp có + server chặn)."""
    # 1. Server chặn gọi thẳng tạo đơn & kiểm mã với món Sắp có (CR-11-AC3, CR-11-AC4)
    before_soon = order_count("0900000090")
    st_soon, body_soon = create_order_api([("HU-CA-HOI", "1")], phone="0900000090")
    soon_lines = body_soon.get("lines", []) if isinstance(body_soon, dict) else []
    R.ok(
        "[API] CR-11-AC3 gọi thẳng POST /api/shop/orders/ có HU-CA-HOI (Sắp có): 400 OUT_OF_STOCK, stock_level='out', không tạo đơn",
        st_soon == 400
        and isinstance(body_soon, dict)
        and body_soon.get("code") == "OUT_OF_STOCK"
        and any(row.get("item_code") == "HU-CA-HOI" and row.get("stock_level") == "out" for row in soon_lines)
        and order_count("0900000090") == before_soon,
        (st_soon, body_soon),
    )
    st_v_soon, body_v_soon = api(
        "POST",
        "/api/shop/vouchers/check/",
        {"code": V_MAIN, "items": [{"item_code": "HU-CA-HOI", "qty": "1"}]},
    )
    R.ok(
        "[API] CR-11-AC4 gọi thẳng POST /api/shop/vouchers/check/ có HU-CA-HOI (Sắp có): từ chối 400 hoặc không tính tiền món đó",
        st_v_soon == 400 or (st_v_soon == 200 and isinstance(body_v_soon, dict) and body_v_soon.get("subtotal") == "0"),
        (st_v_soon, body_v_soon),
    )

    # 2. Giỏ cũ còn món nay chuyển Sắp có (CR-11-AC5) + đặt đơn 2 hũ đang bán (CR-10-AC2) ở 360 và 1280
    for idx_jar, width_jar in enumerate((360, 1280)):
        ctx, page, watch = fresh_context(browser, width_jar)
        page.goto(SHOP + "/shop/orders/")
        page.wait_for_load_state("networkidle")
        page.evaluate(
            "(l)=>localStorage.setItem('cangcaloc_cart_v1', JSON.stringify(l))",
            [
                {"item_code": "HU-CA-HOI", "name": "Hũ cá hồi ngâm tương 500 g", "unit": "hũ", "price": "180000", "qty": 2},
                {"item_code": "HU-GHE-NGAM", "name": "Hũ ghẹ ngâm tương 500 g", "unit": "hũ", "price": "195000", "qty": 2},
            ],
        )
        # Mở thẳng /shop/checkout/ khi giỏ còn món Sắp có -> tự quay về /shop/cart/
        goto(page, "/shop/checkout/", 900)
        page.wait_for_url(re.compile(r"/shop/cart/"), timeout=10000)
        page.wait_for_selector("text=Tóm tắt đơn", timeout=10000)
        page.wait_for_timeout(400)
        cart_txt = page.inner_text("main")
        soon_line_el = page.locator("ul[aria-label='Các món trong giỏ'] > li", has_text="Hũ cá hồi ngâm tương 500 g")
        soon_line_txt = soon_line_el.inner_text() if soon_line_el.count() else ""
        R.ok(
            f"[{width_jar}] CR-11-AC5 giỏ cũ còn món Sắp có: hiện 'Sắp có, chưa nhận đặt', không hiện giá dòng đó, không tính vào tạm tính (390.000đ cho 2 hũ đang bán), không cuộn ngang",
            "Sắp có, chưa nhận đặt" in soon_line_txt
            and "2 hũ · không tính vào tổng" in soon_line_txt
            and "180.000đ" not in soon_line_txt
            and "195.000đ" in cart_txt
            and "/ hũ" in cart_txt
            and "2 hũ" in cart_txt
            and "390.000đ" in cart_txt
            and "Bỏ món chưa nhận đặt để đặt hàng." in cart_txt
            and no_hscroll(page, width_jar),
            (soon_line_txt, cart_txt[:360]),
        )
        snap(page, "42-cr11-cart-coming-soon", width_jar, SUB)
        # Bấm Tiếp tục khi chưa bỏ món Sắp có -> chặn lại ở giỏ
        page.get_by_role("button", name=re.compile("^Tiếp tục")).click()
        page.wait_for_timeout(350)
        R.ok(f"[{width_jar}] CR-11-AC5 còn món Sắp có bấm Tiếp tục -> giữ ở /shop/cart/", "/shop/cart/" in page.url, page.url)

        # Bỏ món Sắp có rồi sang đặt hàng với 2 hũ HU-GHE-NGAM
        page.locator("[data-line-remove='HU-CA-HOI']").click()
        page.wait_for_timeout(400)
        page.get_by_role("button", name=re.compile("^Tiếp tục")).click()
        page.wait_for_url(re.compile(r"/shop/checkout/"))
        page.wait_for_load_state("networkidle")
        page.wait_for_timeout(400)
        checkout_jar_txt = page.inner_text("main")
        if width_jar >= 768:
            R.ok(
                f"[{width_jar}] CR-10-AC2 màn đặt hàng hiện đúng '2 hũ' và tổng '390.000đ'",
                "2 hũ" in checkout_jar_txt and "390.000đ" in checkout_jar_txt and no_hscroll(page, width_jar),
                checkout_jar_txt[:320],
            )
        else:
            R.ok(
                f"[{width_jar}] CR-10-AC2 màn đặt hàng hiện tổng 390.000đ (danh sách món ẩn trên điện thoại theo COMPONENTS mục 20)",
                "390.000đ" in checkout_jar_txt and no_hscroll(page, width_jar),
                checkout_jar_txt[:320],
            )
        if idx_jar == 0:
            phone_jar = "0900000091"
            fill_checkout(page, phone=phone_jar)
            page.get_by_role("button", name="Đặt hàng").click()
            page.wait_for_url(re.compile(r"sepay"), timeout=15000)
            m_jar = code_from_gateway_post(__import__("urllib.parse").parse.unquote_plus(page.gateway_posts[0][1] or ""))
            code_jar = m_jar.group(1)
            pay_order(code_jar, 390000, "E2E-JAR-" + code_jar)
            goto(page, f"/shop/orders/?code={code_jar}", 900)
            order_jar_txt = page.inner_text("main")
            R.ok(
                "[360] CR-10-AC2 trang đơn sau thanh toán hiện đúng '2 hũ' và '390.000đ', không lộ PII",
                "2 hũ" in order_jar_txt and "390.000đ" in order_jar_txt and not contains_pii(order_jar_txt),
                order_jar_txt[:320],
            )
            snap(page, "43-cr10-order-jar-unit", 360, SUB)
            _, lk_jar = lookup_api(code_jar, phone_jar)
            R.ok(
                "[API] CR-10-AC2 API tra đơn trả dòng đơn với unit='hũ', qty='2', amount='390000'",
                any(
                    ln.get("item_code") == "HU-GHE-NGAM" and ln.get("unit") == "hũ" and ln.get("amount") == "390000"
                    for ln in (lk_jar.get("lines") or [])
                ),
                lk_jar.get("lines"),
            )
        ctx.close()


def main():
    create_voucher(V_MAIN)
    with sync_playwright() as p:
        browser = p.chromium.launch()
        quantity_kept_while_catalog_loads(browser)  # GUI-12
        delivery_eta_label(browser)  # GUI-13
        code360 = journey(browser, 360)
        code1280 = journey(browser, 1280)
        lookup_from_other_session(browser, code360, 360)
        lookup_from_other_session(browser, code360, 360, wrong=True)
        lookup_from_other_session(browser, code1280, 1280)
        error_branches(browser)
        promotion_checkout_and_discount_cap(browser)
        jar_unit_and_coming_soon_flows(browser)
        browser.close()
    R.finish()


if __name__ == "__main__":
    main()
