// Kiểu dữ liệu khớp Shop API công khai — contract chuẩn ở doc/features/2026-10-06-shop-giao-dien-moi/02b-tech-design.md §3.

export type ItemType = "SIMPLE" | "BUNDLE";

/** Mức tồn công khai (BR-BH-23). Chỉ ba mức, không bao giờ là số kg. */
export type StockLevel = "in" | "low" | "out";
/** Đơn vị bán: kg cho món lẻ; BUNDLE mặc định combo hoặc đơn vị hiển thị do Chủ đặt như "hũ" (BR-DM-43, 02b §6.1). */
export type SaleUnit = "kg" | "combo" | (string & {});
/** Trạng thái mở bán công khai trên Shop (CR-11, 02b §3.1). */
export type ItemAvailability = "available" | "coming_soon";
/** Tiền là chuỗi số nguyên đồng ("278000"), chỉ đổi sang số ở chỗ cần tính. */
export type Money = string;
/** Icon nhóm dùng làm ảnh dự phòng, FE suy từ slug nhóm (features/catalog/groupIcon.ts). */
export type GroupIcon = "fish" | "shrimp" | "squid" | "crab" | "combo" | "snowflake" | "package";

// Ảnh mặt hàng (A4, doc/features/2026-09-26-anh-mat-hang/02-stories.md). Chưa có ảnh -> `image: null`,
// Shop vẽ khung mặc định bằng code (components/catalog/ImageFrame.tsx) — KHÔNG có field id/người tải/tệp
// gốc (bất biến 1: Shop không lộ dữ liệu nội bộ, chỉ nhận URL công khai).
export type ItemImageUrls = { thumb: string; card: string; detail: string };

export type ItemImage = {
  alt: string;
  is_illustration: boolean;
  urls: ItemImageUrls;
};

// Khớp 02b-tech-design §3.1 (CR-2): cây nhóm 2 cấp phẳng, đã sắp theo (`sort_order`, `name`, `slug`).
export type CatalogGroup = {
  slug: string;
  name: string;
  /** Slug nhóm cha cấp 1; `null` khi là mục cấp 1. */
  parent_slug: string | null;
  /** Thứ tự hiển thị Chủ đặt trong ERP. */
  sort_order: number;
  /** Câu mô tả ngắn hiện dưới tiêu đề mục trên Shop; rỗng khi không có. */
  description: string;
  /** Số món đang bán trong nhóm (mục cha gồm món riêng + mọi mục con), không phải số kg. */
  item_count: number;
};

// Khớp 02b-tech-design §3.1 (GET /api/shop/catalog/). Không có khoá nào chứa số kg tồn, giá vốn hay mã lô.
export type CatalogItem = {
  item_code: string;
  name: string;
  item_type: ItemType;
  unit: SaleUnit;
  /** Giá bán hôm nay (đã tính khuyến mãi nếu có kỳ hiệu lực, CR-7); `null` khi món ở trạng thái "Sắp có" (CR-11). */
  price: Money | null;
  /** Giá gạch khi đủ 7 ngày giá niêm yết không đổi trước đợt giảm; ngược lại `null` (L4, CR-7). */
  compare_at_price: Money | null;
  /** Phần trăm giảm làm tròn xuống nguyên % khi có `compare_at_price`; ngược lại `null` (L5, CR-7). */
  discount_percent: number | null;
  /** Có kỳ khuyến mãi hiệu lực hôm nay (chỉ từ `ItemPromotion`, không suy từ lô/tồn, CR-7-AC13). */
  is_hot_deal: boolean;
  /** Thứ tự 1…n trong mục Hot deal do máy chủ xếp sẵn; `null` khi không thuộc Hot deal. */
  hot_deal_rank: number | null;
  /** Hạn kết thúc kỳ khuyến mãi (ISO UTC có `Z`, tương ứng 23:59:59 ngày kết thúc giờ VN); `null` khi không có kỳ. */
  promotion_ends_at: string | null;
  /** Trạng thái mở bán công khai: `"coming_soon"` không có giá và không nhận đặt (CR-11, 02b §3.1). */
  availability: ItemAvailability;
  stock_level: StockLevel;
  min_qty: string;
  qty_step: string;
  group: { slug: string; name: string; parent_slug: string | null };
  short_note: string;
  image: ItemImage | null;
};

export type CatalogResponse = {
  groups: CatalogGroup[];
  /** Số món đang bán có `is_hot_deal = true` (CR-7-AC1, AC12). */
  hot_deal_count: number;
  items: CatalogItem[];
};

export type BundleComponent = {
  item_code: string;
  name: string;
  qty_per_bundle: string;
  unit: SaleUnit;
};

// §3.2 GET /api/shop/catalog/<item_code>/
export type CatalogItemDetail = CatalogItem & {
  description: string;
  spec: string;
  storage: string;
  origin: string;
  bundle_components?: BundleComponent[];
};

// ---- Đặt hàng, tra đơn, thanh toán (02b §3.3–3.5). Kiểu dây = kiểu dùng: tiền là chuỗi `Money`, giờ là ISO UTC có `Z`. ----

