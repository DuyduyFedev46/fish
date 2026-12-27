import { afterEach, describe, expect, it, vi } from "vitest";
import * as ordersApi from "./api";
import { mockOrderDetailApi, mockOrdersApi, mockUnderpaidHeldAttention } from "./mock";
import {
  BLOCKED_CANCEL_BOOKED,
  BLOCKED_CANCEL_DELIVERING,
  UNDERPAID_CANCEL_REASONS,
  confirmPaymentToast,
  customerLinkHref,
  effectiveOrderStatus,
  enrichMockOrderDetail,
  hasOrderPromotionLines,
  holdInfo,
  orderActionPlan,
  ORDER_STEPS,
  orderLinePricing,
  orderPath,
  orderRowBatchText,
  orderRowQuantityText,
  orderStepKey,
  refundSummaryLine,
  orderTimeline,
  timelineDocHref,
  paymentActionPlan,
  paymentTimeline,
  refundActionPlan,
  refundPath,
  refundTimeline,
  underpaidOrderPaidTotal,
  type OrderDetailView,
} from "./orderDetailModel";

const plan = (status: string, actions: string[], extra: { deliveryStatus?: string | null; canCancel?: boolean; canViewAudit?: boolean } = {}) =>
  orderActionPlan({ status, actions, deliveryStatus: extra.deliveryStatus ?? null, canCancel: extra.canCancel ?? true, canViewAudit: extra.canViewAudit ?? true });

describe("orderActionPlan: Tự huỷ và Nhờ người xử lý (Lô bổ sung A #15, #19)", () => {
  it("AUTO_CANCELLED: ẩn mọi thao tác ghi dù actions còn mục, chỉ còn sao chép mã và nhật ký", () => {
    const p = orderActionPlan({ status: "AUTO_CANCELLED", actions: ["confirm_payment", "cancel", "create_refund"], deliveryStatus: null, canCancel: true, canViewAudit: true, canEscalate: true });
    expect(p.primary).toBeNull();
    expect(p.menu.map((m) => m.key)).toEqual(["copy_code", "audit"]);
  });
  it("canEscalate thêm mục Nhờ người xử lý trước Sao chép mã đơn; không có thì không hiện", () => {
    const base = { status: "PAID", actions: [], deliveryStatus: null, canCancel: false, canViewAudit: false };
    expect(orderActionPlan({ ...base, canEscalate: true }).menu.map((m) => m.key)).toEqual(["escalate", "copy_code"]);
    expect(orderActionPlan(base).menu.map((m) => m.key)).toEqual(["copy_code"]);
  });
});

describe("orderActionPlan (ED-09-AC3/AC4)", () => {
  it("BOOKED: nút chính Xác nhận đã nhận tiền; Huỷ đơn mờ kèm lý do", () => {
    const p = plan("BOOKED", ["confirm_payment"]);
    expect(p.primary?.label).toBe("Xác nhận đã nhận tiền");
    const cancel = p.menu.find((m) => m.key === "cancel");
    expect(cancel?.blockedReason).toBe(BLOCKED_CANCEL_BOOKED);
  });
  it("Quản lý (không confirm_payment, không quyền huỷ): không có nút chính, không có mục Huỷ đơn", () => {
    const p = plan("BOOKED", [], { canCancel: false });
    expect(p.primary).toBeNull();
    expect(p.menu.some((m) => m.key === "cancel")).toBe(false);
  });
  it("PAID và PROCESSING Soạn hàng: Huỷ đơn là nút chính màu đỏ", () => {
    for (const [st, d] of [["PAID", null], ["PROCESSING", "PREPARING"]] as const) {
      const p = plan(st, ["cancel"], { deliveryStatus: d });
      expect(p.primary).toMatchObject({ key: "cancel", label: "Huỷ đơn", danger: true });
    }
  });
  it("PROCESSING Đang giao: không nút chính, Huỷ đơn mờ kèm lý do báo giao thất bại trước", () => {
    const p = plan("PROCESSING", [], { deliveryStatus: "DELIVERING" });
    expect(p.primary).toBeNull();
    expect(p.menu.find((m) => m.key === "cancel")?.blockedReason).toBe(BLOCKED_CANCEL_DELIVERING);
  });
  it("COMPLETED: nút chính Lập phiếu hoàn tiền (S7-AC4), mục … không có Huỷ đơn", () => {
    expect(plan("COMPLETED", ["create_refund"]).primary?.label).toBe("Lập phiếu hoàn tiền");
    expect(plan("COMPLETED", ["create_refund"]).menu.map((m) => m.key)).not.toContain("cancel");
  });
  it("AUTO_CANCELLED: không còn Xác nhận đã nhận tiền (#15), không có mục Huỷ đơn mờ", () => {
    const p = plan("AUTO_CANCELLED", ["confirm_payment"]);
    expect(p.primary).toBeNull();
    expect(p.menu.some((m) => m.key === "cancel")).toBe(false);
  });
  it("luôn có Sao chép mã đơn; Xem nhật ký chỉ khi có quyền", () => {
    expect(plan("PAID", ["cancel"]).menu.map((m) => m.key)).toEqual(expect.arrayContaining(["copy_code", "audit"]));
    expect(plan("PAID", ["cancel"], { canViewAudit: false }).menu.some((m) => m.key === "audit")).toBe(false);
    expect(plan("PAID", [], { canViewAudit: false }).menu.some((m) => m.key === "copy_code")).toBe(true);
  });
});

