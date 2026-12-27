// Mock module orders — CHỈ dùng khi NEXT_PUBLIC_USE_MOCK=1 (bản build thật loại bỏ file này).
// Dựng JSON theo contract THỰC TẾ BE L7 (03-dev-notes.md "Lô L7 — S10, S11 (BE)"): mã SO…/INV…/GH-…, `payments[].source`,
// thêm status_label/total_amount/created_at/reserved_until ở chi tiết; và "Lô L7 — bổ sung (BE)": `q` khớp cả tên khách (bỏ dấu),
// `*_label` của giao dịch/phiếu giao/phiếu hoàn tiền, `timeline [{at, kind, label, actor_display}]` tăng dần. Đổi ở BE thì chép lại ở đây.
//
//   GET  /api/sales/orders/?status=A,B&date_from=YYYY-MM-DD&date_to=YYYY-MM-DD&q=&page=   (20 dòng/trang; `q` CHỈ khớp mã đơn, Lô 17b-BE)
//   POST /api/sales/orders/search/  {q?, status? (chuỗi "A,B" hoặc mảng chuỗi), date_from?, date_to?, customer?, batch?, page?}   (cùng dạng kết quả; tìm cả SĐT/tên)
//   GET  /api/sales/orders/{id}/
//   POST /api/sales/orders/{id}/confirm-payment[/]   {bank_txn_id, amount?}
//
// Luật mock (mô phỏng BE, FE KHÔNG dùng lại các luật này — nút chỉ theo `available_actions`):
//  - Cần sales.view_salesorder (thiếu → 403). Người CHỈ thuộc delivery_staff chỉ thấy đơn của phiếu giao gán cho mình; đơn khác → 404 (S5).
//  - `q` khớp một phần mã đơn (không phân biệt hoa thường), SĐT, hoặc tên khách bỏ dấu ("chi hoa" → "Chị Hoa");
//    ngày lọc theo ngày tạo (giờ VN), sai dạng → 400 INVALID_FILTER.
//  - `allocations[].unit_cost` chỉ có KEY khi có inventory.view_costprice (BR-PQ-15).
//  - `needs_attention` = có giao dịch UNDERPAID/ORPHAN hoặc phiếu giao FAILED (giả định 5 của BE).
//  - available_actions (thứ tự cố định): confirm_payment = BOOKED + sales.confirm_payment_manual (đơn AUTO_CANCELLED: danh sách RỖNG, #15);
//    cancel = PAID/PROCESSING có hoá đơn + sales.cancel_paid_order; create_refund = có hoá đơn, còn tiền hoàn được + sales.create_refund.
//  - confirm-payment: thiếu quyền → 403 (kiểm TRƯỚC khi tra đơn); thiếu mã / mã > 100 ký tự / amount ≤ 0 → 400 BR-TT-08;
//    mã đã ghi cho ĐƠN KHÁC → 400 BR-TT-03; cùng mã cùng đơn (kể cả webhook ghi trước, vd FT2626700002 của đơn "chuyển thiếu")
//    → kết quả + trạng thái HIỆN TẠI của đơn kèm duplicate:true; AUTO_CANCELLED → 400 ORDER_AUTO_CANCELLED (kiểm trước hết, #15;
//    tiền về muộn chỉ vào hàng chờ qua webhook); đơn không BOOKED → 400 BR-TT-08; BOOKED: MỘT giao dịch ≥ tổng → PAID (PROCESSING, hoá đơn, phiếu giao PREPARING),
//    thiếu → UNDERPAID (đơn vẫn BOOKED; paid_total = MATCHED + UNDERPAID của đơn, BR-TT-04 khớp theo từng giao dịch).
//
// Dữ liệu giữ trong sessionStorage (qua reload trong cùng tab), tự gieo lại sau 25 phút để giờ giữ chỗ còn ý nghĩa.
// Công cụ thử trong DevTools (chỉ có ở mock):
//   window.__caveMock.orders("ok" | "fail" | "empty" | "forbidden" | "detailfail") — chế độ (localStorage, qua reload)
//   window.__caveMock.resetOrders()                  — gieo lại dữ liệu
//   window.__caveMock.orderJson(username, id)        — JSON chi tiết đúng như người đó nhận (e2e kiểm key unit_cost)
//
// ---- S12/S13 (lô L8) — theo contract THỰC TẾ BE ở 03-dev-notes.md "Lô L8 — S12, S13 (BE)" ----
//   GET  /api/sales/payments/?resolution_status=OPEN|RESOLVED&match_status=&page=     (20 dòng/trang, mới → cũ)
//   GET  /api/sales/payments/{id}/
//   POST /api/sales/payments/{id}/resolve[/]   {action: ATTACH_TO_ORDER, order_id, note} | {action: CONFIRM_ORDER, note}
//   POST /api/sales/refunds/create[/]          {payment_transaction, amount, reason, request_id, acknowledge_duplicate_warning?}
//   POST /api/sales/payments/record-late/      {bank_txn_id, amount, received_at, order_code?, acknowledge_possible_duplicate?}  (#15, xem khối "#15" bên dưới)
// Hàng chờ = mọi giao dịch có `resolution_status` (UNDERPAID/ORPHAN/UNMATCHED/OVERPAID lúc ghi). Webhook MATCHED không vào.
// Luật mock (giả định FE, BE chốt thì chép lại):
//  - Cần sales.confirm_payment_manual (thiếu → 403, kiểm TRƯỚC khi tra giao dịch) — Quản lý/NV kho 403 (S12-AC7).
//  - available_actions (khoản OPEN): UNMATCHED → attach_to_order; UNDERPAID + đơn Giữ chỗ + tổng đã trả ĐỦ (giả định 1 BE)
//    → confirm_order; mọi loại còn tiền hoàn được (BR-HT-04) + sales.create_refund → refund. Khoản RESOLVED → [].
//    Tổng đã trả = MATCHED + UNDERPAID, TRỪ giao dịch đang có phiếu hoàn tiền chưa Thất bại (Q9 BE).
//  - ATTACH_TO_ORDER: chỉ UNMATCHED; đơn Tự huỷ → BR-TT-05; đơn khác Giữ chỗ → 400 (tạm); đủ tiền (cộng các khoản đã nhận
//    của đơn) → đơn PROCESSING như S11-AC1, khoản RESOLVED/ATTACHED (khoản thiếu cũ của đơn → CONFIRMED); chưa đủ → khoản
//    thành UNDERPAID của đơn, VẪN OPEN.
//  - CONFIRM_ORDER: chỉ UNDERPAID; đơn Tự huỷ/Huỷ → BR-TT-05; tổng MATCHED+UNDERPAID < tổng đơn → BR-TT-09 (S12-AC4);
//    đủ → PROCESSING, MỌI khoản UNDERPAID của đơn RESOLVED/CONFIRMED (S12-AC3). Đã RESOLVED → 400 (S12-AC6).
//  - refunds/create: thiếu create_refund → 403; gắn payment_transaction mà thiếu confirm_payment_manual → 403 (S13-AC6);
//    gửi cả hai nguồn / thiếu cả hai → BR-HT-01; vượt số còn hoàn (không tính phiếu FAILED) → BR-HT-04; request_id không phải
//    UUID → BR-HT-01; cùng request_id → 200 phiếu cũ + duplicate:true.
//    Phiếu PENDING, khoản vẫn OPEN (S13-AC1). Xác nhận phiếu (S16, chưa có màn) giả lập bằng __caveMock.confirmRefund.
// Công cụ thử:
//   window.__caveMock.payments("ok" | "fail" | "empty" | "forbidden")  — chế độ hàng chờ (localStorage)
//   window.__caveMock.expireOrder(id)                 — đơn tự huỷ "trong lúc chờ" (S12-AC5)
//   window.__caveMock.confirmRefund(refundId, ref)    — giả lập S16: phiếu REFUNDED → khoản RESOLVED/REFUNDED (S13-AC2)
//   window.__caveMock.queueJson(username)             — JSON hàng chờ OPEN đúng như người đó nhận
//   window.__caveMock.flagDuplicate(paymentId)        — #15: gắn nhãn nghi trùng cho khoản (như webhook về sau khi màn đã mở)

import { ENUMS } from "@/shared/lib/enums";
import type { MockHandler, MockRequest, MockResponse, Paginated } from "@/shared/lib/http";
import { beError } from "@/shared/lib/beErrors.mock";
import { hasLimitedCourierScope, type CustomerHiddenReason } from "@/shared/lib/personalData";
import { MOCK_UNAUTHORIZED, mockRequireUser, mockUsers, mockPermsOf } from "@/features/auth/mock";
import type { Me } from "@/features/auth/types";
import { money as formatMoney } from "@/shared/lib/format";
import { isDeliveryFinished } from "@/shared/lib/orderCompletion";
import { drainDeliveryOutcomes, publishOrderCancelled } from "@/shared/lib/orderLink.mock";
import { enrichMockOrderDetail } from "./orderDetailModel";
import type {
  ConfirmPaymentResult,
  OrderAllocation,
  OrderDetail,
  OrderListItem,
  OrderPayment,
  OrderRefund,
  OrderStatus,
  OrderTimelineEntry,
  PaymentQueueItem,
  QueueRefund,
  RecordLatePaymentResult,
  RefundQueueItem,
  ResolveResult,
} from "./types";

const STORE_KEY = "cave_erp_mock_orders";
const MODE_KEY = "cave_erp_mock_orders_mode";
const QUEUE_MODE_KEY = "cave_erp_mock_payments_mode";
const RESEED_MS = 25 * 60_000;
const TTL_MIN = 30;
const PAGE_SIZE = 20;
const PERM_VIEW = "sales.view_salesorder";
const PERM_CONFIRM = "sales.confirm_payment_manual";
const PERM_CANCEL = "sales.cancel_paid_order";
const PERM_REFUND = "sales.create_refund";
const PERM_COST = "inventory.view_costprice";
const PERM_VIEW_REFUND = "sales.view_refund";
const PERM_VIEW_CUSTOMER = "sales.view_customer_list";
const PERM_CONFIRM_REFUND = "sales.confirm_refund";
const REFUND_MODE_KEY = "cave_erp_mock_refunds_mode";
/** "completion" = bộ 7 đơn mẫu của S6-AC1 (1 giữ chỗ · 2 đang xử lý · 3 hoàn tất · 1 huỷ). Đặt rồi xoá khoá kho mock để gieo lại. */
const DATASET_KEY = "cave_erp_mock_orders_dataset";

/** Giao dịch trong kho mock: field nội bộ (người xác nhận tay, xử lý hàng chờ, nội dung CK) — BE chỉ trả một phần. */
type Pay = OrderPayment & {
  actor?: string;
  content?: string;
  /** Có key = giao dịch từng vào hàng chờ (S12). */
  resolution_status?: "OPEN" | "RESOLVED";
  resolution?: "ATTACHED" | "CONFIRMED" | "REFUNDED" | null;
  resolved_by?: string | null;
  resolved_at?: string | null;
  resolution_note?: string;
  /** #15: nhãn nghi trùng (BR-TT-15 / BR-TT-18); rỗng/thiếu = không nghi. */
  duplicate_warning?: string;
};
/**
 * Phiếu hoàn tiền gắn `payment_transaction` (S13). S16 bổ sung: người lập/xác nhận (ID số — giả định dev BE #5, chưa đổi
 * thành username), lúc lập/xác nhận, lý do thất bại.
 */
type MockRefund = QueueRefund & {
  txnId: number;
  reason: string;
  request_id: string;
  created_by: number;
  confirmed_by: number | null;
  created_at: string;
  confirmed_at: string | null;
  failure_reason: string;
};
/** Phiếu hoàn tiền gắn `sales_invoice` (S15) — sống trong `Order.refunds`; field nội bộ, `detail()` chỉ lộ phần công khai. */
type MockOrderRefund = OrderRefund & {
  is_partial: boolean;
  reason: string;
  request_id: string;
  created_by: number;
  confirmed_by: number | null;
  created_at: string;
  confirmed_at: string | null;
  failure_reason: string;
};

type Line = { item_code: string; item_name: string; qty: number; price: number; discount: number; batches: [string, number, number][] };
type Delivery = {
  id: number;
  code: string;
  status: string;
  assigned_to: number | null;
  failed_attempts: number;
  /** Mốc kết thúc (COMPLETED) — nguồn tính cửa sổ xem dữ liệu khách của NV giao (SR-PII-02). */
  completed_at?: string;
};
type Order = {
  id: number;
  code: string;
  status: OrderStatus;
  customer: { name: string; phone: string; address: string };
  created_at: string;
  reserved_until: string | null;
  lines: Line[];
  invoice: { id: number; code: string; issued_at: string } | null;
  /** `actor` = tên người xác nhận tay (nội bộ mock, không trả ra) — nguồn `actor_display` của timeline. */
  payments: Pay[];
  delivery: Delivery | null;
  refunds: MockOrderRefund[];
  needs_attention: boolean;
  /** S14: có sau khi huỷ — dùng để dựng dòng thời gian đúng lý do/giờ huỷ thật. */
  cancelReasonLabel?: string;
  /** Mã lý do huỷ (BE `reasons.py`): nguồn của cột "Lý do" ở danh sách. */
  cancelReasonCode?: string;
  cancelledAt?: string;
  /** Ghi chú huỷ đã qua kiểm BR-GH-19; `detail()` trả ra `cancel_note` (che theo `piiHidden`). */
  cancelNote?: string;
  cancelStockRestored?: boolean;
  /** Phiếu giao đã Giao thất bại trước khi bị huỷ (GIVE_UP_AFTER_FAILED) — giữ lại vì `delivery.status` bị ghi đè thành CANCELLED. */
  cancelFromFailedDelivery?: boolean;
};
type Txn = { orderId: number; result: ConfirmPaymentResult };
type Store = {
  seededAt: number;
  orders: Order[];
  txns: Record<string, Txn>;
  seq: number;
  /** S12: tiền về không khớp đơn nào (chưa gắn). */
  unmatched: Pay[];
  /** S13: phiếu hoàn tiền gắn giao dịch (không hoá đơn). */
  txnRefunds: MockRefund[];
  /** Đã áp ít nhất một kết quả giao hàng từ mock Giao hàng (kho nối `orderLink.mock.ts`). */
  linked?: boolean;
};

const ORDER_LABEL: Record<OrderStatus, string> = {
  BOOKED: "Giữ chỗ",
  PAID: "Đã thanh toán",
  PROCESSING: "Đang xử lý",
  COMPLETED: "Hoàn tất",
  CANCELLED: "Đã huỷ",
  AUTO_CANCELLED: "Hết giờ giữ chỗ",
};

// [mã, tên, giá bán/kg, lô, giá vốn/kg]
const ITEMS: [string, string, number, string, number][] = [
  ["TOM-SU-1", "Tôm sú loại 1", 270000, "TOM-SU-1-260920-AB12C", 180000],
  ["CA-THU-PL", "Cá thu phi lê", 260000, "CA-THU-PL-260914-CT01", 182000],
  ["MUC-LA", "Mực lá câu", 320000, "MUC-LA-260915-MU02", 236500],
  ["CA-BOP", "Cá bớp cắt khúc", 230000, "CA-BOP-260917-CB01", 158000],
  ["GHE-XANH", "Ghẹ xanh", 380000, "GHE-XANH-260918-GX01", 265000],
  ["CA-HONG", "Cá hồng đỏ", 210000, "CA-HONG-260918-CH01", 142500],
  ["CA-NGU", "Cá ngừ đại dương loin", 290000, "CA-NGU-260919-CN01", 205000],
];
// Lô khác cùng mặt hàng — để có đơn phân bổ 2 lô (BR-BH-06).
const OLD_BATCH: Record<string, [string, number]> = {
  "TOM-SU-1": ["TOM-SU-1-260912-ZX09A", 176000],
  "CA-BOP": ["CA-BOP-260910-CB00", 151000],
};

