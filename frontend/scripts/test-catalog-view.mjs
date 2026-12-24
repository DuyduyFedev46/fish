#!/usr/bin/env node
// Test cho tìm kiếm và danh mục: lib/text.ts, features/catalog/{catalogView,recentSearches}.ts.
// SHOP-2-03 AC2 (món hết luôn cuối), SHOP-2-04 AC1, AC3, AC4 (không lưu chuỗi giống SĐT). Cùng kiểu test-cart-reconcile.mjs.
//   node scripts/test-catalog-view.mjs
import { readFileSync } from "node:fs";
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
const textUrl = b64(tr("lib/text.ts"));
const formatUrl = b64(tr("lib/format.ts"));
const quantityUrl = b64(tr("lib/quantity.ts"));
const text = await import(textUrl);
const viewUrl = b64(
  tr("features/catalog/catalogView.ts")
    .replace('"@/lib/text"', `"${textUrl}"`)
    .replace('"@/lib/format"', `"${formatUrl}"`)
);
const view = await import(viewUrl);
const recent = await import(b64(tr("features/catalog/recentSearches.ts").replace('"@/lib/text"', `"${textUrl}"`)));
const iconsUrl = b64(tr("features/catalog/groupIcon.ts"));
const icons = await import(iconsUrl);
const cardItem = await import(
  b64(
    tr("features/catalog/cardItem.ts")
      .replace('"@/lib/quantity"', `"${quantityUrl}"`)
      .replace('"./catalogView"', `"${viewUrl}"`)
      .replace('"./groupIcon"', `"${iconsUrl}"`)
  )
);
const links = await import(b64(tr("components/shopLinks.ts")));

let n = 0;
let fail = 0;
function eq(name, got, want) {
  n++;
  if (JSON.stringify(got) !== JSON.stringify(want)) {
    fail++;
    console.log(`SAI  ${name}: được ${JSON.stringify(got)}, cần ${JSON.stringify(want)}`);
  }
}

const item = (code, name, price, level) => ({
  item_code: code, name, price, stock_level: level, unit: "kg", item_type: "SIMPLE", min_qty: "1", qty_step: "0.5",
  group: { slug: "ca", name: "Cá" },
});
const cat = [item("A", "Cá bớp", "300000", "out"), item("B", "Mực ống làm sạch", "200000", "in"), item("C", "Tôm sú", "100000", "low"), item("D", "Hoàng đế", "900000", "out")];
const f = (o) => view.filterAndSort(cat, { q: "", group: "", type: "", sort: "default", ...o }).map((i) => i.item_code);

// 2-03 AC2: món hết luôn cuối, dù sắp xếp kiểu nào
eq("mặc định: hết cuối", f({}), ["B", "C", "A", "D"]);
eq("giá tăng: hết cuối", f({ sort: "price_asc" }), ["C", "B", "A", "D"]);
eq("giá giảm: hết cuối", f({ sort: "price_desc" }), ["B", "C", "D", "A"]);
// 2-04 AC1: tìm không dấu
eq("muc khớp Mực ống", f({ q: "muc" }), ["B"]);
eq("hoang de khớp Hoàng đế", f({ q: "hoang de" }), ["D"]);
eq("fold đ", text.foldVietnamese("Đông Lạnh"), "dong lanh");
// 2-04 AC4: không lưu chuỗi giống SĐT
eq("SĐT liền", text.looksLikePhone("0900000001"), true);
eq("SĐT có khoảng trắng", text.looksLikePhone("090 000 0001"), true);
eq("SĐT +84", text.looksLikePhone("+84 900 000 001"), true);
eq("từ khoá thường", text.looksLikePhone("cá thu 2"), false);
eq("addRecent bỏ SĐT", recent.addRecent(["mực"], "0900000001"), ["mực"]);
eq("addRecent bỏ SĐT có cách", recent.addRecent(["mực"], "090 000 0001"), ["mực"]);
eq("addRecent bỏ chuỗi quá dài", recent.addRecent(["mực"], "x".repeat(41)), ["mực"]);
eq("addRecent nhận 40 ký tự", recent.addRecent([], "x".repeat(40)).length, 1);
// 2-04 AC3: tối đa 5, mới nhất đầu, bỏ trùng
let list = [];
for (const t of ["mực", "tôm", "cá thu", "hến", "ghẹ", "combo"]) list = recent.addRecent(list, t);
eq("tối đa 5, mới nhất đầu", list, ["combo", "ghẹ", "hến", "cá thu", "tôm"]);
eq("trùng không dấu đưa lên đầu", recent.addRecent(list, "HEN"), ["HEN", "combo", "ghẹ", "cá thu", "tôm"]);
// parseRecent
eq("parse hỏng", recent.parseRecent("{không phải json"), []);
eq("parse không phải mảng", recent.parseRecent('{"a":1}'), []);
eq("parse rỗng", recent.parseRecent(null), []);
eq("parse bỏ SĐT, số, chuỗi rỗng", recent.parseRecent(JSON.stringify(["mực", "0900000001", 5, "", "tôm"])), ["mực", "tôm"]);
eq("parse giữ tối đa 5", recent.parseRecent(JSON.stringify(["a", "b", "c", "d", "e", "f", "g"])).length, 5);

