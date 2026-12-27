// Phần THUẦN của màn Tổng quan (ED-08 / D1, OS-1, OS-2): nhãn thẻ, dải tạm ngưng Shop, các dòng "Cần chú ý", đề xuất AI theo khu, cột Lý do.
// Không đụng React, mạng hay giờ máy: mọi hàm nhận dữ liệu vào, trả chuỗi/mảng ra để kiểm bằng vitest.

import { effectiveOrderStatus } from "@/features/orders/orderDetailModel";
import { dateKeyInVietnam, dateOnly, dayMonth, timeHM, vnd } from "@/shared/lib/format";
import type { DashboardAttentionData, ShopOrderingReason, ShopOrderingStatus } from "./types";

/** Tham số mốc nhắc khẩn đơn thiếu tiền quá giờ (02b §9 Q1 mặc định: 24 giờ). */
export const UNDERPAID_HOLD_ALERT_HOURS = 24;

/** 5 lý do tạm ngưng cố định (02b §1.1, BR-BH-37) — dự phòng khi BE chưa gửi kèm mảng `reasons`. */
export const DEFAULT_SHOP_PAUSE_REASONS: readonly ShopOrderingReason[] = [
  { code: "PAYMENT_ISSUE", label: "Thanh toán đang trục trặc" },
  { code: "SYSTEM_ISSUE", label: "Hệ thống đang trục trặc" },
  { code: "STOCK_UPDATE", label: "Đang cập nhật hàng" },
  { code: "DELIVERY_UNAVAILABLE", label: "Tạm chưa giao được" },
  { code: "OTHER", label: "Lý do khác" },
];

// ---------------------------------------------------------------------------------------------------------------------
// Thẻ số liệu & Dải tạm ngưng Shop (OS-1)

/** "Doanh thu 01/10/2026" — ngày theo giờ Việt Nam của mốc dữ liệu (`as_of` của BE); thiếu mốc → "Doanh thu hôm nay". */
export function revenueLabel(asOf: string | null | undefined): string {
  const key = dateKeyInVietnam(asOf);
  return key ? `Doanh thu ${dateOnly(key)}` : "Doanh thu hôm nay";
}

/** "Lô cận hạn (14 ngày tới)"; BE cũ chưa trả số ngày thì bỏ phần trong ngoặc. */
export function nearExpiryLabel(days: number | null): string {
  return days === null ? "Lô cận hạn" : `Lô cận hạn (${days} ngày tới)`;
}

/**
 * OS-1-AC7 (02b §6.2): câu trên dải báo tạm ngưng ở Tổng quan theo giờ Việt Nam (Asia/Ho_Chi_Minh).
 * Ví dụ: "Shop đang tạm ngưng nhận đơn từ 10:15 27/12, lý do: Thanh toán đang trục trặc · người bấm: Chủ vựa."
 */
export function shopOrderingBannerText(
  status: Pick<ShopOrderingStatus, "paused_at" | "reason_code" | "reason_label" | "paused_by" | "reasons">,
): string {
  const hm = timeHM(status.paused_at);
  const dm = dayMonth(dateKeyInVietnam(status.paused_at));
  const when = hm !== "—" && dm !== "—" ? `${hm} ${dm}` : "";
  const reasons = status.reasons?.length ? status.reasons : DEFAULT_SHOP_PAUSE_REASONS;
  const reasonLabel =
    (status.reason_label ?? "").trim() ||
    reasons.find((r) => r.code === status.reason_code)?.label ||
    status.reason_code ||
    "Không rõ";
  const actor = status.paused_by?.display_name?.trim() ?? "";
  return `Shop đang tạm ngưng nhận đơn${when ? ` từ ${when}` : ""}, lý do: ${reasonLabel}${actor ? ` · người bấm: ${actor}` : ""}.`;
}

// ---------------------------------------------------------------------------------------------------------------------
// Cần chú ý

export type AttentionRow = {
  key: string;
  count: number;
  /** Phần chữ sau con số, vd "lô quá hạn còn tồn". */
  label: string;
  /** Cả câu, vd "2 lô quá hạn còn tồn". */
  text: string;
  href: string;
  crit: boolean;
};