const CUSTOMERS: [string, string, string][] = [
  ["Chị Hoa", "0901234567", "12 Lê Lợi, Vũng Tàu"],
  ["Anh Minh", "0912345678", "45 Trần Phú, Vũng Tàu"],
  ["Cô Lan", "0938765432", "8 Hoàng Hoa Thám, Vũng Tàu"],
  ["Anh Khoa", "0977111222", "102 Nguyễn An Ninh, Vũng Tàu"],
  ["Chị Thảo", "0983456123", "27 Bà Triệu, Vũng Tàu"],
  ["Khách lẻ", "0868554561", "Chung cư Vũng Tàu Centre Point, tháp B, tầng 12, căn hộ 1208, 1 Lê Hồng Phong, Phường 7, TP Vũng Tàu"],
  ["Bác Tư", "0703999888", "3 Thùy Vân, Vũng Tàu"],
  ["Chị Ngọc Ánh", "0945222333", "66 Lý Thường Kiệt, Vũng Tàu"],
];

// Kịch bản trạng thái theo thứ tự đơn MỚI → CŨ (45 đơn). Phần tử: [trạng thái, phút trước, ghi chú kịch bản]
// Phần tử đầu: trạng thái đơn, hoặc "DELIVERY" = đơn đã có phiếu giao — khi đó trạng thái đơn KHÔNG khai ở đây mà suy từ trạng thái
// phiếu theo luật dùng chung BR-BH-18 (`isDeliveryFinished`), phiếu do ghi chú kịch bản quyết định (S6-AC8, không gán cứng).
type PlanKind = OrderStatus | "DELIVERY";
type Plan = [PlanKind, number, string?];
const PLAN: Plan[] = [
  ["BOOKED", 10, "hoa"], // id 101 — DH mẫu của contract
  ["BOOKED", 27, "soon"], // còn ~3 phút giữ chỗ
  ["AUTO_CANCELLED", 55],
  ["DELIVERY", 80, "preparing"],
  ["PAID", 95],
  ["BOOKED", 18, "under"],
  ["DELIVERY", 150, "delivering"],
  ["DELIVERY", 200, "failed"],
  ["DELIVERY", 260],
  ["CANCELLED", 320, "refund-pending"],
];

// SR-PII-02: hai đơn đã giao xong 10–11 ngày trước → người có phạm vi giao hạn chế thấy tên/SĐT/địa chỉ = null:
// đơn 143 gán cho giao1 (id 4, chỉ delivery_staff), đơn 142 gán cho cs2 (id 12, customer_service + delivery_staff).
// Đặt vào chỗ hai đơn cũ COMPLETED (42, 41) để tổng số đơn (45) và các id khác không đổi.
const OLD_COURIER_PLANS: Record<number, Plan> = {
  42: ["DELIVERY", 10 * 24 * 60, "old-giao1"],
  41: ["DELIVERY", 11 * 24 * 60, "old-cs2"],
};
/** Bộ đơn mẫu S6-AC1 (mới → cũ). Hai đơn Hoàn tất đầu có phiếu giao đã xong; đơn `refunded` có phiếu hoàn Đã hoàn 200.000 + Chờ hoàn 100.000 (S7-AC5). */
const PLAN_COMPLETION: Plan[] = [
  ["BOOKED", 10, "sample"],
  ["DELIVERY", 80, "delivering"], // phiếu Đang giao
  ["DELIVERY", 140, "failed"], // phiếu Giao thất bại
  ["DELIVERY", 200, "refunded"],
  ["DELIVERY", 260],
  ["DELIVERY", 320],
  ["CANCELLED", 400],
];
/** Trạng thái phiếu giao theo ghi chú kịch bản; không ghi chú nào khớp thì phiếu đã giao xong. */
const DELIVERY_BY_TAG: Record<string, string> = { preparing: "PREPARING", delivering: "DELIVERING", failed: "FAILED" };
const OLD_COURIER_BY_TAG: Record<string, number> = { "old-giao1": 4, "old-cs2": 12 };
/** Số ngày NV giao còn xem được dữ liệu khách của phiếu đã kết thúc (BE `DELIVERY_PII_RECENT_DAYS`, mặc định 7). */
const PII_RECENT_DAYS = 7;

function pad(n: number, w = 2): string {
  return String(n).padStart(w, "0");
}
/** ISO có múi +07:00 như BE (Asia/Ho_Chi_Minh). */
function isoVN(ms: number): string {
  const d = new Date(ms + 7 * 3600_000);
  return `${d.getUTCFullYear()}-${pad(d.getUTCMonth() + 1)}-${pad(d.getUTCDate())}T${pad(d.getUTCHours())}:${pad(
    d.getUTCMinutes(),
  )}:${pad(d.getUTCSeconds())}+07:00`;
}
function dayVN(iso: string): string {
  return iso.slice(0, 10);
}
function yymmdd(iso: string): string {
  return iso.slice(2, 4) + iso.slice(5, 7) + iso.slice(8, 10);
}
/** Đuôi mã kiểu BE (hex in hoa), tất định theo số. */
function hex(n: number, w: number): string {
  return ((n * 2654435761) >>> 0).toString(16).toUpperCase().padStart(8, "0").slice(0, w);
}
function money(n: number): string {
  return String(Math.round(n));
}
function kgStr(n: number): string {
  return n.toFixed(3);
}

function lineTotal(l: Line): number {
  return l.qty * l.price - l.discount;
}
function orderTotal(o: Order): number {
  return o.lines.reduce((s, l) => s + lineTotal(l), 0);
}

function makeLines(i: number): Line[] {
  const count = 1 + (i % 3);
  const out: Line[] = [];
  for (let k = 0; k < count; k++) {
    const [code, name, price, batch, cost] = ITEMS[(i * 2 + k * 3) % ITEMS.length];
    if (out.some((l) => l.item_code === code)) continue;
    const qty = [2, 1.5, 0.5, 3, 1, 2.5][(i + k) % 6];
    const old = OLD_BATCH[code];
    const batches: [string, number, number][] =
      old && qty >= 2 ? [[old[0], 0.5, old[1]], [batch, qty - 0.5, cost]] : [[batch, qty, cost]];
    out.push({ item_code: code, item_name: name, qty, price, discount: k === 1 && i % 4 === 0 ? 20000 : 0, batches });
  }
  return out;
}

function seed(): Store {
  const now = Date.now();
  const orders: Order[] = [];
  let payId = 800;
  let invId = 40;
  let delId = 20;
  let refId = 3;
  const txns: Record<string, Txn> = {};
  const sample = dataset() === "completion";
  const count = sample ? PLAN_COMPLETION.length : 45;
  for (let i = 0; i < count; i++) {
    const plan: Plan = sample
      ? PLAN_COMPLETION[i]
      : PLAN[i] ||
      (() => {
        // Đơn cũ hơn: rải 1–20 ngày trước, chủ yếu hoàn tất, xen huỷ / tự huỷ.
        const st: PlanKind = i % 9 === 0 ? "AUTO_CANCELLED" : i % 11 === 0 ? "CANCELLED" : "DELIVERY";
        return [st, 360 + (i - PLAN.length) * 610 + (i % 5) * 37];
      })();
    const [kind, minutesAgo, tag] = (!sample && OLD_COURIER_PLANS[i]) || plan;
    // Trạng thái phiếu quyết định trạng thái đơn (BR-BH-18), không gán cứng.
    const deliveryStatus = kind === "DELIVERY" ? DELIVERY_BY_TAG[tag ?? ""] ?? "COMPLETED" : null;
    const status: OrderStatus = deliveryStatus ? (isDeliveryFinished([deliveryStatus]) ? "COMPLETED" : "PROCESSING") : (kind as OrderStatus);
    const id = 101 + i;
    const createdMs = now - minutesAgo * 60_000;
    const created = isoVN(createdMs);
    const cust = tag === "hoa" ? CUSTOMERS[0] : CUSTOMERS[1 + (i % (CUSTOMERS.length - 1))];
    const lines: Line[] =
      tag === "refunded"
        ? [{ item_code: "TOM-SU-1", item_name: "Tôm sú loại 1", qty: 2, price: 270000, discount: 0, batches: [["TOM-SU-1-260920-AB12C", 2, 180000]] }]
        : tag === "hoa"
        ? [{ item_code: "TOM-SU-1", item_name: "Tôm sú loại 1", qty: 2, price: 270000, discount: 0, batches: [["TOM-SU-1-260920-AB12C", 2, 180000]] }]
        : makeLines(i);
    const o: Order = {
      id,
      code: `SO${yymmdd(created)}-${hex(id, 6)}`,
      status,
      customer: { name: cust[0], phone: cust[1], address: cust[2] },
      created_at: created,
      reserved_until: isoVN(createdMs + TTL_MIN * 60_000), // BE giữ mốc này cả sau khi đơn đã trả tiền
      lines,
      invoice: null,
      payments: [],
      delivery: null,
      refunds: [],
      needs_attention: false,
    };
    const total = orderTotal(o);
    if (status === "PAID" || status === "PROCESSING" || status === "COMPLETED" || status === "CANCELLED") {
      const paidAt = isoVN(createdMs + 6 * 60_000);
      const txn = `FT26267${pad(id, 5)}`;
      o.payments.push({ id: ++payId, bank_txn_id: txn, amount: money(total), match_status: "MATCHED", received_at: paidAt, source: "WEBHOOK" });
      txns[txn] = { orderId: id, result: { result: "PAID", duplicate: false, order_status: "PROCESSING" } };
      // Đơn Đã thanh toán cũng có hoá đơn (BR-TT: hoá đơn phát hành ngay khi đủ tiền) để có thể huỷ / hoàn theo ED-09-AC3.
      o.invoice = { id: ++invId, code: `INV${yymmdd(created)}-${hex(invId * 7, 6)}`, issued_at: isoVN(createdMs + 6 * 60_000 + 20_000) };
    }
    if (deliveryStatus) {
      const assigned = tag && OLD_COURIER_BY_TAG[tag] ? OLD_COURIER_BY_TAG[tag] : tag === "preparing" ? 4 : tag === "delivering" ? 7 : tag === "failed" ? 4 : status === "COMPLETED" ? [4, 7, 3][i % 3] : null;
      const dStatus = deliveryStatus;
      o.delivery = {
        id: ++delId,
        code: `GH-${o.invoice!.code}-${hex(delId * 13, 5)}`,
        status: dStatus,
        assigned_to: assigned,
        failed_attempts: tag === "failed" ? 1 : 0,
        ...(dStatus === "COMPLETED" ? { completed_at: isoVN(createdMs + 3 * 3600_000) } : {}),
      };
      if (tag === "failed") o.needs_attention = true;
    }
    if (tag === "refunded") {
      // S7-AC5: đơn Hoàn tất đã có hai phiếu hoàn — Đã hoàn 200.000 và Chờ hoàn 100.000. Chip đơn vẫn là Hoàn tất (BR-BH-20).
      for (const [amount, done] of [[200000, true], [100000, false]] as const) {
        o.refunds.push({
          id: ++refId,
          amount: money(amount),
          status: done ? "REFUNDED" : "PENDING",
          bank_txn_ref: done ? `HT26267${pad(refId, 4)}` : "",
          is_partial: true,
          reason: "Khách trả bớt hàng",
          request_id: `seed-order-refund-${refId}`,
          created_by: 1,
          confirmed_by: done ? 1 : null,
          created_at: isoVN(createdMs + 5 * 3600_000),
          confirmed_at: done ? isoVN(createdMs + 6 * 3600_000) : null,
          failure_reason: "",
        });
      }
    }
    if (status === "CANCELLED") {
      const pending = tag === "refund-pending";
      o.refunds.push({
        id: ++refId,
        amount: money(total),
        status: pending ? "PENDING" : "REFUNDED",
        bank_txn_ref: pending ? "" : `HT26267${pad(refId, 4)}`,
        is_partial: false,
        reason: CANCEL_REASON,
        request_id: `seed-order-refund-${refId}`,
        created_by: 1,
        confirmed_by: pending ? null : 1,
        created_at: isoVN(createdMs + 30 * 60_000),
        confirmed_at: pending ? null : isoVN(createdMs + 90 * 60_000),
        failure_reason: "",
      });
    }
    if (tag === "under") {
      // Khách đã chuyển thiếu một lần (webhook ghi UNDERPAID).
      const txn = "FT2626700002";
      o.payments.push({
        id: ++payId,
        bank_txn_id: txn,
        amount: money(total - 100000),
        match_status: "UNDERPAID",
        received_at: isoVN(createdMs + 4 * 60_000),
        source: "WEBHOOK",
        content: `${o.code} chuyen khoan`,
        resolution_status: "OPEN",
      });
      txns[txn] = {
        orderId: id,
        result: { result: "UNDERPAID", duplicate: false, order_status: "BOOKED", paid_total: money(total - 100000), missing: "100000" },
      };
      o.needs_attention = true;
    }
    // S12 — thêm vài khoản lệch trên đơn CŨ (không đụng đơn 101–110 mà e2e S10/S11 bám).
    if (id === 119 && status === "AUTO_CANCELLED") {
      // Tiền về 12′ sau khi đơn tự huỷ (BR-TT-05) — webhook ghi ORPHAN.
      const txn = "FT2626700019";
      o.payments.push({
        id: ++payId, bank_txn_id: txn, amount: money(total), match_status: "ORPHAN",
        received_at: isoVN(createdMs + (TTL_MIN + 12) * 60_000), source: "WEBHOOK", content: `${o.code} thanh toan`, resolution_status: "OPEN",
      });
      txns[txn] = { orderId: id, result: { result: "ORPHAN", duplicate: false, order_status: "AUTO_CANCELLED" } };
    }
    if (id === 113 && status === "COMPLETED") {
      // P5: khách chuyển lần hai cho đơn đã thanh toán → "chuyển thừa", vào hàng chờ để Chủ hoàn.
      const txn = "FT2626700013";
      o.payments.push({
        id: ++payId, bank_txn_id: txn, amount: "150000", match_status: "OVERPAID",
        received_at: isoVN(createdMs + 40 * 60_000), source: "WEBHOOK", content: `${o.code} ck lan 2`, resolution_status: "OPEN",
      });
      txns[txn] = { orderId: id, result: { result: "OVERPAID", duplicate: false, order_status: "COMPLETED" } };
    }
    if (id === 128 && status === "AUTO_CANCELLED") {
      // Lịch sử: khoản về sau khi đơn tự huỷ, đã hoàn xong (RESOLVED/REFUNDED).
      const txn = "FT2626700028";
      o.payments.push({
        id: 870, bank_txn_id: txn, amount: money(total), match_status: "ORPHAN",
        received_at: isoVN(createdMs + (TTL_MIN + 5) * 60_000), source: "WEBHOOK", content: `${o.code}`,
        resolution_status: "RESOLVED", resolution: "REFUNDED", resolved_by: "Lộc",
        resolved_at: isoVN(createdMs + 26 * 3600_000), resolution_note: "Đã chuyển trả khách",
      });
      txns[txn] = { orderId: id, result: { result: "ORPHAN", duplicate: false, order_status: "AUTO_CANCELLED" } };
    }
    orders.push(o);
  }
  // S12 — tiền về không khớp đơn nào (UNMATCHED). Khoản 1 bằng đúng tổng đơn 101 của Chị Hoa (540.000 ₫) → S12-AC2.
  const unmatched: Pay[] = [
    {
      id: 880, bank_txn_id: "FT2626700091", amount: "540000", match_status: "UNMATCHED",
      received_at: isoVN(now - 6 * 60_000), source: "WEBHOOK", content: "CHI HOA CK TIEN TOM", resolution_status: "OPEN",
    },
    {
      id: 881, bank_txn_id: "FT2626700092", amount: "185000", match_status: "UNMATCHED",
      received_at: isoVN(now - 2 * 86_400_000 - 3 * 3600_000), source: "WEBHOOK", content: "chuyen tien", resolution_status: "OPEN",
    },
  ];
  txns["FT2626700091"] = { orderId: 0, result: { result: "UNMATCHED", duplicate: false, order_status: "" } };
  txns["FT2626700092"] = { orderId: 0, result: { result: "UNMATCHED", duplicate: false, order_status: "" } };
  const txnRefunds: MockRefund[] = [
    {
      id: 30, txnId: 870, amount: "0", status: "REFUNDED", bank_txn_ref: "HT2626700028",
      reason: "Tiền về sau khi đơn tự huỷ", request_id: "seed-30",
      created_by: 1, confirmed_by: 1, created_at: isoVN(now - 20 * 3600_000), confirmed_at: isoVN(now - 19 * 3600_000), failure_reason: "",
    },
  ];
  const o128 = orders.find((x) => x.id === 128);
  if (o128) txnRefunds[0].amount = money(orderTotal(o128));
  // S16: một phiếu Thất bại sẵn có để thử "Thử lại" ngay khi mở màn (BR-HT-09).
  txnRefunds.push({
    id: 31, txnId: 881, amount: "80000", status: "FAILED", bank_txn_ref: "",
    reason: "Tiền không khớp đơn nào", request_id: "seed-31",
    created_by: 1, confirmed_by: null, created_at: isoVN(now - 3 * 3600_000), confirmed_at: null, failure_reason: "Sai số tài khoản",
  });
  return { seededAt: now, orders, txns, seq: 60, unmatched, txnRefunds };
}