// GUI-07: groupRepresentativeImage & groupImageMap
const img1 = { alt: "Cá bớp cắt khoanh", is_illustration: false, urls: { thumb: "/m/ca-bop-t.jpg", card: "/m/ca-bop-c.jpg", detail: "/m/ca-bop-d.jpg" } };
const img2 = { alt: "Cá thu tươi", is_illustration: false, urls: { thumb: "/m/ca-thu-t.jpg", card: "/m/ca-thu-c.jpg", detail: "/m/ca-thu-d.jpg" } };
const imgCombo = { alt: "Combo bếp nhà", is_illustration: true, urls: { thumb: "/m/combo-t.jpg", card: "/m/combo-c.jpg", detail: "/m/combo-d.jpg" } };

const catWithImg = [
  { ...item("CA-1", "Cá bớp", "300000", "out"), image: img1 },
  { ...item("CA-2", "Cá cam", "200000", "in"), image: null },
  { ...item("CA-3", "Cá thu", "165000", "in"), image: img2 },
  { ...item("TOM-1", "Tôm sú", "280000", "in"), group: { slug: "tom", name: "Tôm" }, image: null },
  { ...item("CB-1", "Combo lẩu", "450000", "in"), item_type: "BUNDLE", unit: "combo", group: { slug: "combo", name: "Combo" }, image: imgCombo },
];

eq("nhóm có món có ảnh: bỏ qua món đầu không ảnh và ưu tiên món còn hàng trước món hết", view.groupRepresentativeImage(catWithImg, "ca"), img2);
eq("nhóm chỉ có món hết hàng có ảnh: vẫn lấy ảnh của món đó", view.groupRepresentativeImage([catWithImg[0]], "ca"), img1);
eq("nhóm không có món nào có ảnh -> null", view.groupRepresentativeImage(catWithImg, "tom"), null);
eq("nhóm combo -> lấy ảnh từ món BUNDLE", view.groupRepresentativeImage(catWithImg, "combo"), imgCombo);
eq("nhóm all/rỗng -> lấy ảnh món còn hàng đầu tiên có ảnh", view.groupRepresentativeImage(catWithImg, "all"), img2);
eq("groupImageMap trả đủ khoá", view.groupImageMap(catWithImg, ["ca", "tom", "combo"]), {
  ca: img2,
  tom: null,
  combo: imgCombo,
});

// ---- CR-2 & CR-4: cây danh mục 2 cấp, cha gồm con, Combo lọc theo nhóm (BR-DM-34, 35, N7) ----
const treeGroups = [
  { slug: "tuoi-song", name: "Tươi sống", parent_slug: null, sort_order: 1, description: "Hải sản tươi, giữ lạnh.", item_count: 6 }, // naming: allow - slug dữ liệu mẫu CR-2
  { slug: "combo", name: "Combo", parent_slug: "tuoi-song", sort_order: 1, description: "", item_count: 2 }, // naming: allow - slug dữ liệu mẫu CR-2
  { slug: "ca", name: "Cá", parent_slug: "tuoi-song", sort_order: 2, description: "", item_count: 1 }, // naming: allow - slug dữ liệu mẫu CR-2
  { slug: "hai-san", name: "Hải sản", parent_slug: "tuoi-song", sort_order: 3, description: "", item_count: 2 }, // naming: allow - slug dữ liệu mẫu CR-2
  { slug: "cap-dong", name: "Cấp đông", parent_slug: null, sort_order: 2, description: "", item_count: 1 },
  { slug: "ngam-tuong", name: "Ngâm tương", parent_slug: null, sort_order: 3, description: "", item_count: 1 },
];