describe("orderPath", () => {
  it("đơn huỷ kết thúc bằng Đã huỷ sau bước đã qua", () => {
    expect(orderPath({ status: "AUTO_CANCELLED" })).toEqual({ current: "BOOKED", badEnd: { label: "Đã huỷ", after: "BOOKED" } });
    expect(orderPath({ status: "CANCELLED", deliveryStatus: "PREPARING" }).badEnd?.after).toBe("PREPARING");
  });
  it("đơn đang đi: bước theo trạng thái giao", () => {
    expect(orderPath({ status: "PROCESSING", deliveryStatus: "DELIVERING" }).current).toBe("DELIVERING");
    expect(orderPath({ status: "COMPLETED" })).toEqual({ current: "COMPLETED", badEnd: null });
  });
});

describe("thanh bước 5 bước (W37 S7)", () => {
  const ORDER_STATUSES = ["BOOKED", "PAID", "PROCESSING", "COMPLETED", "CANCELLED", "AUTO_CANCELLED"];
  const DELIVERY_STATUSES = [null, "CONFIRMING", "PREPARING", "READY", "DELIVERING", "FAILED", "COMPLETED", "CANCELLED"];

  it("có đúng 5 bước, Hoàn tất ở cuối", () => {
    expect(ORDER_STEPS.map((s) => s.key)).toEqual(["BOOKED", "CONFIRMING", "PREPARING", "DELIVERING", "COMPLETED"]);
  });
  it("mọi tổ hợp: bước Hoàn tất sáng khi và chỉ khi đơn COMPLETED (S7-AC3)", () => {
    for (const status of ORDER_STATUSES) {
      for (const deliveryStatus of DELIVERY_STATUSES) {
        const key = orderStepKey({ status, deliveryStatus });
        expect(ORDER_STEPS.some((s) => s.key === key)).toBe(true);
        expect(key === "COMPLETED").toBe(status === "COMPLETED");
      }
    }
  });
  it("phiếu giao xong nhưng đơn còn PROCESSING vẫn ở Đang giao", () => {
    expect(orderStepKey({ status: "PROCESSING", deliveryStatus: "COMPLETED" })).toBe("DELIVERING");
  });
  it("bảng bước theo phiếu của đơn PROCESSING", () => {
    const at = (d: string | null) => orderStepKey({ status: "PROCESSING", deliveryStatus: d });
    expect(at("CONFIRMING")).toBe("CONFIRMING");
    expect(at(null)).toBe("CONFIRMING");
    expect(at("PREPARING")).toBe("PREPARING");
    expect(at("READY")).toBe("PREPARING");
    expect(at("DELIVERING")).toBe("DELIVERING");
    expect(at("FAILED")).toBe("DELIVERING");
    expect(orderStepKey({ status: "PAID" })).toBe("CONFIRMING");
  });
});

