// LOGO-AC4, LOGO-AC6: màn đăng nhập, đặt mật khẩu mới, chưa xếp nhóm và metadata biểu tượng tab trình duyệt ERP.
import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it, vi } from "vitest";
import type { Me } from "../types";

let mockAuthState: {
  status: "anon" | "ready";
  me: Me | null;
  notice: string | null;
  login: () => Promise<undefined>;
  logout: () => Promise<void>;
  changePassword: () => Promise<void>;
} = {
  status: "anon",
  me: null,
  notice: null,
  login: async () => undefined,
  logout: async () => undefined,
  changePassword: async () => undefined,
};

vi.mock("next/navigation", () => ({
  useRouter: () => ({ replace: () => undefined }),
  useSearchParams: () => new URLSearchParams(),
}));

vi.mock("./AuthProvider", () => ({
  useAuth: () => mockAuthState,
}));

vi.mock("next/font/google", () => ({
  Inter: () => ({ variable: "--font-inter" }),
  JetBrains_Mono: () => ({ variable: "--font-jetmono" }),
}));

import { metadata } from "@/app/layout";
import { LoginScreen } from "./LoginScreen";
import { NoRoleScreen } from "./NoRoleScreen";
import { SetPasswordScreen } from "./SetPasswordScreen";

const BASE_ME: Me = {
  id: 1,
  username: "kho5",
  display_name: "Kho Năm",
  phone: "",
  groups: ["warehouse_staff"],
  permissions: [],
  can_view_cost: false,
  can_view_profit: false,
  home: "dashboard",
  must_change_password: false,
};

describe("Khối thương hiệu màn xác thực (LOGO-AC4, LOGO-AC6)", () => {
  it("LoginScreen hiện logo thật /brand/logo-mark.png cỡ 44, không còn set_meal, giữ chữ Cá Về / Vận hành", () => {
    mockAuthState = { ...mockAuthState, status: "anon", me: null };
    const out = renderToStaticMarkup(createElement(LoginScreen));
    expect(out).toContain('src="/brand/logo-mark.png"');
    expect(out).toContain('width="44"');
    expect(out).toContain('height="44"');
    expect(out).toContain("mark mark-logo");
    expect(out).not.toContain("set_meal");
    expect(out).toContain("<b>Cá Về</b>");
    expect(out).toContain("<small>Vận hành</small>");
    expect(out).toContain("Đăng nhập vận hành");
  });

  it("SetPasswordScreen dùng chung BrandMark (/brand/logo-mark.png), không còn set_meal", () => {
    mockAuthState = {
      ...mockAuthState,
      status: "ready",
      me: { ...BASE_ME, must_change_password: true },
    };
    const out = renderToStaticMarkup(createElement(SetPasswordScreen));
    expect(out).toContain('src="/brand/logo-mark.png"');
    expect(out).toContain('width="44"');
    expect(out).toContain("mark mark-logo");
    expect(out).not.toContain("set_meal");
    expect(out).toContain("<b>Cá Về</b>");
    expect(out).toContain("<small>Vận hành</small>");
  });

  it("NoRoleScreen dùng chung BrandMark (/brand/logo-mark.png), không còn set_meal", () => {
    mockAuthState = {
      ...mockAuthState,
      status: "ready",
      me: { ...BASE_ME, username: "nogroup1", groups: [], home: "no-role", must_change_password: false },
    };
    const out = renderToStaticMarkup(createElement(NoRoleScreen));
    expect(out).toContain('src="/brand/logo-mark.png"');
    expect(out).toContain('width="44"');
    expect(out).toContain("mark mark-logo");
    expect(out).not.toContain("set_meal");
    expect(out).toContain("<b>Cá Về</b>");
    expect(out).toContain("<small>Vận hành</small>");
    expect(out).toContain("Bạn không có quyền vào hệ thống vận hành");
  });
});

describe("ERP metadata.icons (LOGO-AC4)", () => {
  it("khai báo favicon.ico, favicon-64.png và apple-touch-icon.png trong /brand/", () => {
    expect(metadata.icons).toEqual({
      icon: [
        { url: "/brand/favicon.ico" },
        { url: "/brand/favicon-64.png", sizes: "64x64", type: "image/png" },
      ],
      apple: [{ url: "/brand/apple-touch-icon.png", sizes: "180x180", type: "image/png" }],
    });
  });
});
