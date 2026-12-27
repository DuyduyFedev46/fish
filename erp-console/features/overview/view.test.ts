// ED-08, OS-1 (BR-BH-37), OS-2 (BR-BH-03 sửa): phần thuần và mock của màn Tổng quan.
import { describe, expect, it } from "vitest";
import { mockAttention, mockShopOrdering } from "./mock";
import {
  DEFAULT_SHOP_PAUSE_REASONS,
  aiZoneOf,
  attentionRows,
  expiryLine,
  nearExpiryLabel,
  orderLine,
  revenueLabel,
  shopOrderingBannerText,
  summarizeProposals,
  underpaidHeldRows,
  underpaidOverdueText,
  zonesText,
} from "./view";

describe("nhãn thẻ", () => {
  it("Doanh thu theo ngày Việt Nam của mốc dữ liệu", () => {
    expect(revenueLabel("2026-10-01T02:42:00Z")).toBe("Doanh thu 01/10/2026");
    // 17:30 UTC ngày 30/09 đã là 00:30 ngày 01/10 ở Việt Nam
    expect(revenueLabel("2026-09-30T17:30:00Z")).toBe("Doanh thu 01/10/2026");
  });
  it("thiếu hoặc sai mốc → hôm nay", () => {
    expect(revenueLabel(null)).toBe("Doanh thu hôm nay");
    expect(revenueLabel("không phải ngày")).toBe("Doanh thu hôm nay");
  });
  it("Lô cận hạn ghi số ngày khi BE trả", () => {
    expect(nearExpiryLabel(14)).toBe("Lô cận hạn (14 ngày tới)");
    expect(nearExpiryLabel(null)).toBe("Lô cận hạn");
  });
});

describe("shopOrderingBannerText (OS-1-AC7, 02b §6.2)", () => {
  it("đổi giờ UTC sang giờ Việt Nam (Asia/Ho_Chi_Minh) và hiện người bấm khi có quyền", () => {
    expect(
      shopOrderingBannerText({
        paused_at: "2026-12-27T03:15:00Z",
        reason_code: "PAYMENT_ISSUE",
        reason_label: "Thanh toán đang trục trặc",
        paused_by: { id: 1, display_name: "Chủ vựa" },
        reasons: [...DEFAULT_SHOP_PAUSE_REASONS],
      }),
    ).toBe("Shop đang tạm ngưng nhận đơn từ 10:15 27/12, lý do: Thanh toán đang trục trặc · người bấm: Chủ vựa.");
  });

  it("ẩn phần người bấm khi paused_by = null (nhân viên kho) và đổi đúng mốc qua nửa đêm UTC", () => {
    expect(
      shopOrderingBannerText({
        paused_at: "2026-12-26T17:30:00Z",
        reason_code: "STOCK_UPDATE",
        reason_label: "",
        paused_by: null,
        reasons: [],
      }),
    ).toBe("Shop đang tạm ngưng nhận đơn từ 00:30 27/12, lý do: Đang cập nhật hàng.");
  });
});

