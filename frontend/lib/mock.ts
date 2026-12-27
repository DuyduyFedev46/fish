// Dữ liệu mock cho Shop — dùng khi NEXT_PUBLIC_USE_MOCK=1 hoặc khi backend chưa chạy.
// Cho phép /shop render và thao tác được (xem catalog, đặt hàng, tra cứu đơn) mà
// không cần Django API thật.

import {
  ApiError,
  type AddressPlaceInput,
  type AddressPlaceResponse,
  type AddressScheme,
  type AddressSearchInput,
  type AddressSearchItem,
  type AddressSearchResponse,
  type AdministrativeLevel,
  type AdministrativeUnit,
  type AdministrativeUnitList,
  type BundleComponent,
  type DeliveryAddressParts,
  type CatalogGroup,
  type CatalogItem,
  type CatalogItemDetail,
  type CatalogResponse,
  type CancelNotice,
  type CreateOrderPayload,
  type CreateOrderResponse,
  type InvalidQtyLine,
  type ItemImage,
  type OrderDelivery,
  type OrderDiscount,
  type OrderLookupInput,
  type OrderLookupResult,
  type OrderState,
  type OutOfStockLine,
  type PaymentCheckoutSession,
  type PriceChangedLine,
  type SaleUnit,
  type StockLevel,
  type VoucherCheckInput,
  type VoucherCheckResult,
  type VoucherReason,
  type VoucherTerms,
} from "./types";
import { todayInVietnam } from "./format";

// Ảnh mẫu cho mock (A4) — sinh BẰNG CODE lúc chạy (SVG data URI), KHÔNG commit tệp ảnh nào vào repo
// (quy ước 2026-09-25, BR-DM-16). Đủ 3 trạng thái theo 02-stories.md: có ảnh, `image: null`, ảnh lỗi
// (data URI không giải mã được — thử khung mặc định A4-AC6 mà không phụ thuộc mạng thật).
function toBase64Utf8(text: string): string {
  if (typeof TextEncoder !== "undefined" && typeof window !== "undefined") {
    const bytes = new TextEncoder().encode(text);
    let binary = "";
    bytes.forEach((b) => (binary += String.fromCharCode(b)));
    return window.btoa(binary);
  }
  return Buffer.from(text, "utf-8").toString("base64");
}

