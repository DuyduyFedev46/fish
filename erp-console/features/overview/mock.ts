// Mock module overview — chỉ dùng khi NEXT_PUBLIC_USE_MOCK=1.
// - GET /api/dashboard/summary/: token hỏng → 401; còn lại trả seed chung (shared/lib/dashboardSummary.mock.ts),
//   giá vốn theo quyền của người đăng nhập. Thử lỗi: localStorage cave_erp_mock_dashboard = "fail" | "empty".
// - GET /api/dashboard/attention/: việc quá hạn theo quyền, gồm `underpaid_held` cho người có sales.confirm_payment_manual (OS-2).
// - GET|POST /api/sales/shop-ordering/[pause/|resume/]: trạng thái nhận đơn Shop (OS-1, BR-BH-37, 02b §2.2).
import type { MockRequest, MockResponse } from "@/shared/lib/http";
import { dashboardSummaryMockResponse } from "@/shared/lib/dashboardSummary.mock";
import { MOCK_UNAUTHORIZED, mockRequireUser, mockUsers, mockPermsOf } from "@/features/auth/mock";
import type { Me } from "@/features/auth/types";
import { mockExpiredOpenCount } from "@/features/inventory/mock";
import {
  mockOrdersOverviewSlice,
  mockUnderpaidHeldAttention,
  mockUnderpaidHeldRecentOrders,
} from "@/features/orders/mock";
import { ROLE } from "@/shared/lib/roles";
import type { RecentOrder, ShopOrderingStatus } from "./types";
import { DEFAULT_SHOP_PAUSE_REASONS } from "./view";

const SHOP_ORDERING_STORE_KEY = "cave_erp_mock_shop_ordering";
const SHOP_ORDERING_MODE_KEY = "cave_erp_mock_shop_ordering_mode";

type StoredShopOrdering = {
  is_paused: boolean;
  paused_at: string | null;
  reason_code: string;
  paused_by: { id: number; display_name: string } | null;
};

type ShopOrderingAuditRecord = {
  action: "pause_shop_ordering" | "resume_shop_ordering";
  actor: string;
  at: string;
  reason_code: string;
  paused_minutes?: number;
};

const INITIAL_SHOP_ORDERING: StoredShopOrdering = {
  is_paused: false,
  paused_at: null,
  reason_code: "",
  paused_by: null,
};

let shopOrderingMemory: StoredShopOrdering | null = null;
const shopOrderingAudits: ShopOrderingAuditRecord[] = [];

function sessionStore(): Storage | null {
  try {
    return typeof window === "undefined" ? null : window.sessionStorage;
  } catch {
    return null;
  }
}

function shopOrderingMode(): "ok" | "fail" {
  try {
    return typeof window !== "undefined" && window.localStorage.getItem(SHOP_ORDERING_MODE_KEY) === "fail" ? "fail" : "ok";
  } catch {
    return "ok";
  }
}

function loadShopOrdering(): StoredShopOrdering {
  if (shopOrderingMemory) return shopOrderingMemory;
  const raw = sessionStore()?.getItem(SHOP_ORDERING_STORE_KEY);
  if (raw) {
    try {
      const parsed = JSON.parse(raw) as StoredShopOrdering;
      if (typeof parsed.is_paused === "boolean") {
        shopOrderingMemory = parsed;
        return parsed;
      }
    } catch {
      /* hỏng → về mặc định */
    }
  }
  shopOrderingMemory = { ...INITIAL_SHOP_ORDERING };
  return shopOrderingMemory;
}

function saveShopOrdering(next: StoredShopOrdering): void {
  shopOrderingMemory = next;
  try {
    sessionStore()?.setItem(SHOP_ORDERING_STORE_KEY, JSON.stringify(next));
  } catch {
    /* bỏ qua */
  }
}

/** OS-1 (02b §1.2, §2.2): migration 0027 cấp `sales.pause_shop_ordering` cho `owner` và `manager`. */
function canToggleShopOrdering(me: Pick<Me, "is_superuser" | "permissions" | "groups">): boolean {
  return Boolean(
    me.is_superuser ||
      me.permissions.includes("sales.pause_shop_ordering") ||
      me.groups.includes(ROLE.owner) ||
      me.groups.includes(ROLE.manager),
  );
}