function dataset(): "default" | "completion" {
  try {
    return typeof window !== "undefined" && window.localStorage.getItem(DATASET_KEY) === "completion" ? "completion" : "default";
  } catch {
    return "default";
  }
}

function ss(): Storage | null {
  try {
    return typeof window === "undefined" ? null : window.sessionStorage;
  } catch {
    return null;
  }
}

let memory: Store | null = null;

/**
 * S6-AC8: áp kết quả giao hàng từ mock Giao hàng (kho nối `shared/lib/orderLink.mock.ts`) vào đơn cùng `id`. Trạng thái đơn lấy
 * từ kết quả đó (BR-BH-18, đã xét mọi phiếu cùng đơn ở bên Giao hàng); đơn chưa có phiếu hoặc đã huỷ thì bỏ qua.
 */
function applyDeliveryOutcomes(store: Store): boolean {
  let changed = false;
  for (const x of drainDeliveryOutcomes()) {
    const o = store.orders.find((n) => n.id === x.orderId);
    if (!o?.delivery || (o.status !== "PROCESSING" && o.status !== "COMPLETED") || x.deliveryStatus === "CANCELLED") continue;
    if (x.deliveryStatus === "FAILED" && o.delivery.status !== "FAILED") o.delivery.failed_attempts += 1;
    if (x.deliveryStatus === "COMPLETED" && o.delivery.status !== "COMPLETED") o.delivery.completed_at = isoVN(Date.now());
    o.delivery.status = x.deliveryStatus;
    o.status = x.orderStatus === "COMPLETED" ? "COMPLETED" : "PROCESSING";
    store.linked = true;
    changed = true;
  }
  return changed;
}

function load(): Store {
  const store = loadSeeded();
  if (applyDeliveryOutcomes(store)) save(store);
  return store;
}

function loadSeeded(): Store {
  if (memory && Date.now() - memory.seededAt < RESEED_MS) return memory;
  const raw = ss()?.getItem(STORE_KEY);
  if (raw) {
    try {
      const s = JSON.parse(raw) as Store;
      if (Date.now() - s.seededAt < RESEED_MS && Array.isArray(s.unmatched) && Array.isArray(s.txnRefunds)) {
        memory = s;
        return s;
      }
    } catch {
      /* hỏng → gieo lại */
    }
  }
  memory = seed();
  save(memory);
  return memory;
}
function save(s: Store): void {
  memory = s;
  try {
    ss()?.setItem(STORE_KEY, JSON.stringify(s));
  } catch {
    /* bỏ qua */
  }
}

type Mode = "ok" | "fail" | "empty" | "forbidden" | "detailfail";
function mode(): Mode {
  try {
    const v = typeof window === "undefined" ? null : window.localStorage.getItem(MODE_KEY);
    return v === "fail" || v === "empty" || v === "forbidden" || v === "detailfail" ? v : "ok";
  } catch {
    return "ok";
  }
}

// ---------- Nhãn BE (TextChoices) + dòng thời gian ----------
const DELIVERY_LABEL: Record<string, string> = {
  PREPARING: "Đang soạn hàng",
  READY: "Chờ lấy hàng",
  DELIVERING: "Đang giao",
  COMPLETED: "Đã giao",
  FAILED: "Giao thất bại",
  CANCELLED: "Đã huỷ theo đơn",
};
const CANCEL_REASON_CODES = new Set(["CUSTOMER_CHANGED_MIND", "DAMAGED_WHEN_PACKING", "GIVE_UP_AFTER_FAILED", "OTHER"]);
const MATCH_LABEL: Record<string, string> = {
  MATCHED: "Khớp đơn",
  UNDERPAID: "Chuyển thiếu",
  ORPHAN: "Về sau khi đơn đã huỷ",
  UNMATCHED: "Không khớp đơn",
  OVERPAID: "Chuyển thừa",
};
const SOURCE_LABEL: Record<string, string> = { WEBHOOK: "Ngân hàng báo", MANUAL: "Xác nhận tay" };
const REFUND_LABEL: Record<string, string> = Object.fromEntries(Object.entries(ENUMS.refundStatus).map(([k, v]) => [k, v.label]));
const SYSTEM = "Hệ thống";
const CANCEL_REASON = "Khách đổi ý";

/** Như BE `fold_text`: bỏ dấu, đ→d, không phân biệt hoa thường. */
function fold(v: string): string {
  return v.normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/đ/g, "d").replace(/Đ/g, "D").toLowerCase();
}

function courierName(id: number | null): string {
  if (id == null) return SYSTEM;
  const u = mockUsers().find((x) => x.id === id);
  return u ? u.display_name || u.username : SYSTEM;
}

/** Dựng `timeline` theo đúng cách BE ghép (chứng từ + AuditLog), `at` tăng dần, cùng giờ giữ thứ tự nghiệp vụ. */
function timelineOf(o: Order): OrderTimelineEntry[] {
  const out: OrderTimelineEntry[] = [];
  const at = (iso: string, plusMin: number) => isoVN(new Date(iso).getTime() + plusMin * 60_000);
  out.push({ at: o.created_at, kind: "order_placed", label: `Khách đặt đơn ${o.code} (${beVnd(orderTotal(o))})`, actor_display: SYSTEM });
  o.payments.forEach((p) => {
    if (!p.received_at) return;
    out.push({
      at: p.received_at,
      kind: "payment_received",
      label: `Nhận ${beVnd(p.amount)} · ${SOURCE_LABEL[p.source || "WEBHOOK"]} · ${MATCH_LABEL[p.match_status]} (mã GD ${p.bank_txn_id})`,
      actor_display: p.source === "MANUAL" ? p.actor || SYSTEM : SYSTEM,
    });
  });
  // W39: dòng do AI làm (BE bật AI mới trả; giao diện tắt thì FE phải ẩn).
  out.push({ at: at(o.created_at, 1), kind: "ai_proposal_confirmed", label: "Duyệt đề xuất của trợ lý", actor_display: "AI của owner1" });
  if (o.invoice) out.push({ at: o.invoice.issued_at, kind: "invoice_issued", label: `Xuất hoá đơn ${o.invoice.code}`, actor_display: SYSTEM });
  const d = o.delivery;
  if (d && o.invoice) {
    const base = o.invoice.issued_at;
    out.push({ at: base, kind: "delivery_created", label: `Tạo phiếu giao ${d.code} (Đang soạn hàng)`, actor_display: SYSTEM });
    const who = courierName(d.assigned_to);
    // Chỉ những phiếu THỰC SỰ đi qua Đang giao mới có hai bước chuyển đầu (Giao thất bại/Hoàn tất luôn đi qua đó;
    // huỷ trực tiếp từ Soạn hàng/Chờ lấy — BR-GH-07 chặn huỷ khi Đang giao — thì KHÔNG, trừ khi huỷ sau khi đã thất bại).
    const wentThroughDelivering = d.status === "FAILED" || d.status === "COMPLETED" || o.cancelFromFailedDelivery;
    const steps: [number, OrderTimelineEntry["kind"], string][] = [];
    if (wentThroughDelivering) {
      steps.push([8, "delivery_status", `Phiếu giao ${d.code}: Đang soạn hàng → Chờ lấy hàng`]);
      steps.push([15, "delivery_status", `Phiếu giao ${d.code}: Chờ lấy hàng → Đang giao`]);
    }
    if (d.status === "FAILED" || o.cancelFromFailedDelivery) {
      steps.push([40, "delivery_failed", `Giao thất bại lần ${d.failed_attempts || 1} (${d.code})`]);
    }
    if (d.status === "COMPLETED") {
      const label = o.status === "COMPLETED" ? `Đã giao — đơn hoàn tất (${d.code})` : `Giao hàng thành công (${d.code})`;
      steps.push([45, "delivered", label]);
    }
    steps.forEach(([m, kind, label]) => out.push({ at: at(base, m), kind, label, actor_display: who }));
  }
  if (o.status === "AUTO_CANCELLED" && o.reserved_until) {
    out.push({ at: o.reserved_until, kind: "auto_cancelled", label: "Tự huỷ vì quá hạn giữ chỗ, đã nhả hàng giữ", actor_display: SYSTEM });
  }
  if (o.status === "CANCELLED" && o.invoice) {
    // Đơn huỷ qua nút thật (S14) có cancelReasonLabel/cancelledAt riêng; đơn CANCELLED gieo sẵn (seed lịch sử) thì ghép tạm.
    const reasonLabel = o.cancelReasonLabel || CANCEL_REASON;
    const when = o.cancelledAt || at(o.invoice.issued_at, 30);
    const restored = o.cancelStockRestored ?? true;
    const restoreText = restored ? "hoàn hàng về lô gốc" : "KHÔNG hoàn kho (đã giao thất bại — chờ duyệt hàng hoàn)";
    out.push({ at: when, kind: "cancelled", label: `Huỷ đơn, ${restoreText} — lý do: ${reasonLabel}`, actor_display: "Lộc" });
    // Lô 4 SR-13/14 (BE `orders/timeline.py`): huỷ đơn đã xuất hoá đơn → chứng từ đảo doanh thu `DC-<mã hoá đơn>`, số tiền = tổng đơn.
    out.push({
      at: when,
      kind: "credit_note_issued",
      label: `Lập phiếu trừ doanh thu DC-${o.invoice.code} (${beVnd(orderTotal(o))})`,
      actor_display: "Lộc",
    });
  } else if (o.status === "CANCELLED" && !o.invoice) {
    // OS-2 (02b §4.4): huỷ đơn chuyển thiếu đang giữ chỗ — nhả giữ chỗ, không có hoá đơn nên không có chứng từ đảo doanh thu.
    const reasonLabel = o.cancelReasonLabel || CANCEL_REASON;
    const when = o.cancelledAt || at(o.created_at, 30);
    out.push({ at: when, kind: "cancelled", label: `Huỷ đơn chuyển thiếu, đã nhả hàng giữ — lý do: ${reasonLabel}`, actor_display: "Lộc" });
  }
  const storeForTimeline = memory;
  const paymentRefunds = storeForTimeline
    ? storeForTimeline.txnRefunds.filter((tr) => o.payments.some((p) => p.id === tr.txnId))
    : [];
  [...o.refunds, ...paymentRefunds].forEach((r) => {
    const who = courierName(r.created_by);
    out.push({
      at: r.created_at || o.created_at,
      kind: "refund_created",
      // Như BE Lô 3: không ghép `Refund.reason` (chữ tự do) vào nhãn dòng thời gian (bất biến 9).
      label: `Lập phiếu hoàn tiền ${beVnd(r.amount)}`,
      actor_display: who,
      doc: { type: "refund", id: r.id }, // BE Lô bổ sung A #2: mốc có chứng từ riêng
    });
    if (r.status === "REFUNDED") {
      out.push({ at: r.confirmed_at || r.created_at || o.created_at, kind: "refund_confirmed", label: `Đã hoàn tiền ${beVnd(r.amount)} (mã GD ${r.bank_txn_ref})`, actor_display: "Lộc" });
    }
  });
  // Sắp tăng dần theo giờ, giữ thứ tự chèn (= thứ tự nghiệp vụ) khi cùng giờ.
  return out.map((e, i) => ({ e, i })).sort((a, b) => a.e.at.localeCompare(b.e.at) || a.i - b.i).map((x) => x.e);
}

// ---------- Quyền + phạm vi ----------
const has = (me: Me, p: string) => me.permissions.includes(p);
function inScope(me: Me, o: Order): boolean {
  if (!hasLimitedCourierScope(me)) return true;
  return !!o.delivery && o.delivery.assigned_to === me.id;
}

/**
 * SR-PII-02: người có phạm vi giao hạn chế (delivery_staff không kèm chủ/quản lý/NV kho) không thấy dữ liệu khách của đơn có phiếu giao đã kết thúc quá 7 ngày.
 * Như BE: hết ngày lịch thứ N tính từ ngày kết thúc (giờ VN); phiếu chưa kết thúc (kể cả FAILED) luôn thấy.
 */
function piiHidden(me: Me, o: Order): boolean {
  if (!hasLimitedCourierScope(me) || !o.delivery) return false;
  const d = o.delivery;
  if (d.status !== "COMPLETED" && d.status !== "CANCELLED") return false;
  const endedDay = dayVN(d.completed_at || o.created_at);
  const cutoffDay = dayVN(isoVN(Date.now() - PII_RECENT_DAYS * 86_400_000));
  return endedDay < cutoffDay;
}

/**
 * §2.7 `customer_hidden_reason` như BE (`sales/customers/permissions.py`): không có V2 → "not_permitted" (đứng trước);
 * NV giao quá cửa sổ SR-PII-02 → "expired"; còn lại null.
 */
function hiddenReason(me: Me, o: Order): CustomerHiddenReason | null {
  if (!has(me, "sales.view_order_customer_info")) return "not_permitted";
  return piiHidden(me, o) ? "expired" : null;
}

/** Phiếu giao còn ở trạng thái huỷ được (Soạn hàng/Chờ lấy/Giao thất bại) — BE `_cancellable_delivery_status`. */
function cancellableDeliveryStatus(d: Delivery | null): boolean {
  return !d || d.status === "PREPARING" || d.status === "READY" || d.status === "FAILED";
}

/** Số tiền còn được hoàn của một đơn (BR-HT-04): tổng đơn trừ các phiếu hoàn tiền CHƯA Thất bại. */
function refundableOfOrderMock(o: Order): number {
  const refunded = o.refunds.filter((r) => r.status !== "FAILED").reduce((sum, r) => sum + Number(r.amount), 0);
  return Math.max(0, orderTotal(o) - refunded);
}

/** OS-2 (02b §4.1): các giao dịch MATCHED/UNDERPAID đang tính cho đơn (chưa hoàn, không có phiếu hoàn chưa thất bại). */
function countablePaymentsMock(o: Order, store: Store): Pay[] {
  return o.payments.filter(
    (p) =>
      (p.match_status === "MATCHED" || p.match_status === "UNDERPAID") &&
      p.resolution !== "REFUNDED" &&
      !store.txnRefunds.some((r) => r.txnId === p.id && r.status !== "FAILED"),
  );
}

/** OS-2 (02b §4.1): đơn BOOKED đã quá mốc giữ chỗ và đã có tiền về. */
function isHeldForPaymentMock(o: Order, store: Store, nowMs = Date.now()): boolean {
  if (o.status !== "BOOKED" || !o.reserved_until) return false;
  const expMs = Date.parse(o.reserved_until);
  if (Number.isNaN(expMs) || expMs >= nowMs) return false;
  return countablePaymentsMock(o, store).length > 0;
}

