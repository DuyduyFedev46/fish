// Kiểu dữ liệu module orders — khớp contract S10 (GET /api/sales/orders/, GET /api/sales/orders/{id}/) và
// S11 (POST /api/sales/orders/{id}/confirm-payment) trong 02-stories.md. Tiền/kg là CHUỖI thập phân (bất biến #7).
// Field đánh dấu optional = contract không ghi rõ ở chi tiết; FE chịu được khi BE không trả (xem 03-dev-notes.md, L7 FE).

import type { CustomerHiddenReason } from "@/shared/lib/personalData";

export type OrderStatus = "BOOKED" | "PAID" | "PROCESSING" | "COMPLETED" | "CANCELLED" | "AUTO_CANCELLED";

/** Một dòng của GET /api/sales/orders/ (phân trang DRF, 20 dòng/trang). */
export type OrderListItem = {
  id: number;
  code: string;
  status: OrderStatus | string;
  status_label: string;
  /** `null` = đã ẩn theo thời hạn (NV giao, phiếu giao kết thúc quá 7 ngày — SR-PII-02); "" = chưa có. */
  customer_name: string | null;
  customer_phone: string | null;
  /** §2.7 — lý do ô khách là `null`: "expired" (quá cửa sổ) | "not_permitted" (không có V2). null/thiếu = không bị che hoặc không kèm lý do. */
  customer_hidden_reason?: CustomerHiddenReason | null;
  total_amount: string;
  created_at: string;
  /** Mốc hết giữ chỗ (BR-BH-03) — BE trả; FE chỉ đếm lùi, không tự tính. */
  reserved_until: string | null;
  /** OS-2 (BR-BH-03 sửa, 02b §4.5): đơn thiếu tiền quá giờ giữ — FE không đổi chip sang "Hết giờ giữ chỗ". */
  held_for_payment?: boolean;
  /** Mã trạng thái phiếu giao (PREPARING…), null khi chưa có phiếu. */
  delivery_status: string | null;
  needs_attention: boolean;
  /** Lý do huỷ (Lô 3 R3): tập nhãn cố định của BE; AUTO_CANCELLED → "Hết giờ giữ chỗ". null khi đơn không bị huỷ. */
  reason?: { code: string; label: string } | null;
};

/** Bộ lọc danh sách — gửi lên BE đúng tên tham số của contract. */
export type OrderListParams = {
  /** Nhiều trạng thái nối bằng dấu phẩy, vd "BOOKED,PAID". Rỗng = mọi trạng thái. */
  status: string;
  /** YYYY-MM-DD (ngày theo giờ Việt Nam). Rỗng = không giới hạn. */
  date_from: string;
  date_to: string;
  /** Mã đơn, SĐT hoặc tên, khớp một phần. Đi bằng POST search/ (không vào URL). */
  q: string;
  /** Lô 3 R3: lọc theo khách (id) — BE trả 403 khi người xem không có quyền xem khách. Chỉ id, không bao giờ là SĐT/tên. */
  customer?: string;
  /** Lô 3 R3: lọc theo lô hàng (pk) — BE trả 400 INVALID_FILTER khi sai dạng. */
  batch?: string;
};

export type OrderLine = {
  no: number;
  item_code: string;
  item_name: string;
  qty_kg: string;
  unit_price: string;
  discount: string;
  line_total: string;
};

/** Phân bổ lô (BR-BH-06). `unit_cost` CHỈ có key khi người xem có view_costprice (BR-PQ-15). */
export type OrderAllocation = {
  line_no: number;
  batch_id: string;
  qty_kg: string;
  unit_cost?: string;
};

export type OrderPayment = {
  id: number;
  bank_txn_id: string;
  amount: string;
  /** MATCHED | UNDERPAID | ORPHAN | UNMATCHED */
  match_status: string;
  /** Nhãn BE (L7 bổ sung) — ưu tiên; thiếu thì FE dịch bằng labels.ts. */
  match_status_label?: string;
  received_at: string | null;
  /** WEBHOOK | MANUAL */
  source?: string;
  source_label?: string;
};

export type OrderDelivery = {
  id: number;
  code: string;
  /** PREPARING | READY | DELIVERING | COMPLETED | FAILED */
  status: string;
  status_label?: string;
  assigned_to: { id: number; display_name: string; phone: string } | null;
  failed_attempts: number;
};

export type OrderRefund = {
  id: number;
  amount: string;
  /** PENDING | REFUNDED | FAILED */
  status: string;
  status_label?: string;
  bank_txn_ref: string;
};