function buildShopOrderingBody(
  state: StoredShopOrdering,
  canToggle: boolean,
  changed?: boolean,
): ShopOrderingStatus {
  const reasonLabel = state.is_paused
    ? DEFAULT_SHOP_PAUSE_REASONS.find((r) => r.code === state.reason_code)?.label ?? ""
    : "";
  return {
    is_paused: state.is_paused,
    paused_at: state.is_paused ? state.paused_at : null,
    reason_code: state.is_paused ? state.reason_code : "",
    reason_label: reasonLabel,
    // 02b §2.2: `paused_by` chỉ trả khi người gọi có sales.pause_shop_ordering; vai khác nhận null.
    paused_by: state.is_paused && canToggle ? state.paused_by : null,
    can_toggle: canToggle,
    ...(changed !== undefined ? { changed } : {}),
    reasons: DEFAULT_SHOP_PAUSE_REASONS.map((r) => ({ ...r })),
  };
}

export function mockShopOrdering(req: MockRequest): MockResponse {
  const me = mockRequireUser(req);
  if (!me) return MOCK_UNAUTHORIZED;
  if (shopOrderingMode() === "fail") return { status: 500, body: null };

  const canToggle = canToggleShopOrdering(me);
  const path = req.path.split("?")[0];
  const state = loadShopOrdering();

  if (path === "/api/sales/shop-ordering/") {
    if (req.method !== "GET") return { status: 405, body: { detail: "Phương thức không được phép." } };
    return { status: 200, body: buildShopOrderingBody(state, canToggle) };
  }

  if (path === "/api/sales/shop-ordering/pause/") {
    if (req.method !== "POST") return { status: 405, body: { detail: "Phương thức không được phép." } };
    if (!canToggle) return { status: 403, body: { detail: "Bạn không có quyền tạm ngưng nhận đơn." } };
    const body = (req.body && typeof req.body === "object" ? req.body : {}) as Record<string, unknown>;
    const reasonCode = typeof body.reason_code === "string" ? body.reason_code.trim() : "";
    const valid = DEFAULT_SHOP_PAUSE_REASONS.some((r) => r.code === reasonCode);
    if (!valid) {
      return {
        status: 400,
        body: { code: "SHOP_PAUSE_REASON_INVALID", detail: "Chọn một lý do hợp lệ trong danh sách để tạm ngưng nhận đơn." },
      };
    }
    if (state.is_paused) {
      return { status: 200, body: buildShopOrderingBody(state, canToggle, false) };
    }
    const nowIso = new Date().toISOString();
    const next: StoredShopOrdering = {
      is_paused: true,
      paused_at: nowIso,
      reason_code: reasonCode,
      paused_by: { id: me.id, display_name: me.display_name || me.username },
    };
    saveShopOrdering(next);
    shopOrderingAudits.push({
      action: "pause_shop_ordering",
      actor: me.username,
      at: nowIso,
      reason_code: reasonCode,
    });
    return { status: 200, body: buildShopOrderingBody(next, canToggle, true) };
  }

  if (path === "/api/sales/shop-ordering/resume/") {
    if (req.method !== "POST") return { status: 405, body: { detail: "Phương thức không được phép." } };
    if (!canToggle) return { status: 403, body: { detail: "Bạn không có quyền tạm ngưng nhận đơn." } };
    if (!state.is_paused) {
      return { status: 200, body: buildShopOrderingBody(state, canToggle, false) };
    }
    const nowMs = Date.now();
    const pausedMs = state.paused_at ? Date.parse(state.paused_at) : nowMs;
    const pausedMinutes = Number.isNaN(pausedMs) ? 0 : Math.max(0, Math.round((nowMs - pausedMs) / 60_000));
    const prevReason = state.reason_code;
    const next: StoredShopOrdering = { ...INITIAL_SHOP_ORDERING };
    saveShopOrdering(next);
    shopOrderingAudits.push({
      action: "resume_shop_ordering",
      actor: me.username,
      at: new Date(nowMs).toISOString(),
      reason_code: prevReason,
      paused_minutes: pausedMinutes,
    });
    return { status: 200, body: buildShopOrderingBody(next, canToggle, true) };
  }

  return { status: 404, body: { detail: "Không tìm thấy." } };
}

export function mockOverview(req: MockRequest): MockResponse {
  const me = mockRequireUser(req);
  if (!me) return MOCK_UNAUTHORIZED;
  const res = dashboardSummaryMockResponse({
    username: me.username,
    can_cost: me.can_view_cost,
    can_view_dashboard: me.permissions.includes("reports.view_dashboard"),
  });
  if (res.status !== 200) return res;
  const body = res.body as { kpis?: Record<string, unknown>; recent_orders?: RecentOrder[] };
  // S6-AC5/AC6: khi kho đơn mock đã có bộ mẫu hoặc đã nhận kết quả giao hàng, số đơn chưa xong và danh sách đơn gần đây lấy từ đó.
  const slice = mockOrdersOverviewSlice();
  if (slice && body.kpis) {
    return { ...res, body: { ...body, kpis: { ...body.kpis, pending_orders: slice.pending }, recent_orders: slice.recent } };
  }
  const heldRecent = mockUnderpaidHeldRecentOrders();
  if (heldRecent.length > 0 && Array.isArray(body.recent_orders)) {
    const heldCodes = new Set(heldRecent.map((o) => o.code));
    const merged = [...heldRecent, ...body.recent_orders.filter((o) => !heldCodes.has(o.code))].slice(0, 8);
    return { ...res, body: { ...body, recent_orders: merged } };
  }
  return { ...res, body };
}

