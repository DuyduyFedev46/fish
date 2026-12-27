// Mô hình thuần của ba trang chi tiết (đơn · khoản tiền · phiếu hoàn): nút chính, mục "…", thanh trạng thái, đếm lùi giữ
// chỗ. Không React, không gọi API → vitest kiểm được. Luật nghiệp vụ nằm ở BE: nút CHỈ theo `available_actions`; hàm
// này chỉ quyết định nút nào là nút chính và mục nào hiện mờ kèm lý do (bảng 1 và 2 của ERP-D2c).

import { ENUMS, enumOf } from "@/shared/lib/enums";
import { kg, vnd } from "@/shared/lib/format";
import type { PathStep } from "@/shared/ui/detail/StatusPath";
import type { TimelineEntry } from "@/shared/ui/detail/Timeline";
import { ORDERS_MSG as M } from "./messages";
import type {
  ConfirmPaymentResult,
  OrderAction,
  OrderDetail,
  OrderLine,
  OrderTimelineEntry,
  PaymentAction,
  PaymentQueueItem,
  RefundQueueAction,
  RefundQueueItem,
  UnderpaidCancelReasonCode,
} from "./types";

export type ActionItem = { key: string; label: string; danger?: boolean; blockedReason?: string };
export type ActionPlan = { primary: ActionItem | null; menu: ActionItem[] };

// ---------------------------------------------------------------------------------------------------------------------
// Đơn

export const ORDER_STEPS: PathStep[] = [
  { key: "BOOKED", label: "Giữ chỗ" },
  { key: "CONFIRMING", label: "Chờ gọi xác nhận" },
  { key: "PREPARING", label: "Soạn hàng" },
  { key: "DELIVERING", label: "Đang giao" },
  { key: "COMPLETED", label: "Hoàn tất" },
];

export const BLOCKED_CANCEL_BOOKED = "Đơn chưa thanh toán sẽ tự huỷ khi hết giờ giữ chỗ.";
export const BLOCKED_CANCEL_DELIVERING = "Đơn đang giao: báo giao thất bại trước rồi mới huỷ được.";

/** OS-2 (02b §4.4): 4 lý do cố định khi huỷ đơn chuyển thiếu đang giữ chỗ. */
export const UNDERPAID_CANCEL_REASONS: readonly { value: UnderpaidCancelReasonCode; label: string }[] = [
  { value: "CUSTOMER_NO_TOP_UP", label: "Khách không chuyển bù" },
  { value: "CUSTOMER_CHANGED_MIND", label: "Khách đổi ý" },
  { value: "UNREACHABLE", label: "Không liên lạc được khách" },
  { value: "OTHER", label: "Lý do khác" },
];

type PathInput = { status: string; deliveryStatus?: string | null; hasInvoice?: boolean };

/**
 * Bước hiện tại của thanh trạng thái (đơn huỷ: bước cuối cùng đã qua trước khi huỷ). W37 S7: bước Hoàn tất CHỈ sáng khi
 * đơn `COMPLETED`; phiếu giao xong mà đơn còn PROCESSING (đợi phiếu khác) vẫn đứng ở Đang giao.
 */
export function orderStepKey(o: PathInput): string {
  if (o.status === "BOOKED" || o.status === "AUTO_CANCELLED") return "BOOKED";
  if (o.status === "COMPLETED") return "COMPLETED";
  if (o.status === "PAID") return "CONFIRMING";
  if (o.status === "PROCESSING" || o.status === "CANCELLED") {
    const d = o.deliveryStatus;
    if (d === "DELIVERING" || d === "FAILED" || d === "COMPLETED") return "DELIVERING";
    if (d === "PREPARING" || d === "READY") return "PREPARING";
    if (d === "CONFIRMING") return "CONFIRMING";
    return o.hasInvoice === false ? "BOOKED" : "CONFIRMING";
  }
  return "BOOKED";
}

/**
 * W37 S7-AC5: dòng dưới chip "Đã hoàn {x} · Chờ hoàn {y}". Phần bằng 0 bỏ; cả hai bằng 0 (hoặc BE cũ chưa trả
 * `refund_summary`) thì không có dòng. Chip vẫn là Hoàn tất: phiếu hoàn không đổi trạng thái đơn (BR-BH-20).
 */
