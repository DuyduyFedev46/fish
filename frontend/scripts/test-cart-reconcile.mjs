#!/usr/bin/env node
// Test cho features/cart/reconcile.ts (so giỏ với catalog: đổi giá, món hết, số lượng lẻ). Cùng kiểu test-quantity.mjs.
//   node scripts/test-cart-reconcile.mjs
import { existsSync, readFileSync } from "node:fs";
import { createRequire } from "node:module";
import { resolve } from "node:path";
import { fileURLToPath } from "node:url";
import ts from "typescript";

const require = createRequire(import.meta.url);
const React = require("react");
const { renderToStaticMarkup } = require("react-dom/server");

const root = resolve(fileURLToPath(import.meta.url), "..", "..");
const tr = (f) =>
  ts.transpileModule(readFileSync(`${root}/${f}`, "utf8"), {
    compilerOptions: { module: ts.ModuleKind.ESNext, target: ts.ScriptTarget.ES2020 },
  }).outputText;
const b64 = (js) => `data:text/javascript;base64,${Buffer.from(js).toString("base64")}`;
const quantityUrl = b64(tr("lib/quantity.ts"));
const formatUrl = b64(tr("lib/format.ts"));
const typesUrl = b64(tr("lib/types.ts"));
const mod = await import(b64(tr("features/cart/reconcile.ts").replace('"@/lib/quantity"', `"${quantityUrl}"`)));
const textUrl = b64(tr("lib/text.ts"));
const view = await import(
  b64(
    tr("features/catalog/catalogView.ts")
      .replace('"@/lib/text"', `"${textUrl}"`)
      .replace('"@/lib/format"', `"${formatUrl}"`)
  )
);
const text = await import(textUrl);
const typesMod = await import(typesUrl);
const reactStubUrl = b64(
  "export const createContext=()=>null,useCallback=x=>x,useContext=()=>null,useEffect=()=>{},useMemo=f=>f(),useState=v=>[v,()=>{}];"
);
const cartCtxMod = await import(
  b64(
    ts.transpileModule(readFileSync(`${root}/components/CartContext.tsx`, "utf8"), {
      compilerOptions: { module: ts.ModuleKind.ESNext, target: ts.ScriptTarget.ES2020, jsx: ts.JsxEmit.React },
    }).outputText
      .replace('from "react"', `from "${reactStubUrl}"`)
      .replace('from "@/lib/types"', `from "${typesUrl}"`)
  )
);
const reorderMod = await import(b64(tr("features/checkout/reorder.ts")));
const priceChangedMod = existsSync(`${root}/features/checkout/priceChanged.ts`)
  ? await import(
      b64(
        tr("features/checkout/priceChanged.ts")
          .replace('"@/lib/types"', `"${typesUrl}"`)
          .replace('"@/lib/format"', `"${formatUrl}"`)
          .replace('"@/lib/quantity"', `"${quantityUrl}"`)
      )
    )
  : {};

let n = 0;
let fail = 0;
function eq(name, got, want) {
  n++;
  const g = JSON.stringify(got);
  const w = JSON.stringify(want);
  if (g !== w) {
    fail++;
    console.log(`SAI  ${name}: được ${g}, cần ${w}`);
  }
}

const item = (code, price, level, unit = "kg") => ({
  item_code: code, price, stock_level: level, unit, min_qty: "1", qty_step: unit === "kg" ? "0.5" : "1",
  item_type: unit === "kg" ? "SIMPLE" : "BUNDLE", name: code, group: { slug: "ca", name: "Cá" },
});
const entry = (code, price, qty, unit = "kg") => ({ item_code: code, name: code, unit, price, qty });