export function mockAttention(req: MockRequest): MockResponse {
  const me = mockRequireUser(req);
  if (!me) return MOCK_UNAUTHORIZED;
  const isOwner = me.groups.includes(ROLE.owner) || me.username === "loc";
  const canConfirm =
    isOwner ||
    me.permissions.includes("delivery.confirm_with_customer") ||
    me.groups.includes(ROLE.customerService) ||
    me.groups.includes(ROLE.manager);
  const canDecide = isOwner || me.permissions.includes("delivery.decide_unconfirmed") || me.groups.includes(ROLE.manager);
  const canPrint =
    isOwner ||
    me.permissions.includes("delivery.print_label") ||
    me.groups.includes(ROLE.warehouseStaff) ||
    me.groups.includes(ROLE.manager);

  // P8 Lô 5: quyền inventory.cancel_expired_batch (Chủ) — 02b §5.4: thêm khoá expired_batches_open, tính vào điều kiện 403.
  const canProcessExpired = isOwner;
  // OS-2 (02b §4.5): nhánh 5 cho người có sales.confirm_payment_manual, thêm vào điều kiện 403.
  const hasPayment = isOwner || me.permissions.includes("sales.confirm_payment_manual");

  if (!canConfirm && !canDecide && !canPrint && !canProcessExpired && !hasPayment) {
    return { status: 403, body: { detail: "Không có quyền xem mục cần chú ý." } };
  }

  const res: Record<string, unknown> = {};
  if (canConfirm) {
    res.confirmation_queue_waiting = 0;
    res.refund_calls_open = 0;
  }
  if (canDecide) {
    res.confirmation_escalated = 0;
    res.confirmation_auto_cancel_blocked = 0;
  }
  if (canPrint) {
    res.labels_not_printed = 0;
    res.labels_to_void = 0;
  }
  if (canProcessExpired) {
    res.expired_batches_open = mockExpiredOpenCount();
  }
  if (hasPayment) {
    res.underpaid_held = mockUnderpaidHeldAttention();
  }
  return { status: 200, body: res };
}

function mockMeForUsername(username: string): Me | null {
  const u = mockUsers().find((x) => x.username === username);
  if (!u) return null;
  return {
    id: u.id,
    username: u.username,
    display_name: u.display_name || u.username,
    groups: u.groups,
    is_superuser: u.is_superuser,
    permissions: mockPermsOf(u),
  } as unknown as Me;
}

if (process.env.NEXT_PUBLIC_USE_MOCK === "1" && typeof window !== "undefined") {
  const w = window as unknown as { __caveMock?: Record<string, unknown> };
  w.__caveMock = {
    ...(w.__caveMock || {}),
    shopOrdering: (mode: "ok" | "fail") => {
      window.localStorage.setItem(SHOP_ORDERING_MODE_KEY, mode);
      return `Shop ordering mock: ${mode}`;
    },
    resetShopOrdering: () => {
      shopOrderingMemory = null;
      shopOrderingAudits.length = 0;
      window.sessionStorage.removeItem(SHOP_ORDERING_STORE_KEY);
      window.localStorage.removeItem(SHOP_ORDERING_MODE_KEY);
      return "Đã đặt lại trạng thái nhận đơn Shop.";
    },
    setShopOrdering: (patch: Partial<StoredShopOrdering>) => {
      const next = { ...loadShopOrdering(), ...patch };
      saveShopOrdering(next);
      return next;
    },
    shopOrderingAudit: () => shopOrderingAudits.map((a) => ({ ...a })),
    shopOrderingCall: (username: string, method: "GET" | "POST", subPath = "", body?: unknown) => {
      const me = mockMeForUsername(username);
      if (!me) return { status: 401, body: { detail: "Chưa đăng nhập." } };
      const token = `mock-token-${me.username}-${Date.now() + 60_000}`;
      return mockShopOrdering({ method, path: `/api/sales/shop-ordering/${subPath}`, body, token });
    },
    attentionJson: (username: string) => {
      const me = mockMeForUsername(username);
      if (!me) return { status: 401, body: { detail: "Chưa đăng nhập." } };
      const token = `mock-token-${me.username}-${Date.now() + 60_000}`;
      return mockAttention({ method: "GET", path: "/api/dashboard/attention/", token });
    },
  };
}