export function refundSummaryLine(summary: { refunded_amount: string; pending_amount: string } | null | undefined): string | null {
  if (!summary) return null;
  const parts: string[] = [];
  if (Number(summary.refunded_amount) > 0) parts.push(`${ENUMS.refundStatus.REFUNDED.label} ${vnd(summary.refunded_amount)}`);
  if (Number(summary.pending_amount) > 0) parts.push(`${ENUMS.refundStatus.PENDING.label} ${vnd(summary.pending_amount)}`);
  return parts.length ? parts.join(" · ") : null;
}

export function isCancelledStatus(status: string): boolean {
  return status === "CANCELLED" || status === "AUTO_CANCELLED";
}

export function orderPath(o: PathInput): { current: string; badEnd: { label: string; after: string } | null } {
  const key = orderStepKey(o);
  return { current: key, badEnd: isCancelledStatus(o.status) ? { label: "Đã huỷ", after: key } : null };
}

type PlanInput = {
  status: string;
  deliveryStatus?: string | null;
  actions: readonly OrderAction[];
  /** Có quyền huỷ đơn đã thanh toán (để hiện mục "Huỷ đơn" mờ kèm lý do khi đang bị chặn). */
  canCancel: boolean;
  canViewAudit: boolean;
  /** Có việc đang chờ người khác (bước guidance mình chưa làm được) → hiện mục "Nhờ người xử lý" (Lô bổ sung A #19). */
  canEscalate?: boolean;
};

/** Nút chính + mục "…" của một đơn (ED-09-AC3, AC4). Quyền đã nằm sẵn trong `actions` (BE tính cả luật lẫn quyền). */
export function orderActionPlan(i: PlanInput): ActionPlan {
  const has = (a: string) => i.actions.includes(a);
  let primary: ActionItem | null = null;
  const menu: ActionItem[] = [];

  // #15: đơn Tự huỷ là đơn đã chết — mọi thao tác ghi bị ẩn, dù `actions` (bản cũ của BE / đơn vừa hết giờ giữ chỗ) còn mục nào.
  if (i.status === "AUTO_CANCELLED") {
    menu.push({ key: "copy_code", label: "Sao chép mã đơn" });
    if (i.canViewAudit) menu.push({ key: "audit", label: "Xem nhật ký của đơn" });
    return { primary, menu };
  }

  if (has("confirm_payment")) primary = { key: "confirm_payment", label: "Xác nhận đã nhận tiền" };
  else if (has("cancel")) primary = { key: "cancel", label: "Huỷ đơn", danger: true };
  else if (has("create_refund") && isCancelledStatus(i.status)) primary = { key: "create_refund", label: "Lập phiếu hoàn tiền" };
  else if (has("create_refund") && i.status === "COMPLETED") primary = { key: "create_refund", label: "Lập phiếu hoàn tiền" };

  if (has("create_refund") && primary?.key !== "create_refund") menu.push({ key: "create_refund", label: "Lập phiếu hoàn tiền" });

  // OS-2 (02b §6.3): đơn giữ chỗ đã nhận một phần tiền → mục "Huỷ và hoàn phần đã trả" thay cho mục khoá BLOCKED_CANCEL_BOOKED.
  if (has("cancel_underpaid")) {
    menu.push({ key: "cancel_underpaid", label: M.cancelUnderpaidMenu, danger: true });
  } else if (!has("cancel") && i.canCancel) {
    if (i.status === "BOOKED") menu.push({ key: "cancel", label: "Huỷ đơn", danger: true, blockedReason: BLOCKED_CANCEL_BOOKED });
    else if (i.status === "PROCESSING" && i.deliveryStatus === "DELIVERING")
      menu.push({ key: "cancel", label: "Huỷ đơn", danger: true, blockedReason: BLOCKED_CANCEL_DELIVERING });
  }

  if (i.canEscalate) menu.push({ key: "escalate", label: "Nhờ người xử lý" });
  menu.push({ key: "copy_code", label: "Sao chép mã đơn" });
  if (i.canViewAudit) menu.push({ key: "audit", label: "Xem nhật ký của đơn" });
  return { primary, menu };
}

// ---------------------------------------------------------------------------------------------------------------------
// Giữ chỗ

export type HoldInfo = { over: boolean; left: string | null; until: string | null; heldForPayment?: boolean };

