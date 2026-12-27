// Module overview (S8, OS-1, OS-2) đọc response /api/dashboard/summary/ (contract ở shared/lib/dashboardSummary.ts),
// /api/dashboard/attention/ và /api/sales/shop-ordering/ (02b §2.2, §4.5).
import type {
  DashboardBatch,
  DashboardSummary,
  ExpiryAlert,
  RecentOrder as BaseRecentOrder,
} from "@/shared/lib/dashboardSummary";

export type RecentOrder = BaseRecentOrder & {
  /** OS-2 (02b §4.5): đơn thiếu tiền quá giờ giữ — không đổi chip sang "Hết giờ giữ chỗ". */
  held_for_payment?: boolean;
};

export type OverviewData = Omit<DashboardSummary, "recent_orders"> & {
  recent_orders: RecentOrder[];
};
export type { DashboardBatch, ExpiryAlert };

/** OS-2 (02b §4.5 + chốt bổ sung với Lô 1 BE): một dòng đơn chuyển thiếu quá giờ giữ trong khối Cần chú ý. Không có tên/SĐT/địa chỉ khách hay giá vốn. */
export type UnderpaidHeldItem = {
  order_id: number;
  order_code: string;
  total_amount: string;
  paid_total: string;
  missing: string;
  hold_expired_at: string;
  /** Máy chủ tính: `true` khi đơn đã quá `alert_hours` (mặc định 24 giờ) kể từ `hold_expired_at`. FE dùng trực tiếp cờ này, không tự tính ngưỡng. */
  urgent: boolean;
};

export type UnderpaidHeldAttention = {
  count: number;
  alert_hours: number;
  items: UnderpaidHeldItem[];
};

export type DashboardAttentionData = {
  confirmation_queue_waiting?: number;
  confirmation_escalated?: number;
  confirmation_auto_cancel_blocked?: number;
  refund_calls_open?: number;
  labels_not_printed?: number;
  labels_to_void?: number;
  /** P8 Lô 5 (BR-LO-07): số lô Quá hạn còn tồn. Chỉ có khi người xem có inventory.cancel_expired_batch (Chủ). */
  expired_batches_open?: number;
  /** OS-2 (BR-BH-03 sửa, 02b §4.5): đơn chuyển thiếu quá giờ giữ, chờ xử lý. Chỉ có khi có sales.confirm_payment_manual. */
  underpaid_held?: UnderpaidHeldAttention;
};

/** OS-1 (BR-BH-37, 02b §1.1): 5 mã lý do tạm ngưng cố định, không chữ tự do. */
export type ShopPauseReasonCode =
  | "PAYMENT_ISSUE"
  | "SYSTEM_ISSUE"
  | "STOCK_UPDATE"
  | "DELIVERY_UNAVAILABLE"
  | "OTHER";

export type ShopOrderingReason = {
  code: ShopPauseReasonCode | string;
  label: string;
};

/** OS-1 (BR-BH-37, 02b §2.2): response của GET / POST pause / POST resume tại /api/sales/shop-ordering/. */
export type ShopOrderingStatus = {
  is_paused: boolean;
  paused_at: string | null;
  reason_code: string;
  reason_label?: string | null;
  paused_by: { id: number; display_name: string } | null;
  can_toggle: boolean;
  changed?: boolean;
  reasons: ShopOrderingReason[];
};
