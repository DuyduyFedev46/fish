// LOGO-AC4, LOGO-AC5, LOGO-AC6: thanh bên ERP dùng logo thật qua BrandMark thay cho set_meal, giữ chữ Cá Về / Vận hành.
// HD-2 AC1–AC4: khu chân menu trái có mục "Hướng dẫn sử dụng" mở /guide/ ở thẻ mới cho mọi vai, tách khỏi các nhóm nghiệp vụ.
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { createElement, createRef, isValidElement, type ReactElement, type ReactNode } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it, vi } from "vitest";

vi.mock("next/navigation", () => ({
  useRouter: () => ({ push: () => undefined }),
}));

vi.mock("next/link", () => ({
  default: (p: {
    href: string;
    className?: string;
    title?: string;
    "aria-label"?: string;
    "aria-current"?: "page";
    children?: unknown;
  }) =>
    createElement(
      "a",
      {
        href: p.href,
        className: p.className,
        title: p.title,
        "aria-label": p["aria-label"],
        "aria-current": p["aria-current"],
        "data-next-link": "true",
      },
      p.children as never,
    ),
}));

import {
  GUIDE_ICON,
  GUIDE_LABEL,
  GUIDE_URL,
  menuItems,
  NAV,
  PERM,
  type NavItem,
  type Viewer,
} from "@/shared/lib/nav";
import { HOME_CONFIRMATION_QUEUE, ROLE } from "@/shared/lib/roles";
import { BRAND_MARK_SRC } from "../BrandMark";
import { CommandSearch } from "./CommandSearch";
import { Sidebar } from "./Sidebar";

function renderSidebar(
  collapsed: boolean,
  open = false,
  itemsOverride?: NavItem[],
  currentOverride?: NavItem | undefined,
): string {
  const items = itemsOverride ?? NAV.filter((item) => item.menu !== false).slice(0, 3);
  const current = arguments.length >= 4 ? currentOverride : items[0];
  return renderToStaticMarkup(
    createElement(Sidebar, {
      items,
      current,
      collapsed,
      onToggleCollapsed: () => undefined,
      open,
      onCloseDrawer: () => undefined,
      panelRef: createRef<HTMLElement>(),
    }),
  );
}

function extractFootSection(html: string): string {
  const match = html.match(/<div class="rail-foot">([\s\S]*?)<\/div>/);
  return match ? match[1] : "";
}

function findAnchorByHref(node: ReactNode, targetHref: string): ReactElement<{ onClick?: () => void }> | null {
  if (!isValidElement(node)) return null;
  const element = node as ReactElement<{ href?: string; onClick?: () => void; children?: ReactNode }>;
  if (element.type === "a" && element.props.href === targetHref) {
    return element;
  }
  const children = element.props.children;
  if (Array.isArray(children)) {
    for (const child of children) {
      const found = findAnchorByHref(child, targetHref);
      if (found) return found;
    }
    return null;
  }
  return children ? findAnchorByHref(children, targetHref) : null;
}

describe("Sidebar logo (LOGO-AC4, LOGO-AC6)", () => {
  it("thanh bên mở: hiện logo thật trên ô nền sáng, không còn icon set_meal, giữ chữ Cá Về / Vận hành", () => {
    const out = renderSidebar(false);
    expect(out).toContain(`src="${BRAND_MARK_SRC}"`);
    expect(out).toContain('width="32"');
    expect(out).toContain('height="32"');
    expect(out).toContain('alt=""');
    expect(out).toContain("mark mark-logo");
    expect(out).not.toContain("set_meal");
    expect(out).toContain("<b>Cá Về</b>");
    expect(out).toContain("<small>Vận hành</small>");
  });

  it("thanh bên thu gọn: giữ logo thật kèm nhãn đọc màn hình và tooltip tên thương hiệu", () => {
    const out = renderSidebar(true);
    expect(out).toContain("rail-left collapsed");
    expect(out).toContain(`src="${BRAND_MARK_SRC}"`);
    expect(out).toContain('alt="Cá Về"');
    expect(out).toContain('title="Cá Về · Vận hành"');
    expect(out).not.toContain("set_meal");
  });
});