/** Các dòng cảnh báo từ `/api/dashboard/attention/`; chỉ dòng có số > 0. Thứ tự: quá hạn, đơn thiếu tiền, gọi xác nhận, hoàn/huỷ, tem. */
export function attentionRows(data: DashboardAttentionData): AttentionRow[] {
  const rows: AttentionRow[] = [];
  const add = (key: string, count: number | undefined, label: string, href: string, crit: boolean) => {
    if (typeof count === "number" && count > 0) rows.push({ key, count, label, text: `${count} ${label}`, href, crit });
  };
  add("expired_batches_open", data.expired_batches_open, "lô quá hạn còn tồn", "/inventory/?status=EXPIRED", true);
  add("underpaid_held", data.underpaid_held?.count, "đơn chuyển thiếu đang chờ xử lý", "/orders/payments/?state=open", true);
  add("confirmation_queue_waiting", data.confirmation_queue_waiting, "đơn chờ gọi xác nhận quá hạn", "/confirmation/", true);
  add("confirmation_escalated", data.confirmation_escalated, "đơn cần Quản lý quyết định", "/confirmation/", true);
  add("confirmation_auto_cancel_blocked", data.confirmation_auto_cancel_blocked, "đơn quá hạn bị hoãn tự huỷ", "/confirmation/", true);
  add("refund_calls_open", data.refund_calls_open, "cuộc gọi cần nhắc báo hoàn/huỷ", "/confirmation/", false);
  add("labels_not_printed", data.labels_not_printed, "phiếu soạn chưa in tem quá hạn", "/deliveries/", false);
  add("labels_to_void", data.labels_to_void, "tem giấy cần huỷ (xé)", "/deliveries/", true);
  return rows;
}

export type UnderpaidHeldRow = {
  orderId: number;
  orderCode: string;
  missingText: string;
  overdueText: string;
  urgent: boolean;
  text: string;
  href: string;
};

/**
 * OS-2-AC3 (02b §4.5, §6.3, §9 Q1 + chốt bổ sung contract với Lô 1 BE):
 * - `isUrgent` lấy trực tiếp từ `item.urgent` do máy chủ tính (FE không tự tính ngưỡng 24 giờ).
 * - Khi `isUrgent === true` → hiện chữ khẩn "quá {alertHours} giờ, cần xử lý ngay" (mặc định 24 giờ).
 * - Khi `isUrgent === false` → hiện thời gian quá giờ giữ tính từ `hold_expired_at` tới giờ máy chủ (`as_of`), vd "quá giờ 2 giờ 15 phút".
 */
export function underpaidOverdueText(
  holdExpiredAt: string | null | undefined,
  asOf: string | number | null | undefined,
  isUrgent = false,
  alertHours = UNDERPAID_HOLD_ALERT_HOURS,
): { text: string; urgent: boolean } {
  const normalizedAlertHours = typeof alertHours === "number" && Number.isFinite(alertHours) && alertHours > 0 ? alertHours : UNDERPAID_HOLD_ALERT_HOURS;
  if (isUrgent) {
    return { text: `quá ${normalizedAlertHours} giờ, cần xử lý ngay`, urgent: true };
  }
  const expiredMs = holdExpiredAt ? Date.parse(holdExpiredAt) : Number.NaN;
  const refMs = typeof asOf === "number" ? asOf : asOf ? Date.parse(asOf) : Number.NaN;
  if (Number.isNaN(expiredMs) || Number.isNaN(refMs)) {
    return { text: "quá giờ", urgent: false };
  }
  const elapsedMs = Math.max(0, refMs - expiredMs);
  const totalMinutes = Math.max(1, Math.floor(elapsedMs / 60_000));
  const hours = Math.floor(totalMinutes / 60);
  const minutes = totalMinutes % 60;
  if (hours > 0 && minutes > 0) return { text: `quá giờ ${hours} giờ ${minutes} phút`, urgent: false };
  if (hours > 0) return { text: `quá giờ ${hours} giờ`, urgent: false };
  return { text: `quá giờ ${minutes} phút`, urgent: false };
}