describe("giữ chỗ (ED-09-AC5)", () => {
  const until = "2026-10-01T10:00:00Z";
  const end = Date.parse(until);
  it("đếm lùi mm:ss, và mốc tự huỷ là trường riêng", () => {
    const h = holdInfo("BOOKED", until, end - (2 * 60 + 5) * 1000);
    expect(h).toMatchObject({ over: false, left: "02:05", until });
  });
  it("hết giờ: over và chip đổi sang Đã huỷ mà không cần tải lại", () => {
    expect(holdInfo("BOOKED", until, end + 1)?.over).toBe(true);
    expect(effectiveOrderStatus("BOOKED", until, end + 1)).toBe("AUTO_CANCELLED");
    expect(effectiveOrderStatus("BOOKED", until, end - 1000)).toBe("BOOKED");
  });
  it("trạng thái khác BOOKED hoặc thiếu mốc: không có giữ chỗ", () => {
    expect(holdInfo("PAID", until, 0)).toBeNull();
    expect(holdInfo("BOOKED", null, 0)).toBeNull();
    expect(effectiveOrderStatus("PAID", until, end + 1)).toBe("PAID");
  });
  it("OS-2 (02b §6.3): heldForPayment = true thì quá giờ vẫn giữ chip BOOKED và hiện câu chờ xử lý tiền thiếu", () => {
    expect(effectiveOrderStatus("BOOKED", until, end + 60_000, true)).toBe("BOOKED");
    expect(holdInfo("BOOKED", until, end + 60_000, true)).toEqual({
      over: true,
      left: "Quá giờ, đang chờ xử lý tiền thiếu",
      until,
      heldForPayment: true,
    });
  });
});