function actions(me: Me, o: Order): string[] {
  const out: string[] = [];
  // Lô bổ sung A #15: đơn Tự huỷ là đơn đã chết, không còn thao tác nào (kể cả xác nhận tiền).
  if (o.status === "AUTO_CANCELLED") return out;
  if (o.status === "BOOKED" && has(me, PERM_CONFIRM)) out.push("confirm_payment");
  // OS-2 (02b §4.4): đơn BOOKED có tiền về + cả sales.cancel_paid_order và sales.create_refund → cancel_underpaid.
  if (o.status === "BOOKED" && countablePaymentsMock(o, load()).length > 0 && has(me, PERM_CANCEL) && has(me, PERM_REFUND)) {
    out.push("cancel_underpaid");
  }
  if ((o.status === "PAID" || o.status === "PROCESSING") && o.invoice && cancellableDeliveryStatus(o.delivery) && has(me, PERM_CANCEL))
    out.push("cancel");
  if (o.invoice && refundableOfOrderMock(o) > 0 && has(me, PERM_REFUND)) out.push("create_refund");
  return out;
}

/** Nhãn cố định theo mã như BE `reasons.py` (không bao giờ chữ tự do). */
const REASON_LABEL: Record<string, string> = {
  AUTO_CANCELLED: "Hết giờ giữ chỗ",
  CUSTOMER_NO_TOP_UP: "Khách không chuyển bù",
  CUSTOMER_CHANGED_MIND: "Khách đổi ý",
  UNREACHABLE: "Không liên lạc được khách",
  DAMAGED_WHEN_PACKING: "Hàng hư lúc soạn hàng",
  GIVE_UP_AFTER_FAILED: "Giao thất bại, không giao lại",
  OTHER: "Lý do khác",
  UNDERPAID: "Chuyển thiếu tiền",
  DELIVERY_FAILED: "Giao thất bại",
};

function reasonOf(o: Order): { code: string; label: string } | null {
  let code: string | null = null;
  if (o.status === "AUTO_CANCELLED") code = "AUTO_CANCELLED";
  else if (o.status === "CANCELLED") code = o.cancelReasonCode || "CUSTOMER_CHANGED_MIND";
  else if (o.payments.some((p) => p.match_status === "UNDERPAID" && p.resolution_status === "OPEN")) code = "UNDERPAID";
  else if (o.delivery?.status === "FAILED") code = "DELIVERY_FAILED";
  return code ? { code, label: REASON_LABEL[code] ?? "Khác" } : null;
}

/** Id khách giả của mock = vị trí trong CUSTOMERS + 1 (BE lọc `customer=<id>`; id không bao giờ là SĐT/tên). */
function customerIdOf(o: Order): number {
  return CUSTOMERS.findIndex((c) => c[1] === o.customer.phone) + 1;
}

function listItem(me: Me, o: Order): OrderListItem {
  const reason = hiddenReason(me, o);
  const hidden = reason !== null;
  const store = load();
  return {
    id: o.id,
    code: o.code,
    status: o.status,
    status_label: ORDER_LABEL[o.status],
    customer_name: hidden ? null : o.customer.name,
    customer_phone: hidden ? null : o.customer.phone,
    customer_hidden_reason: reason,
    total_amount: money(orderTotal(o)),
    created_at: o.created_at,
    reserved_until: o.reserved_until,
    held_for_payment: isHeldForPaymentMock(o, store),
    delivery_status: o.delivery ? o.delivery.status : null,
    // Giả định 5 của BE L7 + S12: chỉ tính khoản lệch CÒN MỞ (khoản đã xử lý không còn cần chú ý).
    needs_attention: o.delivery?.status === "FAILED" || o.payments.some((p) => p.resolution_status === "OPEN"),
    reason: reasonOf(o),
  };
}

function detail(me: Me, o: Order): OrderDetail {
  const canCost = has(me, PERM_COST);
  const users = mockUsers();
  const courier = o.delivery?.assigned_to != null ? users.find((u) => u.id === o.delivery!.assigned_to) : undefined;
  const allocations: OrderAllocation[] = [];
  o.lines.forEach((l, idx) =>
    l.batches.forEach(([batch, qty, cost]) => {
      const a: OrderAllocation = { line_no: idx + 1, batch_id: batch, qty_kg: kgStr(qty) };
      if (canCost) a.unit_cost = money(cost); // thiếu quyền → KHÔNG có key (BR-PQ-15)
      allocations.push(a);
    }),
  );
  const store = load();
  const paymentRefunds = store.txnRefunds.filter((tr) => o.payments.some((p) => p.id === tr.txnId));
  const mergedRefunds = [...o.refunds, ...paymentRefunds];
  return {
    id: o.id,
    code: o.code,
    status: o.status,
    status_label: ORDER_LABEL[o.status],
    total_amount: money(orderTotal(o)),
    created_at: o.created_at,
    reserved_until: o.reserved_until,
    held_for_payment: isHeldForPaymentMock(o, store),
    customer: hiddenReason(me, o) ? { name: null, phone: null, address: null } : { ...o.customer },
    customer_hidden_reason: hiddenReason(me, o),
    cancel_note: hiddenReason(me, o) ? "" : o.cancelNote ?? "",
    lines: o.lines.map((l, idx) => ({
      no: idx + 1,
      item_code: l.item_code,
      item_name: l.item_name,
      qty_kg: kgStr(l.qty),
      unit_price: money(l.price),
      discount: money(l.discount),
      line_total: money(lineTotal(l)),
    })),
    allocations: o.status === "AUTO_CANCELLED" ? [] : allocations,
    invoice: o.invoice ? { ...o.invoice } : null,
    // Chỉ các key của contract S10 — field nội bộ (người xác nhận tay, hàng chờ S12) không trả ra.
    payments: o.payments.map((p) => ({
      id: p.id,
      bank_txn_id: p.bank_txn_id,
      amount: p.amount,
      match_status: p.match_status,
      match_status_label: MATCH_LABEL[p.match_status],
      received_at: p.received_at,
      source: p.source,
      source_label: p.source ? SOURCE_LABEL[p.source] : undefined,
    })),
    delivery: o.delivery
      ? {
          id: o.delivery.id,
          code: o.delivery.code,
          status: o.delivery.status,
          status_label: DELIVERY_LABEL[o.delivery.status],
          assigned_to: courier ? { id: courier.id, display_name: courier.display_name, phone: courier.phone } : null,
          failed_attempts: o.delivery.failed_attempts,
        }
      : null,
    // Chỉ lộ field công khai (contract S10) — reason/request_id/created_by/created_at/confirmed_at/failure_reason
    // là bookkeeping nội bộ cho S16, không nằm trong OrderRefund.
    refunds: mergedRefunds.map((r) => ({ id: r.id, amount: r.amount, status: r.status, status_label: REFUND_LABEL[r.status], bank_txn_ref: r.bank_txn_ref ?? "" })),
    refund_summary: {
      refunded_amount: money(mergedRefunds.filter((r) => r.status === "REFUNDED").reduce((s, r) => s + Number(r.amount), 0)),
      pending_amount: money(mergedRefunds.filter((r) => r.status === "PENDING").reduce((s, r) => s + Number(r.amount), 0)),
    },
    timeline: timelineOf(o),
    available_actions: actions(me, o),
    ...(has(me, "sales.view_privacy_consent")
      ? {
          privacy_consent:
            o.id % 2 === 0
              ? {
                  accepted_at: o.created_at,
                  policy_entry_id: 1,
                  policy_version: 1,
                  policy_version_id: 1,
                }
              : null,
        }
      : {}),
  };
}

// ---------- Handler ----------
function parsePath(path: string): { id: number | null; action: string | null; query: URLSearchParams } {
  const [p, q = ""] = path.split("?");
  const m = /^\/api\/sales\/orders\/(?:(\d+)\/(?:([a-z-]+)\/?)?)?$/.exec(p);
  return { id: m && m[1] ? Number(m[1]) : null, action: m && m[2] ? m[2] : null, query: new URLSearchParams(q) };
}

/** Chuỗi GET `?q=` chỉ được là đoạn mã: có dãy từ 9 chữ số, khoảng trắng hoặc ký tự ngoài ASCII (giống tên người) → 400 SEARCH_USE_POST (BE Lô 17b). */
function getSearchRejected(q: string): boolean {
  return /\d{9,}/.test(q) || /\s/.test(q) || /[^\x00-\x7F]/.test(q);
}

/** POST search/: đổi thân JSON sang cùng bộ tham số của listResponse. Sai kiểu (q không phải chuỗi, status là số…) → 400 INVALID_FILTER. */
function searchQueryOf(body: unknown): { query: URLSearchParams } | { error: MockResponse } {
  const b = (body && typeof body === "object" && !Array.isArray(body) ? body : {}) as Record<string, unknown>;
  const bad = (param: string) => ({ error: beError("INVALID_FILTER", { param }) });
  const qs = new URLSearchParams();
  if (b.q !== undefined && b.q !== null) {
    if (typeof b.q !== "string") return bad("q");
    qs.set("q", b.q);
  }
  if (b.status !== undefined && b.status !== null) {
    const list = Array.isArray(b.status) ? b.status : [b.status];
    if (!list.every((s) => typeof s === "string")) return bad("status");
    qs.set("status", (list as string[]).join(","));
  }
  for (const key of ["date_from", "date_to", "customer", "batch"] as const) {
    const v = b[key];
    if (v === undefined || v === null || v === "") continue;
    if (typeof v !== "string") return bad(key);
    qs.set(key, v);
  }
  if (b.page !== undefined && b.page !== null) {
    if (!Number.isInteger(b.page) || (b.page as number) < 1) return bad("page");
    qs.set("page", String(b.page));
  }
  return { query: qs };
}

function listResponse(me: Me, query: URLSearchParams, opts: { search?: boolean } = {}): MockResponse {
  const statuses = (query.get("status") || "").split(",").map((s) => s.trim()).filter(Boolean);
  const from = query.get("date_from") || "";
  const to = query.get("date_to") || "";
  const q = (query.get("q") || "").trim().toLowerCase();
  const page = Math.max(1, Number(query.get("page") || "1") || 1);
  for (const [param, v] of [["date_from", from], ["date_to", to]] as const) {
    if (v && !/^\d{4}-\d{2}-\d{2}$/.test(v)) return beError("INVALID_FILTER", { param });
  }
  const customer = query.get("customer") || "";
  const batch = query.get("batch") || "";
  // Lô 3 R3: `customer` đòi quyền xem khách (403), sai dạng → 400; `batch` sai dạng → 400.
  if (customer) {
    if (!has(me, PERM_VIEW_CUSTOMER)) return beError("DRF_FORBIDDEN");
    if (!/^\d+$/.test(customer)) return beError("INVALID_FILTER", { param: "customer" });
  }
  if (batch && !/^\d+$/.test(batch)) return beError("INVALID_FILTER", { param: "batch" });
  const rows = mode() === "empty" ? [] : load().orders;
  const hit = rows
    .filter((o) => inScope(me, o))
    .filter((o) => !statuses.length || statuses.includes(o.status))
    .filter((o) => !from || dayVN(o.created_at) >= from)
    .filter((o) => !to || dayVN(o.created_at) <= to)
    .filter((o) => !customer || customerIdOf(o) === Number(customer))
    // Mock không có pk lô: `batch=<n>` khớp lô thứ n của bảng ITEMS (đủ để thử bộ lọc).
    .filter((o) => !batch || o.lines.some((l) => l.batches.some(([code]) => code === ITEMS[(Number(batch) - 1) % ITEMS.length]?.[3])))
    // Đơn đã ẩn dữ liệu khách chỉ tìm được theo mã đơn (BE chống dò SĐT/tên). GET `?q=` (không phải search) chỉ khớp MÃ đơn.
    .filter(
      (o) =>
        !q ||
        o.code.toLowerCase().includes(q) ||
        (opts.search && !hiddenReason(me, o) && (o.customer.phone.includes(q) || fold(o.customer.name).includes(fold(q)))),
    )
    .sort((a, b) => (a.created_at < b.created_at ? 1 : a.created_at > b.created_at ? -1 : b.id - a.id));
  const pages = Math.max(1, Math.ceil(hit.length / PAGE_SIZE));
  if (page > pages) return { status: 404, body: { detail: "Trang không hợp lệ." } };
  const link = (n: number) => {
    const qs = new URLSearchParams(query);
    qs.delete("q"); // `next` không chứa từ khoá (BE: gửi lại POST với `page`)
    qs.set("page", String(n));
    return `http://localhost:8000/api/sales/orders/?${qs.toString()}`;
  };
  const body: Paginated<OrderListItem> = {
    count: hit.length,
    next: page < pages ? link(page + 1) : null,
    previous: page > 1 ? link(page - 1) : null,
    results: hit.slice((page - 1) * PAGE_SIZE, page * PAGE_SIZE).map((o) => listItem(me, o)),
  };
  return { status: 200, body };
}

/** Dòng phần thừa `<mã GD>-THUA` (BE `split_overpaid`): cùng nguồn, cùng giờ, OVERPAID, vào hàng chờ. */
function splitOverpaid(store: Store, from: Pay, extra: number): Pay {
  const code = `${from.bank_txn_id.slice(0, 95)}-THUA`;
  const extraPay: Pay = {
    id: ++store.seq + 900,
    bank_txn_id: code,
    amount: money(extra),
    match_status: "OVERPAID",
    received_at: from.received_at,
    source: from.source,
    actor: from.actor,
    resolution_status: "OPEN",
  };
  return extraPay;
}

/** Đủ tiền → hoá đơn + phiếu giao PREPARING + đơn PROCESSING (lõi chung `_record_payment` của BE, S11-AC1). */
function markPaid(store: Store, o: Order): void {
  const created = isoVN(Date.now());
  o.status = "PROCESSING";
  o.invoice = { id: ++store.seq, code: `INV${yymmdd(created)}-${hex(store.seq * 7, 6)}`, issued_at: created };
  o.delivery = { id: ++store.seq, code: `GH-${o.invoice.code}-${hex(store.seq * 13, 5)}`, status: "PREPARING", assigned_to: null, failed_attempts: 0 };
}

function confirm(me: Me, o: Order, body: unknown): MockResponse {
  // #15: kiểm trạng thái TRƯỚC mọi thứ (như BE): đơn Tự huỷ → 400 ORDER_AUTO_CANCELLED, không ghi giao dịch, không audit.
  if (o.status === "AUTO_CANCELLED") return beError("ORDER_AUTO_CANCELLED");
  const b = (body && typeof body === "object" ? body : {}) as Record<string, unknown>;
  const txn = typeof b.bank_txn_id === "string" ? b.bank_txn_id.trim() : "";
  if (!txn) return beError("TT_TXN_REQUIRED");
  if (txn.length > 100) return beError("TT_TXN_TOO_LONG");
  const store = load();
  const prev = store.txns[txn];
  if (prev && prev.orderId !== o.id) return beError("TT_TXN_OTHER");
  if (prev) return { status: 200, body: { ...prev.result, order_status: o.status, duplicate: true } }; // BR-TT-03
  const total = orderTotal(o);
  const rawAmount = b.amount === undefined || b.amount === null || b.amount === "" ? String(total) : String(b.amount);
  // B13: làm tròn 2 lẻ như cột `amount` (14 chữ số, 2 lẻ) — ≤ 0 sau làm tròn (0.004) hoặc vượt 12 chữ số phần nguyên → 400,
  // KHÔNG ghi giao dịch 0 ₫, KHÔNG 500. BE đang sửa song song, câu "quá lớn" chưa chốt → mock dùng chung câu TT_AMOUNT_INVALID.
  const amount = Math.round(Number(rawAmount) * 100) / 100;
  if (!Number.isFinite(amount) || amount <= 0 || amount >= 1e12) return beError("TT_AMOUNT_INVALID");
  if (amount < 1) return beError("TT_AMOUNT_MIN"); // L8 bổ sung tiền: tối thiểu 1 ₫
  if (o.status !== "BOOKED") return beError("TT_WRONG_STATUS");

  const now = Date.now();
  const payment: Pay = {
    id: ++store.seq + 900,
    bank_txn_id: txn,
    amount: money(amount),
    match_status: "MATCHED",
    received_at: isoVN(now),
    source: "MANUAL",
    actor: me.display_name || me.username,
  };
  let result: ConfirmPaymentResult;
  if (amount >= total) {
    markPaid(store, o);
    result = { result: "PAID", duplicate: false, order_status: "PROCESSING", invoice_id: o.invoice!.id, delivery_note_code: o.delivery!.code };
    if (amount > total) {
      // L8 bổ sung tiền (BR-TT-10 mở rộng): dòng khớp mang đúng tổng đơn, phần thừa tách thành `<mã>-THUA` OVERPAID/OPEN.
      payment.amount = money(total);
      o.payments.push(splitOverpaid(store, payment, amount - total));
      result.overpaid_amount = money(amount - total);
    }
  } else {
    payment.match_status = "UNDERPAID";
    payment.resolution_status = "OPEN"; // vào hàng chờ S12
    o.needs_attention = true;
    const paid =
      o.payments.filter((p) => p.match_status === "MATCHED" || p.match_status === "UNDERPAID").reduce((sum, p) => sum + Number(p.amount), 0) +
      amount;
    result = { result: "UNDERPAID", duplicate: false, order_status: "BOOKED", paid_total: money(paid), missing: money(Math.max(0, total - paid)) };
  }
  o.payments.push(payment);
  store.txns[txn] = { orderId: o.id, result };
  save(store);
  return { status: 200, body: result };
}