/**
 * "Còn giữ chỗ" mm:ss và "Tự huỷ lúc" — hai trường riêng (ED-09-AC5). Chỉ đơn Giữ chỗ; mốc luôn do BE trả.
 * OS-2 (02b §6.3): `heldForPayment` = true → đơn thiếu tiền quá giờ không tự huỷ, ô "Còn giữ chỗ" hiện
 * "Quá giờ, đang chờ xử lý tiền thiếu".
 */
export function holdInfo(
  status: string,
  reservedUntil: string | null | undefined,
  now: number,
  heldForPayment = false,
): HoldInfo | null {
  if (status !== "BOOKED" || !reservedUntil) return null;
  const end = new Date(reservedUntil).getTime();
  if (Number.isNaN(end)) return null;
  if (heldForPayment) {
    return { over: true, left: M.heldForPaymentHoldText, until: reservedUntil, heldForPayment: true };
  }
  const ms = Math.max(0, end - now);
  const total = Math.floor(ms / 1000);
  const m = Math.floor(total / 60);
  const s = total % 60;
  return { over: ms <= 0, left: `${String(m).padStart(2, "0")}:${String(s).padStart(2, "0")}`, until: reservedUntil };
}

/**
 * Đơn Giữ chỗ đã hết giờ thì chip đổi sang "Đã huỷ" ngay, không cần tải lại (ED-09-AC5).
 * OS-2 (02b §6.3): `heldForPayment` = true thì giữ nguyên trạng thái BOOKED, không đổi chip.
 */
export function effectiveOrderStatus(
  status: string,
  reservedUntil: string | null | undefined,
  now: number,
  heldForPayment = false,
): string {
  if (heldForPayment) return status;
  const h = holdInfo(status, reservedUntil, now, false);
  return h?.over ? "AUTO_CANCELLED" : status;
}

/** Tổng tiền khách đã trả còn tính cho đơn chuyển thiếu (để hiện trong hộp thoại "Huỷ và hoàn phần đã trả", 02b §6.3). */
export function underpaidOrderPaidTotal(order: Pick<OrderDetail, "payments" | "refund_summary">): string {
  const gross = order.payments
    .filter((p) => p.match_status === "MATCHED" || p.match_status === "UNDERPAID")
    .reduce((sum, p) => sum + Number(p.amount || 0), 0);
  const deducted =
    Number(order.refund_summary?.refunded_amount ?? 0) + Number(order.refund_summary?.pending_amount ?? 0);
  return String(Math.max(0, Math.round(gross - deducted)));
}

// ---------------------------------------------------------------------------------------------------------------------
// Liên kết "Mở trang khách" (ED-09-AC8): chỉ khi có id khách VÀ người xem có quyền xem khách.

export function customerLinkHref(customerId: number | null | undefined, canViewCustomer: boolean): string | null {
  if (!canViewCustomer || !customerId) return null;
  return `/customers/detail/?id=${customerId}`;
}

// ---------------------------------------------------------------------------------------------------------------------
// Khoản tiền (hàng chờ thanh toán)

export const PAYMENT_STEPS: PathStep[] = [
  { key: "OPEN", label: "Chờ xử lý" },
  { key: "RESOLVED", label: "Đã xử lý" },
];

const PAYMENT_LABEL: Record<string, string> = {
  attach_to_order: "Gắn vào đơn",
  confirm_order: "Xác nhận đơn đủ tiền",
  refund: "Lập phiếu hoàn tiền",
};

/** Khoản tiền: thao tác đầu tiên BE cho phép là nút chính, còn lại vào "…". */
export function paymentActionPlan(actions: readonly PaymentAction[]): ActionPlan {
  const order = ["attach_to_order", "confirm_order", "refund"];
  const items = order.filter((a) => actions.includes(a)).map((a) => ({ key: a, label: PAYMENT_LABEL[a] }));
  return { primary: items[0] ?? null, menu: items.slice(1) };
}

// ---------------------------------------------------------------------------------------------------------------------
// Phiếu hoàn

export const REFUND_STEPS: PathStep[] = [
  { key: "PENDING", label: ENUMS.refundStatus.PENDING.label },
  { key: "REFUNDED", label: ENUMS.refundStatus.REFUNDED.label },
];

export function refundPath(status: string): { current: string; badEnd: { label: string; after: string } | null } {
  if (status === "FAILED") return { current: "PENDING", badEnd: { label: ENUMS.refundStatus.FAILED.label, after: "PENDING" } };
  return { current: status === "REFUNDED" ? "REFUNDED" : "PENDING", badEnd: null };
}