describe("attentionRows & underpaidHeldRows (OS-2-AC3, 02b §4.5, §6.3, §9 Q1)", () => {
  it("chỉ lấy khoá có số > 0, đúng thứ tự và đường dẫn", () => {
    const rows = attentionRows({ expired_batches_open: 2, confirmation_queue_waiting: 0, refund_calls_open: 4, labels_to_void: 1 });
    expect(rows.map((r) => r.key)).toEqual(["expired_batches_open", "refund_calls_open", "labels_to_void"]);
    expect(rows[0]).toMatchObject({ text: "2 lô quá hạn còn tồn", href: "/inventory/?status=EXPIRED", crit: true });
    expect(rows[1].crit).toBe(false);
  });

  it("thêm dòng underpaid_held crit=true trỏ Hàng chờ thanh toán khi count > 0", () => {
    const rows = attentionRows({
      underpaid_held: {
        count: 2,
        alert_hours: 24,
        items: [
          {
            order_id: 12,
            order_code: "SO261227-ABC123",
            total_amount: "450000",
            paid_total: "300000",
            missing: "150000",
            hold_expired_at: "2026-12-27T01:25:00Z",
            urgent: false,
          },
        ],
      },
    });
    expect(rows).toEqual([
      {
        key: "underpaid_held",
        count: 2,
        label: "đơn chuyển thiếu đang chờ xử lý",
        text: "2 đơn chuyển thiếu đang chờ xử lý",
        href: "/orders/payments/?state=open",
        crit: true,
      },
    ]);
  });

  it("không có khoá nào hoặc count = 0 → rỗng", () => {
    expect(attentionRows({})).toEqual([]);
    expect(attentionRows({ underpaid_held: { count: 0, alert_hours: 24, items: [] } })).toEqual([]);
  });

  it("định dạng danh sách tối đa 10 đơn thiếu tiền quá giờ và dùng thẳng cờ urgent của máy chủ (không tự tính ngưỡng)", () => {
    const asOf = "2026-12-27T03:40:00Z";
    expect(underpaidOverdueText("2026-12-27T01:25:00Z", asOf, false, 24)).toEqual({
      text: "quá giờ 2 giờ 15 phút",
      urgent: false,
    });
    expect(underpaidOverdueText("2026-12-27T03:25:00Z", asOf, false, 24)).toEqual({
      text: "quá giờ 15 phút",
      urgent: false,
    });
    expect(underpaidOverdueText("2026-12-27T01:40:00Z", asOf, false, 24)).toEqual({
      text: "quá giờ 2 giờ",
      urgent: false,
    });
    // Cờ urgent=false thì dù chênh lệch 30 giờ FE cũng KHÔNG tự nhảy sang câu khẩn (tuân thủ chốt: không tự tính ngưỡng).
    expect(underpaidOverdueText("2026-12-25T21:40:00Z", asOf, false, 24)).toEqual({
      text: "quá giờ 30 giờ",
      urgent: false,
    });
    // Cờ urgent=true từ BE → đổi sang câu nhắc khẩn theo alert_hours.
    expect(underpaidOverdueText("2026-12-27T03:35:00Z", asOf, true, 24)).toEqual({
      text: "quá 24 giờ, cần xử lý ngay",
      urgent: true,
    });

    const twelveItems = Array.from({ length: 12 }, (_, idx) => ({
      order_id: 100 + idx,
      order_code: `SO261227-AA00${String(idx).padStart(2, "0")}`,
      total_amount: "450000",
      paid_total: "300000",
      missing: "150000",
      hold_expired_at: "2026-12-27T01:25:00Z",
      urgent: idx === 1,
    }));
    const list = underpaidHeldRows(
      { underpaid_held: { count: 12, alert_hours: 24, items: twelveItems } },
      asOf,
    );
    expect(list).toHaveLength(10);
    expect(list[0]).toEqual({
      orderId: 100,
      orderCode: "SO261227-AA0000",
      missingText: "thiếu 150.000 đ",
      overdueText: "quá giờ 2 giờ 15 phút",
      urgent: false,
      text: "SO261227-AA0000 · thiếu 150.000 đ · quá giờ 2 giờ 15 phút",
      href: "/orders/detail/?id=100",
    });
    expect(list[1]).toMatchObject({
      urgent: true,
      overdueText: "quá 24 giờ, cần xử lý ngay",
      text: "SO261227-AA0001 · thiếu 150.000 đ · quá 24 giờ, cần xử lý ngay",
    });
  });
});

describe("expiryLine", () => {
  it("số ngày còn lại", () => {
    expect(expiryLine(4)).toBe("Còn 4 ngày tới hạn");
    expect(expiryLine(0)).toBe("Hết hạn hôm nay");
  });
});