/** Nhãn lý do huỷ dùng cho dòng thời gian (BE có `CANCEL_REASON_LABELS` tương đương, không lộ ra JSON). */
const CANCEL_REASON_LABEL: Record<string, string> = {
  CUSTOMER_CHANGED_MIND: "Khách đổi ý",
  DAMAGED_WHEN_PACKING: "Hàng hư lúc soạn hàng",
  GIVE_UP_AFTER_FAILED: "Giao thất bại, không giao lại",
  OTHER: "Lý do khác",
};

/**
 * S14 — Huỷ đơn đã thanh toán (BR-HT-05, BR-GH-07). Chỉ hoàn kho khi phiếu giao còn ở kho (Soạn hàng/Chờ lấy) —
 * Giao thất bại thì KHÔNG hoàn kho (Q8b). Phiếu giao luôn chuyển CANCELLED khi huỷ thành công.
 */
function cancel(o: Order, body: unknown): MockResponse {
  const b = (body && typeof body === "object" ? body : {}) as Record<string, unknown>;
  const reasonCode = typeof b.reason_code === "string" ? b.reason_code : "";
  const note = typeof b.note === "string" ? b.note.trim() : "";
  // BR-GH-19: ghi chú ≤ 200 ký tự, không chứa chuỗi ≥ 9 chữ số (SĐT, số tài khoản).
  if (note.length > 200) return { status: 400, body: { code: "BR-GH-19", detail: "Ghi chú không quá 200 ký tự." } };
  if (/\d{9,}/.test(note.replace(/[\s.\-_/]/g, ""))) {
    return { status: 400, body: { code: "BR-GH-19", detail: "Không ghi SĐT hay số tài khoản vào ghi chú." } };
  }
  if (!CANCEL_REASON_CODES.has(reasonCode)) return beError("HT_CANCEL_REASON_INVALID");
  if (reasonCode === "OTHER" && !note) return beError("HT_CANCEL_NOTE_REQUIRED");
  if (!((o.status === "PAID" || o.status === "PROCESSING") && o.invoice)) return beError("HT_CANCEL_INVALID_STATUS");
  const d = o.delivery;
  if (d?.status === "DELIVERING") return beError("GH_CANCEL_DELIVERING");
  if (d?.status === "COMPLETED") return beError("GH_CANCEL_COMPLETED");
  const store = load();
  const restored = d ? d.status === "PREPARING" || d.status === "READY" : false;
  o.cancelFromFailedDelivery = d?.status === "FAILED";
  o.status = "CANCELLED";
  if (d) d.status = "CANCELLED";
  o.cancelReasonCode = reasonCode;
  o.cancelReasonLabel = CANCEL_REASON_LABEL[reasonCode] + (note ? ` — ${note}` : "");
  o.cancelledAt = isoVN(Date.now());
  o.cancelNote = note;
  o.cancelStockRestored = restored;
  const total = orderTotal(o);
  save(store);
  publishOrderCancelled(o.id);
  return {
    status: 200,
    body: {
      order_status: "CANCELLED",
      stock_restored: restored,
      delivery_status: d ? "CANCELLED" : null,
      suggest_refund_amount: money(total),
      invoice_id: o.invoice!.id,
    },
  };
}


const UNDERPAID_CANCEL_REASON_LABEL: Record<string, string> = {
  CUSTOMER_NO_TOP_UP: "Khách không chuyển bù",
  CUSTOMER_CHANGED_MIND: "Khách đổi ý",
  UNREACHABLE: "Không liên lạc được khách",
  OTHER: "Lý do khác",
};

/**
 * OS-2 (02b §4.4) — Huỷ đơn chuyển thiếu đang giữ chỗ, nhả hàng giữ và lập phiếu hoàn phần đã trả.
 */
function cancelUnderpaid(me: Me, o: Order, body: unknown): MockResponse {
  const b = (body && typeof body === "object" ? body : {}) as Record<string, unknown>;
  const reasonCode = typeof b.reason_code === "string" ? b.reason_code.trim() : "";
  const cancelNote = typeof b.cancel_note === "string" ? b.cancel_note.trim() : "";
  const requestId = typeof b.request_id === "string" ? b.request_id.trim() : "";

  if (requestId && !UUID_RE.test(requestId)) return beError("HT_REQUEST_ID_INVALID");
  if (cancelNote.length > 200) return { status: 400, body: { code: "BR-GH-19", detail: "Ghi chú không quá 200 ký tự." } };
  if (/\d{9,}/.test(cancelNote.replace(/[\s.\-_/]/g, ""))) {
    return { status: 400, body: { code: "BR-GH-19", detail: "Không ghi số điện thoại hay số tài khoản vào ghi chú." } };
  }
  if (!(reasonCode in UNDERPAID_CANCEL_REASON_LABEL)) {
    return { status: 400, body: { code: "UNDERPAID_CANCEL_REASON_INVALID", detail: "Chọn một lý do huỷ hợp lệ." } };
  }

  const store = load();
  // Chống bấm đúp theo `request_id`: gửi lại cùng mã trên cùng đơn → trả kết quả cũ, không sinh phiếu thứ hai.
  if (requestId) {
    const prefix = `${requestId}:`;
    const dupRefunds = store.txnRefunds.filter(
      (r) => (r.request_id === requestId || r.request_id.startsWith(prefix)) && o.payments.some((p) => p.id === r.txnId),
    );
    if (dupRefunds.length > 0) {
      return {
        status: 200,
        body: {
          order: { id: o.id, code: o.code, status: o.status },
          refunds: dupRefunds.map((r) => ({ id: r.id, amount: r.amount, status: r.status })),
        },
      };
    }
  }

  const countable = countablePaymentsMock(o, store);
  if (o.status !== "BOOKED" || countable.length === 0) {
    return {
      status: 400,
      body: { code: "UNDERPAID_CANCEL_NOT_ALLOWED", detail: "Chỉ huỷ theo luồng này với đơn đang giữ chỗ đã nhận một phần tiền." },
    };
  }

  const openPayments = countable.filter((p) => p.resolution_status === "OPEN" && refundableOf(store, p) > 0);
  const flagged = openPayments.find((p) => p.duplicate_warning);
  if (flagged) {
    // 02b §4.4 bước 4: khoản có nhãn nghi trùng → 409 PAYMENT_DUPLICATE_WARNING, rollback cả lần huỷ.
    return {
      status: 409,
      body: { code: "PAYMENT_DUPLICATE_WARNING", detail: flagged.duplicate_warning },
    };
  }

  const reasonLabel = UNDERPAID_CANCEL_REASON_LABEL[reasonCode];
  const nowIso = isoVN(Date.now());
  const createdRefunds: MockRefund[] = openPayments.map((p, index) => {
    const amount = money(refundableOf(store, p));
    const derivedReqId = requestId ? (openPayments.length === 1 && index === 0 ? requestId : `${requestId}:${p.id}`) : `underpaid-cancel-${o.id}-${p.id}`;
    const r: MockRefund = {
      id: ++store.seq + 100,
      txnId: p.id,
      amount,
      status: "PENDING",
      bank_txn_ref: "",
      reason: reasonLabel,
      request_id: derivedReqId,
      created_by: me.id,
      confirmed_by: null,
      created_at: nowIso,
      confirmed_at: null,
      failure_reason: "",
    };
    store.txnRefunds.push(r);
    return r;
  });

  o.status = "CANCELLED";
  o.cancelReasonCode = reasonCode;
  o.cancelReasonLabel = reasonLabel;
  o.cancelNote = cancelNote;
  o.cancelledAt = nowIso;
  o.needs_attention = false;
  save(store);
  publishOrderCancelled(o.id);

  return {
    status: 200,
    body: {
      order: { id: o.id, code: o.code, status: "CANCELLED" },
      refunds: createdRefunds.map((r) => ({ id: r.id, amount: r.amount, status: r.status })),
    },
  };
}

// E2E: window.__caveMock.conflictNext() — thao tác POST kế tiếp (đơn / khoản tiền / phiếu hoàn tiền) trả 409 STALE_STATE như khi
// người khác vừa xử lý xong (ED-11/ED-12: banner xung đột, không xử lý lần hai). Chỉ một lần.
let conflictOnce = false;
function takeConflict(req: MockRequest): MockResponse | null {
  if (!conflictOnce || req.method !== "POST") return null;
  conflictOnce = false;
  return {
    status: 409,
    body: { detail: "Bản ghi vừa được người khác xử lý.", code: "STALE_STATE", updated_by_name: "Quản lý", updated_at: new Date().toISOString() },
  };
}

export function mockOrdersApi(req: MockRequest): MockResponse {
  const me = mockRequireUser(req);
  if (!me) return MOCK_UNAUTHORIZED;
  { const c = takeConflict(req); if (c) return c; }
  if (!has(me, PERM_VIEW) || mode() === "forbidden") return beError("DRF_FORBIDDEN");
  const { id, action, query } = parsePath(req.path);
  // S11: thiếu sales.confirm_payment_manual → 403 TRƯỚC khi tra đơn (BE L7).
  if (action === "confirm-payment" && req.method === "POST" && !has(me, PERM_CONFIRM)) return beError("DRF_FORBIDDEN");
  // S14: thiếu sales.cancel_paid_order → 403 TRƯỚC khi tra đơn, cùng cách với confirm-payment.
  if (action === "cancel" && req.method === "POST" && !has(me, PERM_CANCEL)) return beError("DRF_FORBIDDEN");
  // OS-2 (02b §4.4): cancel-underpaid đòi cả sales.cancel_paid_order và sales.create_refund (Chủ, Quản lý).
  if (action === "cancel-underpaid" && req.method === "POST" && (!has(me, PERM_CANCEL) || !has(me, PERM_REFUND))) {
    return beError("DRF_FORBIDDEN");
  }
  if (req.path.split("?")[0] === "/api/sales/orders/search/") {
    if (req.method !== "POST") return beError("METHOD_NOT_ALLOWED", { method: req.method });
    if (mode() === "fail") return { status: 500, body: null };
    const parsed = searchQueryOf(req.body);
    if ("error" in parsed) return parsed.error;
    return listResponse(me, parsed.query, { search: true });
  }
  if (id === null) {
    if (req.method !== "GET") return beError("METHOD_NOT_ALLOWED", { method: req.method });
    if (mode() === "fail") return { status: 500, body: null };
    if (getSearchRejected((query.get("q") || "").trim())) return beError("SEARCH_USE_POST");
    return listResponse(me, query);
  }
  const store = load();
  const o = store.orders.find((x) => x.id === id);
  if (!o || !inScope(me, o)) return beError("NOT_FOUND"); // BR-PQ-12: không tiết lộ có tồn tại
  if (!action) {
    if (req.method !== "GET") return beError("METHOD_NOT_ALLOWED", { method: req.method });
    if (mode() === "detailfail") return { status: 500, body: null };
    return { status: 200, body: detail(me, o) };
  }
  if (action === "confirm-payment") {
    if (req.method !== "POST") return beError("METHOD_NOT_ALLOWED", { method: req.method });
    return confirm(me, o, req.body);
  }
  if (action === "cancel") {
    if (req.method !== "POST") return beError("METHOD_NOT_ALLOWED", { method: req.method });
    return cancel(o, req.body);
  }
  if (action === "cancel-underpaid") {
    if (req.method !== "POST") return beError("METHOD_NOT_ALLOWED", { method: req.method });
    return cancelUnderpaid(me, o, req.body);
  }
  return beError("NOT_FOUND");
}

/**
 * Handler mock cho `GET /api/sales/orders/{id}/`: làm giàu `list_unit_price` và `unit` qua hàm thuần `enrichMockOrderDetail`
 * theo contract 02b §3.8 (CR-8-AC9). Đặt trong `mock.ts` để `api.ts` chỉ tham chiếu bên trong biểu thức điều kiện
 * `process.env.NEXT_PUBLIC_USE_MOCK === "1"`, giúp bundler loại bỏ hoàn toàn `./mock` khỏi bản build thật.
 */
export const mockOrderDetailApi: MockHandler = async (req) => {
  const res = await mockOrdersApi(req);
  if (res.status === 200 && res.body && typeof res.body === "object" && "lines" in (res.body as Record<string, unknown>)) {
    return { ...res, body: enrichMockOrderDetail(res.body as OrderDetail) };
  }
  return res;
};

// ---------- S12: hàng chờ thanh toán lệch · S13: phiếu hoàn tiền cho khoản không có hoá đơn ----------
const QUEUE_RESOLUTION_LABEL: Record<string, string> = {
  ATTACHED: "Đã gắn vào đơn",
  CONFIRMED: "Đã xác nhận đơn",
  REFUNDED: "Đã hoàn tiền",
};

type QMode = "ok" | "fail" | "empty" | "forbidden";
function queueMode(): QMode {
  try {
    const v = typeof window === "undefined" ? null : window.localStorage.getItem(QUEUE_MODE_KEY);
    return v === "fail" || v === "empty" || v === "forbidden" ? v : "ok";
  } catch {
    return "ok";
  }
}

/** Tiền trong chữ do BACKEND dựng (`vnd_display` → "540.000 ₫", SR-25). Mock bắt chước BE nên giữ ký hiệu ₫; chữ do FE dựng dùng `vnd()` ("540.000 đ"). */
function beVnd(n: number | string): string {
  return `${formatMoney(n)} ₫`;
}

/** 300000 → "300.000 ₫" (BE viết tiền trong câu lỗi cùng một kiểu `vnd_display`, SR-25 L8-1). */
function vndD(n: number): string {
  return beVnd(n);
}

/** Mọi giao dịch từng vào hàng chờ, kèm đơn (null = chưa gắn đơn). */
function queueEntries(store: Store): { p: Pay; o: Order | null }[] {
  const out: { p: Pay; o: Order | null }[] = [];
  store.orders.forEach((o) => o.payments.forEach((p) => p.resolution_status && out.push({ p, o })));
  store.unmatched.forEach((p) => out.push({ p, o: null }));
  return out;
}
function findEntry(store: Store, id: number): { p: Pay; o: Order | null } | null {
  return queueEntries(store).find((e) => e.p.id === id) || null;
}
/** Tổng đã trả của đơn (BE `order_paid_total`): MATCHED + UNDERPAID, trừ giao dịch đang có phiếu hoàn tiền chưa Thất bại. */
function paidOf(o: Order, store: Store = load()): number {
  return o.payments
    .filter((p) => p.match_status === "MATCHED" || p.match_status === "UNDERPAID")
    .filter((p) => !store.txnRefunds.some((r) => r.txnId === p.id && r.status !== "FAILED"))
    .reduce((sum, p) => sum + Number(p.amount), 0);
}
function refundsOf(store: Store, txnId: number): MockRefund[] {
  return store.txnRefunds.filter((r) => r.txnId === txnId);
}
function refundableOf(store: Store, p: Pay): number {
  const used = refundsOf(store, p.id)
    .filter((r) => r.status !== "FAILED")
    .reduce((sum, r) => sum + Number(r.amount), 0);
  return Math.max(0, Number(p.amount) - used);
}