const imgJar = { alt: "Hũ cá hồi", is_illustration: true, urls: { thumb: "/m/jar-t.jpg", card: "/m/jar-c.jpg", detail: "/m/jar-d.jpg" } };
const treeItems = [
  { ...item("DIRECT-1", "Món gắn thẳng cha", "190000", "in"), group: { slug: "tuoi-song", name: "Tươi sống", parent_slug: null }, image: null }, // naming: allow - slug dữ liệu mẫu CR-2
  { ...item("CB-SEA-1", "Combo bếp nhà", "450000", "in"), item_type: "BUNDLE", unit: "combo", group: { slug: "combo", name: "Combo", parent_slug: "tuoi-song" }, image: null }, // naming: allow - slug dữ liệu mẫu CR-4
  { ...item("CB-SEA-2", "Combo tôm mực", "520000", "out"), item_type: "BUNDLE", unit: "combo", group: { slug: "combo", name: "Combo", parent_slug: "tuoi-song" }, image: null }, // naming: allow - slug dữ liệu mẫu CR-4
  { ...item("CA-THU", "Cá thu", "165000", "in"), group: { slug: "ca", name: "Cá", parent_slug: "tuoi-song" }, image: img2 }, // naming: allow - slug dữ liệu mẫu CR-2
  { ...item("CB-IN-FISH", "Combo xếp ở Cá", "390000", "in"), item_type: "BUNDLE", unit: "combo", group: { slug: "ca", name: "Cá", parent_slug: "tuoi-song" }, image: null }, // naming: allow - slug dữ liệu mẫu CR-4-AC4
  { ...item("MUC-ONG", "Mực ống", "235000", "low"), group: { slug: "hai-san", name: "Hải sản", parent_slug: "tuoi-song" }, image: null }, // naming: allow - slug dữ liệu mẫu CR-2
  { ...item("TOM-SU-1", "Tôm sú loại 1", "420000", "out"), group: { slug: "hai-san", name: "Hải sản", parent_slug: "tuoi-song" }, image: img1 }, // naming: allow - slug dữ liệu mẫu CR-2
  { ...item("CA-HOI-NU", "Cá hồi Na Uy", "390000", "in"), group: { slug: "cap-dong", name: "Cấp đông", parent_slug: null }, image: null },
  { ...item("HU-CA-HOI", "Hũ cá hồi ngâm tương", "180000", "in"), item_type: "BUNDLE", unit: "combo", group: { slug: "ngam-tuong", name: "Ngâm tương", parent_slug: null }, image: imgJar },
];

const ft = (o) => view.filterAndSort(treeItems, { q: "", group: "", type: "", sort: "default", ...o }).map((i) => i.item_code);

// CR-2-AC1: chỉ mục cấp 1 thành ô cấp 1, giữ đúng thứ tự máy chủ trả
eq(
  "CR-2-AC1 topLevelGroups chỉ lấy cấp 1 đúng thứ tự",
  typeof view.topLevelGroups === "function" ? view.topLevelGroups(treeGroups).map((g) => g.slug) : null,
  ["tuoi-song", "cap-dong", "ngam-tuong"] // naming: allow - slug dữ liệu mẫu CR-2
);
eq(
  "CR-2 dữ liệu phẳng cũ không có parent_slug vẫn coi là cấp 1",
  typeof view.topLevelGroups === "function"
    ? view.topLevelGroups([{ slug: "ca", name: "Cá", item_count: 1 }, { slug: "tom", name: "Tôm", item_count: 2 }]).map((g) => g.slug)
    : null,
  ["ca", "tom"]
);
eq(
  "CR-2-AC2 childGroupsOf trả đúng các mục con theo thứ tự",
  typeof view.childGroupsOf === "function" ? view.childGroupsOf(treeGroups, "tuoi-song").map((g) => g.slug) : null, // naming: allow - slug dữ liệu mẫu CR-2
  ["combo", "ca", "hai-san"] // naming: allow - slug dữ liệu mẫu CR-2
);
eq(
  "CR-2 activeRootGroupSlug nhận cả cha lẫn con",
  typeof view.activeRootGroupSlug === "function"
    ? [
        view.activeRootGroupSlug(treeGroups, "tuoi-song"), // naming: allow - slug dữ liệu mẫu CR-2
        view.activeRootGroupSlug(treeGroups, "ca"),
        view.activeRootGroupSlug(treeGroups, "cap-dong"),
        view.activeRootGroupSlug(treeGroups, "khong-ton-tai"), // naming: allow - slug dữ liệu mẫu CR-2
        view.activeRootGroupSlug(treeGroups, ""),
      ]
    : null,
  ["tuoi-song", "tuoi-song", "cap-dong", "", ""] // naming: allow - slug dữ liệu mẫu CR-2
);

// CR-2-AC2 & CR-2-AC8: bấm cha thấy món gắn thẳng cha + mọi con, món hết hàng xuống cuối
eq(
  "CR-2-AC2/AC8 bấm mục cha thấy đủ món riêng + mọi mục con, hết hàng cuối",
  ft({ group: "tuoi-song" }), // naming: allow - slug dữ liệu mẫu CR-2
  ["DIRECT-1", "CB-SEA-1", "CA-THU", "CB-IN-FISH", "MUC-ONG", "CB-SEA-2", "TOM-SU-1"]
);