// giá đổi
let r = mod.reconcileCart([entry("A", "265000", 1)], [item("A", "278000", "in")]);
eq("giá đổi: trạng thái", r.lines[0].status, "price-changed");
eq("giá đổi: giá cũ", r.lines[0].previousUnitPrice, "265000");
eq("giá đổi: tổng theo giá mới", r.subtotal, 278000);
// món hết không tính vào tổng
r = mod.reconcileCart([entry("A", "100000", 1), entry("B", "290000", 1)], [item("A", "100000", "in"), item("B", "290000", "out")]);
eq("hết: đếm", r.outCount, 1);
eq("hết: tổng chỉ món còn hàng", r.subtotal, 100000);
// món không còn trong catalog coi như hết
r = mod.reconcileCart([entry("Z", "1000", 1)], [item("A", "1", "in")]);
eq("mất khỏi catalog = hết", r.lines[0].status, "out");
// số lượng lẻ làm tròn lên
r = mod.reconcileCart([entry("A", "10000", 0.3), entry("B", "10000", 1.2), entry("C", "10000", 1.5)], [item("A", "10000", "in"), item("B", "10000", "in"), item("C", "10000", "in")]);
eq("0,3 -> 1", r.lines[0].qty, 1);
eq("1,2 -> 1,5", r.lines[1].qty, 1.5);
eq("1,5 giữ", r.lines[2].qty, 1.5);
eq("đếm chỉnh", r.adjustedCount, 2);
// combo nguyên
r = mod.reconcileCart([entry("K", "50000", 1.5, "combo")], [item("K", "50000", "in", "combo")]);
eq("combo 1,5 -> 2", r.lines[0].qty, 2);
// chưa có catalog: giữ giá, vẫn chỉnh số lượng theo mặc định 0,5 kg, không báo hết
r = mod.reconcileCart([entry("A", "10000", 0.3), entry("B", "10000", 0.5)], null);
eq("chưa có catalog: ok", r.lines[0].status, "ok");
eq("chưa có catalog: 0,3 -> 0,5", r.lines[0].qty, 0.5);
eq("chưa có catalog: 0,5 giữ 0,5", r.lines[1].qty, 0.5);
// catalog có min_qty = "0.5"
const item05 = (code, price, level) => ({ ...item(code, price, level), min_qty: "0.5" });
r = mod.reconcileCart([entry("A", "10000", 0.3), entry("B", "10000", 0.5)], [item05("A", "10000", "in"), item05("B", "10000", "in")]);
eq("catalog min_qty=0,5: 0,3 -> 0,5", r.lines[0].qty, 0.5);
eq("catalog min_qty=0,5: 0,5 giữ nguyên", r.lines[1].qty, 0.5);
eq("catalog min_qty=0,5: đếm chỉnh = 1", r.adjustedCount, 1);

// GUI-12: chỉ ghi số lượng đã chỉnh vào giỏ khi đã có catalog thật (loadState "ready")
const lazy = mod.reconcileCart([entry("A", "10000", 0.3), entry("B", "10000", 0.5)], null);
eq("GUI-12 chưa có catalog (loading/error): không ghi gì vào giỏ", mod.qtyFixesToPersist(lazy, false), null);
eq("GUI-12 0,5 kg luôn giữ 0,5 khi chưa có catalog", lazy.lines[1].qty, 0.5);
const real = mod.reconcileCart([entry("A", "10000", 0.3), entry("B", "10000", 0.5)], [item05("A", "10000", "in"), item05("B", "10000", "in")]);
eq("GUI-12 có catalog: ghi 0,3 -> 0,5", mod.qtyFixesToPersist(real, true), [["A", 0.5], ["B", 0.5]]);
const clean = mod.reconcileCart([entry("B", "10000", 0.5)], [item05("B", "10000", "in")]);
eq("GUI-12 có catalog, không số lẻ: không ghi", mod.qtyFixesToPersist(clean, true), null);
eq("GUI-12 combo chưa có catalog: tối thiểu 1", mod.reconcileCart([entry("K", "5", 1, "combo")], null).lines[0].qty, 1);

