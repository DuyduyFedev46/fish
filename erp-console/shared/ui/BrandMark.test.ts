// LOGO-AC4: component dùng chung BrandMark hiện logo thật /brand/logo-mark.png trên ô nền sáng.
import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";
import { BrandMark } from "./BrandMark";

describe("BrandMark", () => {
  it("mặc định: cỡ 44x44 cho màn xác thực, alt rỗng khi đứng cạnh tên thương hiệu", () => {
    const out = renderToStaticMarkup(createElement(BrandMark));
    expect(out).toContain('class="mark mark-logo"');
    expect(out).toContain('src="/brand/logo-mark.png"');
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