// CR-2-AC3: bấm mục con chỉ thấy món của mục con đó
eq("CR-2-AC3 bấm mục con Cá chỉ thấy món nhóm Cá", ft({ group: "ca" }), ["CA-THU", "CB-IN-FISH"]);

// CR-2-AC2 ảnh đại diện mục cha lấy từ món còn hàng có ảnh trong mục con
eq(
  "CR-2 ảnh đại diện mục cha lấy từ món mục con còn hàng",
  view.groupRepresentativeImage(treeItems, "tuoi-song"), // naming: allow - slug dữ liệu mẫu CR-2
  img2
);

// CR-2-AC11: biểu tượng nhóm cho các slug mới và slug lạ
eq("CR-2-AC11 icon cap-dong là snowflake", icons.groupIconOf("cap-dong"), "snowflake");
eq("CR-2-AC11 icon ngam-tuong là package", icons.groupIconOf("ngam-tuong"), "package");
eq("CR-2-AC11 icon tuoi-song là fish", icons.groupIconOf("tuoi-song"), "fish"); // naming: allow - slug dữ liệu mẫu CR-2
eq("CR-2-AC11 icon slug lạ xyz rơi về mặc định fish", icons.groupIconOf("xyz"), "fish");

// CR-4-AC1..AC4: Combo chỉ lọc theo nhóm combo, hũ ngâm tương (BUNDLE) không lọt vào
eq("CR-4 groupHref combo dùng ?group=combo", links.groupHref("combo"), "/shop/?group=combo");
eq("CR-4-AC1 lọc group=combo chỉ lấy nhóm combo, không lấy hũ BUNDLE hay combo ở nhóm Cá", ft({ group: "combo" }), ["CB-SEA-1", "CB-SEA-2"]);
eq("CR-4-AC2 lọc type=combo cũ cũng chỉ lấy nhóm combo, không lọc theo loại BUNDLE", ft({ type: "combo" }), ["CB-SEA-1", "CB-SEA-2"]);
eq(
  "CR-4-AC3 không có nhóm combo thì type=combo trả rỗng, không kéo hũ BUNDLE vào",
  view
    .filterAndSort(
      treeItems.filter((i) => i.group.slug !== "combo"),
      { q: "", group: "", type: "combo", sort: "default" }
    )
    .map((i) => i.item_code),
  []
);
eq(
  "CR-4 ảnh đại diện nhóm combo không mượn ảnh từ hũ BUNDLE ở nhóm khác",
  view.groupRepresentativeImage(treeItems, "combo"),
  null
);
eq(
  "CR-4-AC2 resolveCatalogQuery có nhóm combo -> chuyển hướng giữ q và sort",
  typeof view.resolveCatalogQuery === "function"
    ? view.resolveCatalogQuery(treeGroups, { q: "lau", group: "", type: "combo", sort: "price_asc" })
    : null,
  { currentSlug: "combo", redirectHref: "/shop/?q=lau&group=combo&sort=price_asc" }
);
eq(
  "CR-4-AC3 resolveCatalogQuery không có nhóm combo -> không chuyển hướng",
  typeof view.resolveCatalogQuery === "function"
    ? view.resolveCatalogQuery(
        treeGroups.filter((g) => g.slug !== "combo"),
        { q: "", group: "", type: "combo", sort: "default" }
      )
    : null,
  { currentSlug: "combo", redirectHref: null }
);

// ---- CR-7: mục ảo Hot deal (?deal=hot), xếp theo hot_deal_rank, hạn giờ VN, câu giải thích giá cũ ----
const promoItems = [
  {
    ...item("GHE-XANH", "Ghẹ xanh", "240000", "in"),
    compare_at_price: "300000",
    discount_percent: 20,
    is_hot_deal: true,
    hot_deal_rank: 2,
    promotion_ends_at: "2026-12-23T16:59:59Z",
    group: { slug: "hai-san", name: "Hải sản", parent_slug: "tuoi-song" }, // naming: allow - slug dữ liệu mẫu CR-7
    image: null,
  },
  {
    ...item("CA-THU", "Cá thu", "150000", "in"),
    compare_at_price: "200000",
    discount_percent: 25,
    is_hot_deal: true,
    hot_deal_rank: 1,
    promotion_ends_at: "2026-12-21T16:59:59Z",
    group: { slug: "ca", name: "Cá", parent_slug: "tuoi-song" }, // naming: allow - slug dữ liệu mẫu CR-7
    image: img2,
  },
  {
    ...item("TOM-SU-1", "Tôm sú loại 1", "170000", "out"),
    compare_at_price: null,
    discount_percent: null,
    is_hot_deal: true,
    hot_deal_rank: 3,
    promotion_ends_at: "2026-12-22T16:59:59Z",
    group: { slug: "hai-san", name: "Hải sản", parent_slug: "tuoi-song" }, // naming: allow - slug dữ liệu mẫu CR-7
    image: img1,
  },
  {
    ...item("CA-HOI-NU", "Cá hồi Na Uy", "390000", "in"),
    compare_at_price: null,
    discount_percent: null,
    is_hot_deal: false,
    hot_deal_rank: null,
    promotion_ends_at: null,
    group: { slug: "cap-dong", name: "Cấp đông", parent_slug: null },
    image: imgJar,
  },
];

