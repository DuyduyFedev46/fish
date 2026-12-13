// LOGO-AC4, LOGO-AC6: component dùng chung BrandMark hiện logo thật /brand/logo-mark-160.png trên ô nền sáng.
import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";
import { BRAND_MARK_SRC, BrandMark } from "./BrandMark";

describe("BrandMark", () => {
  it("mặc định: dùng ảnh tối ưu /brand/logo-mark-160.png cỡ 44x44 cho màn xác thực, alt rỗng khi đứng cạnh tên thương hiệu", () => {
    expect(BRAND_MARK_SRC).toBe("/brand/logo-mark-160.png");
    const out = renderToStaticMarkup(createElement(BrandMark));
    expect(out).toContain('class="mark mark-logo"');
    expect(out).toContain(`src="${BRAND_MARK_SRC}"`);
    expect(out).toContain('width="44"');
    expect(out).toContain('height="44"');
    expect(out).toContain('alt=""');
  });

  it("tuỳ biến cỡ, alt và tooltip cho thanh bên thu gọn", () => {
    const out = renderToStaticMarkup(createElement(BrandMark, { size: 32, alt: "Cá Về", title: "Cá Về · Vận hành" }));
    expect(out).toContain('width="32"');
    expect(out).toContain('height="32"');
    expect(out).toContain('alt="Cá Về"');
    expect(out).toContain('title="Cá Về · Vận hành"');
  });
});