/**
 * Loại mốc trên dòng thời gian (tập đóng, BE L7 bổ sung). FE chỉ dùng để chọn icon; mã lạ vẫn hiện được (icon mặc định).
 */
export type TimelineKind =
  | "order_placed"
  | "payment_received"
  | "invoice_issued"
  | "delivery_created"
  | "delivery_status"
  | "delivered"
  | "delivery_failed"
  | "return_to_warehouse"
  | "return_approved"
  | "auto_cancelled"
  | "cancelled"
  | "refund_created"
  | "refund_confirmed"
  | "credit_note_issued"
  | "order_completed"
  | "payment_recorded_late";

/** Một mốc trên dòng thời gian (BE L7 bổ sung: ghép chứng từ + AuditLog, `at` tăng dần). `actor_display` "Hệ thống" khi actor=None. */
export type OrderTimelineEntry = {
  at: string;
  kind: TimelineKind | string;
  label: string;
  actor_display?: string | null;
  /** Chứng từ gắn với mốc (BE Lô bổ sung A #2): `refund_created` có `{type:"refund", id}`. Chỉ mốc có chứng từ riêng mới có. */
  doc?: { type: string; id: number } | null;
};

/**
 * Thao tác người đang đăng nhập làm được ở trạng thái hiện tại — BE tính cả luật lẫn quyền, FE chỉ đọc để hiện nút.
 * L7 chỉ nối `confirm_payment` (S11); `cancel` (S14), `create_refund` (S15) nối ở lô sau.
 */
export type OrderAction = "confirm_payment" | "cancel" | "cancel_underpaid" | "create_refund" | string;

/** GET /api/sales/orders/{id}/ */
export type OrderDetail = {
  id: number;
  code: string;
  status: OrderStatus | string;
  status_label?: string;
  total_amount?: string;
  created_at?: string;
  reserved_until?: string | null;
  /** OS-2 (BR-BH-03 sửa, 02b §4.5): đơn thiếu tiền quá giờ giữ — FE không đổi chip sang "Hết giờ giữ chỗ". */
  held_for_payment?: boolean;
  /** Cả ba trường là `null` khi đã ẩn theo thời hạn (NV giao, phiếu giao kết thúc quá 7 ngày — SR-PII-02). */
  /** `id` là FE đề xuất (BE Lô 3 chưa trả) — có thì mới dựng được liên kết "Mở trang khách". */
  customer: { id?: number; name: string | null; phone: string | null; address: string | null };
  /** §2.7 — lý do che `customer` (xem OrderListItem). */
  customer_hidden_reason?: CustomerHiddenReason | null;
  lines: OrderLine[];
  allocations: OrderAllocation[];
  invoice: { id: number; code: string; issued_at: string | null } | null;
  payments: OrderPayment[];
  delivery: OrderDelivery | null;
  refunds: OrderRefund[];
  /** W37 S5: tiền đã hoàn (REFUNDED) và đang chờ hoàn (PENDING). Phiếu FAILED không tính. Chuỗi Decimal. */
  refund_summary?: { refunded_amount: string; pending_amount: string };
  /** Có ở BE L7 bổ sung. Thiếu (BE cũ) → FE ghép tạm từ các mốc giờ sẵn có. */
  timeline?: OrderTimelineEntry[];
  available_actions: OrderAction[];
  /** GL-05: bằng chứng đồng ý chính sách bảo mật (chỉ trả khi có sales.view_privacy_consent). null khi đơn cũ. */
  privacy_consent?: PrivacyConsentInfo | null;
  /** Ghi chú huỷ đơn (BR-GH-19: đã bị chặn SĐT/số TK). BE trả "" khi không có hoặc khi che dữ liệu cá nhân. Thiếu (BE cũ) = không hiện. */
  cancel_note?: string;
};

export type PrivacyConsentInfo = {
  accepted_at: string | null;
  policy_entry_id: number;
  policy_version: number;
  policy_version_id: number;
};

/** Body POST /api/sales/orders/{id}/confirm-payment — `amount` bỏ trống thì BE lấy tổng đơn. */
export type ConfirmPaymentInput = { bank_txn_id: string; amount?: string };

