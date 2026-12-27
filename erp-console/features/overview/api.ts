// API module overview (S8, OS-1, OS-2).
// - GET /api/dashboard/summary/ — BE đòi reports.view_dashboard (S6).
// - GET /api/dashboard/attention/ — việc quá hạn theo quyền.
// - GET|POST /api/sales/shop-ordering/[pause/|resume/] — trạng thái nhận đơn Shop (OS-1, BR-BH-37, 02b §2.2).
import { apiFetch } from "@/shared/lib/http";
import { DASHBOARD_SUMMARY_PATH, fefoOrder } from "@/shared/lib/dashboardSummary";
import { matches } from "@/shared/lib/search";
import { mockAttention, mockOverview, mockShopOrdering } from "./mock";
import type {
  DashboardAttentionData,
  DashboardBatch,
  OverviewData,
  RecentOrder,
  ShopOrderingStatus,
} from "./types";

export const SHOP_ORDERING_PATH = "/api/sales/shop-ordering/";

export function shopOrderingKey(userId: number): string {
  return `GET ${SHOP_ORDERING_PATH}#${userId}`;
}

export function getOverview(): Promise<OverviewData> {
  return apiFetch<OverviewData>(DASHBOARD_SUMMARY_PATH, {
    mock: process.env.NEXT_PUBLIC_USE_MOCK === "1" ? mockOverview : undefined,
  });
}

export function getDashboardAttention(signal?: AbortSignal): Promise<DashboardAttentionData> {
  return apiFetch<DashboardAttentionData>("/api/dashboard/attention/", {
    signal,
    mock: process.env.NEXT_PUBLIC_USE_MOCK === "1" ? mockAttention : undefined,
  });
}

/** OS-1 (02b §2.2): đọc trạng thái nhận đơn Shop hiện tại (mọi vai đã đăng nhập). */
export function getShopOrderingStatus(signal?: AbortSignal): Promise<ShopOrderingStatus> {
  return apiFetch<ShopOrderingStatus>(SHOP_ORDERING_PATH, {
    signal,
    mock: process.env.NEXT_PUBLIC_USE_MOCK === "1" ? mockShopOrdering : undefined,
  });
}

/** OS-1 (02b §2.2): tạm ngưng nhận đơn Shop — cần sales.pause_shop_ordering (Chủ, Quản lý). */
export function pauseShopOrdering(reasonCode: string): Promise<ShopOrderingStatus> {
  return apiFetch<ShopOrderingStatus>(`${SHOP_ORDERING_PATH}pause/`, {
    method: "POST",
    body: { reason_code: reasonCode },
    mock: process.env.NEXT_PUBLIC_USE_MOCK === "1" ? mockShopOrdering : undefined,
  });
}

/** OS-1 (02b §2.2): mở lại nhận đơn Shop — cần sales.pause_shop_ordering (Chủ, Quản lý). */
export function resumeShopOrdering(): Promise<ShopOrderingStatus> {
  return apiFetch<ShopOrderingStatus>(`${SHOP_ORDERING_PATH}resume/`, {
    method: "POST",
    body: {},
    mock: process.env.NEXT_PUBLIC_USE_MOCK === "1" ? mockShopOrdering : undefined,
  });
}

/** Lọc: mã đơn, trạng thái (SR-17: bảng đơn không còn tên khách, bất biến 9). */
export function filterRecentOrders(rows: RecentOrder[], q: string): RecentOrder[] {
  return rows.filter((o) => matches(q, o.code, o.status_label));
}

/** Lọc như bản cũ: mã lô, mặt hàng, kho, trạng thái. */
export function filterBatches(rows: DashboardBatch[], q: string): DashboardBatch[] {
  return fefoOrder(rows.filter((b) => matches(q, b.batch_id, b.item, b.warehouse, b.status_label)));
}

/** Đọc 3 số liệu Gọi xác nhận từ khoá `confirmation_*` (P8b Lô 5: BE đã bỏ khoá cũ `cskh_*`, FE không đọc nữa). */
export function readConfirmationCounts(data: DashboardAttentionData): {
  queueWaiting: number | undefined;
  escalated: number | undefined;
  autoCancelBlocked: number | undefined;
} {
  return {
    queueWaiting: data.confirmation_queue_waiting,
    escalated: data.confirmation_escalated,
    autoCancelBlocked: data.confirmation_auto_cancel_blocked,
  };
}
