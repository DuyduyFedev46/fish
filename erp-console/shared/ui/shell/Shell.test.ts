// LD-3 (EM-1 B1): Shell chỉ truyền aiSettingsHref xuống menu avatar khi AI bật, có quyền VÀ "ai-settings" nằm trong ACTIVE_NAV_KEYS.
import { afterEach, describe, expect, it, vi } from "vitest";
import { PERM, type ViewKey, type Viewer } from "@/shared/lib/nav";
import { ROLE } from "@/shared/lib/roles";

type CapturedAvatarProps = {
  userName: string;
  roleText: string;
  accountHref?: string;
  aiSettingsHref?: string;
};

const captured: { pathname: string; avatarProps: CapturedAvatarProps | null } = {
  pathname: "/overview/",
  avatarProps: null,
};

vi.mock("next/navigation", () => ({
  usePathname: () => captured.pathname,
  useRouter: () => ({ push: () => undefined }),
}));

vi.mock("next/link", async () => {
  const { createElement } = await import("react");
  return {
    default: (p: { href: string; className?: string; children?: unknown }) =>
      createElement("a", { href: p.href, className: p.className }, p.children as never),
  };
});

vi.mock("./AvatarMenu", async () => {
  const { createElement } = await import("react");
  return {
    AvatarMenu: (props: CapturedAvatarProps) => {
      captured.avatarProps = props;
      return createElement(
        "div",
        { "data-testid": "avatar-menu" },
        props.accountHref ? createElement("a", { href: props.accountHref }, "Tài khoản của tôi") : null,
        props.aiSettingsHref ? createElement("a", { href: props.aiSettingsHref }, "AI của tôi") : null,
      );
    },
  };
});

const OWNER_VIEWER: Viewer = {
  groups: [ROLE.owner],
  can_view_profit: true,
  permissions: Object.values(PERM),
  home: "dashboard",
  ai_features_enabled: true,
};

const MANAGER_VIEWER: Viewer = {
  groups: [ROLE.manager],
  can_view_profit: false,
  permissions: [PERM.viewDashboard, PERM.viewSalesOrder],
  home: "dashboard",
  ai_features_enabled: true,
};

const WAREHOUSE_VIEWER: Viewer = {
  groups: [ROLE.warehouseStaff],
  can_view_profit: false,
  permissions: [PERM.viewDashboard, PERM.viewBatch],
  home: "dashboard",
  ai_features_enabled: true,
};

const DELIVERY_VIEWER: Viewer = {
  groups: [ROLE.deliveryStaff],
  can_view_profit: false,
  permissions: [PERM.viewSalesOrder, PERM.viewDeliveryNote],
  home: "my-deliveries",
  ai_features_enabled: true,
};

async function renderShell(
  buildAiFlag: "0" | "1",
  options: {
    viewer: Viewer;
    includeAiSettingsInActiveNav?: boolean;
    pathname?: string;
  },
) {
  captured.pathname = options.pathname ?? "/overview/";
  captured.avatarProps = null;
  vi.resetModules();
  vi.stubEnv("NEXT_PUBLIC_AI_FEATURES", buildAiFlag);

  const { createElement } = await import("react");
  const { renderToStaticMarkup } = await import("react-dom/server");
  const { ACTIVE_NAV_KEYS, AI_SETTINGS_HREF, canView } = await import("@/shared/lib/nav");
  const { Shell } = await import("./Shell");

  const activeSet = ACTIVE_NAV_KEYS as Set<ViewKey>;
  if (options.includeAiSettingsInActiveNav) activeSet.add("ai-settings");
  try {
    const html = renderToStaticMarkup(
      createElement(Shell, {
        viewer: options.viewer,
        userName: "Chủ Vựa Thử",
        roleText: "Chủ vựa",
        accountHref: "/account/",
        onLogout: async () => undefined,
        children: createElement("p", null, "Nội dung màn"),
      }),
    );
    return {
      html,
      avatarProps: captured.avatarProps as CapturedAvatarProps | null,
      canViewAiSettings: canView(options.viewer, "ai-settings"),
      aiSettingsHrefConst: AI_SETTINGS_HREF,
    };
  } finally {
    activeSet.delete("ai-settings");
  }
}