export type CreateOrderItemInput = {
  item_code: string;
  /** Chuỗi tối giản: "1", "1.5"; combo luôn nguyên (BR-BH-22). */
  qty: string;
  /** Giá bán trên một đơn vị khách thấy trong giỏ lúc bấm Đặt hàng (CR-8, 02b §3.2). */
  expected_rate?: Money;
};

/** Kiểu địa chỉ (STA-02): mới = tỉnh → phường/xã; cũ = tỉnh → quận/huyện → phường/xã. */
export type AddressScheme = "current" | "legacy";
export type AdministrativeLevel = "province" | "district" | "ward";
export type AdministrativeUnit = { code: string; name: string };
export type AdministrativeUnitList = {
  scheme: AddressScheme;
  level: AdministrativeLevel;
  parent_code: string | null;
  items: AdministrativeUnit[];
};
/** Địa chỉ giao có cấu trúc gửi lúc đặt đơn (02b §2.2). `district_code` null khi `scheme = "current"`. */
export type DeliveryAddressParts = {
  scheme: AddressScheme;
  province_code: string;
  district_code: string | null;
  ward_code: string;
  street: string;
};

// ---- Tìm địa chỉ VietMap qua máy chủ Cá Về (02b §1.9b.3, SHOP-3-04). Không có toạ độ hay mã nội bộ VietMap. ----

export type AddressSearchInput = {
  scheme: AddressScheme;
  text: string;
};

export type AddressSearchItem = {
  ref: string;
  title: string;
  subtitle: string;
};

export type AddressSearchResponse = {
  results: AddressSearchItem[];
};

export type AddressUnitSuggestion = {
  scheme: AddressScheme;
  province_code: string;
  district_code: string | null;
  ward_code: string;
  ward_name: string;
};

export type AddressPlaceInput = {
  scheme: AddressScheme;
  ref: string;
};

export type AddressPlaceResponse = {
  street: string;
  display: string;
  suggestion: AddressUnitSuggestion | null;
};

export type CreateOrderPayload = {
  /** UUID sinh một lần khi mở form, giữ qua các lần "Thử lại" để không tạo đơn trùng (BR-BH-27). */
  client_request_id: string;
  customer: { name: string; phone: string };
  /** Chỉ còn cho tương thích Shop bản cũ; Shop mới gửi `delivery_address_parts` (STA-02). */
  delivery_address?: string;
  delivery_address_parts?: DeliveryAddressParts;
  items: CreateOrderItemInput[];
  privacy_consent?: { accepted: boolean; policy_version_id: number };
  /** Lô 3b. */
  voucher_code?: string;
};

/** Giảm giá của đơn: nguồn là ưu đãi tự động, mã giảm giá, hoặc không có (`code: null`, `amount: "0"`). */
export type OrderDiscount = {
  source: "promo" | "voucher" | null;
  code: string | null;
  amount: Money;
};

/** Một dòng đơn. `amount` là thành tiền gộp (số lượng nhân đơn giá), không có tên người nhận. */
export type OrderLineData = {
  item_code: string;
  name: string;
  unit: SaleUnit;
  qty: string;
  amount: Money;
  /** Đơn giá bán niêm yết (TD-05). Tuỳ chọn vì máy chủ cũ chưa trả. */
  rate?: Money;
};

export type CreateOrderResponse = {
  order_code: string;
  status: string;
  subtotal: Money;
  discount: OrderDiscount;
  total_amount: Money;
  booked_expires_at: string;
  server_now: string;
  hold_minutes: number;
  lines: OrderLineData[];
  lookup_token: string;
};

/** Một dòng lỗi tồn kho: `out` hết hẳn, `short` còn nhưng không đủ số khách đặt. Không có số kg (BR-BH-24). */
export type OutOfStockLine = { item_code: string; stock_level: "out" | "short" };
export type InvalidQtyLine = { item_code: string; min_qty: string; qty_step: string };

/** Một dòng lệch giá khi đặt hàng (`400 PRICE_CHANGED`, CR-8, 02b §3.2). Chỉ có mã hàng và giá bán công khai. */
export type PriceChangedReason = "PROMOTION_ENDED" | "PRICE_UPDATED";
export type PriceChangedLine = {
  item_code: string;
  old_price: Money;
  new_price: Money;
  reason: PriceChangedReason;
};
export type PriceChangedErrorData = {
  code: "PRICE_CHANGED";
  detail: string;
  lines: PriceChangedLine[];
  new_total: Money;
};

/** Lỗi tạo đơn khi Shop đang tạm ngưng nhận đơn (`503 SHOP_PAUSED`, OS-1, BR-BH-37, 02b §2.1). */
export type ShopPausedErrorData = {
  code: "SHOP_PAUSED";
  detail: string;
  paused_since: string | null;
};