// catalogView
const cat = [item("A", "300", "out"), item("B", "200", "in"), item("C", "100", "low")];
cat[1].name = "Mực ống"; cat[2].name = "Tôm sú"; cat[0].name = "Cá bớp";
const f = (o) => view.filterAndSort(cat, { q: "", group: "", type: "", sort: "default", ...o }).map((i) => i.item_code);
eq("mặc định: hết xuống cuối", f({}), ["B", "C", "A"]);
eq("giá tăng, hết vẫn cuối", f({ sort: "price_asc" }), ["C", "B", "A"]);
eq("giá giảm, hết vẫn cuối", f({ sort: "price_desc" }), ["B", "C", "A"]);
eq("tìm không dấu", f({ q: "muc" }), ["B"]);
eq("tìm đ", text.foldVietnamese("Đông Lạnh"), "dong lanh");
eq("giống SĐT", text.looksLikePhone("0900000001"), true);
eq("từ khoá thường", text.looksLikePhone("cá thu 2"), false);

// TD-06: mã món không có trong danh mục -> tên "Món không còn bán", vẫn là "out", mã giữ nguyên để bỏ khỏi giỏ.
r = mod.reconcileCart([entry("KHONG-CO", "1000", 1)], [item("A", "1", "in")]);
eq("món lạ hiện tên chung", r.lines[0].entry.name, "Món không còn bán");
eq("món lạ giữ mã", r.lines[0].entry.item_code, "KHONG-CO");
eq("món lạ coi như hết", r.lines[0].status, "out");
r = mod.reconcileCart([entry("KHONG-CO", "1000", 1)], null);
eq("chưa có danh mục giữ tên cũ", r.lines[0].entry.name, "KHONG-CO");

// ---- CR-8: giá gạch khuyến mãi (compareAtUnitPrice) tách biệt với dòng đổi giá (price-changed) ----
r = mod.reconcileCart(
  [entry("CA-THU", "150000", 2)],
  [{ ...item("CA-THU", "150000", "in"), compare_at_price: "200000" }]
);
eq("CR-8-AC1 món khuyến mãi khớp giá giỏ: status vẫn là ok", r.lines[0].status, "ok");
eq("CR-8-AC1 món khuyến mãi khớp giá giỏ: priceChangedCount = 0", r.priceChangedCount, 0);
eq("CR-8-AC1 món khuyến mãi có compareAtUnitPrice = 200000", r.lines[0].compareAtUnitPrice, "200000");
eq("CR-8-AC1 món khuyến mãi không gán previousUnitPrice", r.lines[0].previousUnitPrice, undefined);
eq("CR-8-AC1 tạm tính theo giá khuyến mãi 2 * 150000", r.subtotal, 300000);

r = mod.reconcileCart(
  [entry("TOM-SU-1", "170000", 1)],
  [{ ...item("TOM-SU-1", "170000", "in"), compare_at_price: null }]
);
eq("CR-7-AC4 món khuyến mãi không đủ 7 ngày giá cũ: compareAtUnitPrice undefined", r.lines[0].compareAtUnitPrice, undefined);

r = mod.reconcileCart(
  [entry("CA-THU", "150000", 2)],
  [{ ...item("CA-THU", "140000", "in"), compare_at_price: "200000" }]
);
eq("CR-8 dòng price-changed giữ nguyên hành vi cũ: status price-changed", r.lines[0].status, "price-changed");
eq("CR-8 dòng price-changed giữ previousUnitPrice là giá lúc thêm vào giỏ", r.lines[0].previousUnitPrice, "150000");
eq("CR-8 dòng price-changed không trộn compareAtUnitPrice", r.lines[0].compareAtUnitPrice, undefined);
eq("CR-8 dòng price-changed đếm priceChangedCount = 1", r.priceChangedCount, 1);

// ---- CR-8: features/checkout/priceChanged.ts (expected_rate + xử lý lỗi 400 PRICE_CHANGED) ----
eq(
  "CR-8 buildOrderItemsWithExpectedRate gửi expected_rate nguyên đồng",
  typeof priceChangedMod.buildOrderItemsWithExpectedRate === "function"
    ? priceChangedMod.buildOrderItemsWithExpectedRate([
        { item_code: "CA-THU", qty: 2, price: "150000" },
        { item_code: "MUC-ONG", qty: 1.5, price: "235000.00" },
      ])
    : null,
  [
    { item_code: "CA-THU", qty: "2", expected_rate: "150000" },
    { item_code: "MUC-ONG", qty: "1.5", expected_rate: "235000" },
  ]
);