const fp = (o) =>
  view.filterAndSort(promoItems, { q: "", group: "", type: "", deal: "", sort: "default", ...o }).map((i) => i.item_code);

eq(
  "CR-7-AC2/AC11 deal=hot chỉ lấy món is_hot_deal, xếp theo hot_deal_rank tăng dần và món hết xuống cuối",
  fp({ deal: "hot" }),
  ["CA-THU", "GHE-XANH", "TOM-SU-1"]
);
eq(
  "CR-7-AC2 deal=hot kèm sort=price_desc vẫn giữ món hết ở cuối",
  fp({ deal: "hot", sort: "price_desc" }),
  ["GHE-XANH", "CA-THU", "TOM-SU-1"]
);
eq(
  "CR-7 deal lạ khác hot bị bỏ qua, trả đủ danh mục",
  fp({ deal: "flash" }),
  ["GHE-XANH", "CA-THU", "CA-HOI-NU", "TOM-SU-1"]
);
eq(
  "CR-7 isHotDealQuery nhận đúng hot",
  typeof view.isHotDealQuery === "function"
    ? [view.isHotDealQuery("hot"), view.isHotDealQuery("flash"), view.isHotDealQuery(""), view.isHotDealQuery(null)]
    : null,
  [true, false, false, false]
);
eq(
  "CR-7 resolveCatalogQuery deal=hot khi không có group -> currentSlug là __hot_deal__",
  typeof view.resolveCatalogQuery === "function"
    ? view.resolveCatalogQuery(treeGroups, { q: "", group: "", type: "", deal: "hot", sort: "default" })
    : null,
  { currentSlug: "__hot_deal__", redirectHref: null }
);
eq(
  "CR-7 resolveCatalogQuery deal lạ -> currentSlug rỗng",
  typeof view.resolveCatalogQuery === "function"
    ? view.resolveCatalogQuery(treeGroups, { q: "", group: "", type: "", deal: "other", sort: "default" })
    : null,
  { currentSlug: "", redirectHref: null }
);
eq(
  "CR-7 hotDealRepresentativeImage lấy ảnh món Hot deal còn hàng, không mượn món thường",
  typeof view.hotDealRepresentativeImage === "function" ? view.hotDealRepresentativeImage(promoItems) : undefined,
  img2
);
eq(
  "CR-7 hotDealRepresentativeImage chỉ có món Hot deal hết hàng có ảnh -> lấy ảnh đó",
  typeof view.hotDealRepresentativeImage === "function"
    ? view.hotDealRepresentativeImage([promoItems[0], promoItems[2], promoItems[3]])
    : undefined,
  img1
);
eq(
  "CR-7 hotDealRepresentativeImage không có món Hot deal nào có ảnh -> null",
  typeof view.hotDealRepresentativeImage === "function"
    ? view.hotDealRepresentativeImage([promoItems[0], promoItems[3]])
    : undefined,
  null
);
eq(
  "CR-7-AC2/AC4 promotionEndsLabel đổi UTC sang giờ VN đúng mẫu 'Đến 23:59 21/12'",
  typeof view.promotionEndsLabel === "function"
    ? [view.promotionEndsLabel("2026-12-21T16:59:59Z"), view.promotionEndsLabel(null), view.promotionEndsLabel("")]
    : null,
  ["Đến 23:59 21/12", null, null]
);
eq(
  "CR-7-AC3 promotionDetailNote chỉ trả câu giải thích khi là Hot deal và có compare_at_price",
  typeof view.promotionDetailNote === "function"
    ? [
        view.promotionDetailNote(promoItems[1]),
        view.promotionDetailNote(promoItems[2]),
        view.promotionDetailNote(promoItems[3]),
      ]
    : null,
  [
    "Giá Hot deal áp dụng tới 23:59 21/12. Giá cũ 200.000đ là giá bán ngay trước đợt giảm.",
    null,
    null,
  ]
);
eq(
  "CR-7-AC10 emptyCatalogSuggestions có Hot deal đứng đầu khi hotDealCount > 0, ẩn khi = 0",
  typeof view.emptyCatalogSuggestions === "function"
    ? [
        view.emptyCatalogSuggestions(view.topLevelGroups(treeGroups), 2).map((s) => s.label),
        view.emptyCatalogSuggestions(view.topLevelGroups(treeGroups), 0).map((s) => s.label),
      ]
    : null,
  [
    ["Hot deal", "Tươi sống", "Cấp đông", "Ngâm tương"],
    ["Tươi sống", "Cấp đông", "Ngâm tương"],
  ]
);