/** 200 của confirm-payment (BR-TT-03/04/05/08). `duplicate: true` = trùng mã GD, trả lại kết quả lần đầu. */
export type ConfirmPaymentResult = {
  result: "PAID" | "UNDERPAID" | "ORPHAN" | string;
  duplicate: boolean;
  order_status: string;
  invoice_id?: number;
  delivery_note_code?: string;
  paid_total?: string;
  missing?: string;
  /** L8 bổ sung tiền: chuyển thừa ngay lần đầu → phần thừa thành dòng `<mã GD>-THUA` OVERPAID trong hàng chờ. */
  overpaid_amount?: string;
};

// ---------------------------------------------------------------------------------------------------------------------
// S12 — Hàng chờ thanh toán lệch (GET /api/sales/payments/?resolution_status=OPEN, POST …/{id}/resolve)
// S13 — Hoàn tiền cho khoản không có hoá đơn (POST /api/sales/refunds/create {payment_transaction, amount, reason, request_id})
// Khớp contract THỰC TẾ ở 03-dev-notes.md "Lô L8 — S12, S13 (BE)". Key optional = BE không luôn trả / FE đề xuất thêm.

/** Loại lệch. UNDERPAID/ORPHAN/UNMATCHED (BR-TT-04/05); OVERPAID = tiền về cho đơn đã thanh toán (BR-TT-10, P5). */
export type QueueMatchStatus = "UNDERPAID" | "ORPHAN" | "UNMATCHED" | "OVERPAID" | "MATCHED";

export type ResolutionStatus = "OPEN" | "RESOLVED";
/** Cách đã đóng khoản lệch (BR-TT-09): gắn vào đơn · xác nhận đơn khi khách đã bù · hoàn tiền (S13, qua phiếu hoàn tiền đã xác nhận). */
export type Resolution = "ATTACHED" | "CONFIRMED" | "REFUNDED";

/** Thao tác trên một khoản lệch — BE tính cả luật lẫn quyền; FE chỉ đọc để hiện nút. */
export type PaymentAction = "attach_to_order" | "confirm_order" | "refund" | string;

/** Đơn liên quan của một khoản lệch (null khi tiền không khớp đơn nào — UNMATCHED). */
export type QueueOrderRef = {
  id: number;
  code: string;
  status: OrderStatus | string;
  status_label?: string;
  total_amount: string;
  /** Tổng tiền đã nhận của đơn (MATCHED + UNDERPAID, trừ giao dịch đang có phiếu hoàn tiền chưa Thất bại) — BE tính. */
  paid_total: string;
  /** OS-2 (02b §4.5): số tiền đơn còn thiếu (chuỗi đồng). */
  missing?: string;
  /** OS-2 (02b §4.5): mốc hết giữ chỗ (`booked_expires_at`). */
  reserved_until?: string | null;
  /** OS-2 (02b §4.5): đơn thiếu tiền quá giờ giữ. */
  held_for_payment?: boolean;
  /** FE đề xuất (BE L8 chưa trả) — có thì hiện tên khách cạnh mã đơn. */
  customer_name?: string;
};

/** Phiếu hoàn tiền đã lập cho khoản lệch (S13) — FE ĐỀ XUẤT, BE L8 chưa trả trong dòng hàng chờ; có thì hiện. */
export type QueueRefund = {
  id: number;
  amount: string;
  /** PENDING | REFUNDED | FAILED */
  status: string;
  status_label?: string;
  bank_txn_ref?: string;
};

/** Một dòng của GET /api/sales/payments/ (phân trang DRF, 20 dòng/trang). */
export type PaymentQueueItem = {
  id: number;
  bank_txn_id: string;
  amount: string;
  received_at: string | null;
  match_status: QueueMatchStatus | string;
  match_status_label?: string;
  /** WEBHOOK | MANUAL */
  source?: string;
  source_label?: string;
  /** Nội dung chuyển khoản trên sao kê (SePay `content`) — FE ĐỀ XUẤT, BE L8 chưa trả; có thì hiện. */
  content?: string;
  order: QueueOrderRef | null;
  resolution_status: ResolutionStatus | string;
  resolution?: Resolution | string | null;
  resolution_label?: string;
  /** Tên người xử lý (BE có thể trả id số — FE chỉ hiện khi là chuỗi). */
  resolved_by?: string | number | null;
  resolved_at?: string | null;
  resolution_note?: string;
  refunds?: QueueRefund[];
  /** Số tiền còn được hoàn (BR-HT-04) — BE tính; thiếu thì FE mặc định = `amount`, BE vẫn chặn. */
  refundable_amount?: string;
  /** Nhãn "nghi trùng" (BR-TT-15 / BR-TT-18): có chữ thì lập phiếu hoàn tiền phải tick xác nhận đã đối chiếu sao kê. Rỗng = không nghi. */
  duplicate_warning?: string;
  available_actions: PaymentAction[];
};