const endedErr = new typesMod.ApiError("Giá một số món vừa đổi.", 400, "PRICE_CHANGED", {
  code: "PRICE_CHANGED",
  detail: "Giá một số món vừa đổi.",
  lines: [{ item_code: "CA-THU", old_price: "150000", new_price: "200000", reason: "PROMOTION_ENDED" }],
  new_total: "400000",
});
const parsedEnded =
  typeof priceChangedMod.parsePriceChangedError === "function"
    ? priceChangedMod.parsePriceChangedError(endedErr, [
        { item_code: "CA-THU", name: "Cá thu", unit: "kg", price: "150000", qty: 2 },
      ])
    : null;
eq(
  "CR-8-AC2 parsePriceChangedError dựng đúng câu PROMOTION_ENDED",
  parsedEnded && parsedEnded.lines[0] ? parsedEnded.lines[0].message : null,
  "Giá món Cá thu đã đổi vì Hot deal kết thúc lúc 23:59."
);
eq("CR-8-AC2 parsePriceChangedError trả newTotal", parsedEnded ? parsedEnded.newTotal : null, "400000");

const updatedErr = new typesMod.ApiError("Giá một số món vừa đổi.", 400, "PRICE_CHANGED", {
  code: "PRICE_CHANGED",
  detail: "Giá một số món vừa đổi.",
  lines: [{ item_code: "CA-THU", old_price: "150000", new_price: "140000", reason: "PRICE_UPDATED" }],
  new_total: "280000",
});
const parsedUpdated =
  typeof priceChangedMod.parsePriceChangedError === "function"
    ? priceChangedMod.parsePriceChangedError(updatedErr, [
        { item_code: "CA-THU", name: "Cá thu", unit: "kg", price: "150000", qty: 2 },
      ])
    : null;
eq(
  "CR-8-AC4 parsePriceChangedError dựng câu PRICE_UPDATED có giá mới",
  Boolean(parsedUpdated && parsedUpdated.lines[0].message.includes("Cá thu") && parsedUpdated.lines[0].message.includes("140.000đ")),
  true
);
eq(
  "CR-8 parsePriceChangedError trả null cho lỗi khác PRICE_CHANGED",
  typeof priceChangedMod.parsePriceChangedError === "function"
    ? priceChangedMod.parsePriceChangedError(new typesMod.ApiError("Hết hàng", 400, "OUT_OF_STOCK", {}), [])
    : undefined,
  null
);
eq(
  "CR-8 applyPriceChangedToCart cập nhật giá mới trong giỏ, giữ món khác",
  typeof priceChangedMod.applyPriceChangedToCart === "function" && parsedEnded
    ? priceChangedMod.applyPriceChangedToCart(
        [
          entry("CA-THU", "150000", 2),
          entry("MUC-ONG", "235000", 1),
        ],
        parsedEnded.lines
      )
    : null,
  [
    entry("CA-THU", "200000", 2),
    entry("MUC-ONG", "235000", 1),
  ]
);

// ---- CR-10 & CR-11-AC5 (lô D-SHOP): giỏ cũ còn món "Sắp có" & đơn vị "hũ" ----
r = mod.reconcileCart(
  [entry("HU-CA-HOI", "180000", 2, "hũ"), entry("CA-THU", "150000", 1, "kg")],
  [
    {
      ...item("HU-CA-HOI", null, "out", "hũ"),
      availability: "coming_soon",
    },
    {
      ...item("CA-THU", "150000", "in", "kg"),
      availability: "available",
    },
  ]
);
eq("CR-11-AC5 giỏ cũ có món nay chuyển Sắp có: status là coming-soon", r.lines[0].status, "coming-soon");
eq("CR-11-AC5 giỏ cũ có món Sắp có: comingSoonCount = 1", r.comingSoonCount, 1);
eq("CR-11-AC5 giỏ cũ có món Sắp có: outCount = 1 để chặn đặt hàng tới khi bỏ món", r.outCount, 1);
eq("CR-11-AC5 giỏ cũ có món Sắp có: không tính vào tạm tính (chỉ cộng món đang bán)", r.subtotal, 150000);
eq("CR-11-AC5 giỏ cũ có món Sắp có: không coi price=null là price-changed", r.priceChangedCount, 0);

