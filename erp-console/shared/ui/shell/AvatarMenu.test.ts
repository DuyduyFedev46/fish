// HD-2 AC2, AC3, AC4: menu avatar có dòng "Hướng dẫn sử dụng" mở /guide/ ở thẻ mới, không thêm vào thanh menu đáy điện thoại.
import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it, vi } from "vitest";

let mockPathname = "/overview/";

vi.mock("next/navigation", () => ({
  usePathname: () => mockPathname,
  useRouter: () => ({ push: () => undefined }),
}));

vi.mock("next/link", () => ({
  default: (p: {
    href: string;
    role?: string;
    className?: string;
    tabIndex?: number;
    "aria-current"?: string;
    children?: unknown;
  }) =>
    createElement(
      "a",
      {
        href: p.href,
        role: p.role,
        className: p.className,
        tabIndex: p.tabIndex,
        "aria-current": p["aria-current"],
        "data-next-link": "true",
      },
      p.children as never,
    ),
}));

import { ACCOUNT_HREF, AI_SETTINGS_HREF, GUIDE_ICON, GUIDE_LABEL, GUIDE_URL, PERM, type Viewer } from "@/shared/lib/nav";
import { ROLE } from "@/shared/lib/roles";
import { AvatarMenu } from "./AvatarMenu";
import { Shell } from "./Shell";

function extractMenuItems(html: string): string[] {
  const matches = Array.from(html.matchAll(/<(a|button)\b[^>]*role="menuitem"[^>]*>([\s\S]*?)<\/\1>/g));
  return matches.map((m) => m[2].replace(/<i\b[^>]*>[\s\S]*?<\/i>/g, "").replace(/<[^>]+>/g, "").trim());
}

function extractGuideMenuItemTag(html: string): string {
  const match = html.match(/<a\b[^>]*href="\/guide\/"[^>]*>[\s\S]*?<\/a>/);
  return match ? match[0] : "";
}

describe("AvatarMenu — dòng Hướng dẫn sử dụng (HD-2 AC2, AC3, AC4)", () => {
  it("mặc định đóng: chỉ dựng nút avatar, chưa dựng danh sách role=menu", () => {
    const html = renderToStaticMarkup(
      createElement(AvatarMenu, {
        userName: "Lộc Chủ Vựa",
        roleText: "Chủ vựa",
        accountHref: ACCOUNT_HREF,
        onLogout: async () => undefined,
      }),
    );
    expect(html).toContain('aria-haspopup="menu"');
    expect(html).toContain('aria-expanded="false"');
    expect(html).not.toContain('role="menu"');
  });

  it("AC2 & AC3: khi mở với đủ Tài khoản + AI của tôi -> có dòng Hướng dẫn sử dụng là thẻ <a> thường mở /guide/ ở thẻ mới trước Đăng xuất", () => {
    const html = renderToStaticMarkup(
      createElement(AvatarMenu, {
        userName: "Lộc Chủ Vựa",
        roleText: "Chủ vựa",
        accountHref: ACCOUNT_HREF,
        aiSettingsHref: AI_SETTINGS_HREF,
        onLogout: async () => undefined,
        defaultOpen: true,
      }),
    );

    expect(extractMenuItems(html)).toEqual([
      "Tài khoản của tôi",
      "AI của tôi",
      GUIDE_LABEL,
      "Đăng xuất",
    ]);

    const guideTag = extractGuideMenuItemTag(html);
    expect(guideTag).not.toBe("");
    expect(guideTag).toContain(`href="${GUIDE_URL}"`);
    expect(guideTag).toContain('target="_blank"');
    expect(guideTag).toContain('rel="noopener"');
    expect(guideTag).toContain('role="menuitem"');
    expect(guideTag).toContain('class="am-item"');
    expect(guideTag).toContain('tabindex="-1"');
    expect(guideTag).not.toContain("data-next-link");
    expect(guideTag).not.toContain("aria-current");
    expect(guideTag).toContain(`<i class="mi" aria-hidden="true">${GUIDE_ICON}</i>${GUIDE_LABEL}`);
  });

  it("AC3: khi không có AI của tôi hoặc không truyền accountHref -> mọi người vào ERP vẫn thấy Hướng dẫn sử dụng", () => {
    const withoutAi = renderToStaticMarkup(
      createElement(AvatarMenu, {
        userName: "Nhân Viên Giao",
        roleText: "Nhân viên giao hàng",
        accountHref: ACCOUNT_HREF,
        onLogout: async () => undefined,
        defaultOpen: true,
      }),
    );
    expect(extractMenuItems(withoutAi)).toEqual(["Tài khoản của tôi", GUIDE_LABEL, "Đăng xuất"]);

    const minimal = renderToStaticMarkup(
      createElement(AvatarMenu, {
        userName: "Quản Trị",
        roleText: "Quản trị hệ thống",
        onLogout: async () => undefined,
        defaultOpen: true,
      }),
    );
    expect(extractMenuItems(minimal)).toEqual([GUIDE_LABEL, "Đăng xuất"]);
  });
});