describe("OS-2: cancel_underpaid trong orderActionPlan & mock API (02b §4.4, §6.3)", () => {
  const tokenFor = (username: string) => `mock-token-${username}-${Date.now() + 60_000}`;

  it("có cancel_underpaid thì mục menu là 'Huỷ và hoàn phần đã trả' (không còn BLOCKED_CANCEL_BOOKED)", () => {
    expect(UNDERPAID_CANCEL_REASONS.map((r) => r.value)).toEqual([
      "CUSTOMER_NO_TOP_UP",
      "CUSTOMER_CHANGED_MIND",
      "UNREACHABLE",
      "OTHER",
    ]);
    const ownerPlan = plan("BOOKED", ["confirm_payment", "cancel_underpaid"]);
    expect(ownerPlan.primary?.key).toBe("confirm_payment");
    expect(ownerPlan.menu.find((m) => m.key === "cancel_underpaid")).toEqual({
      key: "cancel_underpaid",
      label: "Huỷ và hoàn phần đã trả",
      danger: true,
    });
    expect(ownerPlan.menu.some((m) => m.key === "cancel")).toBe(false);

    const managerPlan = plan("BOOKED", ["cancel_underpaid"]);
    expect(managerPlan.primary).toBeNull();
    expect(managerPlan.menu.find((m) => m.key === "cancel_underpaid")?.label).toBe("Huỷ và hoàn phần đã trả");
  });

  it("underpaidOrderPaidTotal tính đúng tổng khoản MATCHED/UNDERPAID trừ phần đã/chờ hoàn", () => {
    expect(
      underpaidOrderPaidTotal({
        payments: [
          { id: 1, bank_txn_id: "FT1", amount: "200000", match_status: "UNDERPAID", received_at: null },
          { id: 2, bank_txn_id: "FT2", amount: "100000", match_status: "UNDERPAID", received_at: null },
          { id: 3, bank_txn_id: "FT3", amount: "90000", match_status: "ORPHAN", received_at: null },
        ],
        refund_summary: { refunded_amount: "0", pending_amount: "50000" },
      }),
    ).toBe("250000");
  });

  it("mock cancel-underpaid: 3 vai nhân viên 403, đơn không tiền 400, SĐT trong ghi chú 400 BR-GH-19, Chủ/Quản lý 200 idempotent theo request_id", () => {
    const reqId = "11111111-2222-4333-8444-555555555555";
    for (const staff of ["kho1", "giao1", "cs1"]) {
      const denied = mockOrdersApi({
        method: "POST",
        path: "/api/sales/orders/106/cancel-underpaid/",
        body: { reason_code: "CUSTOMER_NO_TOP_UP", cancel_note: "", request_id: reqId },
        token: tokenFor(staff),
      });
      expect(denied.status).toBe(403);
    }

    // Đơn 101 chưa có tiền về → 400 UNDERPAID_CANCEL_NOT_ALLOWED
    const noPay = mockOrdersApi({
      method: "POST",
      path: "/api/sales/orders/101/cancel-underpaid/",
      body: { reason_code: "CUSTOMER_NO_TOP_UP", cancel_note: "", request_id: reqId },
      token: tokenFor("loc"),
    });
    expect(noPay.status).toBe(400);
    expect((noPay.body as { code?: string }).code).toBe("UNDERPAID_CANCEL_NOT_ALLOWED");

    // Ghi chú chứa SĐT → 400 BR-GH-19
    const piiNote = mockOrdersApi({
      method: "POST",
      path: "/api/sales/orders/106/cancel-underpaid/",
      body: { reason_code: "OTHER", cancel_note: "Gọi 0901234567 không bắt máy", request_id: reqId },
      token: tokenFor("loc"),
    });
    expect(piiNote.status).toBe(400);
    expect((piiNote.body as { code?: string }).code).toBe("BR-GH-19");

    // Quản lý (có cancel_paid_order + create_refund) huỷ đơn 106 → CANCELLED + 1 phiếu hoàn PENDING; gửi lại cùng request_id → không sinh phiếu thứ 2
    const first = mockOrdersApi({
      method: "POST",
      path: "/api/sales/orders/106/cancel-underpaid/",
      body: { reason_code: "CUSTOMER_NO_TOP_UP", cancel_note: "Khách báo mai đặt lại", request_id: reqId },
      token: tokenFor("ql1"),
    });
    expect(first.status).toBe(200);
    const firstBody = first.body as { order: { status: string }; refunds: { id: number; status: string }[] };
    expect(firstBody.order.status).toBe("CANCELLED");
    expect(firstBody.refunds).toHaveLength(1);
    expect(firstBody.refunds[0].status).toBe("PENDING");

    const retry = mockOrdersApi({
      method: "POST",
      path: "/api/sales/orders/106/cancel-underpaid/",
      body: { reason_code: "CUSTOMER_NO_TOP_UP", cancel_note: "Khách báo mai đặt lại", request_id: reqId },
      token: tokenFor("ql1"),
    });
    expect(retry.status).toBe(200);
    expect((retry.body as typeof firstBody).refunds).toEqual(firstBody.refunds);
  });

  it("mockUnderpaidHeldAttention tính urgent khi quá 24 giờ và không chứa dữ liệu cá nhân hay giá vốn", () => {
    const futureMs = Date.now() + 26 * 3_600_000;
    const held = mockUnderpaidHeldAttention(futureMs);
    expect(held.alert_hours).toBe(24);
    const raw = JSON.stringify(held);
    expect(raw).not.toContain("phone");
    expect(raw).not.toContain("customer");
    expect(raw).not.toContain("unit_cost");
  });

  it("cancelUnderpaidOrder gọi đúng POST /api/sales/orders/{id}/cancel-underpaid/ khi tắt mock", async () => {
    const called: { url: string; method?: string; body?: string }[] = [];
    vi.stubGlobal(
      "fetch",
      vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
        called.push({ url: String(input), method: init?.method, body: String(init?.body ?? "") });
        return new Response(
          JSON.stringify({
            order: { id: 12, code: "SO261227-ABC123", status: "CANCELLED" },
            refunds: [{ id: 40, amount: "150000", status: "PENDING" }],
          }),
          { status: 200, headers: { "Content-Type": "application/json" } },
        );
      }),
    );
    const res = await ordersApi.cancelUnderpaidOrder(12, {
      reason_code: "CUSTOMER_NO_TOP_UP",
      cancel_note: "",
      request_id: "aaaaaaaa-bbbb-4ccc-8ddd-eeeeeeeeeeee",
    });
    expect(called).toHaveLength(1);
    expect(called[0].url).toContain("/api/sales/orders/12/cancel-underpaid/");
    expect(called[0].method).toBe("POST");
    expect(JSON.parse(called[0].body ?? "{}")).toEqual({
      reason_code: "CUSTOMER_NO_TOP_UP",
      cancel_note: "",
      request_id: "aaaaaaaa-bbbb-4ccc-8ddd-eeeeeeeeeeee",
    });
    expect(res.order.status).toBe("CANCELLED");
    expect(res.refunds[0].amount).toBe("150000");
    vi.unstubAllGlobals();
  });
});