r = mod.reconcileCart([entry("HU-GHE", "195000", 1.5, "hũ")], null);
eq("CR-10 giỏ chưa có catalog: đơn vị 'hũ' vẫn làm tròn lên số nguyên 1,5 -> 2", r.lines[0].qty, 2);

r = mod.reconcileCart(
  [entry("HU-GHE", "195000", 2, "combo")],
  [{ ...item("HU-GHE", "195000", "in", "hũ"), availability: "available" }]
);
eq("CR-10-AC2 giỏ có hũ đang bán: cập nhật đơn vị hiển thị 'hũ' từ catalog và tính đúng tạm tính", {
  status: r.lines[0].status,
  unit: r.lines[0].entry.unit,
  subtotal: r.subtotal,
}, {
  status: "ok",
  unit: "hũ",
  subtotal: 390000,
});

eq(
  "CR-10 parseStoredCart giữ nguyên đơn vị 'hũ' trong localStorage, vẫn chuẩn hoá 'Kg' và 'Combo'",
  cartCtxMod.parseStoredCart(
    JSON.stringify([
      { item_code: "HU-GHE", name: "Hũ ghẹ ngâm tương", unit: "hũ", price: "195000", qty: 2 },
      { item_code: "CA-THU", name: "Cá thu", unit: "Kg", price: "165000", qty: 1.5 },
      { item_code: "CB-1", name: "Combo lẩu", unit: "Combo", price: "380000", qty: 1 },
    ])
  ).map((l) => [l.item_code, l.unit]),
  [
    ["HU-GHE", "hũ"],
    ["CA-THU", "kg"],
    ["CB-1", "combo"],
  ]
);

eq(
  "CR-11 & CR-10 mergeOrderIntoCart bỏ qua món nay chuyển Sắp có (price=null) và giữ đơn vị 'hũ' cho món đang bán",
  reorderMod.mergeOrderIntoCart(
    [],
    [
      { item_code: "HU-CA-HOI", name: "Hũ cá hồi", unit: "hũ", qty: "1", amount: "180000" },
      { item_code: "HU-GHE", name: "Hũ ghẹ", unit: "hũ", qty: "2", amount: "390000" },
    ],
    [
      { item_code: "HU-CA-HOI", name: "Hũ cá hồi", unit: "hũ", price: null, availability: "coming_soon", stock_level: "in" },
      { item_code: "HU-GHE", name: "Hũ ghẹ", unit: "hũ", price: "195000", availability: "available", stock_level: "in" },
    ]
  ),
  [{ item_code: "HU-GHE", name: "Hũ ghẹ", unit: "hũ", price: "195000", qty: 2 }]
);

