// API module orders — S10 (danh sách + chi tiết đơn) và S11 (Chủ xác nhận thanh toán tay), contract ở 02-stories.md.
// Danh sách/chi tiết cần sales.view_salesorder (NV giao chỉ thấy đơn của phiếu mình, ngoài phạm vi → 404, S5).
// Xác nhận tay cần sales.confirm_payment_manual; nút chỉ hiện khi `available_actions` có "confirm_payment".
// S12 (hàng chờ thanh toán lệch) + S13 (phiếu hoàn tiền cho khoản không có hoá đơn): chỉ Chủ (sales.confirm_payment_manual;
// S13 thêm sales.create_refund). Nút trên từng khoản theo `available_actions` của khoản đó.

import { apiFetch, type MockHandler, type Paginated } from "@/shared/lib/http";
import { mockOrdersApi, mockPaymentsApi, mockRefundQueueApi, mockRefundsApi } from "./mock";
import type { OrderDetailView, OrderLineWithPricing } from "./orderDetailModel";
import type {
  CancelOrderInput,
  CancelOrderResult,
  ConfirmPaymentInput,
  ConfirmPaymentResult,
  ConfirmRefundInput,
  ConfirmRefundResult,
  CreateRefundInput,
  CreateRefundResult,
  MarkRefundFailedInput,
  MarkRefundFailedResult,
  OrderDetail,
  OrderListItem,
  OrderListParams,
  PaymentQueueItem,
  PaymentQueueParams,
  RecordLatePaymentInput,
  RecordLatePaymentResult,
  RefundListParams,
  RefundQueueItem,
  ResolveInput,
  ResolveResult,
  RetryRefundResult,
} from "./types";

const BASE = "/api/sales/orders/";

/** Chuỗi query theo đúng tên tham số contract; bỏ tham số rỗng. */
export function orderListQuery(params: OrderListParams, page: number): string {
  const qs = new URLSearchParams();
  if (params.status) qs.set("status", params.status);
  if (params.date_from) qs.set("date_from", params.date_from);
  if (params.date_to) qs.set("date_to", params.date_to);
  // Lô 17b NEW-1: KHÔNG đưa `q` vào URL. Từ khoá có thể là SĐT/tên khách nên đi bằng POST search/ (xem searchOrders); `GET ?q=` chỉ dành cho
  // tra theo mã đơn ở ⌘K (shared/lib/codeLookup.ts).
  if (params.customer) qs.set("customer", params.customer);
  if (params.batch) qs.set("batch", params.batch);
  if (page > 1) qs.set("page", String(page));
  const s = qs.toString();
  return s ? `?${s}` : "";
}

/** Thân POST /api/sales/orders/search/ (contract Lô 17b-BE): `status` là mảng chuỗi (không gửi số), `page` chỉ khi > 1. Bỏ khoá rỗng. */
export function orderSearchBody(params: OrderListParams, page: number): Record<string, unknown> {
  const body: Record<string, unknown> = { q: params.q.trim() };
  const statuses = params.status.split(",").map((s) => s.trim()).filter(Boolean);
  if (statuses.length) body.status = statuses;
  if (params.date_from) body.date_from = params.date_from;
  if (params.date_to) body.date_to = params.date_to;
  if (params.customer) body.customer = params.customer;
  if (params.batch) body.batch = params.batch;
  if (page > 1) body.page = page;
  return body;
}

/**
 * Danh sách đơn, 20 dòng/trang. Có từ khoá → POST /api/sales/orders/search/ (từ khoá, kể cả khi gõ mã đơn, KHÔNG vào URL/access log, bất biến 9);
 * không có → GET /api/sales/orders/?status=&date_from=&date_to=&customer=&batch=&page=. Cùng một dạng kết quả phân trang.
 */
export function listOrders(params: OrderListParams, page = 1, signal?: AbortSignal): Promise<Paginated<OrderListItem>> {
  const mock = process.env.NEXT_PUBLIC_USE_MOCK === "1" ? mockOrdersApi : undefined;
  if (params.q.trim()) {
    return apiFetch<Paginated<OrderListItem>>(`${BASE}search/`, { method: "POST", body: orderSearchBody(params, page), signal, mock });
  }
  return apiFetch<Paginated<OrderListItem>>(BASE + orderListQuery(params, page), { signal, mock });
}

const MOCK_PROMOTION_ORDER_IDS = new Set([102, 105]);
const MOCK_RECENT_PLAIN_ORDER_IDS = new Set([101]);
const MOCK_PROMOTION_DISCOUNT_VND = 50_000;