function queueActions(me: Me, store: Store, p: Pay, o: Order | null): string[] {
  if (p.resolution_status !== "OPEN" || !has(me, PERM_CONFIRM)) return [];
  const out: string[] = [];
  if (!o && p.match_status === "UNMATCHED") out.push("attach_to_order");
  if (o && p.match_status === "UNDERPAID" && o.status === "BOOKED" && paidOf(o, store) >= orderTotal(o)) out.push("confirm_order");
  if (has(me, PERM_REFUND) && refundableOf(store, p) > 0) out.push("refund");
  return out;
}

function queueItem(me: Me, store: Store, p: Pay, o: Order | null): PaymentQueueItem {
  // Đúng key BE L8: KHÔNG có `content`, `refunds`, `order.customer_name` (FE đề xuất thêm, xem 03-dev-notes.md).
  return {
    id: p.id,
    bank_txn_id: p.bank_txn_id,
    amount: p.amount,
    received_at: p.received_at,
    match_status: p.match_status,
    match_status_label: MATCH_LABEL[p.match_status],
    source: p.source,
    source_label: p.source ? SOURCE_LABEL[p.source] : undefined,
    order: o
      ? {
          id: o.id,
          code: o.code,
          status: o.status,
          status_label: ORDER_LABEL[o.status],
          total_amount: money(orderTotal(o)),
          paid_total: money(paidOf(o, store)),
          missing: money(Math.max(0, orderTotal(o) - paidOf(o, store))),
          reserved_until: o.reserved_until,
          held_for_payment: isHeldForPaymentMock(o, store),
        }
      : null,
    resolution_status: p.resolution_status || "OPEN",
    resolution: p.resolution ?? "",
    resolution_label: p.resolution ? QUEUE_RESOLUTION_LABEL[p.resolution] : "",
    resolved_by: p.resolved_by ?? null,
    resolved_at: p.resolved_at ?? null,
    resolution_note: p.resolution_note || "",
    refundable_amount: money(refundableOf(store, p)),
    duplicate_warning: p.duplicate_warning || "",
    available_actions: queueActions(me, store, p, o),
  };
}

function queueList(me: Me, query: URLSearchParams): MockResponse {
  const status = query.get("resolution_status") || "";
  const type = (query.get("match_status") || "").split(",").filter(Boolean);
  const page = Math.max(1, Number(query.get("page") || "1") || 1);
  const store = load();
  const hit = (queueMode() === "empty" ? [] : queueEntries(store))
    .filter(({ p }) => !status || p.resolution_status === status)
    .filter(({ p }) => !type.length || type.includes(p.match_status))
    .sort((a, b) => ((a.p.received_at || "") < (b.p.received_at || "") ? 1 : (a.p.received_at || "") > (b.p.received_at || "") ? -1 : b.p.id - a.p.id));
  const pages = Math.max(1, Math.ceil(hit.length / PAGE_SIZE));
  if (page > pages) return { status: 404, body: { detail: "Trang không hợp lệ." } };
  const link = (n: number) => {
    const qs = new URLSearchParams(query);
    qs.set("page", String(n));
    return `http://localhost:8000/api/sales/payments/?${qs.toString()}`;
  };
  const body: Paginated<PaymentQueueItem> = {
    count: hit.length,
    next: page < pages ? link(page + 1) : null,
    previous: page > 1 ? link(page - 1) : null,
    results: hit.slice((page - 1) * PAGE_SIZE, page * PAGE_SIZE).map(({ p, o }) => queueItem(me, store, p, o)),
  };
  return { status: 200, body };
}

function closeEntry(me: Me, p: Pay, resolution: "ATTACHED" | "CONFIRMED" | "REFUNDED", note: string): void {
  p.resolution_status = "RESOLVED";
  p.resolution = resolution;
  p.resolved_by = me.display_name || me.username;
  p.resolved_at = isoVN(Date.now());
  p.resolution_note = note;
}

function resolve(me: Me, id: number, body: unknown): MockResponse {
  const b = (body && typeof body === "object" ? body : {}) as Record<string, unknown>;
  const note = typeof b.note === "string" ? b.note.trim() : "";
  const store = load();
  const e = findEntry(store, id);
  if (!e) return beError("NOT_FOUND");
  const { p } = e;
  if (b.action !== "ATTACH_TO_ORDER" && b.action !== "CONFIRM_ORDER") return beError("TT_ACTION_INVALID");
  if (p.resolution_status === "RESOLVED") return beError("TT_ALREADY_RESOLVED"); // S12-AC6
  const cancelled = (o: Order) =>
    o.status === "AUTO_CANCELLED" ? beError("TT_ORDER_CANCELLED") : o.status === "CANCELLED" ? beError("TT_ORDER_CANCELLED_MANUAL") : null;
  const closeUnder = (o: Order): number[] => {
    const ids: number[] = [];
    o.payments
      .filter((x) => x.match_status === "UNDERPAID" && x.resolution_status === "OPEN")
      .forEach((x) => {
        closeEntry(me, x, "CONFIRMED", note);
        ids.push(x.id);
      });
    return ids;
  };
  if (b.action === "ATTACH_TO_ORDER") {
    if (e.o || p.match_status !== "UNMATCHED") return beError("TT_ATTACH_ONLY_UNMATCHED");
    const orderId = Number(b.order_id);
    if (!Number.isInteger(orderId) || orderId <= 0) return beError("TT_ORDER_REQUIRED");
    const o = store.orders.find((x) => x.id === orderId);
    if (!o) return beError("TT_ORDER_NOT_FOUND");
    const c = cancelled(o);
    if (c) return c; // S12-AC5
    if (o.status !== "BOOKED") return beError("TT_ORDER_NOT_BOOKED");
    const before = paidOf(o, store);
    store.unmatched = store.unmatched.filter((x) => x.id !== p.id);
    o.payments.push(p);
    // BE giả định 2: đánh giá lại match_status — một mình khoản này đủ thì MATCHED, không thì UNDERPAID.
    p.match_status = Number(p.amount) >= orderTotal(o) ? "MATCHED" : "UNDERPAID";
    store.txns[p.bank_txn_id] = { orderId: o.id, result: { result: p.match_status, duplicate: false, order_status: o.status } };
    if (before + Number(p.amount) >= orderTotal(o)) {
      const ids = closeUnder(o).filter((x) => x !== p.id);
      closeEntry(me, p, "ATTACHED", note);
      markPaid(store, o);
      let overpaid: string | undefined;
      if (Number(p.amount) > orderTotal(o)) {
        // BE giả định 1 (bổ sung tiền): một mình khoản gắn > tổng đơn → tách phần thừa như lần đầu.
        const extra = Number(p.amount) - orderTotal(o);
        p.amount = money(orderTotal(o));
        o.payments.push(splitOverpaid(store, p, extra));
        overpaid = money(extra);
      }
      save(store);
      return {
        status: 200,
        body: {
          payment_id: p.id, resolution_status: "RESOLVED", resolution: "ATTACHED", order_status: o.status,
          invoice_id: o.invoice!.id, delivery_note_code: o.delivery!.code, resolved_payment_ids: [...ids, p.id].sort((a, c2) => a - c2),
          ...(overpaid ? { overpaid_amount: overpaid } : {}),
        } satisfies ResolveResult,
      };
    }
    save(store);
    return { status: 200, body: { payment_id: p.id, resolution_status: "OPEN", resolution: "", order_status: o.status, resolved_payment_ids: [] } satisfies ResolveResult };
  }
  // CONFIRM_ORDER
  const o = e.o;
  if (!o) return beError("TT_CONFIRM_NO_ORDER");
  if (p.match_status !== "UNDERPAID") return beError("TT_CONFIRM_ONLY_UNDERPAID");
  const c = cancelled(o);
  if (c) return c; // S12-AC5
  if (o.status !== "BOOKED") return beError("TT_ORDER_NOT_BOOKED");
  if (refundsOf(store, p.id).some((r) => r.status !== "FAILED")) return beError("TT_CONFIRM_HAS_REFUND");
  const paid = paidOf(o, store);
  const total = orderTotal(o);
  if (paid < total) return beError("TT_NOT_ENOUGH", { paid: vndD(paid), total: vndD(total) }); // S12-AC4
  const ids = closeUnder(o);
  markPaid(store, o);
  save(store);
  return {
    status: 200,
    body: {
      payment_id: p.id, resolution_status: "RESOLVED", resolution: "CONFIRMED", order_status: o.status,
      invoice_id: o.invoice!.id, delivery_note_code: o.delivery!.code, resolved_payment_ids: ids.sort((a, c2) => a - c2),
    } satisfies ResolveResult,
  };
}


// ---------- #15: ghi tiền về muộn (BR-TT-18) ----------
// Luật mock theo contract BE (03-dev-notes.md "#15 ghi tiền về muộn (BE)"): thiếu quyền → 403 (đã chặn ở đầu mockPaymentsApi, kể cả
// Quản lý); mã GD chuẩn hoá (bỏ khoảng trắng, in hoa) ≤ 100 ký tự, chỉ A-Z 0-9 . _ - /; số tiền > 0, ≤ 999.999.999.999,99; giờ nhận
// không muộn quá now+5 phút; mã đơn không phân biệt hoa thường: không thấy → 400, Giữ chỗ → 400 kèm order_id, đã thanh toán → 400;
// mã GD đã có: đúng khoản MANUAL ORPHAN/UNMATCHED cũ (cùng tiền, cùng đơn) → 200 duplicate:true, còn lại → 400 BR-TT-03;
// khoản giống (cùng tiền; có đơn: mọi giao dịch của đơn, bỏ dòng -THUA, hoặc UNMATCHED không đơn trong 72 giờ; không đơn: UNMATCHED
// không đơn hoặc ORPHAN trong 72 giờ) mà chưa ack → 409; ack → gắn nhãn nghi trùng. Không ghi chú, khoá lạ bị bỏ qua. Không đổi đơn/kho.
const LATE_WINDOW_MS = 72 * 3600_000;
const LATE_WARNING = "Nghi trùng khoản ghi tay tiền về muộn, đối chiếu sao kê trước khi hoàn";

function allPays(store: Store): { p: Pay; o: Order | null }[] {
  const out: { p: Pay; o: Order | null }[] = [];
  store.orders.forEach((o) => o.payments.forEach((p) => out.push({ p, o })));
  store.unmatched.forEach((p) => out.push({ p, o: null }));
  return out;
}

function lateAmount(raw: unknown): { value: number } | { err: MockResponse } {
  const bad = (key: "LATE_AMOUNT_INVALID" | "LATE_AMOUNT_MIN" | "LATE_AMOUNT_TOO_LARGE") => ({ err: beError(key, undefined, { amount: "$detail" }) });
  if (raw === null || raw === undefined || typeof raw === "boolean" || typeof raw === "object") return bad("LATE_AMOUNT_INVALID");
  const n = Number(String(raw).trim());
  if (String(raw).trim() === "" || !Number.isFinite(n) || n <= 0) return bad("LATE_AMOUNT_INVALID");
  if (n > 999_999_999_999.99) return bad("LATE_AMOUNT_TOO_LARGE");
  const v = Math.round(n * 100) / 100;
  if (v <= 0) return bad("LATE_AMOUNT_INVALID");
  if (v < 1) return bad("LATE_AMOUNT_MIN");
  return { value: v };
}

/** Như `settings.LATE_PAYMENT_MAX_AGE_DAYS` của BE (mặc định 400). */
const LATE_MAX_AGE_DAYS = 400;

function recordLate(me: Me, body: unknown): MockResponse {
  const b = (body && typeof body === "object" ? body : {}) as Record<string, unknown>; // khoá lạ (note, source…) bị bỏ qua
  const txn = String(b.bank_txn_id ?? "").replace(/\s+/g, "").toUpperCase();
  if (!txn) return beError("LATE_TXN_MISSING", undefined, { bank_txn_id: "$detail" });
  if (txn.length > 100) return beError("LATE_TXN_TOO_LONG", undefined, { bank_txn_id: "$detail" });
  if (!/^[A-Z0-9._/-]+$/.test(txn)) return beError("LATE_TXN_CHARS", undefined, { bank_txn_id: "$detail" });
  const amt = lateAmount(b.amount);
  if ("err" in amt) return amt.err;
  // Lô 17b-BE (TL15-L2): bắt buộc có phần giờ (chỉ có ngày thì BE từ chối, không ngầm thành 00:00) và không cũ quá 400 ngày.
  const rawAt = typeof b.received_at === "string" ? b.received_at.trim() : "";
  const at = /[T ]\d{1,2}:\d{2}/.test(rawAt) ? new Date(rawAt) : null;
  if (!at || Number.isNaN(at.getTime())) return beError("LATE_AT_INVALID", undefined, { received_at: "$detail" });
  if (at.getTime() > Date.now() + 5 * 60_000) return beError("LATE_AT_FUTURE", undefined, { received_at: "$detail" });
  if (at.getTime() < Date.now() - LATE_MAX_AGE_DAYS * 86_400_000) return beError("LATE_AT_TOO_OLD", { days: LATE_MAX_AGE_DAYS }, { received_at: "$detail" });

  const store = load();
  const code = typeof b.order_code === "string" ? b.order_code.trim() : "";
  let order: Order | null = null;
  if (code) {
    order = store.orders.find((x) => x.code.toLowerCase() === code.toLowerCase()) ?? null;
    if (!order) return beError("LATE_ORDER_NOT_FOUND", undefined, { order_code: "$detail" });
    if (order.status === "BOOKED") return beError("LATE_ORDER_BOOKED", undefined, { order_code: "$detail", order_id: order.id });
    if (order.status !== "CANCELLED" && order.status !== "AUTO_CANCELLED") return beError("LATE_ORDER_PAID", undefined, { order_code: "$detail" });
  }

  const amount = money(amt.value);
  const existing = allPays(store).find((e) => e.p.bank_txn_id === txn);
  if (existing) {
    const same =
      existing.p.source === "MANUAL" &&
      (existing.p.match_status === "ORPHAN" || existing.p.match_status === "UNMATCHED") &&
      existing.p.amount === amount &&
      (existing.o?.id ?? null) === (order?.id ?? null);
    if (same) return { status: 200, body: { duplicate: true, payment: queueItem(me, store, existing.p, existing.o) } satisfies RecordLatePaymentResult };
    return beError("LATE_TXN_EXISTS", { id: existing.p.id }, { bank_txn_id: "$detail", existing_payment_id: existing.p.id });
  }

  const near = (p: Pay) => Math.abs(new Date(p.received_at || 0).getTime() - at.getTime()) <= LATE_WINDOW_MS;
  const sameAmount = allPays(store).filter((e) => Number(e.p.amount) === amt.value);
  const similar = order
    ? (sameAmount.find((e) => e.o?.id === order!.id && !e.p.bank_txn_id.endsWith("-THUA")) ?? sameAmount.find((e) => !e.o && e.p.match_status === "UNMATCHED" && near(e.p)))
    : sameAmount.find((e) => near(e.p) && ((!e.o && e.p.match_status === "UNMATCHED") || e.p.match_status === "ORPHAN"));
  if (similar && b.acknowledge_possible_duplicate !== true) {
    return beError("LATE_POSSIBLE_DUPLICATE", undefined, {
      similar_payment_id: similar.p.id,
      similar_bank_txn_id: similar.p.bank_txn_id,
      similar_received_at: similar.p.received_at,
    });
  }

  const pay: Pay = {
    id: ++store.seq + 900,
    bank_txn_id: txn,
    amount,
    match_status: order ? "ORPHAN" : "UNMATCHED",
    received_at: isoVN(at.getTime()),
    source: "MANUAL",
    actor: me.display_name || me.username,
    resolution_status: "OPEN",
    duplicate_warning: similar ? LATE_WARNING : "",
  };
  if (order) order.payments.push(pay);
  else store.unmatched.push(pay);
  store.txns[txn] = { orderId: order?.id ?? 0, result: { result: pay.match_status, duplicate: false, order_status: order?.status ?? "" } };
  save(store);
  return { status: 201, body: { duplicate: false, payment: queueItem(me, store, pay, order) } satisfies RecordLatePaymentResult };
}