// ---- CR-10 & CR-11: test thuần render CartLine.tsx cho cả 4 nhánh (ok + hũ, price-changed, out, coming-soon) ----
const reactRealUrl = b64(
  `const R = globalThis.__TEST_REACT__; export default R; export const { createElement, Fragment } = R;`
);
globalThis.__TEST_REACT__ = React;
const cssStubUrl = b64(`export default new Proxy({}, { get: (_, k) => String(k) });`);
const cxUrl = b64(tr("components/ui/cx.ts"));
const shopLinksUrl = b64(tr("components/shopLinks.ts"));
const iconStubUrl = b64(
  `import React from "${reactRealUrl}"; export default function Icon(p) { return React.createElement("svg", { "data-icon": p.name }); }`
);
const buttonStubUrl = b64(
  `import React from "${reactRealUrl}"; export default function Button(p) { return React.createElement(p.href ? "a" : "button", { href: p.href, "aria-label": p["aria-label"], "data-line-remove": p["data-line-remove"] }, p.children); }`
);
const iconBtnStubUrl = b64(
  `import React from "${reactRealUrl}"; export default function IconButton(p) { return React.createElement("button", { "aria-label": p.label }, p.icon); }`
);
const linkStubUrl = b64(
  `import React from "${reactRealUrl}"; export default function Link(p) { return React.createElement("a", { href: p.href, className: p.className, "data-line-name": p["data-line-name"] }, p.children); }`
);
const imgFrameStubUrl = b64(
  `import React from "${reactRealUrl}"; export default function ImageFrame() { return React.createElement("span", { "data-img": "" }); }`
);
const skelStubUrl = b64(`export default function Skeleton() { return null; }`);
const trJsx = (f) =>
  `import React from "${reactRealUrl}";\n` +
  ts.transpileModule(readFileSync(`${root}/${f}`, "utf8"), {
    compilerOptions: { module: ts.ModuleKind.ESNext, target: ts.ScriptTarget.ES2020, jsx: ts.JsxEmit.React },
  }).outputText;

const priceTagUrl = b64(
  trJsx("components/catalog/PriceTag.tsx")
    .replace('from "@/lib/format"', `from "${formatUrl}"`)
    .replace('from "@/lib/types"', `from "${typesUrl}"`)
    .replace('from "../ui/cx"', `from "${cxUrl}"`)
    .replace('from "./PriceTag.module.css"', `from "${cssStubUrl}"`)
);
const qtyStepperUrl = b64(
  trJsx("components/catalog/QtyStepper.tsx")
    .replace('from "@/lib/types"', `from "${typesUrl}"`)
    .replace('from "@/lib/quantity"', `from "${quantityUrl}"`)
    .replace('from "../ui/Icon"', `from "${iconStubUrl}"`)
    .replace('from "../ui/cx"', `from "${cxUrl}"`)
    .replace('from "./QtyStepper.module.css"', `from "${cssStubUrl}"`)
);
const cartLineMod = await import(
  b64(
    trJsx("components/cart/CartLine.tsx")
      .replace('from "next/link"', `from "${linkStubUrl}"`)
      .replace('from "@/lib/types"', `from "${typesUrl}"`)
      .replace('from "@/lib/quantity"', `from "${quantityUrl}"`)
      .replace('from "@/lib/format"', `from "${formatUrl}"`)
      .replace('from "../catalog/ImageFrame"', `from "${imgFrameStubUrl}"`)
      .replace('from "../catalog/PriceTag"', `from "${priceTagUrl}"`)
      .replace('from "../catalog/QtyStepper"', `from "${qtyStepperUrl}"`)
      .replace('from "../ui/Button"', `from "${buttonStubUrl}"`)
      .replace('from "../ui/Icon"', `from "${iconStubUrl}"`)
      .replace('from "../ui/IconButton"', `from "${iconBtnStubUrl}"`)
      .replace('from "../ui/Skeleton"', `from "${skelStubUrl}"`)
      .replace('from "../ui/cx"', `from "${cxUrl}"`)
      .replace('from "../shopLinks"', `from "${shopLinksUrl}"`)
      .replace('from "./CartLine.module.css"', `from "${cssStubUrl}"`)
  )
);
const priceTagMod = await import(priceTagUrl);

const baseLineProps = {
  href: "/shop/item/?code=HU-GHE-NGAM",
  hotline: "0900000009",
  onChangeQty: () => {},
  onRequestRemove: () => {},
  onRemoveNow: () => {},
};