describe("đề xuất AI theo khu", () => {
  it("map loại chứng từ về khu", () => {
    expect(aiZoneOf("purchasing.purchasereceipt")).toBe("purchasing");
    expect(aiZoneOf("sales.paymenttransaction")).toBe("orders");
    expect(aiZoneOf("inventory.batch")).toBe("inventory");
    expect(aiZoneOf("catalog.item")).toBeNull();
  });
  it("gom số theo khu, tổng gồm cả loại ngoài khu", () => {
    const s = summarizeProposals({ "purchasing.purchasereceipt": 1, "sales.salesorder": 1, "inventory.batch": 1, "catalog.item": 2 });
    expect(s.total).toBe(5);
    expect(zonesText(s)).toBe("Mua hàng 1 · Đơn & tiền 1 · Kho & lô 1");
  });
  it("rỗng hoặc số xấu → tổng 0, không khu", () => {
    expect(summarizeProposals({})).toEqual({ total: 0, zones: [] });
    expect(summarizeProposals({ "inventory.batch": -1, "sales.refund": Number.NaN }).total).toBe(0);
  });
});

describe("orderLine", () => {
  const now = Date.parse("2026-10-01T03:00:00Z");
  it("đơn Giữ chỗ còn hạn: có mốc đếm ngược, không có lý do", () => {
    expect(orderLine("BOOKED", "2026-10-01T03:10:00Z", now)).toEqual({ status: "BOOKED", reason: null, holdUntil: "2026-10-01T03:10:00Z" });
  });
  it("đơn Giữ chỗ quá mốc → Đã huỷ ngay + lý do, hết đếm ngược", () => {
    expect(orderLine("BOOKED", "2026-10-01T02:50:00Z", now)).toEqual({ status: "AUTO_CANCELLED", reason: "Hết giờ giữ chỗ", holdUntil: null });
  });
  it("OS-2: đơn Giữ chỗ quá mốc nhưng heldForPayment = true → giữ nguyên BOOKED, không đổi thành AUTO_CANCELLED", () => {
    expect(orderLine("BOOKED", "2026-10-01T02:50:00Z", now, { label: "Chuyển thiếu tiền" }, true)).toEqual({
      status: "BOOKED",
      reason: "Chuyển thiếu tiền",
      holdUntil: "2026-10-01T02:50:00Z",
    });
  });
  it("Lô 17a: lý do của BE (đơn huỷ có mã, chuyển thiếu tiền, giao thất bại) được hiện đúng nhãn", () => {
    expect(orderLine("CANCELLED", null, now, { label: "Khách đổi ý" }).reason).toBe("Khách đổi ý");
    expect(orderLine("PAID", null, now, { label: "Chuyển thiếu tiền" }).reason).toBe("Chuyển thiếu tiền");
    expect(orderLine("PROCESSING", null, now, null).reason).toBeNull();
  });
  it("đơn đã huỷ sẵn từ BE cũng có lý do; đơn khác không có", () => {
    expect(orderLine("AUTO_CANCELLED", null, now).reason).toBe("Hết giờ giữ chỗ");
    expect(orderLine("PAID", null, now)).toEqual({ status: "PAID", reason: null, holdUntil: null });
  });
});