function mockImage(bg: string, label: string, isIllustration = false): ItemImage {
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="480" height="480"><rect width="480" height="480" fill="${bg}"/><text x="240" y="252" font-size="44" text-anchor="middle" fill="white" font-family="sans-serif" font-weight="600">${label}</text></svg>`;
  const src = `data:image/svg+xml;base64,${toBase64Utf8(svg)}`;
  return { alt: label, is_illustration: isIllustration, urls: { thumb: src, card: src, detail: src } };
}

/** Data URI hỏng — không giải mã được, để thử khung mặc định khi ảnh lỗi (A4-AC6), không cần mạng. */
const BROKEN_IMAGE: ItemImage = {
  alt: "Tôm sú tươi",
  is_illustration: false,
  urls: {
    thumb: "data:image/webp;base64,AAAA",
    card: "data:image/webp;base64,AAAA",
    detail: "data:image/webp;base64,AAAA",
  },
};

// Seed giữ lượng bán được (`mock_stock`: kg với món lẻ, số combo với BUNDLE) CHỈ để mock tự tính
// `stock_level` và kiểm đủ hàng lúc đặt. Ra ngoài mock chỉ còn `stock_level` ("in" | "low" | "out"),
// đúng contract 02b §3.1: không có số kg tồn.
type MockSeedGroup = {
  slug: string;
  name: string;
  parent_slug: string | null;
  sort_order: number;
  description: string;
};

function seedGroup(
  slug: string,
  label: string,
  sortOrder: number,
  parentSlug: string | null = null,
  description = ""
): MockSeedGroup {
  return { slug, name: label, parent_slug: parentSlug, sort_order: sortOrder, description };
}

type MockSeedItem = {
  item_code: string;
  name: string;
  item_type: "SIMPLE" | "BUNDLE";
  /** Đơn vị hiển thị cho BUNDLE (mặc định `"combo"`, ví dụ `"hũ"`, CR-10). */
  display_unit?: string;
  /** Trạng thái mở bán (mặc định `"available"`; `"coming_soon"` không có giá và không nhận đặt, CR-11). */
  availability?: "available" | "coming_soon";
  group: MockSeedGroup;
  price: number | null;
  /** Giá niêm yết gốc để tính trần tổng giảm 50% (CR-9, chỉ dùng nội bộ trong mock, không ra wire khi không có giá gạch). */
  list_price?: number;
  /** Giá gạch khi đủ 7 ngày giá cũ không đổi trước đợt giảm (L4, CR-7). */
  compare_at_price?: number | null;
  is_hot_deal?: boolean;
  hot_deal_rank?: number | null;
  /** Số ngày còn chạy tính từ hôm nay giờ VN (`0` = hết hạn 23:59:59 hôm nay). */
  promotion_days_ahead?: number;
  mock_stock: number;
  image: ItemImage | null;
  bundle_components?: BundleComponent[];
};

const MOCK_LOW_STOCK = 3; // khớp mặc định SHOP_LOW_STOCK_KG / SHOP_LOW_STOCK_COMBO ở backend
const MOCK_MIN_STOCK = 0.5;

function stockLevelOf(stock: number): StockLevel {
  if (stock < MOCK_MIN_STOCK) return "out";
  if (stock < MOCK_LOW_STOCK) return "low";
  return "in";
}

// Ghi chú ngắn và thông tin chi tiết giả để chụp màn (02b §3.1–3.2); món không có trong bảng thì để trống.
const MOCK_TEXT: Record<string, { short_note: string; spec: string; storage: string; origin: string; description: string }> = {
  "MUC-ONG": {
    short_note: "Đã bỏ nội tạng",
    spec: "Đã làm sạch, bỏ nội tạng",
    storage: "Cấp đông, giữ ngăn đá",
    origin: "",
    description: "Mực ống thân dày, đã làm sạch sẵn, rã đông là nấu được.",
  },
  "CA-THU-KHUC": { short_note: "Cắt khúc dày 2–3 cm", spec: "", storage: "Cấp đông, giữ ngăn đá", origin: "", description: "" },
  "TOM-SU-TUOI": { short_note: "Size 30–35 con/kg", spec: "", storage: "", origin: "", description: "" },
  "HU-CA-HOI": {
    short_note: "Hũ thuỷ tinh 500 g",
    spec: "Hũ 500 g",
    storage: "Giữ ngăn mát tủ lạnh",
    origin: "Chế biến tại bếp Cá Về",
    description: "Cá hồi cắt lát ngâm nước tương nấu chín để nguội.",
  },
  "HU-GHE-NGAM": {
    short_note: "Hũ thuỷ tinh 500 g",
    spec: "Hũ 500 g",
    storage: "Giữ ngăn mát tủ lạnh, dùng trong 5 ngày",
    origin: "Ghẹ xanh Phan Thiết, chế biến tại bếp Cá Về",
    description: "Ghẹ xanh sơ chế kỹ, ngâm nước tương nấu chín để nguội.",
  },
};

function promotionEndIsoInVietnam(daysAhead = 0): string {
  const endTodayMs = new Date(`${todayInVietnam()}T23:59:59+07:00`).getTime();
  return new Date(endTodayMs + daysAhead * 86_400_000).toISOString().replace(".000Z", "Z");
}

function toWireItem(seed: MockSeedItem): CatalogItem {
  const isBundle = seed.item_type === "BUNDLE";
  const unit: SaleUnit = isBundle ? (seed.display_unit || "combo") : "kg";
  const comingSoon = seed.availability === "coming_soon" || seed.price === null;
  if (comingSoon) {
    return {
      item_code: seed.item_code,
      name: seed.name,
      item_type: seed.item_type,
      unit,
      price: null,
      compare_at_price: null,
      discount_percent: null,
      is_hot_deal: false,
      hot_deal_rank: null,
      promotion_ends_at: null,
      availability: "coming_soon",
      stock_level: "out",
      min_qty: isBundle ? "1" : "0.5",
      qty_step: isBundle ? "1" : "0.5",
      group: { slug: seed.group.slug, name: seed.group.name, parent_slug: seed.group.parent_slug },
      short_note: MOCK_TEXT[seed.item_code]?.short_note ?? "",
      image: seed.image,
    };
  }
  const salePrice = seed.price as number;
  const isHotDeal = Boolean(seed.is_hot_deal);
  const compareAt =
    isHotDeal && seed.compare_at_price && seed.compare_at_price > salePrice ? seed.compare_at_price : null;
  const discountPercent = compareAt ? Math.floor(((compareAt - salePrice) * 100) / compareAt) : null;
  return {
    item_code: seed.item_code,
    name: seed.name,
    item_type: seed.item_type,
    unit,
    price: String(salePrice),
    compare_at_price: compareAt ? String(compareAt) : null,
    discount_percent: discountPercent,
    is_hot_deal: isHotDeal,
    hot_deal_rank: isHotDeal ? (seed.hot_deal_rank ?? null) : null,
    promotion_ends_at: isHotDeal ? promotionEndIsoInVietnam(seed.promotion_days_ahead ?? 0) : null,
    availability: "available",
    stock_level: stockLevelOf(seed.mock_stock),
    min_qty: isBundle ? "1" : "0.5",
    qty_step: isBundle ? "1" : "0.5",
    group: { slug: seed.group.slug, name: seed.group.name, parent_slug: seed.group.parent_slug },
    short_note: MOCK_TEXT[seed.item_code]?.short_note ?? "",
    image: seed.image,
  };
}

function toWireDetail(seed: MockSeedItem): CatalogItemDetail {
  return {
    ...toWireItem(seed),
    description: MOCK_TEXT[seed.item_code]?.description ?? "",
    spec: MOCK_TEXT[seed.item_code]?.spec ?? "",
    storage: MOCK_TEXT[seed.item_code]?.storage ?? "",
    origin: MOCK_TEXT[seed.item_code]?.origin ?? "",
    ...(seed.bundle_components ? { bundle_components: seed.bundle_components } : {}),
  };
}

// Cây nhóm mẫu 2 cấp khớp contract 02b §3.1 & §6.1 (CR-2, CR-4):
// Tươi sống (1) › Combo (1), Cá (2), Hải sản (3); Cấp đông (2); Ngâm tương (3); kèm nhóm cũ "Tôm" rỗng (CR-2-AC5/AC6).
const GROUP_FRESH = seedGroup(
  "tuoi-song",
  "Tươi sống",
  1,
  null,
  "Hải sản tươi, chưa cấp đông, giữ lạnh từ lúc về vựa tới khi giao."
);
const GROUP_COMBO = seedGroup("combo", "Combo", 1, "tuoi-song");
const GROUP_FISH = seedGroup("ca", "Cá", 2, "tuoi-song");
const GROUP_SEAFOOD = seedGroup("hai-san", "Hải sản", 3, "tuoi-song");
const GROUP_FROZEN = seedGroup("cap-dong", "Cấp đông", 2, null);
const GROUP_MARINATED = seedGroup(
  "ngam-tuong",
  "Ngâm tương",
  3,
  null,
  "Các món ngâm tương do Cá Về tự làm sẽ mở bán sớm. Hiện chưa nhận đặt."
);
const GROUP_EMPTY_SHRIMP = seedGroup("tom", "Tôm", 0, null);

const MOCK_GROUPS: MockSeedGroup[] = [
  GROUP_FRESH,
  GROUP_COMBO,
  GROUP_FISH,
  GROUP_SEAFOOD,
  GROUP_FROZEN,
  GROUP_MARINATED,
  GROUP_EMPTY_SHRIMP,
];

const MOCK_CATALOG: MockSeedItem[] = [
  {
    item_code: "CA-BASA-PHILE",
    name: "Cá basa phi lê",
    item_type: "SIMPLE",
    group: GROUP_FISH,
    price: 65000,
    mock_stock: 120,
    image: null,
  },
  {
    item_code: "CA-THU-KHUC",
    name: "Cá thu cắt khúc",
    item_type: "SIMPLE",
    group: GROUP_FISH,
    price: 150000,
    list_price: 200000,
    compare_at_price: 200000,
    is_hot_deal: true,
    hot_deal_rank: 1,
    promotion_days_ahead: 0,
    mock_stock: 60,
    image: mockImage("rgb(10 110 140)", "Ca thu"),
  },
  {
    item_code: "TOM-SU-TUOI",
    name: "Tôm sú tươi",
    item_type: "SIMPLE",
    group: GROUP_SEAFOOD,
    price: 220000,
    list_price: 250000,
    // CR-7-AC4 (02b §6.1): món khuyến mãi nhưng đổi giá niêm yết trong 7 ngày trước -> không hiện giá gạch/%.
    compare_at_price: null,
    is_hot_deal: true,
    hot_deal_rank: 2,
    promotion_days_ahead: 1,
    // Sắp hết (dưới ngưỡng 3 kg) và ảnh hỏng: thử cả nhãn "Sắp hết" lẫn khung dự phòng.
    mock_stock: 2.7,
    image: BROKEN_IMAGE,
  },
  {
    item_code: "MUC-ONG",
    name: "Mực ống",
    item_type: "SIMPLE",
    group: GROUP_SEAFOOD,
    price: 180000,
    mock_stock: 30,
    image: null,
  },
  {
    item_code: "GHEO-BIEN",
    name: "Ghẹ biển",
    item_type: "SIMPLE",
    group: GROUP_SEAFOOD,
    price: 240000,
    mock_stock: 20,
    // Q8 (02-stories.md): ảnh minh hoạ khi chưa có ảnh Lộc tự chụp — Shop phải ghi rõ nhãn.
    image: mockImage("rgb(168 90 7)", "Ghe bien", true),
  },
  {
    item_code: "NGHEU-TRANG",
    name: "Nghêu trắng",
    item_type: "SIMPLE",
    group: GROUP_SEAFOOD,
    price: 45000,
    mock_stock: 80,
    image: null,
  },
  {
    item_code: "CUA-HOANG-DE",
    name: "Cua hoàng đế",
    item_type: "SIMPLE",
    group: GROUP_SEAFOOD,
    price: 950000,
    // Luôn hết hàng: ca cố định cho QA (02b §1.6).
    mock_stock: 0,
    image: null,
  },
  {
    item_code: "CA-HOI-NA-UY",
    name: "Cá hồi Na Uy phi lê",
    item_type: "SIMPLE",
    group: GROUP_FROZEN,
    price: 320000,
    mock_stock: 25,
    image: null,
  },
  {
    item_code: "COMBO-HAISAN-GD",
    name: "Combo hải sản gia đình",
    item_type: "BUNDLE",
    group: GROUP_COMBO,
    price: 450000,
    mock_stock: 15,
    // A4-AC8: ảnh của COMBO, không tự lấy ảnh thành phần (dù CA-BASA-PHILE ở trên đang image:null).
    image: mockImage("rgb(21 127 61)", "Combo"),
    bundle_components: [
      { item_code: "CA-BASA-PHILE", name: "Cá basa phi lê", qty_per_bundle: "1", unit: "kg" },
      { item_code: "TOM-SU-TUOI", name: "Tôm sú tươi", qty_per_bundle: "0.5", unit: "kg" },
      { item_code: "MUC-ONG", name: "Mực ống", qty_per_bundle: "0.5", unit: "kg" },
    ],
  },
  {
    item_code: "COMBO-LAU-HAISAN",
    name: "Combo lẩu hải sản",
    item_type: "BUNDLE",
    group: GROUP_COMBO,
    price: 380000,
    // Combo sắp hết (ráp được 2 bộ, dưới ngưỡng 3).
    mock_stock: 2,
    // A4-AC8: combo chưa có ảnh riêng -> khung mặc định (không mượn ảnh Tôm sú/Mực ống/Nghêu).
    image: null,
    bundle_components: [
      { item_code: "TOM-SU-TUOI", name: "Tôm sú tươi", qty_per_bundle: "0.3", unit: "kg" },
      { item_code: "MUC-ONG", name: "Mực ống", qty_per_bundle: "0.3", unit: "kg" },
      { item_code: "NGHEU-TRANG", name: "Nghêu trắng", qty_per_bundle: "0.5", unit: "kg" },
    ],
  },
  {
    item_code: "HU-CA-HOI",
    name: "Hũ cá hồi ngâm tương 500 g",
    item_type: "BUNDLE",
    display_unit: "hũ",
    availability: "coming_soon",
    group: GROUP_MARINATED,
    price: null,
    mock_stock: 0,
    // CR-11-AC1, AC2 (02b §3.1 & §6.1): món BUNDLE đơn vị "hũ" ở trạng thái "Sắp có", không giá, không nhận đặt.
    image: mockImage("rgb(140 80 20)", "Hu ca hoi", true),
    bundle_components: [
      { item_code: "CA-HOI-NA-UY", name: "Cá hồi Na Uy phi lê", qty_per_bundle: "0.5", unit: "kg" },
    ],
  },
  {
    item_code: "HU-GHE-NGAM",
    name: "Hũ ghẹ ngâm tương 500 g",
    item_type: "BUNDLE",
    display_unit: "hũ",
    availability: "available",
    group: GROUP_MARINATED,
    price: 195000,
    mock_stock: 10,
    // CR-4-AC1, CR-10-AC2 (02b §6.1): 1 hũ đang bán theo "đ/hũ", là BUNDLE ở mục Ngâm tương nhưng không lọt vào mục Combo.
    image: mockImage("rgb(120 65 25)", "Hu ghe", true),
    bundle_components: [
      { item_code: "GHEO-BIEN", name: "Ghẹ biển", qty_per_bundle: "0.5", unit: "kg" },
    ],
  },
];

// Kho đơn cho mock (02b §1.6) — lưu vào localStorage vì luồng cổng thanh toán đưa khách sang một "trang khác"
// (giả lập bằng điều hướng trình duyệt thật) rồi quay về, mỗi lần như vậy nạp lại toàn bộ JS.
// SĐT KHÔNG được lưu ở đâu: chỉ lưu băm (`phone_key`), để ngay cả dữ liệu giả cũng không nằm nguyên văn trong storage.
// Đơn mẫu `SO000000-MOCK…` được dựng lại theo giờ hiện tại mỗi lần đọc, chỉ phần đã bị thay đổi (vd. vừa trả tiền) mới được lưu.
type MockOrderLine = { item_code: string; name: string; unit: SaleUnit; qty: number; amount: number };

type MockOrder = {
  order_code: string;
  phone_key: string;
  request_id: string | null;
  lines: MockOrderLine[];
  total: number;
  placed_at: number;
  hold_until: number;
  /** Thời điểm (epoch ms) mô phỏng "tiền về" — chỉ mock dùng, vẫn sống sót qua điều hướng thật. */
  pay_confirm_at: number | null;
  paid_at: number | null;
  delivered_at: number | null;
  status: "BOOKED" | "PROCESSING" | "COMPLETED" | "CANCELLED" | "AUTO_CANCELLED";
  /** Trạng thái phiếu giao (CONFIRMING…FAILED); null = chưa có phiếu. */
  delivery_code: string | null;
  cancel: { scope: "full" | "partial"; reason_code: string; amount: number } | null;
  late_payment: boolean;
  /** Số lần mở cổng thanh toán còn phải báo lỗi (ca D1 lỗi mở cổng). */
  checkout_fails: number;
  /** Mã giảm giá đã áp lúc đặt (3b). `total` là tổng sau giảm. */
  voucher?: { code: string; amount: number } | null;
  /** Mốc bắt đầu chờ tiền về (D3), do mock ghi như máy chủ thật sẽ ghi. */
  pending_since?: number | null;
  /** OS-2 (02b §4.6): tổng tiền khách đã chuyển cho đơn BOOKED (thiếu tiền quá giờ -> `payment_short`). */
  paid_amount?: number;
};

const ORDERS_STORAGE_KEY = "cangcaloc_mock_orders_v4";
const MOCK_ORDERING_STORAGE_KEY = "cangcaloc_mock_shop_ordering_v1";
const DEFAULT_MOCK_PAUSED_SINCE = "2026-12-27T03:15:00Z";
const MOCK_HOLD_MINUTES = 30;
const MOCK_PAYMENT_PENDING_MINUTES = 5;
const MOCK_HOTLINE = "0900000000";
const MIN = 60 * 1000;

/** Băm FNV-1a 32 bit: đủ để so khớp SĐT trong mock mà không lưu số thật. */
function phoneKey(phone: string): string {
  let h = 0x811c9dc5;
  for (let i = 0; i < phone.length; i++) {
    h ^= phone.charCodeAt(i);
    h = Math.imul(h, 0x01000193);
  }
  return (h >>> 0).toString(16);
}

/** "+84 900 000 001" | "0900000001" -> "0900000001". */
function normalizePhone(raw: string): string {
  const digits = raw.replace(/[\s.\-()]/g, "");
  return digits.startsWith("+84") ? `0${digits.slice(3)}` : digits.startsWith("84") && digits.length === 11 ? `0${digits.slice(2)}` : digits;
}

const MOCK_SEED_PHONE_KEY = phoneKey("0900000001");

function seedLines(): MockOrderLine[] {
  return [
    { item_code: "MUC-ONG", name: "Mực ống", unit: "kg", qty: 1.5, amount: 270000 },
    { item_code: "COMBO-HAISAN-GD", name: "Combo hải sản gia đình", unit: "combo", qty: 1, amount: 450000 },
  ];
}

const SEED_SUBTOTAL = 720000;

function seedOrder(code: string, now: number, over: Partial<MockOrder>): MockOrder {
  return {
    order_code: code,
    phone_key: MOCK_SEED_PHONE_KEY,
    request_id: null,
    lines: seedLines(),
    total: SEED_SUBTOTAL,
    placed_at: now - 20 * MIN,
    hold_until: now + 10 * MIN,
    pay_confirm_at: null,
    paid_at: null,
    delivered_at: null,
    status: "BOOKED",
    delivery_code: null,
    cancel: null,
    late_payment: false,
    checkout_fails: 0,
    ...over,
  };
}

/** 12 đơn mẫu, mỗi `state` (bảng E6) một đơn; tra bằng SĐT giả 0900000001. */
function seedOrders(now: number): MockOrder[] {
  const paid = { status: "PROCESSING" as const, paid_at: now - 15 * MIN, hold_until: now + 10 * MIN };
  return [
    seedOrder("SO000000-MOCKA1", now, { placed_at: now - 6 * MIN, hold_until: now + 24 * MIN }),
    seedOrder("SO000000-MOCKA2", now, { placed_at: now - 31 * MIN, hold_until: now - 1 * MIN }),
    seedOrder("SO000000-MOCKA3", now, { status: "AUTO_CANCELLED", placed_at: now - 2 * 60 * MIN, hold_until: now - 90 * MIN }),
    seedOrder("SO000000-MOCKA4", now, {
      ...paid,
      status: "CANCELLED",
      delivery_code: "CANCELLED",
      cancel: { scope: "full", reason_code: "DAMAGED_WHEN_PACKING", amount: SEED_SUBTOTAL },
    }),
    seedOrder("SO000000-MOCKA5", now, {
      ...paid,
      status: "CANCELLED",
      delivery_code: "CANCELLED",
      cancel: { scope: "full", reason_code: "UNREACHABLE_AUTO", amount: SEED_SUBTOTAL },
    }),
    seedOrder("SO000000-MOCKA6", now, {
      status: "AUTO_CANCELLED",
      placed_at: now - 3 * 60 * MIN,
      hold_until: now - 150 * MIN,
      late_payment: true,
      cancel: { scope: "full", reason_code: "PAID_AFTER_EXPIRY", amount: SEED_SUBTOTAL },
    }),
    seedOrder("SO000000-MOCKA7", now, { ...paid, delivery_code: "CONFIRMING" }),
    seedOrder("SO000000-MOCKA8", now, { ...paid, delivery_code: "READY" }),
    seedOrder("SO000000-MOCKA9", now, { ...paid, delivery_code: "DELIVERING" }),
    seedOrder("SO000000-MOCKB1", now, { ...paid, delivery_code: "FAILED" }),
    seedOrder("SO000000-MOCKB2", now, {
      ...paid,
      status: "COMPLETED",
      delivery_code: "COMPLETED",
      delivered_at: now - 2 * 60 * MIN,
    }),
    seedOrder("SO000000-MOCKB3", now, {
      ...paid,
      delivery_code: "PREPARING",
      cancel: { scope: "partial", reason_code: "PARTIAL", amount: 270000 },
    }),
    // Đơn còn hạn nhưng mở cổng thanh toán lỗi lần đầu (câu "Chưa mở được trang thanh toán. Thử lại.").
    seedOrder("SO000000-MOCKB4", now, { placed_at: now - 4 * MIN, hold_until: now + 26 * MIN, checkout_fails: 1 }),
    // OS-2 (02b §4.6): đơn chuyển thiếu đã quá giờ giữ hàng -> giữ đơn chờ xử lý (`payment_short`), không tự huỷ.
    seedOrder("SO000000-MOCKB5", now, {
      placed_at: now - 95 * MIN,
      hold_until: now - 65 * MIN,
      paid_amount: 500000,
    }),
  ];
}

function readStoredOrders(): MockOrder[] {
  if (typeof window === "undefined") return [];
  try {
    const raw = window.localStorage.getItem(ORDERS_STORAGE_KEY);
    return raw ? (JSON.parse(raw) as MockOrder[]) : [];
  } catch {
    return [];
  }
}

function writeStoredOrders(orders: MockOrder[]): void {
  if (typeof window === "undefined") return;
  try {
    window.localStorage.setItem(ORDERS_STORAGE_KEY, JSON.stringify(orders));
  } catch {
    // localStorage không khả dụng — mock vẫn chạy trong phiên hiện tại, chỉ không sống sót qua điều hướng thật.
  }
}

/** Đơn đã lưu đè lên đơn mẫu cùng mã; đơn mẫu chưa bị đụng tới thì dựng lại theo giờ hiện tại. */
function allOrders(now: number): MockOrder[] {
  const stored = readStoredOrders();
  const storedCodes = new Set(stored.map((o) => o.order_code));
  return [...seedOrders(now).filter((o) => !storedCodes.has(o.order_code)), ...stored];
}

function saveOrder(order: MockOrder): void {
  const stored = readStoredOrders().filter((o) => o.order_code !== order.order_code);
  stored.push(order);
  writeStoredOrders(stored.slice(-30));
}

/** Xử lý "tới hạn" một cách lười, đúng như job nền thật: tiền về giả lập, hết giờ giữ hàng. Trả `true` nếu đổi. */
function settleOrder(o: MockOrder, now: number): boolean {
  let changed = false;
  if (o.status === "BOOKED" && o.pay_confirm_at != null && now >= o.pay_confirm_at) {
    o.status = "PROCESSING";
    o.paid_at = o.pay_confirm_at;
    o.pay_confirm_at = null;
    o.delivery_code = "CONFIRMING";
    changed = true;
  }
  return changed;
}

type MockState = OrderState;

function stateOf(o: MockOrder, now: number): MockState {
  if (o.status === "BOOKED") {
    if (now < o.hold_until) return "awaiting_payment";
    return (o.paid_amount ?? 0) > 0 ? "payment_short" : "hold_expired";
  }
  if (o.status === "AUTO_CANCELLED") return o.late_payment ? "cancelled" : "expired";
  if (o.status === "CANCELLED") return "cancelled";
  if (o.status === "COMPLETED") return "completed";
  if (o.delivery_code === "DELIVERING") return "delivering";
  if (o.delivery_code === "FAILED") return "delivery_failed";
  return "preparing";
}

const STATUS_LABELS: Record<string, string> = {
  awaiting_payment: "Chờ thanh toán",
  hold_expired: "Chờ thanh toán",
  payment_short: "Đã nhận một phần tiền",
  expired: "Đã huỷ vì quá giờ thanh toán",
  cancelled: "Đã huỷ",
  delivering: "Đang giao",
  delivery_failed: "Giao không thành công",
  completed: "Đã giao",
};

const CANCEL_LABELS: Record<string, string> = {
  DAMAGED_WHEN_PACKING: "Hàng không đạt khi soạn",
  UNREACHABLE_AUTO: "Không liên lạc được để xác nhận đơn",
  PAID_AFTER_EXPIRY: "Hết giờ giữ hàng, tiền về sau",
  PARTIAL: "Một phần đơn không giao được",
};

function deliveryOf(code: string | null): OrderDelivery | null {
  switch (code) {
    case "CONFIRMING":
      return { step: "preparing", step_label: "Chờ vựa gọi xác nhận", awaiting_confirmation: true };
    case "PREPARING":
      return { step: "preparing", step_label: "Đang soạn hàng", awaiting_confirmation: false };
    case "READY":
      return { step: "preparing", step_label: "Đã soạn xong, chờ giao", awaiting_confirmation: false };
    case "DELIVERING":
      return { step: "delivering", step_label: "Đang giao" };
    case "COMPLETED":
      return { step: "delivered", step_label: "Đã giao" };
    case "FAILED":
      return { step: "failed", step_label: "Giao chưa thành công, vựa sẽ liên hệ lại" };
    default:
      return null;
  }
}

function vndText(amount: number): string {
  return `${Math.round(amount).toLocaleString("vi-VN")}đ`;
}

function mockLookupToken(orderCode: string): string {
  return `mock-token.${typeof window !== "undefined" ? window.btoa(orderCode) : orderCode}`;
}

function toWireLookup(o: MockOrder, now: number): OrderLookupResult {
  const state = stateOf(o, now);
  const delivery = deliveryOf(o.delivery_code);
  const discount: OrderDiscount = o.voucher
    ? { source: "voucher", code: o.voucher.code, amount: String(o.voucher.amount) }
    : { source: null, code: null, amount: "0" };
  let cancel_notice: CancelNotice | null = null;
  if (o.cancel) {
    cancel_notice = {
      scope: o.cancel.scope,
      reason_code: o.cancel.reason_code,
      reason_label: CANCEL_LABELS[o.cancel.reason_code] ?? "Cá Về đã huỷ đơn này",
      cancelled_amount: String(o.cancel.amount),
      message: `Cá Về sẽ gọi vào số điện thoại đặt hàng trong 1 ngày làm việc để trả lại ${vndText(o.cancel.amount)}.`,
      hotline: MOCK_HOTLINE,
      policy_url: "/pages/?slug=doi-tra#xu-ly-tien",
    };
  }
  const label =
    state === "preparing"
      ? o.delivery_code === "CONFIRMING"
        ? "Đã thanh toán – chờ vựa gọi xác nhận"
        : "Đang chuẩn bị hàng"
      : STATUS_LABELS[state];
  return {
    order_code: o.order_code,
    status: o.status,
    state,
    status_label: label,
    placed_at: new Date(o.placed_at).toISOString(),
    paid_at: o.paid_at ? new Date(o.paid_at).toISOString() : null,
    delivered_at: o.delivered_at ? new Date(o.delivered_at).toISOString() : null,
    booked_expires_at: o.status === "BOOKED" ? new Date(o.hold_until).toISOString() : null,
    server_now: new Date(now).toISOString(),
    hold_minutes: MOCK_HOLD_MINUTES,
    payment_pending_minutes: MOCK_PAYMENT_PENDING_MINUTES,
    payment_pending_since: o.pending_since ? new Date(o.pending_since).toISOString() : null,
    delivery:
      state === "cancelled" ||
      state === "expired" ||
      state === "hold_expired" ||
      state === "payment_short" ||
      state === "awaiting_payment"
        ? null
        : delivery,
    lines: o.lines.map((l) => ({
      item_code: l.item_code,
      name: l.name,
      unit: l.unit,
      qty: String(l.qty),
      amount: String(l.amount),
      rate: String(Math.round(l.amount / l.qty)),
    })),
    subtotal: String(o.lines.reduce((sum, l) => sum + l.amount, 0)),
    discount,
    total_amount: String(o.total),
    ...(state === "payment_short"
      ? {
          paid_total: String(o.paid_amount ?? 0),
          missing: String(Math.max(0, o.total - (o.paid_amount ?? 0))),
        }
      : {}),
    cancel_notice,
    late_payment: o.late_payment,
    lookup_token: mockLookupToken(o.order_code),
  };
}

function delay<T>(value: T, ms = 250): Promise<T> {
  return new Promise((resolve) => setTimeout(() => resolve(value), ms));
}

// ---- Danh mục địa giới hành chính (STA-01/02, 02b §2.1): mẫu nhỏ, khoá cha-con đúng contract ----
const U = (code: string, name: string): AdministrativeUnit => ({ code, name });
const MOCK_UNITS = {
  current: {
    province: [U("68", "Tỉnh Lâm Đồng"), U("79", "Thành phố Hồ Chí Minh")],
    ward: {
      "68": [U("22918", "Phường Mũi Né"), U("22945", "Phường Phan Thiết"), U("22950", "Xã Hàm Thuận")],
      "79": [U("26734", "Phường Bến Nghé"), U("26737", "Phường Đa Kao")],
    } as Record<string, AdministrativeUnit[]>,
  },
  legacy: {
    province: [U("60", "Tỉnh Bình Thuận"), U("79", "Thành phố Hồ Chí Minh")],
    district: {
      "60": [U("593", "Thành phố Phan Thiết"), U("594", "Huyện Tuy Phong")],
      "79": [U("760", "Quận 1")],
    } as Record<string, AdministrativeUnit[]>,
    ward: {
      "593": [U("22915", "Phường Hàm Tiến"), U("22918", "Phường Mũi Né"), U("22921", "Phường Phú Thủy")],
      "594": [U("22930", "Thị trấn Liên Hương")],
      "760": [U("26734", "Phường Bến Nghé"), U("26737", "Phường Đa Kao")],
    } as Record<string, AdministrativeUnit[]>,
  },
};

function unitError(fields: Record<string, string>): ApiError {
  return new ApiError("Tham số tra cứu địa giới hành chính chưa hợp lệ.", 400, "VALIDATION", {
    code: "VALIDATION",
    fields,
  });
}

/** Tra danh mục mẫu; kiểm tham số như máy chủ (§2.1). */
export async function mockGetAdministrativeUnits(
  scheme: AddressScheme,
  level: AdministrativeLevel,
  parent?: string
): Promise<AdministrativeUnitList> {
  const data = MOCK_UNITS[scheme];
  if (!data) throw unitError({ scheme: "Kiểu địa chỉ chưa hợp lệ." });
  let items: AdministrativeUnit[];
  if (level === "province") {
    items = data.province;
  } else if (level === "district") {
    if (scheme === "current") throw unitError({ level: "Địa chỉ mới không có cấp quận/huyện." });
    if (!parent) throw unitError({ parent: "Thiếu mã đơn vị cấp trên." });
    const found = MOCK_UNITS.legacy.district[parent];
    if (!found) throw unitError({ parent: "Không tìm thấy đơn vị cấp trên." });
    items = found;
  } else if (level === "ward") {
    if (!parent) throw unitError({ parent: "Thiếu mã đơn vị cấp trên." });
    const found = (data.ward as Record<string, AdministrativeUnit[]>)[parent];
    if (!found) throw unitError({ parent: "Không tìm thấy đơn vị cấp trên." });
    items = found;
  } else {
    throw unitError({ level: "Cấp đơn vị chưa hợp lệ." });
  }
  return delay({ scheme, level, parent_code: level === "province" ? null : (parent ?? null), items });
}

// ---- Tìm địa chỉ giả lập (02b §1.9b.3, §1.9b.7): "12" → 2 kết quả (1 khớp 22945 ở current / 22915 ở legacy, 1 suggestion: null);
// chữ `[VIETMAP-LOI]` → 503 ADDRESS_SEARCH_UNAVAILABLE; `[VIETMAP-NHANH]` → 429 throttled. Dữ liệu 100% giả.
const ADDRESS_SEARCH_UNAVAILABLE_TEXT = "Chưa tìm được địa chỉ lúc này. Bạn gõ địa chỉ trực tiếp nhé.";

function foldPlain(raw: string): string {
  return raw
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .replace(/đ/g, "d")
    .replace(/Đ/g, "D")
    .toLowerCase()
    .trim();
}

export async function mockSearchAddress(input: AddressSearchInput): Promise<AddressSearchResponse> {
  if (input.scheme !== "current" && input.scheme !== "legacy") {
    throw unitError({ scheme: "Kiểu địa chỉ chưa hợp lệ." });
  }
  const text = (input.text ?? "").trim().replace(/\s+/g, " ");
  if (text.length < 2 || text.length > 120) {
    throw unitError({ text: "Từ khoá tìm địa chỉ cần từ 2 đến 120 ký tự." });
  }
  const upper = text.toUpperCase();
  if (upper.includes("[VIETMAP-LOI]")) {
    throw new ApiError(ADDRESS_SEARCH_UNAVAILABLE_TEXT, 503, "ADDRESS_SEARCH_UNAVAILABLE", {
      code: "ADDRESS_SEARCH_UNAVAILABLE",
      detail: ADDRESS_SEARCH_UNAVAILABLE_TEXT,
    });
  }
  if (upper.includes("[VIETMAP-NHANH]")) {
    throw new ApiError("Bạn thao tác quá nhanh. Vui lòng thử lại sau vài giây.", 429, "throttled");
  }
  const q = foldPlain(text);
  const candidates: AddressSearchItem[] =
    input.scheme === "legacy"
      ? [
          {
            ref: "auto:mock-matched",
            title: "12 Đường Trần Hưng Đạo",
            subtitle: "Phường Hàm Tiến, Thành phố Phan Thiết, Tỉnh Bình Thuận",
          },
          {
            ref: "auto:mock-unmatched",
            title: "12 Đường Mẫu Khu Mới",
            subtitle: "Phường Ngoài Danh Mục, Tỉnh Giả",
          },
        ]
      : [
          {
            ref: "auto:mock-matched",
            title: "12 Đường Trần Hưng Đạo",
            subtitle: "Phường Phan Thiết, Tỉnh Lâm Đồng",
          },
          {
            ref: "auto:mock-unmatched",
            title: "12 Đường Mẫu Khu Mới",
            subtitle: "Phường Ngoài Danh Mục, Tỉnh Giả",
          },
        ];
  const results = candidates.filter((item) => foldPlain(`${item.title} ${item.subtitle}`).includes(q));
  return delay({ results }, 120);
}

export async function mockGetAddressPlace(input: AddressPlaceInput): Promise<AddressPlaceResponse> {
  if (input.scheme !== "current" && input.scheme !== "legacy") {
    throw unitError({ scheme: "Kiểu địa chỉ chưa hợp lệ." });
  }
  if (!/^(auto|geocode):[A-Za-z0-9_\-+/=.:]{1,500}$/.test(input.ref ?? "")) {
    throw unitError({ ref: "Mã địa điểm chưa hợp lệ." });
  }
  if (input.ref === "auto:mock-error") {
    throw new ApiError(ADDRESS_SEARCH_UNAVAILABLE_TEXT, 503, "ADDRESS_SEARCH_UNAVAILABLE", {
      code: "ADDRESS_SEARCH_UNAVAILABLE",
      detail: ADDRESS_SEARCH_UNAVAILABLE_TEXT,
    });
  }
  if (input.ref === "auto:mock-matched") {
    if (input.scheme === "legacy") {
      return delay(
        {
          street: "12 Đường Trần Hưng Đạo",
          display: "12 Đường Trần Hưng Đạo, Phường Hàm Tiến, Thành phố Phan Thiết, Tỉnh Bình Thuận",
          suggestion: {
            scheme: "legacy",
            province_code: "60",
            district_code: "593",
            ward_code: "22915",
            ward_name: "Phường Hàm Tiến",
          },
        },
        100
      );
    }
    return delay(
      {
        street: "12 Đường Trần Hưng Đạo",
        display: "12 Đường Trần Hưng Đạo, Phường Phan Thiết, Tỉnh Lâm Đồng",
        suggestion: {
          scheme: "current",
          province_code: "68",
          district_code: null,
          ward_code: "22945",
          ward_name: "Phường Phan Thiết",
        },
      },
      100
    );
  }
  return delay(
    {
      street: "12 Đường Mẫu Khu Mới",
      display: "12 Đường Mẫu Khu Mới, Phường Ngoài Danh Mục, Tỉnh Giả",
      suggestion: null,
    },
    100
  );
}

/** Kiểm `delivery_address_parts` như máy chủ (02b §2.2): trả lỗi theo khoá request, rỗng nếu hợp lệ. */
function mockCheckAddressParts(raw: unknown): Record<string, string> {
  const err: Record<string, string> = {};
  if (!raw || typeof raw !== "object" || Array.isArray(raw)) return { delivery_address: "Chọn địa chỉ giao hàng." };
  const p = raw as Partial<DeliveryAddressParts>;
  const street = typeof p.street === "string" ? p.street.split(/\s+/).filter(Boolean).join(" ") : "";
  if (!street || street.length > 200) err.street = "Nhập số nhà, tên đường (tối đa 200 ký tự).";
  if (p.scheme !== "current" && p.scheme !== "legacy") return { ...err, scheme: "Chọn kiểu địa chỉ." };
  const provinces = MOCK_UNITS[p.scheme].province;
  if (typeof p.province_code !== "string" || !provinces.some((u) => u.code === p.province_code)) {
    err.province_code = "Chọn tỉnh/thành phố.";
    err.ward_code = "Chọn phường/xã.";
    if (p.scheme === "legacy") err.district_code = "Chọn quận/huyện.";
    return err;
  }
  let wardParent = p.province_code;
  if (p.scheme === "legacy") {
    const ok = typeof p.district_code === "string" && (MOCK_UNITS.legacy.district[p.province_code] ?? []).some((u) => u.code === p.district_code);
    if (!ok) {
      err.district_code = "Chọn quận/huyện.";
      err.ward_code = "Chọn phường/xã.";
      return err;
    }
    wardParent = p.district_code as string;
  } else if (p.district_code) {
    err.district_code = "Địa chỉ mới không có quận/huyện.";
  }
  const wards = (MOCK_UNITS[p.scheme].ward as Record<string, AdministrativeUnit[]>)[wardParent] ?? [];
  if (typeof p.ward_code !== "string" || !wards.some((u) => u.code === p.ward_code)) err.ward_code = "Chọn phường/xã.";
  return err;
}

function compareSeedGroups(a: MockSeedGroup, b: MockSeedGroup): number {
  return a.sort_order - b.sort_order || a.name.localeCompare(b.name, "vi") || a.slug.localeCompare(b.slug);
}

export async function mockGetCatalog(): Promise<CatalogResponse> {
  // Dựng cây phẳng 2 cấp theo đúng contract 02b §3.1:
  // cấp 1 theo (sort_order, name, slug), mỗi cha theo sau là các con cùng khoá; bỏ nhóm rỗng (CR-2-AC5).
  const directCounts = new Map<string, number>();
  for (const seed of MOCK_CATALOG) {
    directCounts.set(seed.group.slug, (directCounts.get(seed.group.slug) ?? 0) + 1);
  }
  const roots = MOCK_GROUPS.filter((g) => g.parent_slug === null).sort(compareSeedGroups);
  const groups: CatalogGroup[] = [];
  for (const root of roots) {
    const children = MOCK_GROUPS.filter((g) => g.parent_slug === root.slug)
      .sort(compareSeedGroups)
      .filter((c) => (directCounts.get(c.slug) ?? 0) > 0);
    const childSum = children.reduce((sum, c) => sum + (directCounts.get(c.slug) ?? 0), 0);
    const rootCount = (directCounts.get(root.slug) ?? 0) + childSum;
    if (rootCount <= 0) continue;
    groups.push({
      slug: root.slug,
      name: root.name,
      parent_slug: null,
      sort_order: root.sort_order,
      description: root.description,
      item_count: rootCount,
    });
    for (const child of children) {
      groups.push({
        slug: child.slug,
        name: child.name,
        parent_slug: root.slug,
        sort_order: child.sort_order,
        description: child.description,
        item_count: directCounts.get(child.slug) ?? 0,
      });
    }
  }
  const groupOrder = new Map<string, number>(groups.map((g, idx) => [g.slug, idx]));
  const items = [...MOCK_CATALOG]
    .sort(
      (x, y) =>
        (groupOrder.get(x.group.slug) ?? 9999) - (groupOrder.get(y.group.slug) ?? 9999) ||
        x.item_code.localeCompare(y.item_code)
    )
    .map(toWireItem);
  const hot_deal_count = items.filter((i) => i.is_hot_deal).length;
  return delay({ groups, hot_deal_count, items });
}

export async function mockGetCatalogItem(itemCode: string): Promise<CatalogItemDetail | null> {
  const found = MOCK_CATALOG.find((i) => i.item_code === itemCode);
  return delay(found ? toWireDetail(found) : null);
}

// ---- Mã giảm giá giả (02b §3.8). Mã cố định để QA thử từng ca:
//   CAVE10 (10%, trần 100.000đ, đơn từ 300.000đ) · GIAM50K (50.000đ) · MINLON (đơn từ 2.000.000đ -> MIN_ORDER)
//   HETHAN (EXPIRED) · HETLUOT (USED_UP) · UUDAI (BETTER_PROMO) · HETLUC (hợp lệ khi kiểm, hết hiệu lực lúc đặt -> B8)
//   MANGLOI (kiểm mã mất mạng) · NHANH (429). Mã khác -> INVALID.
const MOCK_VOUCHER_ENDS = "2026-12-31T16:59:00Z";
const MOCK_VOUCHER_STARTS = "2026-10-01T00:00:00Z";

function voucherTerms(over: Partial<VoucherTerms>): VoucherTerms {
  return {
    kind: "AMOUNT",
    value: "50000",
    max_discount: null,
    min_order_amount: "0",
    starts_at: MOCK_VOUCHER_STARTS,
    ends_at: MOCK_VOUCHER_ENDS,
    customer_terms: "",
    ...over,
  };
}

const MOCK_VOUCHERS: Record<string, { terms: VoucherTerms; reason?: VoucherReason; autoDiscount?: number }> = {
  CAVE10: {
    terms: voucherTerms({ kind: "PERCENT", value: "10", max_discount: "100000", min_order_amount: "300000", customer_terms: "Áp dụng cho đơn đặt trên web." }),
  },
  GIAM50: {
    terms: voucherTerms({ kind: "PERCENT", value: "50", max_discount: null, min_order_amount: "0" }),
  },
  GIAM50K: { terms: voucherTerms({}) },
  MINLON: { terms: voucherTerms({ value: "100000", min_order_amount: "2000000" }) },
  HETHAN: { terms: voucherTerms({}), reason: "EXPIRED" },
  HETLUOT: { terms: voucherTerms({}), reason: "USED_UP" },
  UUDAI: { terms: voucherTerms({ value: "20000" }), autoDiscount: 60000 },
  HETLUC: { terms: voucherTerms({ kind: "PERCENT", value: "10", max_discount: "100000", min_order_amount: "300000" }) },
};

type VoucherEval = {
  code: string | null;
  valid: boolean | null;
  reason: VoucherReason | null;
  discount: number;
  auto: number;
  missing: number | null;
  terms: VoucherTerms | null;
};

function normalizeVoucherCode(raw: string | undefined): string {
  return (raw ?? "").replace(/\s+/g, "").toUpperCase();
}

/** Cùng thứ tự lý do như `evaluate_voucher` ở máy chủ; giảm làm tròn xuống nguyên đồng, trần 50% đơn. */
function evaluateMockVoucher(rawCode: string | undefined, subtotal: number): VoucherEval {
  const code = normalizeVoucherCode(rawCode);
  if (!code) return { code: null, valid: null, reason: null, discount: 0, auto: 0, missing: null, terms: null };
  const v = MOCK_VOUCHERS[code];
  if (!v) return { code, valid: false, reason: "INVALID", discount: 0, auto: 0, missing: null, terms: null };
  if (v.reason === "EXPIRED" || v.reason === "USED_UP") {
    return { code, valid: false, reason: v.reason, discount: 0, auto: 0, missing: null, terms: null };
  }
  const minOrder = Number(v.terms.min_order_amount);
  if (subtotal < minOrder) {
    return { code, valid: false, reason: "MIN_ORDER", discount: 0, auto: 0, missing: minOrder - subtotal, terms: v.terms };
  }
  let discount = Number(v.terms.value);
  if (v.terms.kind === "PERCENT") {
    discount = Math.floor((subtotal * Number(v.terms.value)) / 100);
    if (v.terms.max_discount) discount = Math.min(discount, Number(v.terms.max_discount));
  }
  discount = Math.min(discount, Math.floor(subtotal / 2));
  const auto = v.autoDiscount ?? 0;
  if (auto >= discount) return { code, valid: false, reason: "BETTER_PROMO", discount: 0, auto, missing: null, terms: v.terms };
  return { code, valid: true, reason: null, discount, auto: 0, missing: null, terms: v.terms };
}

const MOCK_MAX_TOTAL_DISCOUNT_PERCENT = 50;

function mockCartTotals(items: { item_code: string; qty: string }[]): { saleSubtotal: number; listTotal: number } | null {
  let saleSubtotal = 0;
  let listTotal = 0;
  for (const line of items) {
    const item = MOCK_CATALOG.find((i) => i.item_code === line.item_code);
    if (!item || item.availability === "coming_soon" || item.price === null) return null;
    const qty = Number(line.qty);
    const listRate = item.list_price ?? item.price;
    saleSubtotal += Math.round(item.price * qty);
    listTotal += Math.round(listRate * qty);
  }
  return { saleSubtotal, listTotal };
}

/** Trần tổng giảm của đơn không vượt 50% giá niêm yết (CR-9, 02b §3.3). Phần vượt cắt vào mã/PricingRule, không cắt khuyến mãi. */
function capMockOrderDiscount(
  listTotal: number,
  saleSubtotal: number,
  rawDiscount: number
): { discount: number; capApplied: boolean; capNote: string | null } {
  if (rawDiscount <= 0) return { discount: 0, capApplied: false, capNote: null };
  const maxTotalDiscount = Math.floor((listTotal * MOCK_MAX_TOTAL_DISCOUNT_PERCENT) / 100);
  const promoSavings = Math.max(0, listTotal - saleSubtotal);
  const allowedExtra = Math.max(0, maxTotalDiscount - promoSavings);
  if (rawDiscount <= allowedExtra) {
    return { discount: rawDiscount, capApplied: false, capNote: null };
  }
  return {
    discount: allowedExtra,
    capApplied: true,
    capNote: `Mã giảm còn ${vndText(allowedExtra)} vì tổng giảm của đơn tối đa ${MOCK_MAX_TOTAL_DISCOUNT_PERCENT}% giá niêm yết.`,
  };
}

/** Kiểm mã giả (02b §3.4, §3.8). */
export async function mockCheckVoucher(input: VoucherCheckInput): Promise<VoucherCheckResult> {
  const code = normalizeVoucherCode(input.code);
  if (code === "NHANH") throw new ApiError("Bạn thao tác quá nhanh. Vui lòng thử lại sau 60 giây.", 429, "throttled");
  if (code === "MANGLOI" && !sessionFlag("mock_voucher_network_ok")) {
    setSessionFlag("mock_voucher_network_ok");
    throw new TypeError("Failed to fetch");
  }
  if (!input.items?.length) throw new ApiError("Giỏ hàng đang trống.", 400, "VALIDATION", { code: "VALIDATION", fields: { items: "Giỏ hàng đang trống" } });
  const totals = mockCartTotals(input.items);
  if (totals === null) {
    throw new ApiError("Có món không còn bán. Quay lại giỏ để cập nhật.", 400, "VALIDATION", {
      code: "VALIDATION",
      fields: { items: "Có món không còn bán. Quay lại giỏ để cập nhật." },
    });
  }
  const { saleSubtotal, listTotal } = totals;
  const ev = evaluateMockVoucher(code === "MANGLOI" ? "GIAM50K" : code, saleSubtotal);
  const promoApplied = ev.reason === "BETTER_PROMO";
  const cappedVoucher = ev.valid ? capMockOrderDiscount(listTotal, saleSubtotal, ev.discount) : { discount: 0, capApplied: false, capNote: null };
  const cappedAuto = promoApplied ? capMockOrderDiscount(listTotal, saleSubtotal, ev.auto) : { discount: ev.auto, capApplied: false, capNote: null };
  const discount = cappedVoucher.discount;
  const autoAmount = promoApplied ? cappedAuto.discount : ev.auto;
  const totalAfter = saleSubtotal - discount - (promoApplied ? autoAmount : 0);
  return delay({
    code: ev.code,
    valid: ev.valid,
    reason_code: ev.reason,
    subtotal: String(saleSubtotal),
    auto_discount_amount: String(autoAmount),
    discount_amount: String(discount),
    missing_amount: ev.missing === null ? null : String(ev.missing),
    applied: promoApplied && autoAmount > 0
      ? { source: "promo", amount: String(autoAmount) }
      : discount > 0
        ? { source: "voucher", amount: String(discount) }
        : { source: null, amount: "0" },
    total_after: String(totalAfter),
    terms: ev.terms,
    cap_applied: ev.valid ? cappedVoucher.capApplied : false,
    cap_note: ev.valid ? cappedVoucher.capNote : null,
  });
}

function sessionFlag(key: string): boolean {
  try {
    return typeof window !== "undefined" && window.sessionStorage.getItem(key) === "1";
  } catch {
    return false;
  }
}
function setSessionFlag(key: string): void {
  try {
    window.sessionStorage.setItem(key, "1");
  } catch {
    // bỏ qua
  }
}

function genOrderCode(): string {
  // Dạng SO + ngày theo giờ VN (YYMMDD) + 6 ký tự (02b §3.3), không theo múi giờ máy.
  const [y, m, d] = todayInVietnam().split("-");
  const alphabet = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789";
  let tail = "";
  for (let i = 0; i < 6; i++) tail += alphabet[Math.floor(Math.random() * alphabet.length)];
  return `SO${y.slice(2)}${m}${d}-${tail}`;
}

const UUID_RE = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;

function toWireCreate(o: MockOrder, now: number): CreateOrderResponse {
  const lookup = toWireLookup(o, now);
  return {
    order_code: o.order_code,
    status: o.status,
    subtotal: lookup.subtotal,
    discount: lookup.discount,
    total_amount: lookup.total_amount,
    booked_expires_at: new Date(o.hold_until).toISOString(),
    server_now: lookup.server_now,
    hold_minutes: MOCK_HOLD_MINUTES,
    lines: lookup.lines,
    lookup_token: lookup.lookup_token,
  };
}

function readMockPausedSince(customerName: string): string | null {
  if (customerName.includes("#paused")) return DEFAULT_MOCK_PAUSED_SINCE;
  if (typeof window === "undefined") return null;
  try {
    const raw = window.localStorage.getItem(MOCK_ORDERING_STORAGE_KEY);
    if (!raw) return null;
    const parsed = JSON.parse(raw) as { paused?: unknown; paused_since?: unknown };
    if (parsed && parsed.paused === true) {
      return typeof parsed.paused_since === "string" && parsed.paused_since
        ? parsed.paused_since
        : DEFAULT_MOCK_PAUSED_SINCE;
    }
    return null;
  } catch {
    return null;
  }
}

/**
 * Tạo đơn giả (02b §3.3; OS-1 `SHOP_PAUSED` 02b §3.1). Ca cố định cho QA: tên chứa `#timeout` (ghi đơn rồi ném lỗi mạng; gửi lại cùng
 * `client_request_id` trả đơn cũ), `#throttle` (429), `#policy` (409), `#closed` (503 thiếu chính sách), `#paused` (503 tạm ngưng nhận đơn),
 * `#server503` (503 lỗi hệ thống không mã).
 */