// ---- CR-10 & CR-11 (lô D-SHOP): đơn vị hiển thị "hũ" và món "Sắp có" (price: null, availability: "coming_soon") ----
const comingSoonItems = [
  {
    ...item("HU-CA-HOI", "Hũ cá hồi ngâm tương 500 g", null, "out"),
    item_type: "BUNDLE",
    unit: "hũ",
    availability: "coming_soon",
    compare_at_price: null,
    discount_percent: null,
    is_hot_deal: false,
    hot_deal_rank: null,
    promotion_ends_at: null,
    min_qty: "1",
    qty_step: "1",
    group: { slug: "ngam-tuong", name: "Ngâm tương", parent_slug: null },
    image: imgJar,
  },
  {
    ...item("HU-GHE-NGAM", "Hũ ghẹ ngâm tương 500 g", "195000", "in"),
    item_type: "BUNDLE",
    unit: "hũ",
    availability: "available",
    compare_at_price: null,
    discount_percent: null,
    is_hot_deal: false,
    hot_deal_rank: null,
    promotion_ends_at: null,
    min_qty: "1",
    qty_step: "1",
    group: { slug: "ngam-tuong", name: "Ngâm tương", parent_slug: null },
    image: imgJar,
  },
  {
    ...item("CA-BOP-HET", "Cá bớp hết hàng", "300000", "out"),
    availability: "available",
    compare_at_price: null,
    discount_percent: null,
    is_hot_deal: false,
    hot_deal_rank: null,
    promotion_ends_at: null,
    group: { slug: "ca", name: "Cá", parent_slug: "tuoi-song" }, // naming: allow - slug dữ liệu mẫu CR-11
    image: null,
  },
  {
    ...item("CA-THU-ON", "Cá thu đang bán", "150000", "in"),
    availability: "available",
    compare_at_price: null,
    discount_percent: null,
    is_hot_deal: false,
    hot_deal_rank: null,
    promotion_ends_at: null,
    group: { slug: "ca", name: "Cá", parent_slug: "tuoi-song" }, // naming: allow - slug dữ liệu mẫu CR-11
    image: null,
  },
];

eq(
  "CR-11 isComingSoon nhận đúng availability='coming_soon' hoặc price=null",
  typeof view.isComingSoon === "function"
    ? [
        view.isComingSoon(comingSoonItems[0]),
        view.isComingSoon({ availability: "available", price: null }),
        view.isComingSoon(comingSoonItems[1]),
      ]
    : null,
  [true, true, false]
);
eq(
  "CR-10 capitalizeSaleUnit viết hoa chữ đầu cho Đơn vị bán (Kg, Combo, Hũ)",
  typeof view.capitalizeSaleUnit === "function"
    ? [view.capitalizeSaleUnit("kg"), view.capitalizeSaleUnit("combo"), view.capitalizeSaleUnit("hũ")]
    : null,
  ["Kg", "Combo", "Hũ"]
);
eq(
  "CR-11 filterAndSort sort=price_asc: món Sắp có (price=null) đứng cuối cùng, sau cả món hết hàng có giá (02b §6.1 null cuối)",
  view
    .filterAndSort(comingSoonItems, { q: "", group: "", type: "", deal: "", sort: "price_asc" })
    .map((i) => i.item_code),
  ["CA-THU-ON", "HU-GHE-NGAM", "CA-BOP-HET", "HU-CA-HOI"]
);
eq(
  "CR-11 filterAndSort sort=price_desc: món Sắp có (price=null) cũng đứng cuối cùng",
  view
    .filterAndSort(comingSoonItems, { q: "", group: "", type: "", deal: "", sort: "price_desc" })
    .map((i) => i.item_code),
  ["HU-GHE-NGAM", "CA-THU-ON", "CA-BOP-HET", "HU-CA-HOI"]
);
eq(
  "CR-11-AC1/AC10 món Sắp có không bao giờ lọt vào mục Hot deal kể cả khi cờ bị gán sai",
  view
    .filterAndSort(
      [{ ...comingSoonItems[0], is_hot_deal: true, hot_deal_rank: 1 }, promoItems[1]],
      { q: "", group: "", type: "", deal: "hot", sort: "default" }
    )
    .map((i) => i.item_code),
  ["CA-THU"]
);

