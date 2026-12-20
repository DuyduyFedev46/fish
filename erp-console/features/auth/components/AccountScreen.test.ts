// LD-3 (EM-1 B1): trang Tài khoản chỉ hiện dòng "AI của tôi · Mở cài đặt AI" khi AI bật, có quyền VÀ "ai-settings" nằm trong ACTIVE_NAV_KEYS.
import { afterEach, describe, expect, it, vi } from "vitest";
import { PERM, type ViewKey } from "@/shared/lib/nav";
import { ROLE } from "@/shared/lib/roles";
import type { Me } from "../types";

let mockAuthState: {
  me: Me | null;
  logout: () => Promise<void>;
  refreshMe: () => Promise<void>;
} = {
  me: null,
  logout: async () => undefined,
  refreshMe: async () => undefined,
};

vi.mock("next/link", async () => {
  const { createElement } = await import("react");
  return {
    default: (p: { href: string; className?: string; children?: unknown }) =>
      createElement("a", { href: p.href, className: p.className }, p.children as never),
  };
});

vi.mock("./AuthProvider", () => ({
  useAuth: () => mockAuthState,
}));

const OWNER_ME: Me = {
  id: 1,
  username: "owner_test",
  display_name: "Chủ Vựa Thử",
  phone: "",
  groups: [ROLE.owner],
  permissions: Object.values(PERM),
  can_view_cost: true,
  can_view_profit: true,
  home: "dashboard",
  ai_features_enabled: true,
};

const MANAGER_ME: Me = {
  id: 2,
  username: "manager_test",
  display_name: "Quản Lý Thử",
  phone: "",
  groups: [ROLE.manager],
  permissions: [PERM.viewDashboard, PERM.viewSalesOrder],
  can_view_cost: false,
  can_view_profit: false,
  home: "dashboard",
  ai_features_enabled: true,
};

const WAREHOUSE_ME: Me = {
  id: 3,
  username: "warehouse_test",
  display_name: "Kho Thử",
  phone: "",
  groups: [ROLE.warehouseStaff],
  permissions: [PERM.viewDashboard, PERM.viewBatch],
  can_view_cost: false,
  can_view_profit: false,
  home: "dashboard",
  ai_features_enabled: true,
};

const DELIVERY_ME: Me = {
  id: 4,
  username: "delivery_test",
  display_name: "Giao Hàng Thử",
  phone: "",
  groups: [ROLE.deliveryStaff],
  permissions: [PERM.viewSalesOrder, PERM.viewDeliveryNote],
  can_view_cost: false,
  can_view_profit: false,
  home: "my-deliveries",
  ai_features_enabled: true,
};

async function renderAccount(
  buildAiFlag: "0" | "1",
  options: {
    me: Me;
    includeAiSettingsInActiveNav?: boolean;
  },
) {
  mockAuthState = {
    me: options.me,
    logout: async () => undefined,
    refreshMe: async () => undefined,
  };
  vi.resetModules();
  vi.stubEnv("NEXT_PUBLIC_AI_FEATURES", buildAiFlag);

  const { createElement } = await import("react");
  const { renderToStaticMarkup } = await import("react-dom/server");
  const { ACTIVE_NAV_KEYS, AI_SETTINGS_HREF, canView } = await import("@/shared/lib/nav");
  const { ToastProvider } = await import("@/shared/ui/overlay/Toast");
  const { AccountScreen } = await import("./AccountScreen");

  const activeSet = ACTIVE_NAV_KEYS as Set<ViewKey>;
  if (options.includeAiSettingsInActiveNav) activeSet.add("ai-settings");
  try {
    const html = renderToStaticMarkup(createElement(ToastProvider, { children: createElement(AccountScreen) }));
    return {
      html,
      canViewAiSettings: canView(options.me, "ai-settings"),
      aiSettingsHrefConst: AI_SETTINGS_HREF,
    };
  } finally {
    activeSet.delete("ai-settings");
  }
}

afterEach(() => {
  mockAuthState = {
    me: null,
    logout: async () => undefined,
    refreshMe: async () => undefined,
  };
  vi.unstubAllEnvs();
});

describe("AccountScreen — ẩn/hiện dòng AI của tôi theo cờ AI và ACTIVE_NAV_KEYS (LD-3)", () => {
  it("LD-3-AC1: bật AI nhưng ai-settings không nằm trong ACTIVE_NAV_KEYS -> trang Tài khoản không có AI của tôi, canView giữ nguyên", async () => {
    for (const roleMe of [OWNER_ME, MANAGER_ME, WAREHOUSE_ME]) {
      const res = await renderAccount("1", { me: roleMe, includeAiSettingsInActiveNav: false });
      expect(res.html).not.toContain('data-row="ai"');
      expect(res.html).not.toContain("AI của tôi");
      expect(res.html).not.toContain("Mở cài đặt AI");
      expect(res.html).not.toContain(res.aiSettingsHrefConst);
      expect(res.canViewAiSettings).toBe(true);
    }
  });

  it("bật AI và thêm lại ai-settings vào ACTIVE_NAV_KEYS -> Chủ, Quản lý, NV kho thấy dòng AI của tôi; NV giao vẫn không thấy", async () => {
    for (const roleMe of [OWNER_ME, MANAGER_ME, WAREHOUSE_ME]) {
      const res = await renderAccount("1", { me: roleMe, includeAiSettingsInActiveNav: true });
      expect(res.html).toContain('data-row="ai"');
      expect(res.html).toContain("AI của tôi");
      expect(res.html).toContain("Mở cài đặt AI");
      expect(res.html).toContain(`href="${res.aiSettingsHrefConst}"`);
    }

    const deliveryRes = await renderAccount("1", { me: DELIVERY_ME, includeAiSettingsInActiveNav: true });
    expect(deliveryRes.html).not.toContain('data-row="ai"');
    expect(deliveryRes.html).not.toContain("AI của tôi");
    expect(deliveryRes.canViewAiSettings).toBe(false);
  });

  it("tắt cờ build AI -> trang Tài khoản không có AI của tôi kể cả khi ai-settings có hoặc không có trong ACTIVE_NAV_KEYS", async () => {
    for (const includeKey of [false, true]) {
      const res = await renderAccount("0", { me: OWNER_ME, includeAiSettingsInActiveNav: includeKey });
      expect(res.html).not.toContain('data-row="ai"');
      expect(res.html).not.toContain("AI của tôi");
      expect(res.html).not.toContain("Mở cài đặt AI");
      expect(res.canViewAiSettings).toBe(false);
    }
  });

  it("cờ build bật nhưng máy chủ tắt AI (ai_features_enabled = false) -> ẩn AI của tôi kể cả khi có trong ACTIVE_NAV_KEYS", async () => {
    const serverOffMe: Me = { ...OWNER_ME, ai_features_enabled: false };
    const res = await renderAccount("1", { me: serverOffMe, includeAiSettingsInActiveNav: true });
    expect(res.html).not.toContain('data-row="ai"');
    expect(res.html).not.toContain("AI của tôi");
    expect(res.canViewAiSettings).toBe(false);
  });
});
