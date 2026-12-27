# E2E OS-1 (BR-BH-37: tạm ngưng nhận đơn Shop) và OS-2 (BR-BH-03 sửa: giữ đơn chuyển thiếu quá giờ) trên ERP console mock.
#   cd erp-console && NEXT_PUBLIC_USE_MOCK=1 npm run dev -- -p 3301 &
#   BASE=http://127.0.0.1:3301 SHOTS=/tmp/osin-pause-erp-shots python3 erp-console/e2e/shop_pause_underpaid_hold.py
import re

from playwright.sync_api import expect, sync_playwright

from orders_common import (
    SHOTS,
    clear_log,
    dialog,
    finish,
    fonts_ready,
    go,
    header_text,
    hscroll,
    idle,
    login,
    make_new_page,
    open_more,
    open_order,
    ok,
    posts,
    submit_btn,
    toast_text,
)

PII_PATTERN = re.compile(r"09\d{8}|08\d{8}|07\d{8}|Chị Hoa|Anh Minh|Cô Lan|Anh Khoa|Chị Thảo|Bác Tư|Chị Ngọc Ánh|Lê Lợi|Trần Phú")
MISSING_ICONS_SCRIPT = (
    "() => [...new Set([...document.querySelectorAll('.mi')]"
    ".filter(e => e.scrollWidth > e.clientWidth + 1).map(e => e.textContent))]"
)


def field_value(page, label_text):
    return page.locator("dt", has_text=re.compile(f"^{re.escape(label_text)}$")).locator("+ dd").first