export type PaymentQueueParams = {
  /** OPEN | RESOLVED. */
  resolution_status: ResolutionStatus;
  /** Lọc theo loại lệch (BE L8 nhận nhiều giá trị cách dấu phẩy). Rỗng = mọi loại. */
  match_status: string;
};

export type ResolveInput =
  | { action: "ATTACH_TO_ORDER"; order_id: number; note: string }
  | { action: "CONFIRM_ORDER"; note: string };

/** 200 của POST /api/sales/payments/{id}/resolve. */
export type ResolveResult = {
  payment_id: number;
  resolution_status: ResolutionStatus | string;
  /** "" khi khoản vẫn OPEN (gắn đơn mà chưa đủ tiền). */
  resolution: Resolution | string | null;
  order_status: OrderStatus | string;
  /** Có khi đơn vừa đủ tiền (xuất hoá đơn + phiếu giao). */
  invoice_id?: number;
  delivery_note_code?: string;
  /** Mọi giao dịch được đóng trong lần này (S12-AC3: cả hai khoản thiếu). */
  resolved_payment_ids?: number[];
  /** Khoản gắn vào lớn hơn tổng đơn → phần thừa tách thành dòng `-THUA` OVERPAID (L8 bổ sung tiền). */
  overpaid_amount?: string;
};

/**
 * Body POST /api/sales/refunds/create — đúng MỘT trong hai nguồn (BR-HT-01): S13 gửi `payment_transaction` (khoản
 * không có hoá đơn); S15 gửi `sales_invoice` + `is_partial` (huỷ đơn / hoàn một phần đơn có hoá đơn).
 */
export type CreateRefundInput =
  | { payment_transaction: number; amount: string; reason: string; request_id: string; acknowledge_duplicate_warning?: boolean }
  | { sales_invoice: number; amount: string; is_partial: boolean; reason: string; request_id: string };

/** 201 phiếu mới · 200 + `duplicate: true` khi cùng `request_id` (phiếu đã tạo trước đó). */
export type CreateRefundResult = {
  id: number;
  status: string;
  status_label?: string;
  amount: string;
  payment_transaction: number | null;
  sales_invoice: number | null;
  reason?: string;
  bank_txn_ref?: string;
  request_id?: string | null;
  duplicate?: boolean;
};

// ---------------------------------------------------------------------------------------------------------------------
// S14 — Huỷ đơn đã thanh toán theo trạng thái phiếu giao (POST /api/sales/orders/{id}/cancel/)
// Khớp contract THỰC TẾ ở 03-dev-notes.md "Lô L9 — S14, S15, S16 (BE)".

/** OTHER bắt buộc `note` (S14-AC6). */
export type CancelReasonCode = "CUSTOMER_CHANGED_MIND" | "DAMAGED_WHEN_PACKING" | "GIVE_UP_AFTER_FAILED" | "OTHER";

export type CancelOrderInput = { reason_code: CancelReasonCode; note: string };

/** 200 của POST …/cancel/. `stock_restored=false` khi phiếu giao đã Giao thất bại (Q8b — không hoàn kho). */
export type CancelOrderResult = {
  order_status: string;
  stock_restored: boolean;
  delivery_status: string | null;
  /** Gợi ý số tiền hoàn toàn phần — điền sẵn cho nút "Lập phiếu hoàn tiền toàn phần" (S14-AC7, mở S15). */
  suggest_refund_amount: string;
  invoice_id: number | null;
};

// ---------------------------------------------------------------------------------------------------------------------
// OS-2 — Huỷ đơn chuyển thiếu đang giữ chỗ (POST /api/sales/orders/{id}/cancel-underpaid/, 02b §4.4)

export type UnderpaidCancelReasonCode =
  | "CUSTOMER_NO_TOP_UP"
  | "CUSTOMER_CHANGED_MIND"
  | "UNREACHABLE"
  | "OTHER";

export type CancelUnderpaidInput = {
  reason_code: UnderpaidCancelReasonCode;
  cancel_note: string;
  request_id: string;
};

export type CancelUnderpaidResult = {
  order: { id: number; code: string; status: string };
  refunds: { id: number; amount: string; status: string }[];
};