export async function mockCreateOrder(payload: CreateOrderPayload): Promise<CreateOrderResponse> {
  const name = payload.customer?.name ?? "";
  if (name.includes("#closed")) {
    throw new ApiError("Shop tạm chưa nhận đơn.", 503, "SHOP_CLOSED");
  }
  if (name.includes("#server503")) {
    throw new ApiError("Lỗi máy chủ (503)", 503);
  }
  const fields: Record<string, string> = {};
  const phone = normalizePhone(payload.customer?.phone ?? "");
  if (!UUID_RE.test(payload.client_request_id ?? "")) fields.client_request_id = "Mã yêu cầu không hợp lệ.";
  if (!name.trim() || name.length > 100) fields.name = "Nhập họ tên người nhận";
  if (!/^0\d{9}$/.test(phone)) fields.phone = "Số điện thoại cần 10 chữ số, bắt đầu bằng 0";
  if (payload.delivery_address_parts != null) {
    Object.assign(fields, mockCheckAddressParts(payload.delivery_address_parts));
  } else if (!payload.delivery_address?.trim() || payload.delivery_address.length > 500) {
    fields.delivery_address = "Nhập địa chỉ giao hàng hoặc chọn trên bản đồ";
  }
  if (!payload.items?.length) {
    fields.items = "Giỏ hàng đang trống";
  } else if (
    payload.items.some(
      (line) => line.expected_rate !== undefined && (typeof line.expected_rate !== "string" || !/^\d+$/.test(line.expected_rate))
    )
  ) {
    fields.items = "Giá trong giỏ chưa hợp lệ.";
  }
  if (payload.privacy_consent && payload.privacy_consent.accepted !== true) {
    fields.consent = "Đánh dấu đồng ý ở trên để đặt hàng.";
  }
  if (Object.keys(fields).length > 0) {
    throw new ApiError("Thông tin đặt hàng chưa hợp lệ.", 400, "VALIDATION", { code: "VALIDATION", fields });
  }

  const now = Date.now();
  const existing = allOrders(now).find((o) => o.request_id === payload.client_request_id);
  if (existing) return delay(toWireCreate(existing, now));

  const pausedSince = readMockPausedSince(name);
  if (pausedSince !== null) {
    const detail = "Cá Về tạm ngưng nhận đơn online.";
    throw new ApiError(detail, 503, "SHOP_PAUSED", {
      code: "SHOP_PAUSED",
      detail,
      paused_since: pausedSince,
    });
  }

  if (name.includes("#policy")) {
    throw new ApiError("Chính sách vừa cập nhật, vui lòng xem và đồng ý lại.", 409, "POLICY_CHANGED", {
      current: { version: 4, version_id: 930, slug: "quyen-rieng-tu" },
    });
  }
  if (name.includes("#throttle")) {
    throw new ApiError("Bạn thao tác quá nhanh. Vui lòng thử lại sau 60 giây.", 429, "throttled");
  }

  // Số lượng sai bước (BR-BH-22): liệt kê mọi dòng sai.
  const invalid: InvalidQtyLine[] = [];
  for (const line of payload.items) {
    const item = MOCK_CATALOG.find((i) => i.item_code === line.item_code);
    if (!item) continue;
    const isBundle = item.item_type === "BUNDLE";
    const q = Math.round(Number(line.qty) * 1000);
    const min = isBundle ? 1000 : 500;
    const step = isBundle ? 1000 : 500;
    if (!Number.isFinite(q) || q < min || q % step !== 0) {
      invalid.push({ item_code: item.item_code, min_qty: isBundle ? "1" : "0.5", qty_step: isBundle ? "1" : "0.5" });
    }
  }
  if (invalid.length > 0) {
    throw new ApiError("Số lượng không hợp lệ.", 400, "INVALID_QTY", { code: "INVALID_QTY", lines: invalid });
  }

  // Hết hàng (BR-BH-24): chỉ trả `out` hoặc `short`, không có số kg.
  // Thứ tự kiểm khớp 02b §3.2: trần đơn -> VOUCHER_INVALID -> PRICE_CHANGED -> OUT_OF_STOCK -> tạo đơn.
  const limitProbe = String(payload.delivery_address_parts?.street ?? payload.delivery_address ?? "").toUpperCase();
  const limits: Record<string, [string, string]> = {
    "[GIOI-HAN-DONG]": ["ORDER_LINE_TOO_LARGE", "Một món đặt quá nhiều so với mức đặt online. Bạn giảm số lượng hoặc gọi hotline để được hỗ trợ."],
    "[GIOI-HAN-DON]": ["ORDER_TOO_LARGE", "Đơn vượt giới hạn đặt online, vui lòng gọi hotline để được hỗ trợ."],
    "[GIOI-HAN-NHIEU-DON]": ["TOO_MANY_OPEN_ORDERS", "Bạn đang có nhiều đơn chưa hoàn tất. Hoàn tất hoặc đợi đơn cũ hết hạn rồi đặt tiếp."],
  };
  for (const [marker, [limitCode, limitText]] of Object.entries(limits)) {
    if (limitProbe.includes(marker)) throw new ApiError(limitText, 400, limitCode, { code: limitCode, detail: limitText });
  }

  let saleSubtotal = 0;
  let listTotal = 0;
  for (const line of payload.items) {
    const item = MOCK_CATALOG.find((i) => i.item_code === line.item_code);
    if (!item || item.availability === "coming_soon" || item.price === null) continue;
    const qty = Number(line.qty);
    const listRate = item.list_price ?? item.price;
    saleSubtotal += Math.round(item.price * qty);
    listTotal += Math.round(listRate * qty);
  }

  // Mã giảm giá (3b + CR-9): server kiểm lại lúc đặt và áp trần tổng 50% giá niêm yết.
  let voucher: MockOrder["voucher"] = null;
  let voucherDiscount = 0;
  if (payload.voucher_code) {
    const forced = normalizeVoucherCode(payload.voucher_code) === "HETLUC";
    const ev = forced ? evaluateMockVoucher("HETHAN", saleSubtotal) : evaluateMockVoucher(payload.voucher_code, saleSubtotal);
    if (!ev.valid) {
      throw new ApiError("Mã giảm giá không còn dùng được.", 400, "VOUCHER_INVALID", {
        code: "VOUCHER_INVALID",
        reason_code: ev.reason ?? "INVALID",
        ...(ev.missing !== null ? { missing_amount: String(ev.missing) } : {}),
      });
    }
    const capped = capMockOrderDiscount(listTotal, saleSubtotal, ev.discount);
    voucherDiscount = capped.discount;
    // TL-3 (02b §3.3): mã bị trần tổng cắt về 0đ thì không gắn mã vào đơn.
    if (voucherDiscount > 0) {
      voucher = { code: ev.code ?? "", amount: voucherDiscount };
    }
  }

  // So giá khách thấy (`expected_rate`) với giá bán hôm nay (CR-8, 02b §3.2 bước 7, trước OUT_OF_STOCK).
  // Món không có trong danh mục hoặc "Sắp có" bỏ qua bước này để bước 8 báo OUT_OF_STOCK (CR-8-AC7, CR-11-AC3).
  const priceChangedLines: PriceChangedLine[] = [];
  for (const line of payload.items) {
    if (line.expected_rate === undefined) continue;
    const item = MOCK_CATALOG.find((i) => i.item_code === line.item_code);
    if (!item || item.availability === "coming_soon" || item.price === null) continue;
    const expected = Number(line.expected_rate);
    if (expected !== item.price) {
      priceChangedLines.push({
        item_code: item.item_code,
        old_price: line.expected_rate,
        new_price: String(item.price),
        reason: !item.is_hot_deal && expected < item.price ? "PROMOTION_ENDED" : "PRICE_UPDATED",
      });
    }
  }
  if (priceChangedLines.length > 0) {
    throw new ApiError("Giá một số món vừa đổi.", 400, "PRICE_CHANGED", {
      code: "PRICE_CHANGED",
      detail: "Giá một số món vừa đổi.",
      lines: priceChangedLines,
      new_total: String(saleSubtotal - voucherDiscount),
    });
  }

  const short: OutOfStockLine[] = [];
  let total = 0;
  const lines: MockOrderLine[] = [];
  for (const line of payload.items) {
    const item = MOCK_CATALOG.find((i) => i.item_code === line.item_code);
    const qty = Number(line.qty);
    const minStock = item?.item_type === "BUNDLE" ? 1 : MOCK_MIN_STOCK;
    if (!item || item.availability === "coming_soon" || item.price === null || item.mock_stock < minStock) {
      short.push({ item_code: line.item_code, stock_level: "out" });
      continue;
    }
    if (qty > item.mock_stock) {
      short.push({ item_code: item.item_code, stock_level: "short" });
      continue;
    }
    const amount = Math.round(item.price * qty);
    total += amount;
    lines.push({
      item_code: item.item_code,
      name: item.name,
      unit: item.item_type === "BUNDLE" ? (item.display_unit || "combo") : "kg",
      qty,
      amount,
    });
  }
  if (short.length > 0) {
    throw new ApiError("Một số món vừa hết hàng.", 400, "OUT_OF_STOCK", { code: "OUT_OF_STOCK", lines: short });
  }

  const order: MockOrder = {
    order_code: genOrderCode(),
    phone_key: phoneKey(phone),
    request_id: payload.client_request_id,
    lines,
    voucher,
    total: total - (voucher?.amount ?? 0),
    placed_at: now,
    hold_until: now + MOCK_HOLD_MINUTES * MIN,
    pay_confirm_at: null,
    paid_at: null,
    delivered_at: null,
    status: "BOOKED",
    delivery_code: null,
    cancel: null,
    late_payment: false,
    // Tên có "#payfail": mở cổng lỗi một lần ngay sau khi đặt (SHOP-FIX-01 AC3).
    checkout_fails: name.includes("#payfail") ? 1 : 0,
  };
  saveOrder(order);

  // Mất phản hồi sau khi máy chủ đã ghi đơn (C4): lần gửi lại cùng mã yêu cầu sẽ trả đơn này.
  if (name.includes("#timeout")) throw new TypeError("Failed to fetch");
  return delay(toWireCreate(order, now));
}