const cardSoon = cardItem.toCardItem(comingSoonItems[0]);
const cardJarOnSale = cardItem.toCardItem(comingSoonItems[1]);
const cardComboReal = cardItem.toCardItem(treeItems[1]);
eq("CR-11-AC1/AC2 toCardItem món Sắp có: availability='coming_soon', price=null, không Hot deal", {
  availability: cardSoon.availability,
  price: cardSoon.price,
  unit: cardSoon.unit,
  isCombo: cardSoon.isCombo,
  isHotDeal: cardSoon.isHotDeal,
  compareAtPrice: cardSoon.compareAtPrice,
  promotionEndsText: cardSoon.promotionEndsText,
}, {
  availability: "coming_soon",
  price: null,
  unit: "hũ",
  isCombo: false,
  isHotDeal: false,
  compareAtPrice: null,
  promotionEndsText: null,
});
eq("CR-10-AC1/AC2 toCardItem hũ đang bán: unit='hũ', minQty=1, qtyStep=1, không gắn nhãn Combo", {
  availability: cardJarOnSale.availability,
  price: cardJarOnSale.price,
  unit: cardJarOnSale.unit,
  isCombo: cardJarOnSale.isCombo,
  minQty: cardJarOnSale.minQty,
  qtyStep: cardJarOnSale.qtyStep,
}, {
  availability: "available",
  price: "195000",
  unit: "hũ",
  isCombo: false,
  minQty: 1,
  qtyStep: 1,
});
eq("CR-10 toCardItem combo thật (unit='combo') vẫn giữ isCombo=true", cardComboReal.isCombo, true);

// ---- CR-10 & CR-11: test thuần render ProductCard, StockBadge, AddToCart cho món "Sắp có" và đơn vị "hũ" ----
globalThis.__TEST_REACT__ = React;
const reactRealUrl = b64(
  `const R = globalThis.__TEST_REACT__; export default R; export const { createElement, Fragment, useEffect, useId, useRef, useState } = R;`
);
const cssStubUrl = b64(`export default new Proxy({}, { get: (_, k) => String(k) });`);
const cxUrl = b64(tr("components/ui/cx.ts"));
const typesUrl = b64(tr("lib/types.ts"));
const shopLinksUrl = b64(tr("components/shopLinks.ts"));
const focusSoonUrl = b64(`export function focusSoon() {}`);
const iconStubUrl = b64(
  `import React from "${reactRealUrl}"; export default function Icon(p) { return React.createElement("svg", { "data-icon": p.name }); }`
);
const buttonStubUrl = b64(
  `import React from "${reactRealUrl}"; export default function Button(p) { return React.createElement(p.href ? "a" : "button", { href: p.href, "aria-label": p["aria-label"], "data-add": p["data-add"] }, p.children); }`
);
const toggleStubUrl = b64(
  `import React from "${reactRealUrl}"; export default function ToggleButton(p) { return React.createElement("button", null, p.label); }`
);
const linkStubUrl = b64(
  `import React from "${reactRealUrl}"; export default function Link(p) { return React.createElement("a", { id: p.id, href: p.href }, p.children); }`
);
const imgFrameStubUrl = b64(
  `import React from "${reactRealUrl}"; export default function ImageFrame(p) { return React.createElement("div", { "data-dimmed": String(Boolean(p.dimmed)) }, p.topLeft || null, p.topRight || null, p.image && p.image.is_illustration ? React.createElement("span", null, "Ảnh minh hoạ") : null); }`
);
const trJsx = (f) =>
  `import React from "${reactRealUrl}";\n` +
  ts.transpileModule(readFileSync(`${root}/${f}`, "utf8"), {
    compilerOptions: { module: ts.ModuleKind.ESNext, target: ts.ScriptTarget.ES2020, jsx: ts.JsxEmit.React },
  }).outputText;