/** Phiếu hoàn: Xác nhận / Chuyển lại là nút chính; "Báo chuyển thất bại" vào "…" (việc hiếm, đỏ). Quản lý: `actions` rỗng. */
export function refundActionPlan(actions: readonly RefundQueueAction[]): ActionPlan {
  let primary: ActionItem | null = null;
  const menu: ActionItem[] = [];
  if (actions.includes("confirm")) primary = { key: "confirm", label: "Xác nhận đã hoàn tiền" };
  else if (actions.includes("retry")) primary = { key: "retry", label: "Chuyển lại" };
  if (actions.includes("mark_failed")) menu.push({ key: "mark_failed", label: "Báo chuyển thất bại", danger: true });
  return { primary, menu };
}

// ---------------------------------------------------------------------------------------------------------------------
// Dòng thời gian (mới nhất trước) và câu báo kết quả

const byNewest = (a: TimelineEntry, b: TimelineEntry) => Date.parse(b.at) - Date.parse(a.at);

/** Liên kết của mốc có chứng từ: phiếu hoàn → màn chi tiết phiếu hoàn, chỉ khi người xem mở được màn đó (không thì chỉ là chữ). */
export function timelineDocHref(doc: OrderTimelineEntry["doc"], opts: { canOpenRefund?: boolean } = {}): string | undefined {
  if (!doc || !Number.isInteger(doc.id) || doc.id <= 0) return undefined;
  if (doc.type === "refund" && opts.canOpenRefund) return `/orders/refunds/detail/?id=${doc.id}`;
  return undefined;
}

/** Dòng thời gian của đơn: ưu tiên `timeline` của BE; thiếu thì ghép tạm từ các mốc giờ đang có. */
export function orderTimeline(
  o: Pick<OrderDetail, "timeline" | "created_at" | "invoice" | "payments">,
  opts: { canOpenRefund?: boolean } = {},
): TimelineEntry[] {
  if (o.timeline && o.timeline.length > 0) {
    return o.timeline
      .map((e) => ({ at: e.at, label: e.label, actor: e.actor_display || undefined, href: timelineDocHref(e.doc, opts) }))
      .sort(byNewest);
  }
  const out: TimelineEntry[] = [];
  if (o.created_at) out.push({ at: o.created_at, label: "Khách đặt đơn" });
  for (const p of o.payments) if (p.received_at) out.push({ at: p.received_at, label: M.tlPaymentReceived });
  if (o.invoice?.issued_at) out.push({ at: o.invoice.issued_at, label: "Xuất hoá đơn" });
  return out.sort(byNewest);
}

/** Khoản do "Ghi tiền về muộn" tạo ra: nguồn MANUAL mà loại là ORPHAN / UNMATCHED (xác nhận tay trên đơn thì luôn MATCHED / UNDERPAID, BE chặn đơn Tự huỷ). */
export function isLateEntry(p: Partial<Pick<PaymentQueueItem, "source" | "match_status">>): boolean {
  return p.source === "MANUAL" && (p.match_status === "ORPHAN" || p.match_status === "UNMATCHED");
}

/** Dòng thời gian của khoản tiền, ghép từ mốc nhận và mốc xử lý (BE chưa có timeline riêng cho khoản tiền). */
export function paymentTimeline(
  p: Pick<PaymentQueueItem, "received_at" | "resolved_at" | "resolved_by"> & Partial<Pick<PaymentQueueItem, "source" | "match_status" | "amount" | "bank_txn_id">>,
): TimelineEntry[] {
  const out: TimelineEntry[] = [];
  // #15: khoản ghi tay ở hàng chờ (MANUAL + Về sau khi đơn huỷ / Không khớp đơn) là "Ghi tay tiền về muộn" (kind payment_recorded_late
  // ở BE). Nhãn chuẩn, chỉ có tiền và mã GD — không chữ tự do. Mốc hiện là giờ nhận theo sao kê (serializer chưa trả giờ ghi).
  if (p.received_at) out.push({ at: p.received_at, label: isLateEntry(p) ? M.tlRecordedLate(p.amount ?? "0", p.bank_txn_id ?? "") : M.tlPaymentReceived });
  if (p.resolved_at) out.push({ at: p.resolved_at, label: M.tlPaymentResolved, actor: typeof p.resolved_by === "string" ? p.resolved_by : undefined });
  return out.sort(byNewest);
}