/** `state` do máy chủ tính (bảng E6, 02b §3.4.2; OS-2 `payment_short`, 02b §4.6). FE chỉ ánh xạ sang màn (features/checkout/orderState.ts). */
export type OrderState =
  | "awaiting_payment"
  | "hold_expired"
  | "payment_short"
  | "expired"
  | "cancelled"
  | "preparing"
  | "delivering"
  | "delivery_failed"
  | "completed";

/** Thông báo đơn huỷ sau khi đã trả tiền (BR-HT-12). Không có tiến độ phiếu hoàn. */
export type CancelNotice = {
  scope: "full" | "partial";
  reason_code: string;
  reason_label: string;
  cancelled_amount: Money;
  message: string;
  hotline: string;
  policy_url: string;
};

/** `awaiting_confirmation`: máy chủ báo phiếu giao mới nhất đang chờ vựa gọi xác nhận (02b §3.4.2, bổ sung 11/10). */
export type OrderDelivery = {
  step: "preparing" | "delivering" | "delivered" | "failed";
  step_label: string;
  awaiting_confirmation?: boolean;
};

/** Kết quả tra đơn (`POST /api/shop/orders/lookup/`). Không có tên, SĐT hay địa chỉ người nhận. */
export type OrderLookupResult = {
  order_code: string;
  status: string;
  state: OrderState;
  status_label: string;
  placed_at: string;
  paid_at: string | null;
  delivered_at: string | null;
  booked_expires_at: string | null;
  server_now: string;
  hold_minutes: number;
  payment_pending_minutes: number;
  /** Mốc máy chủ bắt đầu chờ tiền về (D3). Tên theo ví dụ ở 02b §12; vắng thì FE dùng mốc ghi trong phiên. */
  payment_pending_since?: string | null;
  delivery: OrderDelivery | null;
  lines: OrderLineData[];
  subtotal: Money;
  discount: OrderDiscount;
  total_amount: Money;
  /** OS-2 (02b §4.6): tổng tiền đã nhận và số còn thiếu; máy chủ chỉ trả khi `state === "payment_short"`. */
  paid_total?: Money;
  missing?: Money;
  cancel_notice: CancelNotice | null;
  late_payment: boolean;
  lookup_token: string;
};

/** Tra bằng mã đơn + SĐT đầy đủ, hoặc mã đơn + mã tra đơn (có cả hai thì máy chủ dùng `token`). */
export type OrderLookupInput = { order_code: string; phone?: string; token?: string };

// Cổng thanh toán (BR-TT-01/13). Shop không tự vẽ QR, cổng lo việc đó. Không hiện tên cổng cho khách.
// Một field gửi cổng thanh toán, ĐÚNG THỨ TỰ máy chủ trả (chữ ký HMAC phụ thuộc thứ tự —
// BR-TT-13). FE không được thêm/bớt/sắp lại/đổi tên field trong mảng này.
export type PaymentGatewayField = { name: string; value: string };

// Bộ tham số lập cổng thanh toán (`POST /api/shop/orders/<order_code>/checkout/`). FE chỉ dựng
// `<form method="POST" action={checkout_url}>` với `fields` làm input ẩn, giữ nguyên thứ tự, rồi submit.
export type PaymentCheckoutSession = {
  checkout_url: string;
  fields: PaymentGatewayField[];
  environment?: "SANDBOX" | "PRODUCTION";
};

// ---- Mã giảm giá (02b §3.8: POST /api/shop/vouchers/check/) ----

export type VoucherReason = "INVALID" | "EXPIRED" | "MIN_ORDER" | "USED_UP" | "BETTER_PROMO";

/** Điều kiện công khai của mã, đủ dựng dòng điều kiện ở giỏ. Không có số lượt còn lại (BR-DM-24). */
export type VoucherTerms = {
  kind: "PERCENT" | "AMOUNT";
  value: string;
  /** AMOUNT thì null. */
  max_discount: Money | null;
  /** "0" = không có đơn tối thiểu. */
  min_order_amount: Money;
  starts_at: string;
  ends_at: string;
  customer_terms: string;
};

export type VoucherCheckInput = {
  /** Vắng thì chỉ báo giá giỏ và ưu đãi tự động. */
  code?: string;
  items: CreateOrderItemInput[];
};

export type VoucherCheckResult = {
  code: string | null;
  /** null khi không gửi mã. */
  valid: boolean | null;
  reason_code: VoucherReason | null;
  subtotal: Money;
  auto_discount_amount: Money;
  discount_amount: Money;
  missing_amount: Money | null;
  applied: { source: "promo" | "voucher" | null; amount: Money };
  /** Tổng hiển thị = số này, FE không tự tính giảm. */
  total_after: Money;
  terms: VoucherTerms | null;
  /** Đã cắt mức giảm của mã theo trần tổng giảm 50% giá niêm yết của đơn (CR-9, 02b §3.4). */
  cap_applied: boolean;
  /** Câu giải thích do máy chủ dựng sẵn khi `cap_applied = true`; ngược lại `null`. */
  cap_note: string | null;
};

export class ApiError extends Error {
  status: number;
  code?: string;
  data?: any;
  constructor(message: string, status: number, code?: string, data?: any) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.code = code;
    this.data = data;
  }
}