describe("customerLinkHref (ED-09-AC8)", () => {
  it("chỉ khi có id khách và có quyền", () => {
    expect(customerLinkHref(7, true)).toBe("/customers/detail/?id=7");
    expect(customerLinkHref(7, false)).toBeNull();
    expect(customerLinkHref(undefined, true)).toBeNull();
  });
});

describe("khoản tiền và phiếu hoàn", () => {
  it("paymentActionPlan: thao tác đầu là nút chính, rỗng (Quản lý) thì không nút", () => {
    expect(paymentActionPlan(["attach_to_order", "refund"]).primary?.label).toBe("Gắn vào đơn");
    expect(paymentActionPlan(["confirm_order", "refund"]).menu.map((m) => m.label)).toEqual(["Lập phiếu hoàn tiền"]);
    expect(paymentActionPlan([])).toEqual({ primary: null, menu: [] });
  });
  it("refundActionPlan: Xác nhận / Chuyển lại chính, Báo chuyển thất bại trong …", () => {
    expect(refundActionPlan(["confirm", "mark_failed"])).toMatchObject({ primary: { label: "Xác nhận đã hoàn tiền" }, menu: [{ key: "mark_failed" }] });
    expect(refundActionPlan(["retry"]).primary?.label).toBe("Chuyển lại");
    expect(refundActionPlan([])).toEqual({ primary: null, menu: [] });
  });
  it("refundPath: Thất bại kết thúc đỏ", () => {
    expect(refundPath("FAILED").badEnd?.label).toBe("Hoàn thất bại");
    expect(refundPath("REFUNDED").current).toBe("REFUNDED");
  });
});

describe("dòng thời gian", () => {
  it("đơn: dùng timeline của BE, mới nhất trước", () => {
    const t = orderTimeline({
      timeline: [
        { at: "2026-10-01T01:00:00Z", kind: "order_placed", label: "A", actor_display: "Hệ thống" },
        { at: "2026-10-01T03:00:00Z", kind: "payment_received", label: "B" },
      ],
      created_at: undefined,
      invoice: null,
      payments: [],
    });
    expect(t.map((e) => e.label)).toEqual(["B", "A"]);
    expect(t[1].actor).toBe("Hệ thống");
  });
  it("#2: mốc refund_created có doc → liên kết sang phiếu hoàn, chỉ khi có quyền mở màn phiếu hoàn", () => {
    const base = {
      timeline: [
        { at: "2026-10-01T01:00:00Z", kind: "order_placed", label: "Khách đặt đơn" },
        { at: "2026-10-01T03:00:00Z", kind: "refund_created", label: "Tạo phiếu hoàn 100.000 đ", doc: { type: "refund", id: 7 } },
      ],
      created_at: undefined,
      invoice: null,
      payments: [],
    };
    const withPerm = orderTimeline(base, { canOpenRefund: true });
    expect(withPerm[0].href).toBe("/orders/refunds/detail/?id=7");
    expect(withPerm[1].href).toBeUndefined(); // mốc không có doc: chỉ là chữ
    expect(orderTimeline(base)[0].href).toBeUndefined(); // không quyền: không liên kết
  });
  it("#2: doc lạ hoặc id hỏng không tạo liên kết", () => {
    expect(timelineDocHref({ type: "refund", id: 0 }, { canOpenRefund: true })).toBeUndefined();
    expect(timelineDocHref({ type: "invoice", id: 3 }, { canOpenRefund: true })).toBeUndefined();
    expect(timelineDocHref(null, { canOpenRefund: true })).toBeUndefined();
  });
  it("đơn: BE cũ không có timeline thì ghép từ mốc giờ", () => {
    const t = orderTimeline({
      created_at: "2026-10-01T01:00:00Z",
      invoice: { id: 1, code: "HD", issued_at: "2026-10-01T02:00:00Z" },
      payments: [{ id: 1, bank_txn_id: "X", amount: "1", match_status: "MATCHED", received_at: "2026-10-01T01:30:00Z" }],
    });
    expect(t).toHaveLength(3);
    expect(t[0].at).toBe("2026-10-01T02:00:00Z");
  });
  it("khoản tiền và phiếu hoàn: chỉ lấy tên người xử lý khi là chuỗi", () => {
    expect(paymentTimeline({ received_at: "2026-10-01T01:00:00Z", resolved_at: "2026-10-01T02:00:00Z", resolved_by: 5 }).every((e) => !e.actor)).toBe(true);
    const r = refundTimeline({ created_at: "2026-10-01T01:00:00Z", confirmed_at: "2026-10-01T02:00:00Z", created_by: "loc", confirmed_by: null });
    expect(r.map((e) => e.label)).toEqual(["Xác nhận đã hoàn tiền", "Lập phiếu hoàn tiền"]);
    expect(r[1].actor).toBe("loc");
  });
});