/** Dòng thời gian của phiếu hoàn: lập · xác nhận (BE chưa trả mốc báo thất bại → chỉ ghi nhận qua chip và lý do). */
export function refundTimeline(r: Pick<RefundQueueItem, "created_at" | "confirmed_at" | "created_by" | "confirmed_by">): TimelineEntry[] {
  const out: TimelineEntry[] = [];
  if (r.created_at) out.push({ at: r.created_at, label: M.tlRefundCreated, actor: typeof r.created_by === "string" ? r.created_by : undefined });
  if (r.confirmed_at) out.push({ at: r.confirmed_at, label: M.tlRefundConfirmed, actor: typeof r.confirmed_by === "string" ? r.confirmed_by : undefined });
  return out.sort(byNewest);
}

/** Câu toast sau "Xác nhận đã nhận tiền": PAID thành công, còn lại là cảnh báo (kết quả do BE quyết). */
export function confirmPaymentToast(r: ConfirmPaymentResult, code: string): { kind: "success" | "warn"; message: string } {
  if (r.duplicate) return { kind: "warn", message: M.duplicate };
  const extra = r.overpaid_amount && Number(r.overpaid_amount) > 0 ? M.resultOverpaid(r.overpaid_amount) : "";
  if (r.result === "PAID") return { kind: "success", message: M.resultPaid(code) + extra };
  if (r.result === "UNDERPAID") return { kind: "warn", message: M.resultUnder(r.paid_total ?? "0", r.missing ?? "0") + extra };
  if (r.result === "ORPHAN") return { kind: "warn", message: M.resultOrphan };
  return { kind: "warn", message: M.resultOther(enumOf(ENUMS.salesOrderStatus, r.order_status).label) };
}

// ---------------------------------------------------------------------------------------------------------------------
// Giá niêm yết lúc đặt, mức giảm khuyến mãi và đơn vị đã chụp trên dòng đơn (CR-8-AC9, CR-10-AC2, 02b §3.8 & §6.2)

export type OrderLineWithPricing = OrderLine & {
  /** Giá niêm yết một đơn vị lúc đặt (chuỗi đồng); `null` cho đơn cũ trước migration 0025, `undefined` khi BE cũ chưa trả. */
  list_unit_price?: string | null;
  /** Đơn vị bán đã chụp trên dòng đơn ("kg", "combo", "hũ"…); thiếu hoặc rỗng thì mặc định "kg". */
  unit?: string | null;
};

export type OrderDetailView = Omit<OrderDetail, "lines"> & {
  lines: OrderLineWithPricing[];
};

export type OrderLinePricingView = {
  unit: string;
  hasPromotion: boolean;
  unitPriceText: string;
  listUnitPriceText: string | null;
  promotionLabel: string | null;
};

const NON_NEGATIVE_MONEY_RE = /^\d+(?:\.\d+)?$/;

export function normalizeLineUnit(unit: string | null | undefined): string {
  const trimmed = (unit ?? "").trim();
  return trimmed || "kg";
}

function parseMoneyWholeVnd(value: string | null | undefined): number | null {
  if (value === null || value === undefined) return null;
  const trimmed = value.trim();
  if (!trimmed || !NON_NEGATIVE_MONEY_RE.test(trimmed)) return null;
  const parsed = Number(trimmed);
  if (!Number.isFinite(parsed) || parsed < 0) return null;
  return Math.round(parsed);
}

function formatPriceForUnit(amount: string | number | null | undefined, unit: string): string {
  const base = vnd(amount);
  if (base === "—") return base;
  return unit === "kg" ? base : `${base}/${unit}`;
}

function formatLineQuantity(value: string | number | null | undefined, unit: string): string {
  const formattedKg = kg(value);
  if (unit === "kg" || formattedKg === "—") return formattedKg;
  return `${formattedKg.slice(0, -3)} ${unit}`;
}

/**
 * CR-8-AC9 & 02b §6.2: chỉ coi dòng có khuyến mãi khi `list_unit_price > unit_price`.
 * Đơn cũ (`list_unit_price` null/thiếu) hoặc món bán đúng giá niêm yết (`list_unit_price === unit_price`) hiện như hiện nay.
 */