export function mockPaymentsApi(req: MockRequest): MockResponse {
  const me = mockRequireUser(req);
  if (!me) return MOCK_UNAUTHORIZED;
  { const c = takeConflict(req); if (c) return c; }
  // S12-AC7: Quản lý / NV kho (không có confirm_payment_manual) → 403 cả xem lẫn xử lý; kiểm TRƯỚC khi tra giao dịch.
  if (!has(me, PERM_CONFIRM) || queueMode() === "forbidden") return beError("DRF_FORBIDDEN");
  const [path, q = ""] = req.path.split("?");
  if (path === "/api/sales/payments/") {
    if (req.method !== "GET") return beError("METHOD_NOT_ALLOWED", { method: req.method });
    if (queueMode() === "fail") return { status: 500, body: null };
    return queueList(me, new URLSearchParams(q));
  }
  if (path === "/api/sales/payments/record-late/") {
    if (req.method !== "POST") return beError("METHOD_NOT_ALLOWED", { method: req.method });
    return recordLate(me, req.body);
  }
  const one = /^\/api\/sales\/payments\/(\d+)\/$/.exec(path);
  if (one) {
    if (req.method !== "GET") return beError("METHOD_NOT_ALLOWED", { method: req.method });
    const store = load();
    const e = findEntry(store, Number(one[1]));
    return e ? { status: 200, body: queueItem(me, store, e.p, e.o) } : beError("NOT_FOUND");
  }
  const m = /^\/api\/sales\/payments\/(\d+)\/resolve\/?$/.exec(path);
  if (!m) return beError("NOT_FOUND");
  if (req.method !== "POST") return beError("METHOD_NOT_ALLOWED", { method: req.method });
  return resolve(me, Number(m[1]), req.body);
}

const UUID_RE = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;

/** Tìm phiếu hoàn tiền theo `request_id` — CẢ hai nguồn (payment_transaction lẫn sales_invoice), vì một Refund duy nhất
 * ở BE dùng chung cột `request_id` bất kể nguồn (Q12: chống trùng khi bấm đúp / gửi lại). */
function findRefundByRequestId(
  store: Store,
  requestId: string,
): { kind: "payment"; r: MockRefund } | { kind: "invoice"; o: Order; r: MockOrderRefund } | null {
  const p = store.txnRefunds.find((x) => x.request_id === requestId);
  if (p) return { kind: "payment", r: p };
  for (const o of store.orders) {
    const r = o.refunds.find((x) => x.request_id === requestId);
    if (r) return { kind: "invoice", o, r };
  }
  return null;
}

function paymentRefundShape(r: MockRefund) {
  return {
    id: r.id, sales_invoice: null, payment_transaction: r.txnId, amount: r.amount, is_partial: false, method: "MANUAL_TRANSFER",
    status: r.status, status_label: REFUND_LABEL[r.status], bank_txn_ref: r.bank_txn_ref || "", reason: r.reason,
    created_by: r.created_by, confirmed_by: r.confirmed_by, created_at: r.created_at, confirmed_at: r.confirmed_at, request_id: r.request_id || null,
  };
}

function invoiceRefundShape(o: Order, r: MockOrderRefund, isPartial: boolean) {
  return {
    id: r.id, sales_invoice: o.invoice!.id, payment_transaction: null, amount: r.amount, is_partial: isPartial, method: "MANUAL_TRANSFER",
    status: r.status, status_label: REFUND_LABEL[r.status], bank_txn_ref: r.bank_txn_ref || "", reason: r.reason,
    created_by: r.created_by, confirmed_by: r.confirmed_by, created_at: r.created_at, confirmed_at: r.confirmed_at, request_id: r.request_id || null,
  };
}

/** S13 — phiếu hoàn tiền gắn `payment_transaction` (khoản không có hoá đơn). */
function createPaymentRefund(me: Me, store: Store, b: Record<string, unknown>, requestId: string): MockResponse {
  const e = findEntry(store, Number(b.payment_transaction));
  const inQueue = e && e.p.resolution_status;
  const anyTxn = store.orders.some((o) => o.payments.some((x) => x.id === Number(b.payment_transaction)));
  if (!e) return beError(anyTxn ? "HT_TXN_MATCHED" : "HT_TXN_NOT_FOUND");
  if (!inQueue) return beError("HT_TXN_MATCHED");
  const dup = requestId ? findRefundByRequestId(store, requestId) : null;
  if (dup) {
    if (dup.kind !== "payment" || dup.r.txnId !== e.p.id) return beError("HT_REQUEST_ID_USED");
    return { status: 200, body: { ...paymentRefundShape(dup.r), duplicate: true } }; // cùng request_id → không tạo phiếu thứ hai
  }
  if (e.p.resolution_status === "RESOLVED") return beError("HT_TXN_RESOLVED");
  // #15: khoản có nhãn nghi trùng mà thiếu cờ xác nhận → 409, `detail` = chính nhãn (BE kiểm trước số tiền).
  if (e.p.duplicate_warning && b.acknowledge_duplicate_warning !== true) {
    const r = beError("PAYMENT_DUPLICATE_WARNING");
    return { status: r.status, body: { ...(r.body as object), detail: e.p.duplicate_warning } };
  }
  const amount = Math.round(Number(b.amount) * 100) / 100;
  if (b.amount === null || b.amount === "" || !Number.isFinite(amount) || amount <= 0) return beError("HT_AMOUNT_INVALID");
  if (amount < 1) return beError("HT_AMOUNT_MIN"); // L8 bổ sung tiền: tối thiểu 1 ₫
  const max = refundableOf(store, e.p);
  if (amount > max) return beError("HT_OVER_REFUNDABLE", { max: vndD(max) }); // S13-AC3
  const r: MockRefund = {
    id: ++store.seq + 100,
    txnId: e.p.id,
    amount: money(amount),
    status: "PENDING",
    bank_txn_ref: "",
    reason: typeof b.reason === "string" ? b.reason : "",
    request_id: requestId,
    created_by: me.id,
    confirmed_by: null,
    created_at: isoVN(Date.now()),
    confirmed_at: null,
    failure_reason: "",
  };
  store.txnRefunds.push(r);
  save(store);
  return { status: 201, body: paymentRefundShape(r) };
}

/** S15 — phiếu hoàn tiền gắn `sales_invoice` (huỷ đơn / hoàn một phần đơn có hoá đơn). `sales_invoice` là id HOÁ ĐƠN, không
 * phải id đơn — tìm đơn qua `order.invoice.id`. */
function createInvoiceRefund(me: Me, store: Store, b: Record<string, unknown>, requestId: string): MockResponse {
  const invoiceId = Number(b.sales_invoice);
  const o = store.orders.find((x) => x.invoice?.id === invoiceId);
  if (!o) return beError("HT_TXN_NOT_FOUND"); // không tìm thấy hoá đơn để hoàn
  const dup = requestId ? findRefundByRequestId(store, requestId) : null;
  if (dup) {
    if (dup.kind !== "invoice" || dup.o.id !== o.id) return beError("HT_REQUEST_ID_USED");
    return { status: 200, body: { ...invoiceRefundShape(dup.o, dup.r, dup.r.is_partial), duplicate: true } };
  }
  const amount = Math.round(Number(b.amount) * 100) / 100;
  if (b.amount === null || b.amount === "" || !Number.isFinite(amount) || amount <= 0) return beError("HT_AMOUNT_INVALID");
  if (amount < 1) return beError("HT_AMOUNT_MIN");
  const max = refundableOfOrderMock(o);
  if (amount > max) return beError("HT_OVER_REFUNDABLE_INVOICE", { max: vndD(max) }); // S15, câu viết lại ở BE L9
  const isPartial = typeof b.is_partial === "boolean" ? b.is_partial : amount < orderTotal(o);
  const r: MockOrderRefund = {
    id: ++store.seq + 5000,
    amount: money(amount),
    status: "PENDING",
    bank_txn_ref: "",
    is_partial: isPartial,
    reason: typeof b.reason === "string" ? b.reason : "",
    request_id: requestId,
    created_by: me.id,
    confirmed_by: null,
    created_at: isoVN(Date.now()),
    confirmed_at: null,
    failure_reason: "",
  };
  o.refunds.push(r);
  save(store);
  return { status: 201, body: invoiceRefundShape(o, r, isPartial) };
}

function createRefundMock(me: Me, body: unknown): MockResponse {
  const b = (body && typeof body === "object" ? body : {}) as Record<string, unknown>;
  const given = (v: unknown) => v !== undefined && v !== null && v !== "";
  const hasInvoice = given(b.sales_invoice);
  const hasTxn = given(b.payment_transaction);
  // S13-AC6: gắn payment_transaction mà thiếu confirm_payment_manual → 403, kiểm TRƯỚC dữ liệu.
  if (hasTxn && !has(me, PERM_CONFIRM)) return beError("DRF_FORBIDDEN");
  if (hasInvoice && hasTxn) return beError("HT_ONE_SOURCE"); // S13-AC4
  if (!hasInvoice && !hasTxn) return beError("HT_NO_SOURCE");
  const store = load();
  const requestId = typeof b.request_id === "string" ? b.request_id : "";
  if (requestId && !UUID_RE.test(requestId)) return beError("HT_REQUEST_ID_INVALID");
  return hasTxn ? createPaymentRefund(me, store, b, requestId) : createInvoiceRefund(me, store, b, requestId);
}

export function mockRefundsApi(req: MockRequest): MockResponse {
  const me = mockRequireUser(req);
  if (!me) return MOCK_UNAUTHORIZED;
  { const c = takeConflict(req); if (c) return c; }
  if (!/^\/api\/sales\/refunds\/create\/?$/.test(req.path)) return beError("NOT_FOUND");
  if (req.method !== "POST") return beError("METHOD_NOT_ALLOWED", { method: req.method });
  if (!has(me, PERM_REFUND)) return beError("DRF_FORBIDDEN");
  return createRefundMock(me, req.body);
}

// ---------------------------------------------------------------------------------------------------------------------
// S16 — phiếu hoàn tiền chờ chuyển: danh sách hợp nhất (payment_transaction + sales_invoice) + confirm/mark-failed/retry.
// Contract THỰC TẾ ở 03-dev-notes.md "Lô L9 — S14, S15, S16 (BE)". GET đòi sales.view_refund (Chủ, Quản lý); ba action
// đòi sales.confirm_refund (chỉ Chủ) — Quản lý vẫn xem được danh sách, `available_actions` luôn rỗng.

type RefundEntry = { kind: "payment"; r: MockRefund } | { kind: "invoice"; o: Order; r: MockOrderRefund };

function allRefundEntries(store: Store): RefundEntry[] {
  const out: RefundEntry[] = store.txnRefunds.map((r) => ({ kind: "payment", r }) as RefundEntry);
  store.orders.forEach((o) => o.refunds.forEach((r) => out.push({ kind: "invoice", o, r })));
  return out;
}

function findRefundEntry(store: Store, id: number): RefundEntry | null {
  return allRefundEntries(store).find((e) => e.r.id === id) || null;
}

function refundQueueActions(me: Me, status: string): string[] {
  if (!has(me, PERM_CONFIRM_REFUND)) return [];
  if (status === "PENDING") return ["confirm", "mark_failed"];
  if (status === "FAILED") return ["retry"];
  return [];
}

/** Tên/SĐT khách của phiếu hoàn tiền: `null` kèm lý do khi bị che (V2 hoặc quá cửa sổ); không có đơn thì bỏ khoá. */
function refundCustomer(me: Me, o: Order | null): Pick<RefundQueueItem, "customer_name" | "customer_phone" | "customer_hidden_reason"> {
  if (!o) return { customer_name: undefined, customer_phone: undefined };
  const reason = hiddenReason(me, o);
  return reason
    ? { customer_name: null, customer_phone: null, customer_hidden_reason: reason }
    : { customer_name: o.customer.name, customer_phone: o.customer.phone, customer_hidden_reason: null };
}

function refundQueueItem(me: Me, store: Store, e: RefundEntry): RefundQueueItem {
  const actionsFor = refundQueueActions(me, e.r.status);
  if (e.kind === "payment") {
    const entry = findEntry(store, e.r.txnId);
    const o = entry?.o || null;
    return {
      ...paymentRefundShape(e.r),
      order_code: o ? o.code : null,
      ...refundCustomer(me, o),
      source_bank_txn_id: entry?.p.bank_txn_id,
      failure_reason: e.r.failure_reason,
      available_actions: actionsFor,
    };
  }
  const { o, r } = e;
  const source = o.payments.find((p) => p.match_status === "MATCHED")?.bank_txn_id;
  return {
    ...invoiceRefundShape(o, r, r.is_partial),
    order_code: o.code,
    ...refundCustomer(me, o),
    source_bank_txn_id: source,
    failure_reason: r.failure_reason,
    available_actions: actionsFor,
  };
}

function refundQueueList(me: Me, query: URLSearchParams): MockResponse {
  const statuses = (query.get("status") || "").split(",").map((s) => s.trim()).filter(Boolean);
  const page = Math.max(1, Number(query.get("page") || "1") || 1);
  const month = query.get("month") || "";
  if (month && !/^\d{4}-(0[1-9]|1[0-2])$/.test(month)) return beError("INVALID_FILTER", { param: "month" });
  const store = load();
  const hit = (refundQueueMode() === "empty" ? [] : allRefundEntries(store))
    .filter((e) => !statuses.length || statuses.includes(e.r.status))
    // Lô 3 R3: `month=YYYY-MM` lọc theo ngày tạo phiếu theo giờ Việt Nam.
    .filter((e) => !month || dayVN(e.r.created_at || "").slice(0, 7) === month)
    .sort((a, b) => ((a.r.created_at || "") < (b.r.created_at || "") ? 1 : (a.r.created_at || "") > (b.r.created_at || "") ? -1 : b.r.id - a.r.id));
  const pages = Math.max(1, Math.ceil(hit.length / PAGE_SIZE));
  if (page > pages) return { status: 404, body: { detail: "Trang không hợp lệ." } };
  const link = (n: number) => {
    const qs = new URLSearchParams(query);
    qs.set("page", String(n));
    return `http://localhost:8000/api/sales/refunds/?${qs.toString()}`;
  };
  const body: Paginated<RefundQueueItem> = {
    count: hit.length,
    next: page < pages ? link(page + 1) : null,
    previous: page > 1 ? link(page - 1) : null,
    results: hit.slice((page - 1) * PAGE_SIZE, page * PAGE_SIZE).map((e) => refundQueueItem(me, store, e)),
  };
  return { status: 200, body };
}

function confirmRefundMock(me: Me, id: number, body: unknown): MockResponse {
  const b = (body && typeof body === "object" ? body : {}) as Record<string, unknown>;
  const txnRef = typeof b.bank_txn_ref === "string" ? b.bank_txn_ref.trim() : "";
  const store = load();
  const e = findRefundEntry(store, id);
  if (!e) return beError("NOT_FOUND");
  if (e.r.status === "REFUNDED") return beError("HT_ALREADY_DONE");
  if (!txnRef) return beError("HT_CONFIRM_TXN_REQUIRED");
  e.r.status = "REFUNDED";
  e.r.bank_txn_ref = txnRef;
  e.r.confirmed_by = me.id;
  e.r.confirmed_at = isoVN(Date.now());
  // Phiếu gắn giao dịch (S13) được xác nhận → giao dịch gốc tự sang RESOLVED/REFUNDED (S13-AC2).
  if (e.kind === "payment") {
    const entry = findEntry(store, e.r.txnId);
    if (entry && entry.p.resolution_status === "OPEN") closeEntry(me, entry.p, "REFUNDED", `Mã GD hoàn ${txnRef}`);
  }
  save(store);
  return { status: 200, body: { status: e.r.status, status_label: REFUND_LABEL[e.r.status], confirmed_at: e.r.confirmed_at } };
}