describe("Sidebar — mục Hướng dẫn sử dụng ở chân menu (HD-2 AC1–AC4)", () => {
  const OWNER_VIEWER: Viewer = {
    groups: [ROLE.owner],
    can_view_profit: true,
    permissions: Object.values(PERM),
    home: "dashboard",
  };
  const MANAGER_VIEWER: Viewer = {
    groups: [ROLE.manager],
    can_view_profit: false,
    permissions: [PERM.viewDashboard, PERM.viewSalesOrder, PERM.viewBatch, PERM.viewItem],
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
  const CUSTOMER_SERVICE_VIEWER: Viewer = {
    groups: [ROLE.customerService],
    can_view_profit: false,
    permissions: [PERM.viewSalesOrder, PERM.confirmWithCustomer, PERM.viewDeliveryNote],
    home: HOME_CONFIRMATION_QUEUE,
  };
  const SUPERUSER_NO_GROUP: Viewer = {
    groups: [],
    is_superuser: true,
    can_view_profit: false,
    permissions: [],
    home: "dashboard",
  };

  it("AC1 & AC2: nằm ở khu chân menu sau </nav> (dưới nhóm Quản trị), là thẻ <a> thường mở /guide/ ở thẻ mới với icon help", () => {
    const ownerItems = menuItems(OWNER_VIEWER);
    const out = renderSidebar(false, false, ownerItems, ownerItems[0]);

    const adminGroupIdx = out.indexOf('<div class="nav-h">Quản trị</div>');
    const navCloseIdx = out.indexOf("</nav>");
    const footIdx = out.indexOf('<div class="rail-foot">');
    const asideCloseIdx = out.indexOf("</aside>");

    expect(adminGroupIdx).toBeGreaterThan(-1);
    expect(navCloseIdx).toBeGreaterThan(adminGroupIdx);
    expect(footIdx).toBeGreaterThan(navCloseIdx);
    expect(asideCloseIdx).toBeGreaterThan(footIdx);

    // Mục nghiệp vụ trong <nav> vẫn đi qua next/link, còn mục Hướng dẫn ở .rail-foot là thẻ <a> thường.
    expect(out).toContain('data-next-link="true"');
    const footHtml = extractFootSection(out);
    expect(footHtml).not.toBe("");
    expect(footHtml).toContain(`href="${GUIDE_URL}"`);
    expect(footHtml).toContain('target="_blank"');
    expect(footHtml).toContain('rel="noopener"');
    expect(footHtml).not.toContain("data-next-link");
    expect(footHtml).toContain(`<i class="mi" aria-hidden="true">${GUIDE_ICON}</i>`);
    expect(footHtml).toContain(`<span class="nav-label">${GUIDE_LABEL}</span>`);
  });

  it("AC1: hiện cho mọi vai đăng nhập vào được ERP, kể cả superuser không nhóm và vai có danh sách mục rỗng", () => {
    for (const roleViewer of [
      OWNER_VIEWER,
      MANAGER_VIEWER,
      WAREHOUSE_VIEWER,
      DELIVERY_VIEWER,
      CUSTOMER_SERVICE_VIEWER,
      SUPERUSER_NO_GROUP,
    ]) {
      const items = menuItems(roleViewer);
      const out = renderSidebar(false, false, items, items[0]);
      const footHtml = extractFootSection(out);
      expect(footHtml).toContain(`href="${GUIDE_URL}"`);
      expect(footHtml).toContain(GUIDE_LABEL);
      expect(footHtml).toContain(GUIDE_ICON);
    }
  });

  it("AC1: menu thu gọn 60px gắn title và aria-label 'Hướng dẫn sử dụng'; mở rộng không gắn title thừa", () => {
    const collapsedFoot = extractFootSection(renderSidebar(true));
    expect(collapsedFoot).toContain(`title="${GUIDE_LABEL}"`);
    expect(collapsedFoot).toContain(`aria-label="${GUIDE_LABEL}"`);

    const expandedFoot = extractFootSection(renderSidebar(false));
    expect(expandedFoot).not.toContain("title=");
    expect(expandedFoot).not.toContain("aria-label=");
  });

  it("AC3: ngăn kéo điện thoại (open=true) có mục ở chân ngăn kéo và bấm vào tự gọi onCloseDrawer", () => {
    const drawerOut = renderSidebar(false, true);
    expect(drawerOut).toContain("rail-left open");
    expect(extractFootSection(drawerOut)).toContain(`href="${GUIDE_URL}"`);

    const onCloseDrawer = vi.fn();
    const openTree = Sidebar({
      items: [],
      current: undefined,
      collapsed: false,
      onToggleCollapsed: () => undefined,
      open: true,
      onCloseDrawer,
      panelRef: createRef<HTMLElement>(),
    });
    const openGuideAnchor = findAnchorByHref(openTree, GUIDE_URL);
    expect(openGuideAnchor).not.toBeNull();
    expect(openGuideAnchor?.props.onClick).toBeTypeOf("function");
    openGuideAnchor?.props.onClick?.();
    expect(onCloseDrawer).toHaveBeenCalledTimes(1);

    const closedTree = Sidebar({
      items: [],
      current: undefined,
      collapsed: false,
      onToggleCollapsed: () => undefined,
      open: false,
      onCloseDrawer,
      panelRef: createRef<HTMLElement>(),
    });
    const closedGuideAnchor = findAnchorByHref(closedTree, GUIDE_URL);
    expect(closedGuideAnchor?.props.onClick).toBeUndefined();
  });

  it("AC4: không bao giờ ở trạng thái đang chọn (không aria-current, không class active), không nằm trong CommandSearch, đích /guide/ chỉ khai ở nav.ts", () => {
    const ownerItems = menuItems(OWNER_VIEWER);
    for (const current of [ownerItems[0], ownerItems[ownerItems.length - 1], undefined]) {
      const footHtml = extractFootSection(renderSidebar(false, false, ownerItems, current));
      expect(footHtml).not.toContain("aria-current");
      expect(footHtml).not.toContain('class="active"');
    }

    const searchHtml = renderToStaticMarkup(
      createElement(CommandSearch, { items: ownerItems, open: true, onOpenChange: () => undefined }),
    );
    expect(searchHtml).toContain("Tổng quan");
    expect(searchHtml).not.toContain(GUIDE_LABEL);
    expect(searchHtml).not.toContain(GUIDE_URL);

    const sidebarSource = readFileSync(resolve(__dirname, "Sidebar.tsx"), "utf8");
    const avatarSource = readFileSync(resolve(__dirname, "AvatarMenu.tsx"), "utf8");
    expect(sidebarSource).not.toContain('"/guide/"');
    expect(avatarSource).not.toContain('"/guide/"');
    expect(sidebarSource).toContain("GUIDE_URL");
    expect(avatarSource).toContain("GUIDE_URL");
  });
});
