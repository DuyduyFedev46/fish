import type {
  FooterLinkItem,
  OrderingStatusResponse,
  PrivacyPolicyResponse,
  SiteInfoResponse,
} from "./types";

const MOCK_ORDERING_STORAGE_KEY = "cangcaloc_mock_shop_ordering_v1";
const DEFAULT_MOCK_PAUSED_SINCE = "2026-12-27T03:15:00Z";
let inMemoryOrderingStatus: OrderingStatusResponse = { paused: false, paused_since: null };

export function readMockOrderingStatus(): OrderingStatusResponse {
  if (typeof window === "undefined") return inMemoryOrderingStatus;
  try {
    const raw = window.localStorage.getItem(MOCK_ORDERING_STORAGE_KEY);
    if (!raw) return inMemoryOrderingStatus;
    const parsed = JSON.parse(raw) as { paused?: unknown; paused_since?: unknown };
    if (parsed && parsed.paused === true) {
      const pausedSince =
        typeof parsed.paused_since === "string" && parsed.paused_since
          ? parsed.paused_since
          : DEFAULT_MOCK_PAUSED_SINCE;
      return { paused: true, paused_since: pausedSince };
    }
    return { paused: false, paused_since: null };
  } catch {
    return inMemoryOrderingStatus;
  }
}

export function setMockOrderingPaused(paused: boolean, pausedSince?: string | null): OrderingStatusResponse {
  const next: OrderingStatusResponse = paused
    ? { paused: true, paused_since: pausedSince ?? DEFAULT_MOCK_PAUSED_SINCE }
    : { paused: false, paused_since: null };
  inMemoryOrderingStatus = next;
  if (typeof window !== "undefined") {
    try {
      if (paused) {
        window.localStorage.setItem(MOCK_ORDERING_STORAGE_KEY, JSON.stringify(next));
      } else {
        window.localStorage.removeItem(MOCK_ORDERING_STORAGE_KEY);
      }
    } catch {
      // localStorage bị chặn — vẫn giữ trong bộ nhớ phiên hiện tại.
    }
  }
  return next;
}

function installSiteMockTools(): void {
  if (typeof window === "undefined") return;
  const w = window as unknown as { __caveMock?: Record<string, unknown> };
  w.__caveMock = {
    ...(w.__caveMock || {}),
    shopOrdering: (paused?: boolean, pausedSince?: string | null) =>
      typeof paused === "boolean" ? setMockOrderingPaused(paused, pausedSince) : readMockOrderingStatus(),
    setShopPaused: (paused: boolean, pausedSince?: string | null) =>
      setMockOrderingPaused(paused, pausedSince),
  };
}

installSiteMockTools();

export const MOCK_SELLER_INFO: SiteInfoResponse = {
  seller: {
    name: "Vựa Thử Nghiệm",
    business_type: "Hộ kinh doanh",
    registration_no: "0000000000",
    tax_code: "0000000000",
    address: "1 Đường Thử, Phường Thử, Tỉnh Thử",
    phone: "0900000000",
    email: "lienhe@example.com",
    zalo: "0900000000",
    facebook: "https://www.facebook.com/example.shop",
    working_hours: "7:00 – 20:00, thứ Hai đến Chủ nhật",
    registration_issued_by: "Sở Thử Nghiệm",
    registration_issued_on: "2026-01-01",
    // Chưa có link thông báo website -> khối biểu tượng ẩn (05-phap-ly §4).
    website_notice_url: null,
    website_notice_image: null,
  },
  seller_complete: true,
  privacy_consent_required: true,
  confirm_call_notice: false,
  confirm_call_hours: "7:00–20:00",
  confirmation_policy: {
    enabled: true,
    working_hours: "07:00-21:00",
    max_attempts: 3,
    window_minutes: 30,
    decision_minutes: 30,
    auto_cancel_enabled: false,
    refund_deadline_days: 30,
    hotline: "1900 xxxx",
  },
  policies: { return_report_hours: null, min_qty_kg: "0.5", qty_step_kg: "0.5", hold_minutes: 30 },
  address_search_enabled: true,
  ordering: { paused: false, paused_since: null },
};

// Khớp 6 trang chính sách do lệnh `load_shop_content` nạp (06-marketing B4, thứ tự footer 1→6).
export const MOCK_FOOTER_LINKS: FooterLinkItem[] = [
  { title: "Chính sách đổi trả và hoàn tiền", slug: "doi-tra" },
  { title: "Chính sách giao hàng", slug: "giao-hang" },
  { title: "Chính sách thanh toán", slug: "thanh-toan" },
  { title: "Chính sách quyền riêng tư", slug: "quyen-rieng-tu" },
  { title: "Điều kiện giao dịch chung", slug: "dieu-khoan" },
  { title: "Cơ chế giải quyết khiếu nại", slug: "khieu-nai" },
];

export const MOCK_PRIVACY_POLICY: PrivacyPolicyResponse = {
  slug: "quyen-rieng-tu",
  title: "Chính sách quyền riêng tư",
  version: 1,
  version_id: 918,
  effective_from: "2026-09-28T00:00:00Z",
};

export async function mockSiteInfo(): Promise<SiteInfoResponse> {
  installSiteMockTools();
  return Promise.resolve({ ...MOCK_SELLER_INFO, ordering: readMockOrderingStatus() });
}

export async function mockOrderingStatus(): Promise<OrderingStatusResponse> {
  installSiteMockTools();
  return Promise.resolve(readMockOrderingStatus());
}

export async function mockFooterLinks(): Promise<FooterLinkItem[]> {
  return Promise.resolve(MOCK_FOOTER_LINKS);
}

export async function mockPrivacyPolicy(): Promise<PrivacyPolicyResponse> {
  return Promise.resolve(MOCK_PRIVACY_POLICY);
}