const stockBadgeUrl = b64(
  trJsx("components/catalog/StockBadge.tsx")
    .replace('from "@/lib/types"', `from "${typesUrl}"`)
    .replace('from "../ui/Icon"', `from "${iconStubUrl}"`)
    .replace('from "../ui/cx"', `from "${cxUrl}"`)
    .replace('from "./StockBadge.module.css"', `from "${cssStubUrl}"`)
);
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
const addToCartUrl = b64(
  trJsx("components/catalog/AddToCart.tsx")
    .replace('from "react"', `from "${reactRealUrl}"`)
    .replace('from "@/lib/format"', `from "${formatUrl}"`)
    .replace('from "@/lib/quantity"', `from "${quantityUrl}"`)
    .replace('from "../ui/Button"', `from "${buttonStubUrl}"`)
    .replace('from "../ui/Icon"', `from "${iconStubUrl}"`)
    .replace('from "../ui/ToggleButton"', `from "${toggleStubUrl}"`)
    .replace('from "../ui/cx"', `from "${cxUrl}"`)
    .replace('from "../ui/focusSoon"', `from "${focusSoonUrl}"`)
    .replace('from "../shopLinks"', `from "${shopLinksUrl}"`)
    .replace('from "./QtyStepper"', `from "${qtyStepperUrl}"`)
    .replace('from "./AddToCart.module.css"', `from "${cssStubUrl}"`)
);
const productCardMod = await import(
  b64(
    trJsx("components/catalog/ProductCard.tsx")
      .replace('from "next/link"', `from "${linkStubUrl}"`)
      .replace('from "@/lib/types"', `from "${typesUrl}"`)
      .replace('from "../ui/Button"', `from "${buttonStubUrl}"`)
      .replace('from "../ui/Icon"', `from "${iconStubUrl}"`)
      .replace('from "../ui/cx"', `from "${cxUrl}"`)
      .replace('from "../shopLinks"', `from "${shopLinksUrl}"`)
      .replace('from "./AddToCart"', `from "${addToCartUrl}"`)
      .replace('from "./ImageFrame"', `from "${imgFrameStubUrl}"`)
      .replace('from "./PriceTag"', `from "${priceTagUrl}"`)
      .replace('from "./StockBadge"', `from "${stockBadgeUrl}"`)
      .replace('from "./ProductCard.module.css"', `from "${cssStubUrl}"`)
  )
);
const addToCartMod = await import(addToCartUrl);

const soonGridHtml = renderToStaticMarkup(
  React.createElement(productCardMod.default, {
    item: cardSoon,
    variant: "grid",
    href: "/shop/item/?code=HU-CA-HOI",
  })
);
const soonRailHtml = renderToStaticMarkup(
  React.createElement(productCardMod.default, {
    item: cardSoon,
    variant: "rail",
    href: "/shop/item/?code=HU-CA-HOI",
  })
);
const soonDetailActionHtml = renderToStaticMarkup(
  React.createElement(addToCartMod.default, {
    item: cardSoon,
    variant: "detail",
    quantityInCart: 0,
    onAdd: () => {},
    onChangeQty: () => {},
    onRequestRemove: () => {},
  })
);
eq(
  "CR-11-AC2 ProductCard & AddToCart cho món Sắp có: hiện 'Sắp có' + 'Ảnh minh hoạ', không giá, không nút giỏ/Chọn mua/Liên hệ, không stepper",
  [
    soonGridHtml.includes("Sắp có"),
    soonGridHtml.includes("Ảnh minh hoạ"),
    !soonGridHtml.includes("/ hũ"),
    !soonGridHtml.includes("Thêm "),
    !soonGridHtml.includes("Liên hệ"),
    !soonGridHtml.includes("Hết hàng"),
    soonRailHtml.includes("Sắp có"),
    !soonRailHtml.includes("Chọn mua"),
    !soonRailHtml.includes("Liên hệ"),
    soonDetailActionHtml === "",
  ],
  [true, true, true, true, true, true, true, true, true, true]
);

const jarGridHtml = renderToStaticMarkup(
  React.createElement(productCardMod.default, {
    item: cardJarOnSale,
    variant: "grid",
    href: "/shop/item/?code=HU-GHE-NGAM",
  })
);
const jarDetailActionHtml = renderToStaticMarkup(
  React.createElement(addToCartMod.default, {
    item: cardJarOnSale,
    variant: "detail",
    quantityInCart: 0,
    onAdd: () => {},
    onChangeQty: () => {},
    onRequestRemove: () => {},
  })
);
eq(
  "CR-10-AC2 ProductCard & AddToCart cho hũ đang bán: hiện '195.000đ', '/ hũ', 'Thêm 1 hũ', 'Số hũ', 'Tối thiểu 1 hũ', không gắn chữ Combo",
  [
    jarGridHtml.includes("195.000đ"),
    jarGridHtml.includes("/ hũ"),
    jarGridHtml.includes("Thêm 1 hũ"),
    !jarGridHtml.includes(">Combo<"),
    jarDetailActionHtml.includes("Số hũ"),
    jarDetailActionHtml.includes("Tối thiểu 1 hũ"),
  ],
  [true, true, true, true, true, true]
);

console.log(`test-catalog-view: ${n - fail}/${n} đạt, ${fail} sai`);
process.exit(fail ? 1 : 0);