afterEach(() => {
  captured.pathname = "/overview/";
  captured.avatarProps = null;
  vi.unstubAllEnvs();
});

describe("Shell — ẩn/hiện AI của tôi ở menu avatar theo cờ AI và ACTIVE_NAV_KEYS (LD-3)", () => {
  it("LD-3-AC1: bật AI nhưng ai-settings không nằm trong ACTIVE_NAV_KEYS -> menu avatar ẩn AI của tôi ở mọi vai, canView giữ nguyên", async () => {
    for (const roleViewer of [OWNER_VIEWER, MANAGER_VIEWER, WAREHOUSE_VIEWER]) {
      const res = await renderShell("1", { viewer: roleViewer, includeAiSettingsInActiveNav: false });
      expect(res.avatarProps?.aiSettingsHref).toBeUndefined();
      expect(res.html).not.toContain("AI của tôi");
      expect(res.html).not.toContain(res.aiSettingsHrefConst);
      expect(res.canViewAiSettings).toBe(true);
    }
  });

  it("bật AI và thêm lại ai-settings vào ACTIVE_NAV_KEYS -> Chủ, Quản lý, NV kho thấy AI của tôi; NV giao vẫn không thấy", async () => {
    for (const roleViewer of [OWNER_VIEWER, MANAGER_VIEWER, WAREHOUSE_VIEWER]) {
      const res = await renderShell("1", { viewer: roleViewer, includeAiSettingsInActiveNav: true });
      expect(res.avatarProps?.aiSettingsHref).toBe(res.aiSettingsHrefConst);
      expect(res.html).toContain("AI của tôi");
      expect(res.html).toContain(`href="${res.aiSettingsHrefConst}"`);
    }

    const deliveryRes = await renderShell("1", { viewer: DELIVERY_VIEWER, includeAiSettingsInActiveNav: true });
    expect(deliveryRes.avatarProps?.aiSettingsHref).toBeUndefined();
    expect(deliveryRes.html).not.toContain("AI của tôi");
    expect(deliveryRes.canViewAiSettings).toBe(false);
  });

  it("tắt cờ build AI -> menu avatar không có AI của tôi kể cả khi ai-settings có hoặc không có trong ACTIVE_NAV_KEYS", async () => {
    for (const includeKey of [false, true]) {
      const res = await renderShell("0", { viewer: OWNER_VIEWER, includeAiSettingsInActiveNav: includeKey });
      expect(res.avatarProps?.aiSettingsHref).toBeUndefined();
      expect(res.html).not.toContain("AI của tôi");
      expect(res.canViewAiSettings).toBe(false);
    }
  });

  it("cờ build bật nhưng máy chủ tắt AI (ai_features_enabled = false) -> ẩn AI của tôi kể cả khi có trong ACTIVE_NAV_KEYS", async () => {
    const serverOffViewer: Viewer = { ...OWNER_VIEWER, ai_features_enabled: false };
    const res = await renderShell("1", { viewer: serverOffViewer, includeAiSettingsInActiveNav: true });
    expect(res.avatarProps?.aiSettingsHref).toBeUndefined();
    expect(res.html).not.toContain("AI của tôi");
    expect(res.canViewAiSettings).toBe(false);
  });

  it("gõ thẳng /ai/settings/ khi bật AI: tiêu đề thanh trên vẫn hiện AI của tôi dù menu avatar ẩn", async () => {
    const res = await renderShell("1", {
      viewer: OWNER_VIEWER,
      includeAiSettingsInActiveNav: false,
      pathname: "/ai/settings/",
    });
    expect(res.avatarProps?.aiSettingsHref).toBeUndefined();
    expect(res.html).toContain("<h1>AI của tôi</h1>");
  });
});