describe("confirmPaymentToast", () => {
  it("PAID = thành công, không có địa chỉ trong câu", () => {
    const t = confirmPaymentToast({ result: "PAID", duplicate: false, order_status: "PAID" }, "SO261001-AB12CD");
    expect(t.kind).toBe("success");
    expect(t.message).toContain("SO261001-AB12CD");
  });
  it("thiếu / mồ côi / trùng = cảnh báo", () => {
    expect(confirmPaymentToast({ result: "UNDERPAID", duplicate: false, order_status: "BOOKED", paid_total: "100000", missing: "50000" }, "X").kind).toBe("warn");
    expect(confirmPaymentToast({ result: "ORPHAN", duplicate: false, order_status: "AUTO_CANCELLED" }, "X").kind).toBe("warn");
    expect(confirmPaymentToast({ result: "PAID", duplicate: true, order_status: "PAID" }, "X").kind).toBe("warn");
  });
  it("chuyển thừa ghi thêm số thừa", () => {
    expect(confirmPaymentToast({ result: "PAID", duplicate: false, order_status: "PAID", overpaid_amount: "10000" }, "X").message).toContain("10.000");
  });
});

describe("refundSummaryLine (W37 S7-AC5)", () => {
  it("đủ hai phần, bỏ phần bằng 0, bỏ cả dòng khi 0/0 hoặc thiếu khoá", () => {
    expect(refundSummaryLine({ refunded_amount: "200000", pending_amount: "100000" })).toBe("Đã hoàn tiền 200.000 đ · Chờ hoàn tiền 100.000 đ");
    expect(refundSummaryLine({ refunded_amount: "200000", pending_amount: "0" })).toBe("Đã hoàn tiền 200.000 đ");
    expect(refundSummaryLine({ refunded_amount: "0", pending_amount: "100000" })).toBe("Chờ hoàn tiền 100.000 đ");
    expect(refundSummaryLine({ refunded_amount: "0", pending_amount: "0" })).toBeNull();
    expect(refundSummaryLine(undefined)).toBeNull();
  });
});