/** Tra đơn giả (02b §3.4). `null` = 404 một câu chung. Token `mock-expired…` -> 401 TOKEN_EXPIRED. */
export async function mockLookupOrder(input: OrderLookupInput): Promise<OrderLookupResult | null> {
  const now = Date.now();
  const code = (input.order_code ?? "").trim().toUpperCase();
  if (input.token) {
    if (input.token.startsWith("mock-expired")) {
      throw new ApiError("Phiên xem đơn đã hết hạn. Nhập số điện thoại để xem lại.", 401, "TOKEN_EXPIRED");
    }
    if (input.token !== mockLookupToken(code)) return delay(null);
  } else if (!input.phone) {
    throw new ApiError("Thông tin tra đơn chưa hợp lệ.", 400, "VALIDATION");
  }
  const record = allOrders(now).find((o) => o.order_code === code);
  if (!record) return delay(null);
  if (!input.token && phoneKey(normalizePhone(input.phone ?? "")) !== record.phone_key) return delay(null);
  if (settleOrder(record, now)) saveOrder(record);
  return delay(toWireLookup(record, now));
}

// Lập bộ tham số cổng thanh toán (BR-TT-01/13/14/17). Hình dạng `fields` (mảng có thứ tự) khớp SDK cổng
// thật. Mock KHÔNG dùng URL trong `fields` để điều hướng (static export không có route nhận POST) — xem
// `goToMockGateway` ở features/checkout/gateway.ts.
export async function mockStartCheckoutSession(orderCode: string): Promise<PaymentCheckoutSession> {
  const now = Date.now();
  const record = allOrders(now).find((o) => o.order_code === orderCode);
  if (!record) throw new ApiError("Không tìm thấy đơn.", 404, "ORDER_NOT_FOUND");
  if (record.checkout_fails > 0) {
    record.checkout_fails -= 1;
    saveOrder(record);
    throw new ApiError("Chưa mở được trang thanh toán. Thử lại.", 400, "CHECKOUT_UNAVAILABLE", {
      code: "CHECKOUT_UNAVAILABLE",
      reason: "MOCK",
    });
  }
  if (settleOrder(record, now)) saveOrder(record);
  if (stateOf(record, now) !== "awaiting_payment") {
    throw new ApiError("Chưa mở được trang thanh toán. Thử lại.", 400, "CHECKOUT_UNAVAILABLE", {
      code: "CHECKOUT_UNAVAILABLE",
      reason: "NOT_PAYABLE",
    });
  }

  const origin = typeof window !== "undefined" ? window.location.origin : "";
  const returnBase = `${origin}/shop/orders?code=${encodeURIComponent(orderCode)}`;

  return delay({
    checkout_url: "https://pay-sandbox.example.invalid/v1/checkout/init",
    environment: "SANDBOX",
    fields: [
      { name: "merchant", value: "MOCK_MERCHANT" },
      { name: "operation", value: "pay" },
      { name: "payment_method", value: "BANK_TRANSFER" },
      { name: "order_amount", value: String(record.total) },
      { name: "currency", value: "VND" },
      { name: "order_invoice_number", value: orderCode },
      { name: "order_description", value: `Thanh toan don hang ${orderCode}` },
      { name: "success_url", value: `${returnBase}&result=success` },
      { name: "error_url", value: `${returnBase}&result=error` },
      { name: "cancel_url", value: `${returnBase}&result=cancel` },
      { name: "signature", value: "mock-signature-khong-dung-that" },
    ],
  });
}

// Chỉ mock dùng: giả lập "tiền sẽ về sau `delayMs`" (`null` = không bao giờ về, để thử màn chờ quá 5 phút).
// Ghi thẳng vào localStorage (không dùng setTimeout) để sống sót qua việc điều hướng thật sang trang "cổng" rồi quay về.
export function mockMarkPaymentPending(orderCode: string, delayMs: number | null): void {
  const now = Date.now();
  const record = allOrders(now).find((o) => o.order_code === orderCode);
  if (!record) return;
  record.pay_confirm_at = delayMs === null ? null : now + delayMs;
  record.pending_since = now;
  saveOrder(record);
}