/**
 * Bổ sung `list_unit_price` và `unit` cho chi tiết đơn ở chế độ mock theo contract 02b §3.8 (CR-8-AC9):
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

export const mockOrderDetailApi: MockHandler = async (req) => {
  const res = await mockOrdersApi(req);
  if (res.status === 200 && res.body && typeof res.body === "object" && "lines" in (res.body as Record<string, unknown>)) {
    return { ...res, body: enrichMockOrderDetail(res.body as OrderDetail) };
  }
  return res;
};

/** GET /api/sales/orders/{id}/ */
export function getOrder(id: number, signal?: AbortSignal): Promise<OrderDetailView> {
  return apiFetch<OrderDetailView>(`${BASE}${id}/`, {
    signal,
    mock: process.env.NEXT_PUBLIC_USE_MOCK === "1" ? mockOrderDetailApi : undefined,
  });
}

/**
 * POST /api/sales/orders/{id}/confirm-payment/ — contract S11 viết không có "/" cuối, nhưng router DRF của BE
 * (DefaultRouter) sinh URL có "/" cuối như mọi action khác → FE gọi có "/" (ghi ở 03-dev-notes.md, L7 FE).
 */
export function confirmPayment(id: number, input: ConfirmPaymentInput): Promise<ConfirmPaymentResult> {
  return apiFetch<ConfirmPaymentResult>(`${BASE}${id}/confirm-payment/`, {
    method: "POST",
    body: input,
    mock: process.env.NEXT_PUBLIC_USE_MOCK === "1" ? mockOrdersApi : undefined,
  });
}

/** POST /api/sales/orders/{id}/cancel/ (S14) — nút chỉ hiện khi `available_actions` có "cancel". */
export function cancelOrder(id: number, input: CancelOrderInput): Promise<CancelOrderResult> {
  return apiFetch<CancelOrderResult>(`${BASE}${id}/cancel/`, {
    method: "POST",
    body: input,
    mock: process.env.NEXT_PUBLIC_USE_MOCK === "1" ? mockOrdersApi : undefined,
  });
}

// ---------------------------------------------------------------------------------------------------------------------
// S12 — hàng chờ thanh toán lệch

const PAYMENTS = "/api/sales/payments/";

/** Chuỗi query hàng chờ (BE L8: `resolution_status`, `match_status`, `page`). */
export function paymentQueueQuery(params: PaymentQueueParams, page: number): string {
  const qs = new URLSearchParams();
  qs.set("resolution_status", params.resolution_status);
  if (params.match_status) qs.set("match_status", params.match_status);
  if (page > 1) qs.set("page", String(page));
  return `?${qs.toString()}`;
}

/** GET /api/sales/payments/?resolution_status=OPEN&match_status=&page= — 20 dòng/trang. */
export function listPaymentQueue(params: PaymentQueueParams, page = 1, signal?: AbortSignal): Promise<Paginated<PaymentQueueItem>> {
  return apiFetch<Paginated<PaymentQueueItem>>(PAYMENTS + paymentQueueQuery(params, page), {
    signal,
    mock: process.env.NEXT_PUBLIC_USE_MOCK === "1" ? mockPaymentsApi : undefined,
  });
}

/**
 * GET /api/sales/payments/{id}/ — một khoản (để tải lại tấm chi tiết sau thao tác, lấy `available_actions` mới).
 * BE L8: cùng hình một dòng danh sách. Lỗi → FE sửa tại chỗ theo response của thao tác.
 */
export function getPayment(id: number, signal?: AbortSignal): Promise<PaymentQueueItem> {
  return apiFetch<PaymentQueueItem>(`${PAYMENTS}${id}/`, {
    signal,
    mock: process.env.NEXT_PUBLIC_USE_MOCK === "1" ? mockPaymentsApi : undefined,
  });
}

/**
 * POST /api/sales/payments/{id}/resolve/ — ATTACH_TO_ORDER {order_id, note} hoặc CONFIRM_ORDER {note}.
 * BE nhận cả hai dạng có/không "/" cuối; FE gọi có "/" như confirm-payment.
 */
export function resolvePayment(id: number, input: ResolveInput): Promise<ResolveResult> {
  return apiFetch<ResolveResult>(`${PAYMENTS}${id}/resolve/`, {
    method: "POST",
    body: input,
    mock: process.env.NEXT_PUBLIC_USE_MOCK === "1" ? mockPaymentsApi : undefined,
  });
}

/**
 * POST /api/sales/payments/record-late/ (#15, BR-TT-18) — ghi tay khoản tiền đã vào tài khoản mà webhook không báo. Cần
 * sales.confirm_payment_manual. 201 dòng mới · 200 `duplicate:true`. Lỗi 400 có khoá trùng tên ô; 409 LATE_PAYMENT_POSSIBLE_DUPLICATE
 * → gửi lại kèm `acknowledge_possible_duplicate: true`. Không ghi thân yêu cầu vào log.
 */
export function recordLatePayment(input: RecordLatePaymentInput): Promise<RecordLatePaymentResult> {
  return apiFetch<RecordLatePaymentResult>(`${PAYMENTS}record-late/`, {
    method: "POST",
    body: input,
    mock: process.env.NEXT_PUBLIC_USE_MOCK === "1" ? mockPaymentsApi : undefined,
  });
}