describe("mockShopOrdering & mockAttention (OS-1-AC5/AC6, OS-2-AC6)", () => {
  const tokenFor = (username: string) => `mock-token-${username}-${Date.now() + 60_000}`;

  it("phân quyền tạm ngưng/mở lại theo vai, bấm đúp trả changed=false và ẩn paused_by với vai không quyền", () => {
    // Chưa đăng nhập → 401
    expect(mockShopOrdering({ method: "GET", path: "/api/sales/shop-ordering/", token: null }).status).toBe(401);

    // Đưa về trạng thái đang mở trước khi kiểm
    mockShopOrdering({ method: "POST", path: "/api/sales/shop-ordering/resume/", body: {}, token: tokenFor("loc") });

    // 3 vai nhân viên gọi POST pause → 403, trạng thái không đổi
    for (const staff of ["kho1", "giao1", "cs1"]) {
      const denied = mockShopOrdering({
        method: "POST",
        path: "/api/sales/shop-ordering/pause/",
        body: { reason_code: "PAYMENT_ISSUE" },
        token: tokenFor(staff),
      });
      expect(denied.status).toBe(403);
    }

    // reason_code ngoài danh sách → 400
    const badReason = mockShopOrdering({
      method: "POST",
      path: "/api/sales/shop-ordering/pause/",
      body: { reason_code: "FREE_TEXT_NOT_ALLOWED" },
      token: tokenFor("loc"),
    });
    expect(badReason.status).toBe(400);

    // Chủ tạm ngưng → 200 changed=true; Quản lý bấm tạm ngưng lần hai → 200 changed=false
    const paused = mockShopOrdering({
      method: "POST",
      path: "/api/sales/shop-ordering/pause/",
      body: { reason_code: "PAYMENT_ISSUE" },
      token: tokenFor("loc"),
    });
    expect(paused.status).toBe(200);
    expect(paused.body).toMatchObject({
      is_paused: true,
      reason_code: "PAYMENT_ISSUE",
      can_toggle: true,
      changed: true,
      paused_by: { display_name: "Lộc" },
    });

    const dupPause = mockShopOrdering({
      method: "POST",
      path: "/api/sales/shop-ordering/pause/",
      body: { reason_code: "SYSTEM_ISSUE" },
      token: tokenFor("ql1"),
    });
    expect(dupPause.status).toBe(200);
    expect(dupPause.body).toMatchObject({ is_paused: true, reason_code: "PAYMENT_ISSUE", changed: false });

    // NV kho đọc trạng thái: thấy đang tạm ngưng nhưng can_toggle=false và paused_by=null
    const staffGet = mockShopOrdering({ method: "GET", path: "/api/sales/shop-ordering/", token: tokenFor("kho1") });
    expect(staffGet.status).toBe(200);
    expect(staffGet.body).toMatchObject({ is_paused: true, can_toggle: false, paused_by: null });

    // NV kho gọi resume → 403; Quản lý gọi resume → 200 changed=true, xoá sạch lý do/mốc cũ
    expect(mockShopOrdering({ method: "POST", path: "/api/sales/shop-ordering/resume/", body: {}, token: tokenFor("kho1") }).status).toBe(403);
    const resumed = mockShopOrdering({ method: "POST", path: "/api/sales/shop-ordering/resume/", body: {}, token: tokenFor("ql1") });
    expect(resumed.status).toBe(200);
    expect(resumed.body).toMatchObject({ is_paused: false, paused_at: null, reason_code: "", paused_by: null, changed: true });
  });

  it("mockAttention: chỉ Chủ có underpaid_held (kèm alert_hours=24), không lộ dữ liệu khách hay giá vốn", () => {
    const ownerRes = mockAttention({ method: "GET", path: "/api/dashboard/attention/", token: tokenFor("loc") });
    expect(ownerRes.status).toBe(200);
    const ownerBody = ownerRes.body as Record<string, unknown>;
    expect(ownerBody.underpaid_held).toMatchObject({ alert_hours: 24 });
    const rawJson = JSON.stringify(ownerBody);
    for (const forbiddenKey of ["customer", "phone", "delivery_address", "unit_cost", "landed_unit_cost"]) {
      expect(rawJson).not.toContain(forbiddenKey);
    }

    for (const other of ["ql1", "kho1"]) {
      const otherRes = mockAttention({ method: "GET", path: "/api/dashboard/attention/", token: tokenFor(other) });
      expect(otherRes.status).toBe(200);
      expect("underpaid_held" in (otherRes.body as Record<string, unknown>)).toBe(false);
    }
  });
});