// ---------------------------------------------------------------------------------------------------------------------
// S16 — Hoàn tiền chờ chuyển: xác nhận, báo thất bại, thử lại (GET /api/sales/refunds/?status=PENDING,FAILED,
// POST …/{id}/confirm/ | mark-failed/ | retry/). Khớp contract THỰC TẾ ở 03-dev-notes.md "Lô L9 — S14, S15, S16 (BE)".

export type RefundQueueStatus = "PENDING" | "REFUNDED" | "FAILED";
/** Thao tác một phiếu hoàn tiền làm được ở trạng thái hiện tại — BE tính cả luật lẫn quyền (chỉ Chủ có confirm_refund;
 * Quản lý xem được danh sách nhưng `available_actions` luôn rỗng). */
/** Bộ lọc danh sách phiếu hoàn tiền (Lô 3 R3): `status` nhiều giá trị cách dấu phẩy; `month` = YYYY-MM theo giờ Việt Nam. */
export type RefundListParams = { status: string; month: string };

export type RefundQueueAction = "confirm" | "mark_failed" | "retry" | string;

/**
 * Một dòng của GET /api/sales/refunds/?status=PENDING,FAILED — `RefundSerializer` đầy đủ (S13/L8) + field S16 bổ sung
 * (`order_code`, `customer_name`, `customer_phone`, `source_bank_txn_id`, `failure_reason`, `available_actions`).
 * `created_by`/`confirmed_by` là ID số (giả định dev BE #5 — chưa đổi thành username); FE chỉ hiện khi là chuỗi.
 */
export type RefundQueueItem = {
  id: number;
  sales_invoice: number | null;
  payment_transaction: number | null;
  amount: string;
  is_partial: boolean;
  method?: string;
  status: RefundQueueStatus | string;
  status_label?: string;
  bank_txn_ref?: string;
  reason?: string;
  created_by?: string | number | null;
  confirmed_by?: string | number | null;
  created_at?: string;
  confirmed_at?: string | null;
  request_id?: string | null;
  /** Có khi phiếu gắn `sales_invoice`; null khi gắn thẳng giao dịch không hoá đơn (S13). */
  order_code?: string | null;
  /** `null` khi bị che theo V2 hoặc quá cửa sổ (kèm `customer_hidden_reason`). */
  customer_name?: string | null;
  customer_phone?: string | null;
  /** §2.7 — lý do che tên/SĐT khách (xem OrderListItem). */
  customer_hidden_reason?: CustomerHiddenReason | null;
  /** Mã GD của khoản tiền VÀO ban đầu (không phải mã GD hoàn) — để Lộc đối chiếu số tài khoản trên sao kê (Q13). */
  source_bank_txn_id?: string;
  /** Lý do lần báo thất bại gần nhất (BR-HT-09); `retry` xoá về "" (giả định dev BE #4). */
  failure_reason?: string;
  available_actions: RefundQueueAction[];
};

export type ConfirmRefundInput = { bank_txn_ref: string };
/** 200 của POST …/confirm/. */
export type ConfirmRefundResult = { status: string; status_label?: string; confirmed_at?: string };

export type MarkRefundFailedInput = { reason: string };
/** 200 của POST …/mark-failed/. */
export type MarkRefundFailedResult = { status: string; status_label?: string; failure_reason?: string };

/** 200 của POST …/retry/ (thân rỗng). `failure_reason` về "". */
export type RetryRefundResult = { status: string; status_label?: string; failure_reason?: string };

/** Thân gửi POST /api/sales/payments/record-late/ (BR-TT-18). KHÔNG có ô ghi chú: BE bỏ qua mọi khoá lạ. */
export type RecordLatePaymentInput = {
  bank_txn_id: string;
  amount: string;
  /** ISO 8601 (đổi từ ô giờ Việt Nam bằng `vnInputToIso`). */
  received_at: string;
  /** Rỗng / bỏ = không gắn đơn (khoản UNMATCHED). */
  order_code?: string;
  acknowledge_possible_duplicate?: boolean;
};

/** 201 (dòng mới) / 200 + `duplicate: true` (gửi lại đúng khoản đã ghi). `payment` cùng hình một dòng hàng chờ. */
export type RecordLatePaymentResult = { duplicate: boolean; payment: PaymentQueueItem };

/** Thân lỗi 409 LATE_PAYMENT_POSSIBLE_DUPLICATE: khoản giống đã có (chỉ id, mã GD, giờ — không dữ liệu cá nhân). */
export type SimilarPayment = { id: number; bank_txn_id: string; received_at: string };