export function orderLinePricing(
  line: Pick<OrderLineWithPricing, "unit_price" | "list_unit_price" | "unit">,
): OrderLinePricingView {
  const unit = normalizeLineUnit(line.unit);
  const unitPriceText = formatPriceForUnit(line.unit_price, unit);
  const unitInt = parseMoneyWholeVnd(line.unit_price);
  const listInt = parseMoneyWholeVnd(line.list_unit_price);

  if (unitInt !== null && listInt !== null && listInt > unitInt) {
    const discountPerUnit = listInt - unitInt;
    return {
      unit,
      hasPromotion: true,
      unitPriceText,
      listUnitPriceText: formatPriceForUnit(listInt, unit),
      promotionLabel: `Khuyến mãi \u2212${vnd(discountPerUnit)}/${unit}`,
    };
  }

  return {
    unit,
    hasPromotion: false,
    unitPriceText,
    listUnitPriceText: null,
    promotionLabel: null,
  };
}

/** Đơn có ít nhất một dòng bán theo giá khuyến mãi (`list_unit_price > unit_price`) để bật cột Giá niêm yết & Khuyến mãi. */
export function hasOrderPromotionLines(
  lines: readonly Pick<OrderLineWithPricing, "unit_price" | "list_unit_price" | "unit">[],
): boolean {
  return lines.some((line) => orderLinePricing(line).hasPromotion);
}

/** Số lượng hiển thị trên từng dòng bảng Hàng & phân bổ lô: "kg" theo từng lô xuất; đơn vị khác ("hũ", "combo") ghi ở dòng đầu. */
export function orderRowQuantityText(input: {
  lineQty: string;
  unit?: string | null;
  allocQtyKg?: string | null;
  first: boolean;
}): string {
  const unit = normalizeLineUnit(input.unit);
  if (unit === "kg") return kg(input.allocQtyKg ?? input.lineQty);
  return input.first ? formatLineQuantity(input.lineQty, unit) : "";
}

/** Cột Lô: đơn vị "kg" giữ nguyên mã lô; đơn vị khác ("hũ", "combo") ghi kèm số kg thành phần rút từ lô đó (CR-10-AC4). */
export function orderRowBatchText(input: {
  batchId?: string | null;
  allocQtyKg?: string | null;
  unit?: string | null;
}): string {
  if (!input.batchId) return "—";
  const unit = normalizeLineUnit(input.unit);
  if (unit === "kg" || !input.allocQtyKg) return input.batchId;
  return `${input.batchId} (${kg(input.allocQtyKg)})`;
}

const MOCK_PROMOTION_ORDER_IDS = new Set([102, 105]);
const MOCK_RECENT_PLAIN_ORDER_IDS = new Set([101]);
const MOCK_PROMOTION_DISCOUNT_VND = 50_000;

/**
 * Hàm thuần bổ sung `list_unit_price` và `unit` cho chi tiết đơn ở chế độ mock theo contract 02b §3.8 (CR-8-AC9):
 * - Dòng đã có sẵn `list_unit_price` / `unit` giữ nguyên.
 * - Đơn mẫu 102, 105: dòng đầu có `list_unit_price = unit_price + 50.000` (bán theo khuyến mãi), các dòng sau bán giá niêm yết.
 * - Đơn mẫu 101: đơn mới không khuyến mãi (`list_unit_price = unit_price`).
 * - Các đơn cũ khác: `list_unit_price = null` (trước migration 0025, hiện như hiện nay).
 */
export function enrichMockOrderDetail(detail: OrderDetail): OrderDetailView {
  const lines: OrderLineWithPricing[] = detail.lines.map((line, index) => {
    const existing = line as OrderLineWithPricing;
    const hasExplicitList = "list_unit_price" in existing && existing.list_unit_price !== undefined;
    const hasExplicitUnit = "unit" in existing && existing.unit !== undefined;
    let listUnitPrice: string | null;
    if (hasExplicitList) {
      listUnitPrice = existing.list_unit_price ?? null;
    } else if (MOCK_PROMOTION_ORDER_IDS.has(detail.id)) {
      listUnitPrice = index === 0 ? String(Math.round(Number(line.unit_price)) + MOCK_PROMOTION_DISCOUNT_VND) : line.unit_price;
    } else if (MOCK_RECENT_PLAIN_ORDER_IDS.has(detail.id)) {
      listUnitPrice = line.unit_price;
    } else {
      listUnitPrice = null;
    }
    return {
      ...line,
      list_unit_price: listUnitPrice,
      unit: hasExplicitUnit ? existing.unit : "kg",
    };
  });
  return { ...detail, lines };
}