with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    errors = []

    # ============ 1. OS-1: NV kho lúc đang mở không thấy dải hay nút tạm ngưng ============
    ctx, page = make_new_page(browser, errors, width=1280, height=860)
    login(page, "kho1")
    page.evaluate("() => window.__caveMock.resetShopOrdering()")
    go(page, "/overview/")
    fonts_ready(page)
    ok(
        "OS-1-AC5: NV kho khi Shop đang mở không thấy nút hay dải tạm ngưng",
        page.get_by_test_id("shop-ordering-banner").count() == 0
        and page.get_by_role("button", name="Tạm ngưng nhận đơn").count() == 0,
    )
    direct_pause = page.evaluate(
        "() => window.__caveMock.shopOrderingCall('kho1', 'POST', 'pause/', {reason_code: 'PAYMENT_ISSUE'})"
    )
    ok("OS-1-AC5: NV kho gọi thẳng POST pause/ nhận 403", direct_pause["status"] == 403, str(direct_pause))
    ctx.close()

    # ============ 2. OS-1: Chủ tạm ngưng nhận đơn ở Tổng quan (1280 px & 360 px) ============
    ctx, page = make_new_page(browser, errors, width=1280, height=860)
    login(page, "loc")
    page.evaluate("() => { window.__caveMock.resetShopOrdering(); window.__caveMock.resetOrders(); }")
    go(page, "/overview/")
    fonts_ready(page)

    banner = page.get_by_test_id("shop-ordering-banner")
    expect(banner).to_be_visible()
    ok(
        "OS-1: Chủ thấy dòng 'Shop đang nhận đơn' + nút 'Tạm ngưng nhận đơn'",
        "Shop đang nhận đơn" in banner.inner_text()
        and banner.get_by_role("button", name="Tạm ngưng nhận đơn").count() == 1,
    )
    page.screenshot(path=f"{SHOTS}/overview-open-owner-1280.png", full_page=True)

    banner.get_by_role("button", name="Tạm ngưng nhận đơn").click()
    pause_dlg = dialog(page, "Tạm ngưng nhận đơn Shop?")
    ok(
        "OS-1-AC6: Hộp thoại tạm ngưng chỉ có radio lý do cố định, không có ô chữ tự do và khoá nút khi chưa chọn",
        pause_dlg.locator("input[type=text], textarea").count() == 0
        and pause_dlg.get_by_role("radio").count() == 5
        and submit_btn(pause_dlg).is_disabled(),
    )
    pause_dlg.get_by_role("radio", name="Thanh toán đang trục trặc").check()
    ok("OS-1: Chọn lý do thì bật nút Tạm ngưng", submit_btn(pause_dlg).is_enabled())
    page.screenshot(path=f"{SHOTS}/pause-dialog-1280.png")

    clear_log(page)
    submit_btn(pause_dlg).click()
    expect(page.locator("[data-testid='shop-ordering-banner'][data-paused='true']")).to_be_visible()
    idle(page)
    ok(
        "OS-1: Bấm Tạm ngưng gửi đúng 1 POST /api/sales/shop-ordering/pause/",
        posts(page) == ["POST /api/sales/shop-ordering/pause/"],
        str(posts(page)),
    )

    # Đặt mốc UTC cố định 2026-12-27T03:15:00Z để kiểm định dạng giờ Việt Nam 10:15 27/12
    page.evaluate(
        "() => window.__caveMock.setShopOrdering({paused_at: '2026-12-27T03:15:00Z'})"
    )
    page.reload()
    page.wait_for_load_state("networkidle")
    idle(page)
    paused_banner = page.locator("[data-testid='shop-ordering-banner'][data-paused='true']")
    expect(paused_banner).to_be_visible()
    paused_text = paused_banner.inner_text()
    ok(
        "OS-1-AC7: Dải báo hiện đúng giờ Việt Nam (10:15 27/12), lý do và người bấm, có role=status",
        "Shop đang tạm ngưng nhận đơn từ 10:15 27/12, lý do: Thanh toán đang trục trặc" in paused_text
        and "người bấm: Lộc" in paused_text
        and paused_banner.get_attribute("role") == "status"
        and paused_banner.get_by_role("button", name="Mở lại nhận đơn").count() == 1,
        paused_text,
    )
    ok("OS-1: Không có icon rỗng", page.evaluate(MISSING_ICONS_SCRIPT) == [])
    page.screenshot(path=f"{SHOTS}/overview-paused-owner-1280.png", full_page=True)

    # Kiểm trạng thái đang tạm ngưng với NV kho (cùng sessionStorage trên tab mới hay đặt qua helper)
    ctx_staff, page_staff = make_new_page(browser, errors, width=1280, height=860)
    login(page_staff, "kho1")
    page_staff.evaluate(
        "() => window.__caveMock.setShopOrdering({"
        "is_paused: true, paused_at: '2026-12-27T03:15:00Z', reason_code: 'PAYMENT_ISSUE', "
        "paused_by: {id: 1, display_name: 'Lộc'}})"
    )
    go(page_staff, "/overview/")
    fonts_ready(page_staff)
    staff_banner = page_staff.locator("[data-testid='shop-ordering-banner'][data-paused='true']")
    expect(staff_banner).to_be_visible()
    staff_text = staff_banner.inner_text()
    ok(
        "OS-1-AC5/AC7: NV kho thấy dải tạm ngưng đúng giờ VN + lý do, KHÔNG thấy nút Mở lại và không lộ người bấm",
        "Shop đang tạm ngưng nhận đơn từ 10:15 27/12, lý do: Thanh toán đang trục trặc." in staff_text
        and "người bấm" not in staff_text
        and staff_banner.get_by_role("button").count() == 0,
        staff_text,
    )
    page_staff.screenshot(path=f"{SHOTS}/overview-paused-staff-1280.png", full_page=True)
    ctx_staff.close()

    # Chủ mở lại nhận đơn
    paused_banner.get_by_role("button", name="Mở lại nhận đơn").click()
    resume_dlg = dialog(page, "Mở lại nhận đơn?")
    expect(resume_dlg.get_by_text("Khách đặt được ngay.")).to_be_visible()
    resume_dlg.get_by_role("button", name="Mở lại").click()
    expect(page.locator("[data-testid='shop-ordering-banner'][data-paused='false']")).to_be_visible()
    idle(page)
    ok("OS-1-AC4: Chủ mở lại nhận đơn thành công", "Đã mở lại nhận đơn Shop" in toast_text(page), toast_text(page))

    # ============ 3. OS-2: Đơn thiếu tiền quá giờ ở Cần chú ý, Hàng chờ, Danh sách & Chi tiết đơn ============
    aged = page.evaluate("() => window.__caveMock.ageUnderpaidOrder(106, 135)")
    held_code = aged["code"]
    page.reload()
    page.wait_for_load_state("networkidle")
    idle(page)

    attn_block = page.locator("[data-attention='underpaid_held']")
    expect(attn_block).to_be_visible()
    attn_text = attn_block.inner_text()
    ok(
        "OS-2-AC3: Cần chú ý hiện dòng đếm + dòng đơn thiếu tiền kèm số thiếu và thời gian quá giờ",
        "1 đơn chuyển thiếu đang chờ xử lý" in attn_text
        and held_code in attn_text
        and "thiếu 100.000 đ" in attn_text
        and "quá giờ 2 giờ" in attn_text,
        attn_text,
    )
    ok(
        "OS-2-AC6: Dòng Cần chú ý tuyệt đối không có tên, số điện thoại hay địa chỉ khách",
        PII_PATTERN.search(attn_text) is None,
        attn_text,
    )
    page.screenshot(path=f"{SHOTS}/overview-underpaid-held-1280.png", full_page=True)

    # Mốc quá 24 giờ (urgent = true từ máy chủ) → đổi sang câu khẩn
    page.evaluate("() => window.__caveMock.ageUnderpaidOrder(106, 1500)")
    page.reload()
    page.wait_for_load_state("networkidle")
    idle(page)
    urgent_text = page.locator("[data-attention='underpaid_held']").inner_text()
    ok(
        "OS-2 (Q1 mặc định): Đơn quá 24 giờ hiện 'quá 24 giờ, cần xử lý ngay'",
        "quá 24 giờ, cần xử lý ngay" in urgent_text and PII_PATTERN.search(urgent_text) is None,
        urgent_text,
    )
    page.screenshot(path=f"{SHOTS}/overview-underpaid-urgent-1280.png", full_page=True)

    # Hàng chờ thanh toán: có chip "Đơn quá giờ, đang giữ" và "Thiếu 100.000 đ"
    go(page, "/orders/payments/?state=open")
    queue_row = page.locator("tbody tr", has_text=held_code)
    expect(queue_row).to_be_visible()
    q_text = queue_row.inner_text()
    ok(
        "OS-2-AC3: Hàng chờ thanh toán hiện chip 'Đơn quá giờ, đang giữ' và 'Thiếu 100.000 đ'",
        "Đơn quá giờ, đang giữ" in q_text and "Thiếu 100.000 đ" in q_text,
        q_text,
    )
    page.screenshot(path=f"{SHOTS}/payment-queue-held-1280.png", full_page=True)

    # Danh sách đơn: đơn thiếu tiền quá giờ KHÔNG bị đổi chip sang "Hết giờ giữ chỗ"
    go(page, "/orders/")
    list_row = page.locator("tbody tr", has_text=held_code)
    expect(list_row).to_be_visible()
    l_text = list_row.inner_text()
    ok(
        "OS-2: Danh sách đơn giữ nguyên chip 'Giữ chỗ' (không đổi sang 'Hết giờ giữ chỗ')",
        "Giữ chỗ" in l_text and "Hết giờ giữ chỗ" not in l_text,
        l_text,
    )

    # Chi tiết đơn: chip vẫn "Giữ chỗ", ô Còn giữ chỗ ghi "Quá giờ, đang chờ xử lý tiền thiếu"
    open_order(page, 106)
    ok(
        "OS-2: Chi tiết đơn giữ chip 'Giữ chỗ', không đổi sang 'Hết giờ giữ chỗ'",
        "Giữ chỗ" in header_text(page) and "Hết giờ giữ chỗ" not in header_text(page),
        header_text(page),
    )
    hold_dd = field_value(page, "Còn giữ chỗ").inner_text().strip()
    ok(
        "OS-2: Ô 'Còn giữ chỗ' hiện 'Quá giờ, đang chờ xử lý tiền thiếu'",
        hold_dd == "Quá giờ, đang chờ xử lý tiền thiếu",
        hold_dd,
    )

    # 409 PAYMENT_DUPLICATE_WARNING khi khoản tiền đang nghi trùng → báo đối chiếu sao kê, đơn vẫn Giữ chỗ
    pay_id = page.evaluate("() => window.__caveMock.orderJson('loc', 106).payments[0].id")
    page.evaluate("(pid) => window.__caveMock.flagDuplicate(pid)", pay_id)
    more = open_more(page)
    more.get_by_role("menuitem", name="Huỷ và hoàn phần đã trả").click()
    cancel_dlg = dialog(page, "Huỷ và hoàn phần đã trả")
    ok(
        "OS-2: Hộp thoại nêu rõ nhả hàng giữ và lập phiếu hoàn tiền đúng số tiền đã trả",
        "Hàng giữ cho đơn sẽ được nhả. Hệ thống lập phiếu hoàn tiền" in cancel_dlg.inner_text()
        and "chờ anh/chị chuyển trả." in cancel_dlg.inner_text(),
        cancel_dlg.inner_text(),
    )
    cancel_dlg.get_by_label("Lý do huỷ").select_option(label="Khách không chuyển bù")
    submit_btn(cancel_dlg).click()
    expect(cancel_dlg.get_by_text("đối chiếu sao kê ở Hàng chờ thanh toán")).to_be_visible()
    idle(page)
    ok(
        "OS-2: 409 nghi trùng hiện câu đối chiếu sao kê ở Hàng chờ, đơn vẫn BOOKED",
        page.evaluate("() => window.__caveMock.orderJson('loc', 106).status") == "BOOKED",
    )
    page.screenshot(path=f"{SHOTS}/cancel-underpaid-409-1280.png")

    # Đặt lại kho đơn mock (bỏ cờ nghi trùng) rồi bấm huỷ → đơn CANCELLED và sinh phiếu hoàn PENDING
    cancel_dlg.get_by_role("button", name="Quay lại").click()
    page.evaluate("() => { window.__caveMock.resetOrders(); window.__caveMock.ageUnderpaidOrder(106, 135); }")
    open_order(page, 106)
    open_more(page).get_by_role("menuitem", name="Huỷ và hoàn phần đã trả").click()
    cancel_dlg = dialog(page, "Huỷ và hoàn phần đã trả")
    cancel_dlg.get_by_label("Lý do huỷ").select_option(label="Khách không chuyển bù")
    cancel_dlg.get_by_label("Ghi chú").fill("Khách hẹn đặt lại đơn mới")
    clear_log(page)
    submit_btn(cancel_dlg).dblclick()
    expect(page.locator(".toast-item.success")).to_be_visible()
    idle(page)
    ok(
        "OS-2-AC5: Bấm đúp chỉ gửi 1 POST cancel-underpaid, đơn sang Đã huỷ và có phiếu hoàn Chờ hoàn tiền",
        posts(page) == ["POST /api/sales/orders/106/cancel-underpaid/"]
        and "Đã huỷ" in header_text(page)
        and "Chờ hoàn tiền" in page.locator("main").inner_text(),
        f"{posts(page)} | {header_text(page)}",
    )
    page.screenshot(path=f"{SHOTS}/order-cancelled-underpaid-1280.png", full_page=True)
    ctx.close()

    # ============ 4. Tổng quan 360 px (mobile-first, không cuộn ngang, vùng bấm >= 44px) ============
    ctx, page = make_new_page(browser, errors, width=360, height=800, mobile=True)
    login(page, "loc")
    page.evaluate(
        "() => {"
        "  window.__caveMock.resetOrders();"
        "  window.__caveMock.ageUnderpaidOrder(106, 135);"
        "  window.__caveMock.setShopOrdering({"
        "    is_paused: true, paused_at: '2026-12-27T03:15:00Z', reason_code: 'PAYMENT_ISSUE',"
        "    paused_by: {id: 1, display_name: 'Lộc'}"
        "  });"
        "}"
    )
    go(page, "/overview/")
    fonts_ready(page)
    resume_btn = page.get_by_role("button", name="Mở lại nhận đơn")
    expect(resume_btn).to_be_visible()
    btn_box = resume_btn.bounding_box()
    ok(
        "360 px: Tổng quan có dải tạm ngưng + Cần chú ý không cuộn ngang, nút >= 44px",
        hscroll(page) <= 361 and btn_box is not None and btn_box["height"] >= 44,
        f"hscroll={hscroll(page)} box={btn_box}",
    )
    page.screenshot(path=f"{SHOTS}/overview-paused-held-360.png", full_page=True)
    ctx.close()

    browser.close()
    finish(errors)