/** Danh sách tối đa 10 đơn thiếu tiền quá giờ dưới dòng đếm `underpaid_held` (02b §4.5, §6.3). Không có tên/SĐT khách. */
export function underpaidHeldRows(
  data: DashboardAttentionData,
  asOf: string | number | null | undefined,
): UnderpaidHeldRow[] {
  const items = data.underpaid_held?.items;
  if (!Array.isArray(items) || items.length === 0) return [];
  const alertHours = data.underpaid_held?.alert_hours ?? UNDERPAID_HOLD_ALERT_HOURS;
  return items.slice(0, 10).map((item) => {
    const missingText = `thiếu ${vnd(item.missing)}`;
    const overdue = underpaidOverdueText(item.hold_expired_at, asOf, Boolean(item.urgent), alertHours);
    return {
      orderId: item.order_id,
      orderCode: item.order_code,
      missingText,
      overdueText: overdue.text,
      urgent: overdue.urgent,
      text: `${item.order_code} · ${missingText} · ${overdue.text}`,
      href: `/orders/detail/?id=${item.order_id}`,
    };
  });
}

/** "Còn 1 ngày tới hạn" / "Hết hạn hôm nay". */
export function expiryLine(daysLeft: number): string {
  if (daysLeft <= 0) return "Hết hạn hôm nay";
  return `Còn ${daysLeft} ngày tới hạn`;
}

// ---------------------------------------------------------------------------------------------------------------------
// Đề xuất AI theo khu

export type AiZone = "purchasing" | "orders" | "inventory";

export const AI_ZONE_LABEL: Record<AiZone, string> = {
  purchasing: "Mua hàng",
  orders: "Đơn & tiền",
  inventory: "Kho & lô",
};

const ZONE_ORDER: AiZone[] = ["purchasing", "orders", "inventory"];

/** Loại chứng từ đích (vd "purchasing.purchasereceipt") → khu. Loại không thuộc khu nào (danh mục, tài khoản) → null. */
export function aiZoneOf(targetModel: string): AiZone | null {
  const app = targetModel.toLowerCase().split(".")[0];
  if (app === "purchasing") return "purchasing";
  if (app === "sales" || app === "delivery") return "orders";
  if (app === "inventory") return "inventory";
  return null;
}

export type ProposalSummary = {
  total: number;
  zones: { zone: AiZone; label: string; count: number }[];
};

/** Gom số đề xuất theo khu để vẽ dòng "N đề xuất AI chờ duyệt — Mua hàng 1 · Đơn & tiền 1 · Kho & lô 1". Tổng gồm cả loại ngoài 3 khu. */
export function summarizeProposals(byTargetModel: Record<string, number>): ProposalSummary {
  const per: Record<AiZone, number> = { purchasing: 0, orders: 0, inventory: 0 };
  let total = 0;
  for (const [model, n] of Object.entries(byTargetModel)) {
    if (!Number.isFinite(n) || n <= 0) continue;
    total += n;
    const zone = aiZoneOf(model);
    if (zone) per[zone] += n;
  }
  return {
    total,
    zones: ZONE_ORDER.filter((z) => per[z] > 0).map((z) => ({ zone: z, label: AI_ZONE_LABEL[z], count: per[z] })),
  };
}

export function zonesText(summary: ProposalSummary): string {
  return summary.zones.map((z) => `${z.label} ${z.count}`).join(" · ");
}

// ---------------------------------------------------------------------------------------------------------------------
// Đơn gần đây

export type OrderLine = { status: string; reason: string | null; holdUntil: string | null };

/**
 * Trạng thái hiệu lực của đơn ở máy (đơn Giữ chỗ quá mốc → Đã huỷ ngay, ED-09-AC5; riêng đơn giữ chờ tiền thiếu `heldForPayment`
 * giữ nguyên Giữ chỗ, OS-2 02b §6.3), cột Lý do và mốc đếm ngược. Đếm ngược nằm ở CỘT RIÊNG (ED-08-AC2).
 */
export function orderLine(
  status: string,
  expiresAt: string | null,
  now: number,
  serverReason?: { label: string } | null,
  heldForPayment = false,
): OrderLine {
  const effective = effectiveOrderStatus(status, expiresAt, now, heldForPayment);
  return {
    status: effective,
    // Lô 17b (G1): lý do lấy từ BE (`reason.label`, Lô 17a); riêng đơn Giữ chỗ vừa quá mốc ở máy thì BE chưa kịp huỷ nên FE tự ghi.
    reason: effective === "AUTO_CANCELLED" ? (serverReason?.label ?? "Hết giờ giữ chỗ") : (serverReason?.label ?? null),
    holdUntil: effective === "BOOKED" ? expiresAt : null,
  };
}
