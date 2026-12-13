// LOGO-AC4, LOGO-AC5, LOGO-AC6: thanh bên ERP dùng logo thật qua BrandMark thay cho set_meal, giữ chữ Cá Về / Vận hành.
import { createElement, createRef } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it, vi } from "vitest";

vi.mock("next/link", () => ({
  default: (p: { href: string; className?: string; children?: unknown }) =>
    createElement("a", { href: p.href, className: p.className }, p.children as never),
}));

import { NAV } from "@/shared/lib/nav";
import { BRAND_MARK_SRC } from "../BrandMark";
import { Sidebar } from "./Sidebar";

function renderSidebar(collapsed: boolean, open = false): string {
  const items = NAV.filter((item) => item.menu !== false).slice(0, 3);
  return renderToStaticMarkup(
    createElement(Sidebar, {
      items,
      current: items[0],
      collapsed,
      onToggleCollapsed: () => undefined,
      open,
      onCloseDrawer: () => undefined,
      panelRef: createRef<HTMLElement>(),
    }),
  );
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