// ---------------------------------------------------------------------------------------------------------------------
// S13 — phiếu hoàn tiền cho khoản tiền không có hoá đơn

/** POST /api/sales/refunds/create/ {payment_transaction, amount, reason, request_id, acknowledge_duplicate_warning?} → 201 phiếu PENDING (200 + duplicate khi trùng request_id).
 * Khoản có nhãn nghi trùng mà thiếu cờ → 409 PAYMENT_DUPLICATE_WARNING (`detail` = nhãn). */
export function createRefund(input: CreateRefundInput): Promise<CreateRefundResult> {
  return apiFetch<CreateRefundResult>("/api/sales/refunds/create/", {
    method: "POST",
    body: input,
    mock: process.env.NEXT_PUBLIC_USE_MOCK === "1" ? mockRefundsApi : undefined,
  });
}

// ---------------------------------------------------------------------------------------------------------------------
// S16 — phiếu hoàn tiền chờ chuyển: danh sách + xác nhận / báo thất bại / thử lại

const REFUNDS = "/api/sales/refunds/";

/** Chuỗi query phiếu hoàn tiền: `status` (nhiều giá trị), `month=YYYY-MM` (Lô 3 R3), `page`. */
export function refundListQuery(params: RefundListParams, page: number): string {
  const qs = new URLSearchParams();
  if (params.status) qs.set("status", params.status);
  if (params.month) qs.set("month", params.month);
  if (page > 1) qs.set("page", String(page));
  const s = qs.toString();
  return s ? `?${s}` : "";
}

/** GET /api/sales/refunds/?status=&month=&page= — cần sales.view_refund (Chủ, Quản lý). */
export function listRefunds(params: RefundListParams, page = 1, signal?: AbortSignal): Promise<Paginated<RefundQueueItem>> {
  return apiFetch<Paginated<RefundQueueItem>>(`${REFUNDS}${refundListQuery(params, page)}`, {
    signal,
    mock: process.env.NEXT_PUBLIC_USE_MOCK === "1" ? mockRefundQueueApi : undefined,
  });
}

/** GET /api/sales/refunds/{id}/ — cùng hình một dòng danh sách (không có id đơn, chỉ `order_code`). */
export function getRefund(id: number, signal?: AbortSignal): Promise<RefundQueueItem> {
  return apiFetch<RefundQueueItem>(`${REFUNDS}${id}/`, {
    signal,
    mock: process.env.NEXT_PUBLIC_USE_MOCK === "1" ? mockRefundQueueApi : undefined,
  });
}

/** POST /api/sales/refunds/{id}/confirm/ {bank_txn_ref} → 200 REFUNDED. Cần sales.confirm_refund (chỉ Chủ). */
export function confirmRefund(id: number, input: ConfirmRefundInput): Promise<ConfirmRefundResult> {
  return apiFetch<ConfirmRefundResult>(`${REFUNDS}${id}/confirm/`, {
    method: "POST",
    body: input,
    mock: process.env.NEXT_PUBLIC_USE_MOCK === "1" ? mockRefundQueueApi : undefined,
  });
}

/** POST /api/sales/refunds/{id}/mark-failed/ {reason} → 200 FAILED. */
export function markRefundFailed(id: number, input: MarkRefundFailedInput): Promise<MarkRefundFailedResult> {
  return apiFetch<MarkRefundFailedResult>(`${REFUNDS}${id}/mark-failed/`, {
    method: "POST",
    body: input,
    mock: process.env.NEXT_PUBLIC_USE_MOCK === "1" ? mockRefundQueueApi : undefined,
  });
}

/** POST /api/sales/refunds/{id}/retry/ {} → 200 PENDING (quay lại Chờ hoàn). */
export function retryRefund(id: number): Promise<RetryRefundResult> {
  return apiFetch<RetryRefundResult>(`${REFUNDS}${id}/retry/`, {
    method: "POST",
    body: {},
    mock: process.env.NEXT_PUBLIC_USE_MOCK === "1" ? mockRefundQueueApi : undefined,
  });
}

/**
 * ⌘K (Lô 17b H1): id đơn khớp ĐÚNG mã, hoặc null. Dùng `GET ?q=<mã>` (chỉ mã đơn, không SĐT/tên; BE trả 400 SEARCH_USE_POST với chuỗi lạ),
 * nên chỉ gọi với chuỗi đã đúng mẫu mã đơn (shared/lib/codeLookup.ts).
 */
export async function findOrderIdByCode(code: string, signal?: AbortSignal): Promise<number | null> {
  const qs = new URLSearchParams({ q: code });
  const page = await apiFetch<Paginated<OrderListItem>>(`${BASE}?${qs.toString()}`, {
    signal,
    mock: process.env.NEXT_PUBLIC_USE_MOCK === "1" ? mockOrdersApi : undefined,
  });
  return page.results.find((o) => o.code.toLowerCase() === code.toLowerCase())?.id ?? null;
}