describe("orderLinePricing & đơn vị dòng đơn (CR-8-AC9, CR-10-AC2, BR-DM-37, BR-DM-43)", () => {
  it("CR-8-AC9: dòng có list_unit_price > unit_price hiện giá khuyến mãi, giá niêm yết và 'Khuyến mãi −50.000 đ/kg'", () => {
    const view = orderLinePricing({ unit_price: "150000", list_unit_price: "200000" });
    expect(view).toEqual({
      unit: "kg",
      hasPromotion: true,
      unitPriceText: "150.000 đ",
      listUnitPriceText: "200.000 đ",
      promotionLabel: "Khuyến mãi −50.000 đ/kg",
    });
  });

  it("CR-8-AC9: đơn cũ (list_unit_price null hoặc thiếu) hiện như hiện nay, không có giá niêm yết hay nhãn khuyến mãi", () => {
    expect(orderLinePricing({ unit_price: "270000", list_unit_price: null })).toEqual({
      unit: "kg",
      hasPromotion: false,
      unitPriceText: "270.000 đ",
      listUnitPriceText: null,
      promotionLabel: null,
    });
    expect(orderLinePricing({ unit_price: "270000" })).toEqual({
      unit: "kg",
      hasPromotion: false,
      unitPriceText: "270.000 đ",
      listUnitPriceText: null,
      promotionLabel: null,
    });
    expect(hasOrderPromotionLines([{ unit_price: "270000", list_unit_price: null }])).toBe(false);
  });

  it("ngoài đường thuận: list_unit_price bằng hoặc thấp hơn unit_price, rỗng hoặc sai dạng -> không coi là khuyến mãi", () => {
    for (const bad of ["200000", "180000", "", "   ", "-50000", "abc"] as const) {
      const view = orderLinePricing({ unit_price: "200000", list_unit_price: bad });
      expect(view.hasPromotion).toBe(false);
      expect(view.listUnitPriceText).toBeNull();
      expect(view.promotionLabel).toBeNull();
    }
    expect(hasOrderPromotionLines([{ unit_price: "200000", list_unit_price: "200000" }])).toBe(false);
  });

  it("đơn trộn 1 món khuyến mãi và 1 món giá niêm yết: bật cột khuyến mãi, chỉ dòng giảm mới có nhãn", () => {
    const lines = [
      { unit_price: "150000", list_unit_price: "200000", unit: "kg" },
      { unit_price: "260000", list_unit_price: "260000", unit: "kg" },
    ];
    expect(hasOrderPromotionLines(lines)).toBe(true);
    expect(orderLinePricing(lines[0]).promotionLabel).toBe("Khuyến mãi −50.000 đ/kg");
    expect(orderLinePricing(lines[1]).promotionLabel).toBeNull();
    expect(orderLinePricing(lines[1]).listUnitPriceText).toBeNull();
  });

  it("02b §6.2 & CR-10-AC2 (BR-DM-43): đơn vị 'hũ' / 'combo' định dạng đúng giá, mức giảm, số lượng và lô thành phần", () => {
    expect(orderLinePricing({ unit_price: "150000", list_unit_price: "180000", unit: "hũ" })).toEqual({
      unit: "hũ",
      hasPromotion: true,
      unitPriceText: "150.000 đ/hũ",
      listUnitPriceText: "180.000 đ/hũ",
      promotionLabel: "Khuyến mãi −30.000 đ/hũ",
    });
    expect(orderLinePricing({ unit_price: "180000", list_unit_price: "180000", unit: "hũ" })).toEqual({
      unit: "hũ",
      hasPromotion: false,
      unitPriceText: "180.000 đ/hũ",
      listUnitPriceText: null,
      promotionLabel: null,
    });
    // Số lượng: đơn vị "hũ" hiện "2 hũ" ở dòng đầu (dù phân bổ kho là 1 kg thành phần), dòng lô phụ để trống tránh cộng trùng.
    expect(orderRowQuantityText({ lineQty: "2.000", unit: "hũ", allocQtyKg: "1.000", first: true })).toBe("2 hũ");
    expect(orderRowQuantityText({ lineQty: "2.000", unit: "hũ", allocQtyKg: "0.500", first: false })).toBe("");
    // Đơn vị kg (hoặc thiếu unit) giữ nguyên số kg theo từng lô xuất.
    expect(orderRowQuantityText({ lineQty: "2.000", unit: "kg", allocQtyKg: "0.500", first: true })).toBe("0,5 kg");
    expect(orderRowQuantityText({ lineQty: "2.000", allocQtyKg: "1.500", first: false })).toBe("1,5 kg");
    expect(orderRowQuantityText({ lineQty: "2.000", first: true })).toBe("2 kg");
    // Cột Lô: đơn vị khác kg ghi kèm số kg rút từ lô thành phần; kg giữ nguyên mã lô.
    expect(orderRowBatchText({ batchId: "CA-HOI-NT-01", allocQtyKg: "1.000", unit: "hũ" })).toBe("CA-HOI-NT-01 (1 kg)");
    expect(orderRowBatchText({ batchId: "TOM-SU-1-260920-AB12C", allocQtyKg: "2.000", unit: "kg" })).toBe("TOM-SU-1-260920-AB12C");
    expect(orderRowBatchText({ batchId: null, allocQtyKg: null, unit: "hũ" })).toBe("—");
  });

  it("mock theo 02b §3.8: Chủ và Quản lý đều thấy list_unit_price trên đơn khuyến mãi, Quản lý không lộ unit_cost, đơn cũ list_unit_price = null", async () => {
    const tokenFor = (username: string) => `mock-token-${username}-${Date.now() + 60_000}`;
    const ownerRes = await mockOrderDetailApi({ method: "GET", path: "/api/sales/orders/105/", token: tokenFor("loc") });
    const managerRes = await mockOrderDetailApi({ method: "GET", path: "/api/sales/orders/105/", token: tokenFor("ql1") });
    expect(ownerRes.status).toBe(200);
    expect(managerRes.status).toBe(200);
    const ownerBody = ownerRes.body as OrderDetailView;
    const managerBody = managerRes.body as OrderDetailView;
    expect(hasOrderPromotionLines(ownerBody.lines)).toBe(true);
    expect(orderLinePricing(ownerBody.lines[0]).promotionLabel).toBe("Khuyến mãi −50.000 đ/kg");
    expect(orderLinePricing(managerBody.lines[0]).promotionLabel).toBe("Khuyến mãi −50.000 đ/kg");
    // Bất biến 1: Quản lý xem chi tiết đơn có khuyến mãi vẫn tuyệt đối không có khoá unit_cost.
    expect(managerBody.allocations.length).toBeGreaterThan(0);
    expect(managerBody.allocations.every((a) => !("unit_cost" in a))).toBe(true);

    // Đơn mới không khuyến mãi (101): list_unit_price === unit_price -> hiện như hiện nay.
    const regularRes = await mockOrderDetailApi({ method: "GET", path: "/api/sales/orders/101/", token: tokenFor("loc") });
    const regularBody = regularRes.body as OrderDetailView;
    expect(regularBody.lines[0].list_unit_price).toBe(regularBody.lines[0].unit_price);
    expect(hasOrderPromotionLines(regularBody.lines)).toBe(false);

    // Đơn cũ trước migration (112): list_unit_price = null -> hiện như hiện nay.
    const legacyRes = await mockOrderDetailApi({ method: "GET", path: "/api/sales/orders/112/", token: tokenFor("loc") });
    const legacyBody = legacyRes.body as OrderDetailView;
    expect(legacyBody.lines.every((l) => l.list_unit_price === null)).toBe(true);
    expect(hasOrderPromotionLines(legacyBody.lines)).toBe(false);

    // Dữ liệu đã có sẵn list_unit_price / unit từ BE hoặc mock thì giữ nguyên, không ghi đè.
    const preserved = enrichMockOrderDetail({
      ...regularBody,
      id: 105,
      lines: [{ ...regularBody.lines[0], unit_price: "150000", list_unit_price: "180000", unit: "hũ" } as OrderDetailView["lines"][number]],
    });
    expect(preserved.lines[0].list_unit_price).toBe("180000");
    expect(preserved.lines[0].unit).toBe("hũ");
  });

  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it("orders/api.ts không xuất hằng mock ở cấp module và getOrder gọi fetch thật khi tắt mock", async () => {
    expect("mockOrderDetailApi" in ordersApi).toBe(false);
    expect("enrichMockOrderDetail" in ordersApi).toBe(false);

    const calledUrls: string[] = [];
    vi.stubGlobal(
      "fetch",
      vi.fn(async (input: RequestInfo | URL) => {
        calledUrls.push(String(input));
        return new Response(
          JSON.stringify({
            id: 105,
            code: "SO261221-ABCDEF",
            status: "BOOKED",
            status_label: "Giữ chỗ",
            total_amount: "300000",
            created_at: "2026-12-21T08:00:00+07:00",
            reserved_until: null,
            customer: { name: "Chị Giả Lập", phone: "0900000000", address: "1 Đường Mẫu" },
            customer_hidden_reason: null,
            cancel_note: "",
            lines: [
              {
                no: 1,
                item_code: "CA-THU",
                item_name: "Cá thu cắt khúc",
                qty_kg: "2.000",
                unit_price: "150000",
                list_unit_price: "200000",
                unit: "kg",
                discount: "0",
                line_total: "300000",
              },
            ],
            allocations: [],
            invoice: null,
            payments: [],
            delivery: null,
            refunds: [],
            available_actions: [],
          }),
          { status: 200, headers: { "Content-Type": "application/json" } },
        );
      }),
    );

    const detail = await ordersApi.getOrder(105);
    expect(calledUrls).toHaveLength(1);
    expect(calledUrls[0]).toContain("/api/sales/orders/105/");
    expect(detail.lines[0].list_unit_price).toBe("200000");
    expect(orderLinePricing(detail.lines[0]).promotionLabel).toBe("Khuyến mãi −50.000 đ/kg");
  });
});