const htmlOkJar = renderToStaticMarkup(
  React.createElement(cartLineMod.default, {
    ...baseLineProps,
    status: "ok",
    line: {
      itemCode: "HU-GHE-NGAM",
      name: "Hũ ghẹ ngâm tương 500 g",
      unit: "hũ",
      qty: 2,
      unitPrice: "195000",
      group: "package",
      minQty: 1,
      qtyStep: 1,
    },
  })
);
eq(
  "CR-10-AC2 CartLine nhánh ok với đơn vị 'hũ': hiện '195.000đ', '/ hũ', '2 hũ', thành tiền '390.000đ'",
  [
    htmlOkJar.includes("195.000đ"),
    htmlOkJar.includes("/ hũ"),
    htmlOkJar.includes("2 hũ"),
    htmlOkJar.includes("390.000đ"),
    htmlOkJar.includes("Thêm 1 hũ Hũ ghẹ ngâm tương 500 g"),
  ],
  [true, true, true, true, true]
);

const htmlChanged = renderToStaticMarkup(
  React.createElement(cartLineMod.default, {
    ...baseLineProps,
    status: "price-changed",
    line: {
      itemCode: "CA-THU",
      name: "Cá thu",
      unit: "kg",
      qty: 1,
      unitPrice: "200000",
      previousUnitPrice: "150000",
      group: "fish",
      minQty: 1,
      qtyStep: 0.5,
    },
  })
);
eq(
  "CartLine nhánh price-changed giữ nguyên hành vi cũ",
  [htmlChanged.includes("150.000đ"), htmlChanged.includes("200.000đ"), htmlChanged.includes("Giá đã cập nhật")],
  [true, true, true]
);

const htmlOut = renderToStaticMarkup(
  React.createElement(cartLineMod.default, {
    ...baseLineProps,
    status: "out",
    line: {
      itemCode: "TOM-SU-1",
      name: "Tôm sú loại 1",
      unit: "kg",
      qty: 1,
      unitPrice: "420000",
      group: "shrimp",
      minQty: 1,
      qtyStep: 0.5,
    },
  })
);
eq(
  "CartLine nhánh out giữ nguyên hành vi cũ: 'Món này đã hết', có nút 'Liên hệ' và 'Bỏ khỏi giỏ'",
  [
    htmlOut.includes("Món này đã hết"),
    htmlOut.includes("420.000đ / kg · không tính vào tổng"),
    htmlOut.includes(">Liên hệ<"),
    htmlOut.includes('data-line-remove="TOM-SU-1"'),
  ],
  [true, true, true, true]
);

const htmlComingSoon = renderToStaticMarkup(
  React.createElement(cartLineMod.default, {
    ...baseLineProps,
    status: "coming-soon",
    line: {
      itemCode: "HU-CA-HOI",
      name: "Hũ cá hồi ngâm tương 500 g",
      unit: "hũ",
      qty: 2,
      unitPrice: "180000",
      group: "package",
      minQty: 1,
      qtyStep: 1,
    },
  })
);
eq(
  "CR-11-AC5 CartLine nhánh coming-soon: hiện 'Sắp có, chưa nhận đặt', '2 hũ · không tính vào tổng', không hiện giá, có nút 'Bỏ khỏi giỏ'",
  [
    htmlComingSoon.includes("Sắp có, chưa nhận đặt"),
    htmlComingSoon.includes("2 hũ · không tính vào tổng"),
    !htmlComingSoon.includes("180.000đ"),
    !htmlComingSoon.includes(">Liên hệ<"),
    htmlComingSoon.includes('data-line-remove="HU-CA-HOI"'),
  ],
  [true, true, true, true, true]
);

eq(
  "CR-11 PriceTag với amount=null trả rỗng ở thẻ/chi tiết và trả 'Sắp có' ở gợi ý tìm kiếm",
  [
    renderToStaticMarkup(React.createElement(priceTagMod.default, { amount: null, unit: "hũ", size: "card" })),
    renderToStaticMarkup(React.createElement(priceTagMod.default, { amount: null, unit: "hũ", size: "suggest" })).includes("Sắp có"),
  ],
  ["", true]
);

console.log(`test-cart-reconcile: ${n - fail}/${n} đạt, ${fail} sai`);
process.exit(fail ? 1 : 0);