describe("Shell — thanh menu đáy điện thoại và trạng thái chọn với /guide/ (HD-2 AC3, AC4)", () => {
  const OWNER_VIEWER: Viewer = {
    groups: [ROLE.owner],
    can_view_profit: true,
    permissions: Object.values(PERM),
    home: "dashboard",
  };
  const WAREHOUSE_VIEWER: Viewer = {
    groups: [ROLE.warehouseStaff],
    can_view_profit: false,
    permissions: [PERM.viewDashboard, PERM.viewBatch, PERM.viewPurchaseReceipt],
    home: "dashboard",
  };
  const DELIVERY_VIEWER: Viewer = {
    groups: [ROLE.deliveryStaff],
    can_view_profit: false,
    permissions: [PERM.viewSalesOrder, PERM.viewDeliveryNote],
    home: "my-deliveries",
  };

  it("AC3: thanh menu đáy điện thoại (.bottom-nav) không thêm ô Hướng dẫn sử dụng ở cả trường hợp tràn (>5 mục) lẫn không tràn (<=5 mục)", () => {
    mockPathname = "/overview/";
    for (const viewer of [OWNER_VIEWER, WAREHOUSE_VIEWER, DELIVERY_VIEWER]) {
      const html = renderToStaticMarkup(
        createElement(Shell, {
          viewer,
          userName: "Người Thử",
          roleText: "Nhân viên",
          accountHref: ACCOUNT_HREF,
          onLogout: async () => undefined,
          children: createElement("p", null, "Nội dung"),
        }),
      );
      const bottomMatch = html.match(/<nav class="bottom-nav"[\s\S]*?<\/nav>/);
      const bottomHtml = bottomMatch ? bottomMatch[0] : "";
      expect(bottomHtml).not.toContain(GUIDE_URL);
      expect(bottomHtml).not.toContain(GUIDE_LABEL);
      // Trong khi khu chân menu trái vẫn luôn có Hướng dẫn sử dụng
      expect(html).toContain(`<div class="rail-foot">`);
      expect(html).toContain(`href="${GUIDE_URL}"`);
    }
  });

  it("AC4: kể cả khi pathname là /guide/, mục Hướng dẫn sử dụng không bao giờ có aria-current hay class active", () => {
    mockPathname = "/guide/";
    const html = renderToStaticMarkup(
      createElement(Shell, {
        viewer: OWNER_VIEWER,
        userName: "Người Thử",
        roleText: "Chủ vựa",
        accountHref: ACCOUNT_HREF,
        onLogout: async () => undefined,
        children: createElement("p", null, "Nội dung"),
      }),
    );
    expect(html).not.toContain("aria-current");
    const footMatch = html.match(/<div class="rail-foot">([\s\S]*?)<\/div>/);
    expect(footMatch?.[1] ?? "").not.toContain("active");
    expect(html).toContain("<h1>Cá Về</h1>");
  });
});