function markRefundFailedMock(id: number, body: unknown): MockResponse {
  const b = (body && typeof body === "object" ? body : {}) as Record<string, unknown>;
  const reason = typeof b.reason === "string" ? b.reason.trim() : "";
  const store = load();
  const e = findRefundEntry(store, id);
  if (!e) return beError("NOT_FOUND");
  if (e.r.status === "REFUNDED") return beError("HT_ALREADY_DONE");
  if (e.r.status !== "PENDING") return beError("HT_MARK_FAILED_WRONG_STATUS");
  e.r.status = "FAILED";
  e.r.failure_reason = reason;
  save(store);
  return { status: 200, body: { status: e.r.status, status_label: REFUND_LABEL[e.r.status], failure_reason: e.r.failure_reason } };
}

function retryRefundMock(id: number): MockResponse {
  const store = load();
  const e = findRefundEntry(store, id);
  if (!e) return beError("NOT_FOUND");
  if (e.r.status === "REFUNDED") return beError("HT_ALREADY_DONE");
  if (e.r.status !== "FAILED") return beError("HT_RETRY_WRONG_STATUS");
  // S16-AC6: phiếu FAILED không tính vào "đã hoàn" — số còn hoàn có thể đã bị phiếu khác lấp đầy trong lúc chờ.
  const max = e.kind === "payment" ? (() => { const entry = findEntry(store, e.r.txnId); return entry ? refundableOf(store, entry.p) : 0; })() : refundableOfOrderMock(e.o);
  if (Number(e.r.amount) > max) return beError("HT_OVER_REFUNDABLE", { max: vndD(max) });
  e.r.status = "PENDING";
  e.r.failure_reason = ""; // giả định dev BE #4
  save(store);
  return { status: 200, body: { status: e.r.status, status_label: REFUND_LABEL[e.r.status], failure_reason: "" } };
}

export function mockRefundQueueApi(req: MockRequest): MockResponse {
  const me = mockRequireUser(req);
  if (!me) return MOCK_UNAUTHORIZED;
  { const c = takeConflict(req); if (c) return c; }
  if (!has(me, PERM_VIEW_REFUND) || refundQueueMode() === "forbidden") return beError("DRF_FORBIDDEN");
  const [path, q = ""] = req.path.split("?");
  if (path === "/api/sales/refunds/") {
    if (req.method !== "GET") return beError("METHOD_NOT_ALLOWED", { method: req.method });
    if (refundQueueMode() === "fail") return { status: 500, body: null };
    return refundQueueList(me, new URLSearchParams(q));
  }
  const one = /^\/api\/sales\/refunds\/(\d+)\/$/.exec(path);
  if (one) {
    if (req.method !== "GET") return beError("METHOD_NOT_ALLOWED", { method: req.method });
    const store = load();
    const e = findRefundEntry(store, Number(one[1]));
    return e ? { status: 200, body: refundQueueItem(me, store, e) } : beError("NOT_FOUND");
  }
  const m = /^\/api\/sales\/refunds\/(\d+)\/(confirm|mark-failed|retry)\/?$/.exec(path);
  if (!m) return beError("NOT_FOUND");
  if (req.method !== "POST") return beError("METHOD_NOT_ALLOWED", { method: req.method });
  // Cả 3 action đòi sales.confirm_refund — kiểm TRƯỚC khi tra phiếu (S16-AC7).
  if (!has(me, PERM_CONFIRM_REFUND)) return beError("DRF_FORBIDDEN");
  const id = Number(m[1]);
  if (m[2] === "confirm") return confirmRefundMock(me, id, req.body);
  if (m[2] === "mark-failed") return markRefundFailedMock(id, req.body);
  return retryRefundMock(id);
}

type RefundQMode = "ok" | "fail" | "empty" | "forbidden";
function refundQueueMode(): RefundQMode {
  try {
    const v = typeof window === "undefined" ? null : window.localStorage.getItem(REFUND_MODE_KEY);
    return v === "fail" || v === "empty" || v === "forbidden" ? v : "ok";
  } catch {
    return "ok";
  }
}

function meOf(username: string): Me | null {
  const u = mockUsers().find((x) => x.username === username);
  if (!u) return null;
  return { id: u.id, username: u.username, display_name: u.display_name, groups: u.groups, permissions: mockPermsOf(u) } as unknown as Me;
}

if (process.env.NEXT_PUBLIC_USE_MOCK === "1" && typeof window !== "undefined") {
  const w = window as unknown as { __caveMock?: Record<string, unknown> };
  w.__caveMock = {
    ...(w.__caveMock || {}),
    conflictNext: () => {
      conflictOnce = true;
      return "POST kế tiếp sẽ trả 409.";
    },
    orders: (m: Mode) => {
      window.localStorage.setItem(MODE_KEY, m);
      return `Chế độ mock đơn: ${m}`;
    },
    resetOrders: () => {
      memory = null;
      window.sessionStorage.removeItem(STORE_KEY);
      return "Đã gieo lại đơn mock.";
    },
    orderJson: (username: string, id: number) => {
      const u = mockUsers().find((x) => x.username === username);
      const o = load().orders.find((x) => x.id === id);
      if (!u || !o) return null;
      const perms = mockPermsOf(u);
      const me = { id: u.id, groups: u.groups, permissions: perms } as unknown as Me;
      return detail(me, o);
    },
    payments: (m: QMode) => {
      window.localStorage.setItem(QUEUE_MODE_KEY, m);
      return `Chế độ mock hàng chờ: ${m}`;
    },
    /** S12-AC5: đơn tự huỷ "trong lúc Chủ đang xem" (danh sách cũ vẫn còn nút). */
    expireOrder: (id: number) => {
      const store = load();
      const o = store.orders.find((x) => x.id === id);
      if (!o) return null;
      o.status = "AUTO_CANCELLED";
      save(store);
      return o.status;
    },
    /** S16 nay đã có màn thật — devtool giữ chữ ký cũ (dùng bởi e2e hồi quy s12_s13) nhưng chạy qua đúng luật thật,
     * dưới danh "Lộc" (chỉ Chủ mới confirm được). Trả `null` nếu không tìm thấy phiếu. */
    confirmRefund: (refundId: number, ref: string) => {
      const loc = meOf("loc");
      if (!loc) return null;
      const res = confirmRefundMock(loc, refundId, { bank_txn_ref: ref });
      return res.status === 200 ? (res.body as { status: string }).status : null;
    },
    /** #15 (E2E): webhook về muộn khác mã làm khoản có nhãn nghi trùng SAU khi màn đã tải (409 PAYMENT_DUPLICATE_WARNING lúc lập phiếu hoàn tiền). */
    flagDuplicate: (paymentId: number) => {
      const store = load();
      const e = findEntry(store, paymentId);
      if (!e) return null;
      e.p.duplicate_warning = LATE_WARNING;
      save(store);
      return e.p.duplicate_warning;
    },
    /** E2E: gọi thẳng luật resolve như gọi API (kiểm lớp chặn "BE": S12-AC4/AC6). */
    resolveJson: (username: string, id: number, body: unknown) => {
      const me = meOf(username);
      if (!me) return null;
      if (!me.permissions.includes(PERM_CONFIRM)) return { status: 403 };
      return resolve(me, id, body);
    },
    /** Phiếu hoàn tiền đã lập cho một giao dịch (để e2e lấy id giả lập S16). */
    txnRefundsOf: (txnId: number) => refundsOf(load(), txnId).map((r) => ({ ...r })),
    queueJson: (username: string, status = "OPEN") => {
      const me = meOf(username);
      if (!me) return null;
      return queueList(me, new URLSearchParams({ resolution_status: status })).body;
    },
    refundJson: (username: string, body: unknown) => {
      const me = meOf(username);
      if (!me) return null;
      if (!me.permissions.includes(PERM_REFUND)) return { status: 403 };
      return createRefundMock(me, body);
    },
    // ---- S16: phiếu hoàn tiền chờ chuyển ----
    refunds: (m: RefundQMode) => {
      window.localStorage.setItem(REFUND_MODE_KEY, m);
      return `Chế độ mock phiếu hoàn tiền: ${m}`;
    },
    /** JSON danh sách `status=PENDING,FAILED` đúng như người đó nhận (e2e kiểm cột + available_actions). */
    refundQueueJson: (username: string) => {
      const me = meOf(username);
      if (!me) return null;
      if (!me.permissions.includes(PERM_VIEW_REFUND)) return { status: 403 };
      return refundQueueList(me, new URLSearchParams({ status: "PENDING,FAILED" })).body;
    },
    /** E2E: gọi thẳng confirm/mark-failed/retry như gọi API (kiểm lớp chặn "BE" — S16-AC4/AC5/AC6/AC7). */
    confirmRefundJson: (username: string, id: number, body: unknown) => {
      const me = meOf(username);
      if (!me) return null;
      if (!me.permissions.includes(PERM_CONFIRM_REFUND)) return { status: 403 };
      return confirmRefundMock(me, id, body);
    },
    markRefundFailedJson: (username: string, id: number, body: unknown) => {
      const me = meOf(username);
      if (!me) return null;
      if (!me.permissions.includes(PERM_CONFIRM_REFUND)) return { status: 403 };
      return markRefundFailedMock(id, body);
    },
    retryRefundJson: (username: string, id: number) => {
      const me = meOf(username);
      if (!me) return null;
      if (!me.permissions.includes(PERM_CONFIRM_REFUND)) return { status: 403 };
      return retryRefundMock(id);
    },
    /** E2E: gọi thẳng luật cancel như gọi API (kiểm lớp chặn "BE" — S14-AC4/AC5/AC6/AC8). */
    cancelJson: (username: string, id: number, body: unknown) => {
      const u = mockUsers().find((x) => x.username === username);
      const o = load().orders.find((x) => x.id === id);
      if (!u || !o) return null;
      if (!mockPermsOf(u).includes(PERM_CANCEL)) return { status: 403 };
      return cancel(o, body);
    },
    /** E2E: gọi thẳng luật confirm-payment của mock như gọi API (bỏ qua ô FE) — kiểm lớp chặn phía "BE" (B13). */
    confirmJson: (username: string, id: number, body: unknown) => {
      const u = mockUsers().find((x) => x.username === username);
      const o = load().orders.find((x) => x.id === id);
      if (!u || !o) return null;
      const me = { id: u.id, username: u.username, display_name: u.username, groups: u.groups, permissions: mockPermsOf(u) } as unknown as Me;
      return confirm(me, o, body);
    },
    /** OS-2 (E2E): lùi mốc `reserved_until` của đơn thiếu tiền để đơn thành đơn giữ chờ tiền quá giờ (`held_for_payment = true`). */
    ageUnderpaidOrder: (id = 106, overdueMinutes = 135) => {
      const store = load();
      const o = store.orders.find((x) => x.id === id);
      if (!o) return null;
      o.reserved_until = isoVN(Date.now() - overdueMinutes * 60_000);
      save(store);
      return { id: o.id, code: o.code, reserved_until: o.reserved_until, held_for_payment: isHeldForPaymentMock(o, store) };
    },
    /** OS-2 (E2E): gọi thẳng luật cancel-underpaid theo vai để kiểm 403/400/409/idempotent. */
    cancelUnderpaidJson: (username: string, id: number, body: unknown) => {
      const u = mockUsers().find((x) => x.username === username);
      const o = load().orders.find((x) => x.id === id);
      if (!u || !o) return null;
      const perms = mockPermsOf(u);
      if (!perms.includes(PERM_CANCEL) || !perms.includes(PERM_REFUND)) return { status: 403 };
      const me = { id: u.id, username: u.username, display_name: u.display_name || u.username, groups: u.groups, permissions: perms } as unknown as Me;
      return cancelUnderpaid(me, o, body);
    },
  };
}

const MOCK_UNDERPAID_HOLD_ALERT_HOURS = 24;

/**
 * OS-2 (02b §4.5 + chốt bổ sung contract với Lô 1 BE): khối `underpaid_held` của `/api/dashboard/attention/`.
 * Tối đa 10 dòng, cũ nhất trước (`reserved_until` tăng dần); mỗi item có `urgent: boolean` (máy chủ tính khi quá 24 giờ);
 * khối có `alert_hours: 24`. Không có tên, SĐT, địa chỉ khách hay giá vốn.
 */
export function mockUnderpaidHeldAttention(nowMs = Date.now()): {
  count: number;
  alert_hours: number;
  items: {
    order_id: number;
    order_code: string;
    total_amount: string;
    paid_total: string;
    missing: string;
    hold_expired_at: string;
    urgent: boolean;
  }[];
} {
  if (mode() === "empty") return { count: 0, alert_hours: MOCK_UNDERPAID_HOLD_ALERT_HOURS, items: [] };
  const store = load();
  const held = store.orders
    .filter((o) => isHeldForPaymentMock(o, store, nowMs))
    .sort((a, b) => Date.parse(a.reserved_until || "") - Date.parse(b.reserved_until || "") || a.id - b.id);
  return {
    count: held.length,
    alert_hours: MOCK_UNDERPAID_HOLD_ALERT_HOURS,
    items: held.slice(0, 10).map((o) => {
      const total = orderTotal(o);
      const paid = paidOf(o, store);
      const expMs = Date.parse(o.reserved_until!);
      return {
        order_id: o.id,
        order_code: o.code,
        total_amount: money(total),
        paid_total: money(paid),
        missing: money(Math.max(0, total - paid)),
        hold_expired_at: o.reserved_until!,
        urgent: !Number.isNaN(expMs) && nowMs - expMs >= MOCK_UNDERPAID_HOLD_ALERT_HOURS * 3_600_000,
      };
    }),
  };
}

/** OS-2: các đơn thiếu tiền quá giờ hiện có trong kho đơn mock, dùng để phản chiếu lên bảng "Đơn hàng gần đây" ở Tổng quan mock. */
export function mockUnderpaidHeldRecentOrders(nowMs = Date.now()): {
  id: number;
  code: string;
  amount: number;
  status: OrderStatus;
  status_label: string;
  expires_at: string | null;
  held_for_payment: boolean;
  reason: { code: string; label: string } | null;
}[] {
  if (mode() === "empty") return [];
  const store = load();
  return store.orders
    .filter((o) => isHeldForPaymentMock(o, store, nowMs))
    .sort((a, b) => (a.created_at < b.created_at ? 1 : a.created_at > b.created_at ? -1 : b.id - a.id))
    .map((o) => ({
      id: o.id,
      code: o.code,
      amount: orderTotal(o),
      status: o.status,
      status_label: ORDER_LABEL[o.status],
      expires_at: o.reserved_until,
      held_for_payment: true,
      reason: reasonOf(o),
    }));
}

/**
 * Lát cắt cho Tổng quan mock (S6-AC5/AC6): số đơn chưa xong (BOOKED + PAID + PROCESSING) và 8 đơn mới nhất, tính từ chính kho đơn
 * này để khớp với bộ lọc "Chưa xong". Chỉ trả khi kho đơn đang dùng bộ mẫu `completion` hoặc đã nhận kết quả từ mock Giao hàng;
 * ngoài hai trường hợp đó Tổng quan giữ seed riêng của nó (các e2e cũ bám seed đó).
 */
export function mockOrdersOverviewSlice(): {
  pending: number;
  recent: { id: number; code: string; amount: number; status: OrderStatus; status_label: string; expires_at: string | null; held_for_payment: boolean; reason: { code: string; label: string } | null }[];
} | null {
  if (mode() === "empty") return null;
  const store = load();
  if (dataset() !== "completion" && !store.linked) return null;
  const sorted = [...store.orders].sort((a, b) => (a.created_at < b.created_at ? 1 : a.created_at > b.created_at ? -1 : b.id - a.id));
  return {
    pending: store.orders.filter((o) => o.status === "BOOKED" || o.status === "PAID" || o.status === "PROCESSING").length,
    recent: sorted.slice(0, 8).map((o) => ({
      id: o.id,
      code: o.code,
      amount: orderTotal(o),
      status: o.status,
      status_label: ORDER_LABEL[o.status],
      expires_at: o.status === "BOOKED" ? o.reserved_until : null,
      held_for_payment: isHeldForPaymentMock(o, store),
      reason: reasonOf(o),
    })),
  };
}
