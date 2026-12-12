// LOGO-AC4, LOGO-AC6: màn đăng nhập và metadata biểu tượng tab trình duyệt ERP.
import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it, vi } from "vitest";

vi.mock("next/navigation", () => ({
  useRouter: () => ({ replace: () => undefined }),
  useSearchParams: () => new URLSearchParams(),
}));

vi.mock("./AuthProvider", () => ({
  useAuth: () => ({
    status: "anon",
    me: null,
    notice: null,
    login: async () => undefined,
  }),
}));

vi.mock("next/font/google", () => ({
  Inter: () => ({ variable: "--font-inter" }),
  JetBrains_Mono: () => ({ variable: "--font-jetmono" }),
}));

import { metadata } from "@/app/layout";
import { LoginScreen } from "./LoginScreen";

describe("LoginScreen logo (LOGO-AC4, LOGO-AC6)", () => {
  it("hiện logo thật /brand/logo-mark.png kèm kích thước cố định, không còn set_meal, giữ chữ Cá Về / Vận hành", () => {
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
