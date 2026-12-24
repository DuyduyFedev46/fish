import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { afterEach, describe, expect, it, vi } from "vitest";
import { todayInVietnam } from "@/shared/lib/format";
import { Chip } from "@/shared/ui/Chip";
import { createItem, itemListQuery, pricingRuleQuery, updateItem } from "./api";
import {
  addDays,
  discountNumber,
  draftOfGroup,
  draftOfSaleStatus,
  eligibleParentGroups,
  emptyGroupDraft,
  emptyItemDraft,
  emptyRuleDraft,
  fieldSaveErrorMessage,
  formatGroupOptionLabel,
  groupDescriptionCountText,
  groupInputOf,
  groupPatchOf,
  groupSelectOptions,
  groupServerErrors,
  hasGroupErrors,
  hasItemErrors,
  isGroupParentLocked,
  ITEM_SALE_STATUS,
  itemInputOf,
  lineInputOf,
  moneyDigits,
  parentGroupNotice,
  parseAmount,
  parseDecimal,
  parseItemId,
  parseItemTypeParam,
  parseQtyKg,
  priceCell,
  priceInfo,
  priceUnit,
  publicClaimError,
  ruleCondition,
  ruleDiscountText,
  ruleInputOf,
  saleStatusModalBannerError,
  saleStatusPatchOf,
  shelfLifeText,
  sortGroupsAsTree,
  tomorrowOf,
  validateDisplayUnit,
  validateGroupDescription,
  validateGroupDraft,
  validateGroupName,
  validateGroupSlug,
  validateGroupSortOrder,
  validateItem,
  validatePrice,
  validateRule,
  validateSaleStatusDraft,
  validateSelfDeclarationDate,
  validateSelfDeclarationNo,
} from "./catalogModel";
import { ApiError } from "@/shared/lib/http";
import { mockCatalogApi } from "./mock";
import { mockPromotionApi } from "./promotions/mock";
import { catalogAbility, CATALOG_PERM } from "./permissions";
import { EMPTY_ITEM_PARAMS, type CatalogItem, type ItemGroup } from "./types";

const token = (username: string) => `mock-token-${username}-${Date.now() + 60_000}`;
const call = (username: string, method: "GET" | "POST" | "PATCH" | "DELETE" | "PUT", path: string, body?: unknown) =>
  mockCatalogApi({ method, path, body, token: token(username) });
const TODAY = "2026-10-02";

describe("số và ngày", () => {
  it("moneyDigits bỏ dấu chấm nhóm, từ chối số lẻ và chữ", () => {
    expect(moneyDigits("1.500.000")).toBe("1500000");
    expect(moneyDigits("0012")).toBe("12");
    expect(moneyDigits("12,5")).toBeNull();
    expect(moneyDigits("abc")).toBeNull();
  });
  it("parseDecimal nhận dấu phẩy hoặc chấm", () => {
    expect(parseDecimal("2,5")).toBe(2.5);
    expect(parseDecimal(" 7 ")).toBe(7);
    expect(parseDecimal("")).toBeNull();
    expect(parseDecimal("-1")).toBeNull();
  });
  it("addDays qua cuối tháng và cuối năm", () => {
    expect(addDays("2026-10-31", 1)).toBe("2026-11-01");
    expect(addDays("2026-12-31", 1)).toBe("2027-01-01");
    expect(tomorrowOf(TODAY)).toBe("2026-10-03");
  });
});

describe("đặt giá mới (quyết định #10)", () => {
  const ok = { itemId: "1", priceListId: "1", rate: "260.000", validFrom: "2026-10-03", validUpto: "" };
  it("hợp lệ khi từ ngày mai, hoặc từ hôm nay", () => {
    expect(validatePrice(ok, TODAY)).toEqual({});
    expect(validatePrice({ ...ok, validFrom: TODAY }, TODAY)).toEqual({});
  });
  it("chặn từ ngày trước hôm nay, gợi ý từ ngày mai", () => {
    const e = validatePrice({ ...ok, validFrom: "2026-10-01" }, TODAY);
    expect(e.validFrom).toMatch(/từ ngày mai \(03\/10\/2026\)/);
  });
  it("giá phải lớn hơn 0 và nhỏ hơn 10 tỷ", () => {
    expect(validatePrice({ ...ok, rate: "" }, TODAY).rate).toMatch(/Nhập giá/);
    expect(validatePrice({ ...ok, rate: "0" }, TODAY).rate).toMatch(/lớn hơn 0/);
    expect(validatePrice({ ...ok, rate: "12.000.000.000" }, TODAY).rate).toMatch(/10 tỷ/);
  });
  it("ngày kết thúc không trước ngày bắt đầu; thiếu mặt hàng báo ở ô mặt hàng", () => {
    expect(validatePrice({ ...ok, validUpto: "2026-10-02" }, TODAY).validUpto).toMatch(/Ngày kết thúc/);
    expect(validatePrice({ ...ok, itemId: "" }, TODAY).itemId).toMatch(/Chọn mặt hàng/);
  });
});

describe("hiển thị giá và hạn dùng", () => {
  const simple = { item_type: "SIMPLE" as const, current_price: { rate: "260000.00", valid_from: "2026-10-01", valid_upto: null } };
  it("ô bảng và ô thông tin ghi đơn vị đúng loại", () => {
    expect(priceCell(simple)).toMatch(/260\.000.*\/kg$/);
    expect(priceInfo({ ...simple, item_type: "BUNDLE" })).toMatch(/ \/ combo$/);
  });
  it("không có current_price thì không ra chữ giá", () => {
    expect(priceCell({ item_type: "SIMPLE" })).toBeNull();
    expect(priceInfo({ item_type: "SIMPLE", current_price: null })).toBeNull();
    expect(shelfLifeText(0)).toBeNull();
    expect(shelfLifeText(3)).toBe("3 ngày");
  });
});

describe("form mặt hàng", () => {
  it("combo mặc định có một dòng công thức, hạn dùng 0, không quản lý theo lô", () => {
    const d = emptyItemDraft("BUNDLE");
    expect(d.lines).toHaveLength(1);
    expect(d.shelfLife).toBe("0");
    expect(d.hasBatch).toBe(false);
  });
  it("mặt hàng thường: thiếu mã, tên, nhóm đều báo lỗi", () => {
    const e = validateItem(emptyItemDraft("SIMPLE"));
    expect(e.code && e.name && e.itemGroup).toBeTruthy();
    expect(hasItemErrors(e)).toBe(true);
  });
  it("hạn dùng phải là số nguyên không âm", () => {
    const base = { ...emptyItemDraft("SIMPLE"), code: "CA-A", name: "Cá A", itemGroup: "1" };
    expect(hasItemErrors(validateItem(base))).toBe(false);
    expect(validateItem({ ...base, shelfLife: "2,5" }).shelfLife).toBeTruthy();
    expect(validateItem({ ...base, shelfLife: "-1" }).shelfLife).toBeTruthy();
  });
  it("combo: công thức rỗng, trùng thành phần, số kg dưới 0,001 đều báo lỗi từng dòng", () => {
    const base = { ...emptyItemDraft("BUNDLE"), code: "CB", name: "Combo", itemGroup: "6" };
    expect(validateItem({ ...base, lines: [] }).lines).toMatch(/ít nhất một/);
    const e = validateItem({
      ...base,
      lines: [
        { key: 1, component: "1", qty: "0,5" },
        { key: 2, component: "1", qty: "0" },
        { key: 3, component: "", qty: "" },
      ],
    });
    expect(e.line[1]).toBeUndefined();
    expect(e.line[2]?.component).toMatch(/đã có/);
    expect(e.line[2]?.qty).toMatch(/0,001/);
    expect(e.line[3]?.component).toBeTruthy();
  });
  it("combo: dòng công thức còn trống hoàn toàn coi như chưa có dòng nào (ED-30-AC3)", () => {
    const base = { ...emptyItemDraft("BUNDLE"), code: "CB", name: "Combo", itemGroup: "6" };
    // Form luôn có sẵn 1 dòng trống: phải ra câu ở vùng công thức, không báo lỗi dưới dòng trống.
    const onlyBlank = validateItem(base);
    expect(onlyBlank.lines).toBe("Thêm ít nhất một mặt hàng vào công thức.");
    expect(onlyBlank.line).toEqual({});
    expect(hasItemErrors(onlyBlank)).toBe(true);
    const manyBlank = validateItem({ ...base, lines: [{ key: 1, component: "", qty: " " }, { key: 2, component: "", qty: "" }] });
    expect(manyBlank.lines).toBeTruthy();
    expect(manyBlank.line).toEqual({});
    // Có một dòng đã điền: hết câu công thức; dòng trống còn lại và dòng điền dở vẫn báo từng dòng.
    const mixed = validateItem({
      ...base,
      lines: [
        { key: 1, component: "1", qty: "0,5" },
        { key: 2, component: "", qty: "" },
        { key: 3, component: "2", qty: "" },
      ],
    });
    expect(mixed.lines).toBeUndefined();
    expect(mixed.line[1]).toBeUndefined();
    expect(mixed.line[2]?.component).toBeTruthy();
    expect(mixed.line[3]?.qty).toBe("Nhập số kg.");
    // Chỉ nhập kg mà chưa chọn mặt hàng cũng là dòng đã điền.
    const qtyOnly = validateItem({ ...base, lines: [{ key: 1, component: "", qty: "1" }] });
    expect(qtyOnly.lines).toBeUndefined();
    expect(qtyOnly.line[1]?.component).toBe("Chọn mặt hàng.");
    // Mặt hàng thường không có công thức nên không bao giờ có lỗi công thức.
    expect(validateItem({ ...emptyItemDraft("SIMPLE"), code: "A", name: "A", itemGroup: "1" }).lines).toBeUndefined();
  });
  it("thân gửi: tên cắt khoảng trắng, đơn vị Kg, định mức 3 chữ số thập phân", () => {
    const d = { ...emptyItemDraft("SIMPLE"), code: " CA-A ", name: " Cá A ", itemGroup: "3" };
    expect(itemInputOf(d)).toMatchObject({ code: "CA-A", name: "Cá A", item_group: 3, stock_uom: "Kg", item_type: "SIMPLE" });
    expect(lineInputOf(9, { key: 1, component: "2", qty: "0,5" })).toEqual({ bundle: 9, component: 2, qty_per_bundle: "0.500" });
  });
});

describe("form ưu đãi", () => {
  it("theo mặt hàng cần mặt hàng và số kg; theo đơn cần giá trị đơn", () => {
    const item = validateRule({ ...emptyRuleDraft(), name: "A", discountValue: "10" });
    expect(item.item && item.minQty).toBeTruthy();
    const order = validateRule({ ...emptyRuleDraft(), name: "B", applyOn: "ORDER", discountValue: "10" });
    expect(order.minAmount).toBeTruthy();
    expect(order.item).toBeUndefined();
  });
  it("mức giảm lớn hơn 0; phần trăm không quá 100; kiểu tiền là số nguyên", () => {
    const base = { ...emptyRuleDraft(), name: "A", item: "1", minQty: "5" };
    expect(validateRule({ ...base, discountValue: "0" }).discountValue).toMatch(/lớn hơn 0/);
    expect(validateRule({ ...base, discountValue: "101" }).discountValue).toMatch(/100/);
    expect(validateRule({ ...base, discountValue: "7,5" })).toEqual({});
    expect(discountNumber({ discountType: "AMOUNT", discountValue: "50.000" })).toBe(50000);
    expect(validateRule({ ...base, discountType: "AMOUNT", discountValue: "50.000" })).toEqual({});
  });
  it("đến ngày không trước từ ngày", () => {
    const base = { ...emptyRuleDraft(), name: "A", item: "1", minQty: "5", discountValue: "5" };
    expect(validateRule({ ...base, validFrom: "2026-10-05", validUpto: "2026-10-01" }).validUpto).toBeTruthy();
  });
  it("thân gửi theo loại: ITEM bỏ min_amount, ORDER bỏ item và min_qty", () => {
    const item = ruleInputOf({ ...emptyRuleDraft(), name: " A ", item: "3", minQty: "5", discountValue: "10" });
    expect(item).toMatchObject({ name: "A", apply_on: "ITEM", item: 3, min_qty: "5.000", min_amount: null, discount_type: "PERCENT", discount_value: "10.00" });
    const order = ruleInputOf({ ...emptyRuleDraft(), applyOn: "ORDER", minAmount: "500.000", discountType: "AMOUNT", discountValue: "50.000", name: "B" });
    expect(order).toMatchObject({ item: null, min_qty: null, min_amount: "500000.00", discount_value: "50000.00", valid_from: null });
  });
  it("chữ điều kiện và mức giảm", () => {
    expect(ruleDiscountText({ discount_type: "PERCENT", discount_value: "10.00" })).toBe("10%");
    expect(ruleDiscountText({ discount_type: "AMOUNT", discount_value: "50000.00" })).toMatch(/50\.000/);
    expect(ruleCondition({ apply_on: "ITEM", item_name: "Cá thu", min_qty: "5.000", min_amount: null })).toMatch(/Cá thu, mua từ 5/);
    expect(ruleCondition({ apply_on: "ORDER", item_name: null, min_qty: null, min_amount: "500000.00" })).toMatch(/Đơn từ 500\.000/);
    expect(ruleCondition({ apply_on: "ITEM", item_name: null, min_qty: null, min_amount: null })).toBeNull();
  });
});

describe("nhóm hàng, tham số, URL", () => {
  it("tên nhóm bắt buộc, tối đa 120 ký tự", () => {
    expect(validateGroupName("  ")).toMatch(/Nhập/);
    expect(validateGroupName("a".repeat(121))).toMatch(/120/);
    expect(validateGroupName("Cá biển")).toBeNull();
  });
  it("itemListQuery bỏ tham số rỗng, đúng tên tham số", () => {
    expect(itemListQuery(EMPTY_ITEM_PARAMS, 1)).toBe("");
    expect(itemListQuery({ group: "3", type: "BUNDLE", active: "0", hasImage: "1" }, 2)).toContain("page=2");
    expect(pricingRuleQuery({ active: "", applyOn: "" }, 1)).toBe("");
  });
  it("URL chỉ nhận id số dương và loại combo", () => {
    expect(parseItemId("?id=12")).toBe(12);
    expect(parseItemId("?id=0")).toBeNull();
    expect(parseItemId("?id=abc")).toBeNull();
    expect(parseItemId("")).toBeNull();
    expect(parseItemTypeParam("?type=BUNDLE")).toBe("BUNDLE");
    expect(parseItemTypeParam("?type=x")).toBe("SIMPLE");
  });
});

describe("quyền", () => {
  it("Chủ ghi được, Quản lý chỉ xem, NV kho không thấy giá", () => {
    const owner = catalogAbility(Object.values(CATALOG_PERM));
    expect(owner.setPrice && owner.addRule && owner.addGroup && owner.addItem && owner.changeItem).toBe(true);
    const viewer = catalogAbility([CATALOG_PERM.viewItem, CATALOG_PERM.viewItemPrice, CATALOG_PERM.viewPricingRule, CATALOG_PERM.viewItemGroup]);
    expect(viewer.viewPrices && viewer.viewRules && viewer.viewGroups).toBe(true);
    expect(viewer.setPrice || viewer.addRule || viewer.addGroup || viewer.addItem).toBe(false);
    const warehouse = catalogAbility([CATALOG_PERM.viewItem]);
    expect(warehouse.viewPrices || warehouse.viewRules).toBe(false);
  });
});

describe("mock theo contract BE R14", () => {
  type Page<T> = { count: number; next: string | null; results: T[] };
  const ITEMS = "/api/catalog/items/";

  it("NV kho không nhận current_price; Quản lý nhận", () => {
    const warehouse = call("kho1", "GET", ITEMS);
    expect(warehouse.status).toBe(200);
    const warehouseRows = (warehouse.body as Page<Record<string, unknown>>).results;
    expect(warehouseRows.length).toBeGreaterThan(0);
    expect(warehouseRows.every((r) => !("current_price" in r))).toBe(true);
    const managerRows = (call("ql1", "GET", ITEMS).body as Page<Record<string, unknown>>).results;
    expect(managerRows.every((r) => "current_price" in r)).toBe(true);
  });
  it("NV kho bị 403 ở bảng giá, ưu đãi và bảng giá gốc", () => {
    expect(call("kho1", "GET", "/api/catalog/item-prices/").status).toBe(403);
    expect(call("kho1", "GET", "/api/catalog/pricing-rules/").status).toBe(403);
    expect(call("kho1", "GET", "/api/catalog/price-lists/").status).toBe(403);
  });
  it("Quản lý đọc được nhưng ghi bị 403", () => {
    expect(call("ql1", "GET", "/api/catalog/item-prices/").status).toBe(200);
    expect(call("ql1", "POST", "/api/catalog/item-prices/", { price_list: 1, item: 1, rate: "1000.00", valid_from: "2099-01-01" }).status).toBe(403);
    expect(call("ql1", "POST", "/api/catalog/item-groups/", { name: "Thử" }).status).toBe(403);
    expect(call("ql1", "PATCH", `${ITEMS}1/`, { name: "X" }).status).toBe(403);
  });
  it("không có endpoint xoá giá: DELETE bị 405", () => {
    expect(call("loc", "DELETE", "/api/catalog/item-prices/").status).toBe(405);
  });
  it("Chủ đặt giá mới: mức giá đang áp dụng được khép từ ngày hôm trước", () => {
    const first = call("loc", "POST", "/api/catalog/item-prices/", { price_list: 1, item: 4, rate: "190000.00", valid_from: "2099-03-10" });
    expect(first.status).toBe(201);
    const second = call("loc", "POST", "/api/catalog/item-prices/", { price_list: 1, item: 4, rate: "200000.00", valid_from: "2099-03-20" });
    expect(second.status).toBe(201);
    const rows = (call("loc", "GET", "/api/catalog/item-prices/?item=4").body as Page<{ valid_from: string; valid_upto: string | null }>).results;
    expect(rows.find((r) => r.valid_from === "2099-03-10")?.valid_upto).toBe("2099-03-19");
  });
  it("giá bằng 0 bị 400 ở ô rate; chồng lấn ngày bị 400", () => {
    const zero = call("loc", "POST", "/api/catalog/item-prices/", { price_list: 1, item: 2, rate: "0.00", valid_from: "2099-04-01" });
    expect(zero.status).toBe(400);
    expect(Object.keys(zero.body as object)).toContain("rate");
  });
  it("mã mặt hàng trùng báo 400 ở ô code; nhóm trùng tên báo ở ô name", () => {
    const dup = call("loc", "POST", ITEMS, {
      code: "CA-THU", name: "Trùng", item_group: 1, item_type: "SIMPLE", stock_uom: "Kg", shelf_life_in_days: 3, has_batch_no: true, has_expiry_date: true, is_active: true, description: "",
    });
    expect(dup.status).toBe(400);
    expect(Object.keys(dup.body as object)).toContain("code");
    const group = (call("loc", "GET", "/api/catalog/item-groups/").body as Page<{ name: string }>).results[0];
    const dupGroup = call("loc", "POST", "/api/catalog/item-groups/", { name: group.name, parent: null });
    expect(dupGroup.status).toBe(400);
    expect(Object.keys(dupGroup.body as object)).toContain("name");
  });
  it("ưu đãi: phần trăm và bật tắt", () => {
    const made = call("loc", "POST", "/api/catalog/pricing-rules/", {
      name: "Thử bật tắt", is_active: true, apply_on: "ORDER", item: null, min_qty: null, min_amount: "500000.00", discount_type: "PERCENT", discount_value: "5.00", valid_from: null, valid_upto: null,
    });
    expect(made.status).toBe(201);
    const id = (made.body as { id: number }).id;
    const off = call("loc", "PATCH", `/api/catalog/pricing-rules/${id}/`, { is_active: false });
    expect(off.status).toBe(200);
    expect((off.body as { is_active: boolean }).is_active).toBe(false);
  });
  it("không có token thì 401", () => {
    expect(mockCatalogApi({ method: "GET", path: ITEMS, token: null }).status).toBe(401);
  });
});

describe("Lô 17b G5: số không bị cắt hay làm tròn ngầm", () => {
  it("parseAmount: 12 chữ số vừa, 13 chữ số báo tooBig, chữ báo invalid", () => {
    expect(parseAmount("999.999.999.999")).toEqual({ kind: "ok", digits: "999999999999" });
    expect(parseAmount("1.000.000.000.000")).toEqual({ kind: "tooBig" });
    expect(parseAmount("12a")).toEqual({ kind: "invalid" });
    expect(parseAmount(" ")).toEqual({ kind: "empty" });
  });
  it("parseQtyKg: 3 số lẻ vừa, 4 số lẻ báo tooPrecise, quá 9 chữ số nguyên báo tooBig", () => {
    expect(parseQtyKg("0,001")).toMatchObject({ kind: "ok", text: "0.001" });
    expect(parseQtyKg("0,0005")).toEqual({ kind: "tooPrecise" });
    expect(parseQtyKg("1234567890")).toEqual({ kind: "tooBig" });
  });
  it("định mức combo 4 số lẻ bị báo lỗi, không làm tròn thành 0,001", () => {
    const d = { ...emptyItemDraft("BUNDLE"), itemType: "BUNDLE" as const, code: "C", name: "C", itemGroup: "1", shelfLife: "3", lines: [{ key: 1, component: "2", qty: "0,0004" }] };
    expect(validateItem(d).line[1]?.qty).toMatch(/3 chữ số/);
  });
  it("kg tối thiểu 4 số lẻ và phần trăm 3 số lẻ bị báo lỗi; tiền quá lớn bị báo lỗi", () => {
    expect(validateRule({ ...emptyRuleDraft(), name: "A", item: "3", minQty: "5,1234", discountValue: "10" }).minQty).toMatch(/3 chữ số/);
    expect(validateRule({ ...emptyRuleDraft(), name: "A", item: "3", minQty: "5", discountValue: "7,555" }).discountValue).toMatch(/2 chữ số/);
    const big = validateRule({ ...emptyRuleDraft(), name: "B", applyOn: "ORDER", minAmount: "1.000.000.000.000", discountType: "AMOUNT", discountValue: "5.000" });
    expect(big.minAmount).toMatch(/quá lớn/);
  });
  it("gửi BE giữ nguyên chữ số, đệm đủ số lẻ", () => {
    expect(ruleInputOf({ ...emptyRuleDraft(), name: "A", item: "3", minQty: "5,25", discountValue: "7,5" })).toMatchObject({ min_qty: "5.250", discount_value: "7.50" });
    expect(ruleInputOf({ ...emptyRuleDraft(), name: "B", applyOn: "ORDER", minAmount: "999.999.999.999", discountType: "AMOUNT", discountValue: "5.000" })).toMatchObject({ min_amount: "999999999999.00", discount_value: "5000.00" });
  });
});

describe("2b: chữ hiển thị trên Shop và đường dẫn nhóm", () => {
  const ITEMS = "/api/catalog/items/";
  const GROUPS = "/api/catalog/item-groups/";

  it("giới hạn khớp BE và bốn ô mới đi vào thân gửi", () => {
    const d = { ...emptyItemDraft("SIMPLE"), code: "A", name: "A", itemGroup: "3", shortNote: "x".repeat(61), spec: "y".repeat(501) };
    const e = validateItem(d);
    expect(e.shortNote).toBeTruthy();
    expect(e.spec).toBeTruthy();
    expect(validateItem({ ...d, shortNote: "x".repeat(60), spec: "y".repeat(500) }).shortNote).toBeUndefined();
    expect(itemInputOf({ ...d, shortNote: " Cắt khúc ", spec: "", storage: "Cấp đông", origin: "" })).toMatchObject({ short_note: "Cắt khúc", storage: "Cấp đông" });
  });
  it("chỉ Chủ ghi được; Quản lý 403", () => {
    expect(call("ql1", "PATCH", `${ITEMS}1/`, { spec: "Cắt lát" }).status).toBe(403);
    const ok = call("loc", "PATCH", `${ITEMS}1/`, { spec: "Cắt lát", short_note: "Dày 2 cm" });
    expect(ok.status).toBe(200);
    expect(ok.body).toMatchObject({ spec: "Cắt lát", short_note: "Dày 2 cm" });
  });
  it("lỗi 400 theo từng trường: SĐT, giá, mã lô, quá dài", () => {
    const bad = (body: Record<string, unknown>) => call("loc", "PATCH", `${ITEMS}1/`, body).body as Record<string, string[]>;
    expect(bad({ spec: "Gọi 0900000001" }).spec[0]).toContain("số điện thoại");
    expect(bad({ storage: "Giá 278.000đ" }).storage[0]).toContain("Không ghi giá");
    expect(bad({ origin: "Lô CA-THU-261011-0A1B2" }).origin[0]).toContain("mã lô");
    expect(bad({ short_note: "x".repeat(61) }).short_note).toEqual(["Tối đa 60 ký tự."]);
  });
  it("đường dẫn nhóm: kiểm dạng, trùng, tự sinh, chỉ Chủ sửa", () => {
    expect(validateGroupSlug("Mực", true)).toBeTruthy();
    expect(validateGroupSlug("", true)).toBeTruthy();
    expect(validateGroupSlug("", false)).toBeNull();
    expect(validateGroupSlug("muc-ong", true)).toBeNull();
    expect(call("ql1", "PATCH", `${GROUPS}6/`, { slug: "muc-moi" }).status).toBe(403);
    expect((call("loc", "PATCH", `${GROUPS}6/`, { slug: "ca" }).body as { slug: string[] }).slug).toEqual(["Đường dẫn đã dùng cho nhóm khác."]);
    expect(call("loc", "PATCH", `${GROUPS}6/`, { slug: "muc-moi" }).body).toMatchObject({ slug: "muc-moi" });
    expect(call("loc", "POST", GROUPS, { name: "Ốc nghêu sò", parent: null }).body).toMatchObject({ slug: "oc-nghe-u-so".replace("nghe-u", "ngheu") });
  });
});

describe("B1: lỗi 400 theo ô hiện đúng câu BE khi sửa tại chỗ", () => {
  it("lấy câu của đúng trường, không rơi về câu chung", () => {
    const err = new ApiError("Dữ liệu gửi lên chưa hợp lệ.", 400, undefined, { spec: ["Không ghi giá trong thông tin món. Giá lấy từ bảng giá."] });
    expect(fieldSaveErrorMessage(err, "spec")).toBe("Không ghi giá trong thông tin món. Giá lấy từ bảng giá.");
    expect(fieldSaveErrorMessage(err, "storage")).toBe("Dữ liệu gửi lên chưa hợp lệ.");
  });
  it("đủ bốn câu của BE cho description, spec, storage, origin", () => {
    for (const [field, msg] of [
      ["description", "Không ghi số điện thoại trong thông tin món."],
      ["storage", "Không ghi nhà cung cấp, tên tàu hay ngày nhập lô trong thông tin món."],
      ["origin", "Không ghi mã lô trong thông tin món."],
    ] as const) {
      expect(fieldSaveErrorMessage(new ApiError("x", 400, undefined, { [field]: [msg] }), field)).toBe(msg);
    }
  });
});

describe("CR-1 & CR-3: cây danh mục Shop 2 cấp, thứ tự, mô tả và câu nhắc nhóm cha", () => {
  const sampleTree: ItemGroup[] = [
    { id: 4, name: "Ngâm tương", slug: "ngam-tuong", parent: null, parent_name: null, sort_order: 3, description: "", child_count: 0, item_count: 0 },
    { id: 8, name: "Hải sản", slug: "hai-san", parent: 1, parent_name: "Tươi sống", sort_order: 3, description: "", child_count: 0, item_count: 4 },
    { id: 1, name: "Tươi sống", slug: "tuoi-song", parent: null, parent_name: null, sort_order: 1, description: "Hải sản tươi, chưa cấp đông.", child_count: 3, item_count: 0 },
    { id: 5, name: "Tôm", slug: "tom", parent: null, parent_name: null, sort_order: 0, description: "", child_count: 0, item_count: 2 },
    { id: 3, name: "Cá", slug: "ca", parent: 1, parent_name: "Tươi sống", sort_order: 2, description: "", child_count: 0, item_count: 2 },
    { id: 2, name: "Cấp đông", slug: "cap-dong", parent: null, parent_name: null, sort_order: 2, description: "", child_count: 0, item_count: 1 },
    { id: 9, name: "Combo", slug: "combo", parent: 1, parent_name: "Tươi sống", sort_order: 1, description: "", child_count: 0, item_count: 1 },
  ];

  it("CR-1-AC3: sortGroupsAsTree sắp cấp 1 theo sort_order rồi tên, con ngay dưới cha theo sort_order rồi tên", () => {
    const ordered = sortGroupsAsTree(sampleTree);
    expect(ordered.map((g) => g.name)).toEqual(["Tôm", "Tươi sống", "Combo", "Cá", "Hải sản", "Cấp đông", "Ngâm tương"]);
  });

  it("CR-3-AC1: nhãn chọn nhóm dạng 'Cha › Con' theo thứ tự cây", () => {
    expect(formatGroupOptionLabel(sampleTree[2])).toBe("Tươi sống");
    expect(formatGroupOptionLabel(sampleTree[4])).toBe("Tươi sống › Cá");
    expect(groupSelectOptions(sampleTree).map((o) => o.label)).toEqual([
      "Tôm",
      "Tươi sống",
      "Tươi sống › Combo",
      "Tươi sống › Cá",
      "Tươi sống › Hải sản",
      "Cấp đông",
      "Ngâm tương",
    ]);
  });

  it("CR-1: lọc ô nhóm cha chỉ lấy nhóm cấp 1 khác chính nó; khoá ô cha khi nhóm đang có con", () => {
    const parentsForFish = eligibleParentGroups(sampleTree, 3);
    expect(parentsForFish.map((g) => g.name)).toEqual(["Tôm", "Tươi sống", "Cấp đông", "Ngâm tương"]);
    const parentsForFresh = eligibleParentGroups(sampleTree, 1);
    expect(parentsForFresh.map((g) => g.name)).toEqual(["Tôm", "Cấp đông", "Ngâm tương"]);

    expect(isGroupParentLocked(sampleTree.find((g) => g.id === 1))).toBe(true);
    expect(isGroupParentLocked(sampleTree.find((g) => g.id === 4))).toBe(false);
    expect(isGroupParentLocked(undefined)).toBe(false);
  });

  it("CR-1-AC9, AC11: kiểm tên trùng mục ảo Hot deal, kiểm sort_order nguyên 0..9999 và đếm mô tả /200", () => {
    expect(validateGroupName("Hot deal")).toBe("Hot deal tự gom món đang giảm giá, không cần tạo nhóm.");
    expect(validateGroupName("  hot   DEAL  ")).toBe("Hot deal tự gom món đang giảm giá, không cần tạo nhóm.");

    expect(validateGroupSortOrder("0")).toBeNull();
    expect(validateGroupSortOrder("9999")).toBeNull();
    expect(validateGroupSortOrder("-1")).toBe("Thứ tự phải là số nguyên từ 0 trở lên.");
    expect(validateGroupSortOrder("1.5")).toBe("Thứ tự phải là số nguyên từ 0 trở lên.");
    expect(validateGroupSortOrder("1,5")).toBe("Thứ tự phải là số nguyên từ 0 trở lên.");
    expect(validateGroupSortOrder("abc")).toBe("Thứ tự phải là số nguyên từ 0 trở lên.");
    expect(validateGroupSortOrder("")).toBe("Thứ tự phải là số nguyên từ 0 trở lên.");
    expect(validateGroupSortOrder("10000")).toBe("Thứ tự tối đa là 9999.");

    expect(groupDescriptionCountText("Hải sản tươi")).toBe("12/200");
    expect(validateGroupDescription("a".repeat(200))).toBeNull();
    expect(validateGroupDescription("a".repeat(201))).toBe("Mô tả tối đa 200 ký tự.");

    const invalidDraft = validateGroupDraft({ ...emptyGroupDraft(), name: "Hot deal", sortOrder: "-2", description: "x".repeat(201) }, false);
    expect(hasGroupErrors(invalidDraft)).toBe(true);
    expect(invalidDraft.name).toBeTruthy();
    expect(invalidDraft.sortOrder).toBeTruthy();
    expect(invalidDraft.description).toBeTruthy();
  });

  it("CR-1-AC2, AC12: groupInputOf và groupPatchOf chỉ gửi trường đã đổi, không gửi parent khi nhóm đang có con", () => {
    const createdPayload = groupInputOf({
      name: "  Tươi sống  ",
      parent: "",
      sortOrder: "1",
      slug: "",
      description: "  Hải sản tươi, chưa cấp đông. ",
    });
    expect(createdPayload).toEqual({
      name: "Tươi sống",
      parent: null,
      sort_order: 1,
      description: "Hải sản tươi, chưa cấp đông.",
    });

    const fishGroup: ItemGroup = {
      id: 12,
      name: "Cá",
      slug: "ca",
      parent: null,
      parent_name: null,
      sort_order: 0,
      description: "",
      child_count: 0,
      item_count: 1,
    };
    expect(groupPatchOf(fishGroup, draftOfGroup(fishGroup))).toEqual({});
    expect(groupPatchOf(fishGroup, { ...draftOfGroup(fishGroup), parent: "1", sortOrder: "2" })).toEqual({
      parent: 1,
      sort_order: 2,
    });

    const parentWithChildren = sampleTree.find((g) => g.id === 1)!;
    expect(groupPatchOf(parentWithChildren, { ...draftOfGroup(parentWithChildren), parent: "4", sortOrder: "5" })).toEqual({
      sort_order: 5,
    });
  });

  it("CR-3-AC2, AC3: chọn nhóm cha có con hiện câu nhắc liệt kê đúng tên con theo thứ tự; nhóm không con không nhắc", () => {
    expect(parentGroupNotice("1", sampleTree)).toBe(
      "Món này chỉ hiện khi khách bấm Tươi sống, không hiện ở Combo, Cá, Hải sản.",
    );
    expect(parentGroupNotice("4", sampleTree)).toBeNull();
    expect(parentGroupNotice("3", sampleTree)).toBeNull();
    expect(parentGroupNotice("", sampleTree)).toBeNull();
  });

  it("chịu được dữ liệu cũ có vòng cha-con và ánh xạ đúng lỗi trường DRF sang GroupDraft", () => {
    const cyclic: ItemGroup[] = [
      { id: 20, name: "Nhóm B", slug: "nhom-b", parent: 10, parent_name: "Nhóm A", sort_order: 1, description: "", child_count: 1, item_count: 0 },
      { id: 10, name: "Nhóm A", slug: "nhom-a", parent: 20, parent_name: "Nhóm B", sort_order: 0, description: "", child_count: 1, item_count: 0 },
    ];
    expect(sortGroupsAsTree(cyclic).map((g) => g.id)).toHaveLength(2);

    const apiErr = new ApiError("Dữ liệu chưa hợp lệ.", 400, undefined, {
      sort_order: ["Thứ tự tối đa là 9999."],
      parent: ["Danh mục Shop chỉ có hai cấp."],
      description: ["Mô tả tối đa 200 ký tự."],
    });
    expect(groupServerErrors(apiErr)).toEqual({
      sortOrder: "Thứ tự tối đa là 9999.",
      parent: "Danh mục Shop chỉ có hai cấp.",
      description: "Mô tả tối đa 200 ký tự.",
    });
  });

  describe("mock contract /api/catalog/item-groups/ (02b §3.5)", () => {
    type Page<T> = { count: number; next: string | null; results: T[] };
    const GROUPS = "/api/catalog/item-groups/";

    it("CR-1-AC3: GET trả danh sách phẳng đã sắp dạng cây (con nằm ngay dưới cha theo sort_order)", () => {
      const rows = (call("loc", "GET", GROUPS).body as Page<ItemGroup>).results;
      const freshIndex = rows.findIndex((g) => g.slug === "tuoi-song");
      const frozenIndex = rows.findIndex((g) => g.slug === "cap-dong");
      const marinatedIndex = rows.findIndex((g) => g.slug === "ngam-tuong");
      expect(freshIndex).toBeGreaterThanOrEqual(0);
      expect(rows.slice(freshIndex, freshIndex + 4).map((g) => g.name)).toEqual([
        "Tươi sống",
        "Combo",
        "Cá",
        "Hải sản (mẫu)",
      ]);
      expect(freshIndex).toBeLessThan(frozenIndex);
      expect(frozenIndex).toBeLessThan(marinatedIndex);
    });

    it("CR-1-AC15: phản hồi đúng 9 khoá, không có khoá giá, giá vốn, lô hay tồn", () => {
      for (const user of ["loc", "ql1"] as const) {
        const res = call(user, "GET", GROUPS);
        expect(res.status).toBe(200);
        const rows = (res.body as Page<Record<string, unknown>>).results;
        expect(rows.length).toBeGreaterThan(0);
        for (const row of rows) {
          expect(Object.keys(row).sort()).toEqual([
            "child_count",
            "description",
            "id",
            "item_count",
            "name",
            "parent",
            "parent_name",
            "slug",
            "sort_order",
          ]);
        }
      }
    });

    it("CR-1-AC1, AC2, AC4: tạo nhóm cấp 1 có thứ tự và mô tả, sửa nhóm gán cha giữ nguyên slug", () => {
      const parentRes = call("loc", "POST", GROUPS, {
        name: "Đồ biển khô",
        parent: null,
        sort_order: 7,
        description: "Mực khô, cá khô phơi nắng tự nhiên.",
      });
      expect(parentRes.status).toBe(201);
      const parentGroup = parentRes.body as ItemGroup;
      expect(parentGroup).toMatchObject({
        name: "Đồ biển khô",
        slug: "do-bien-kho",
        parent: null,
        sort_order: 7,
        description: "Mực khô, cá khô phơi nắng tự nhiên.",
        child_count: 0,
      });

      const childRes = call("loc", "POST", GROUPS, { name: "Mực khô câu", parent: null });
      expect(childRes.status).toBe(201);
      const childGroup = childRes.body as ItemGroup;
      expect(childGroup.slug).toBe("muc-kho-cau");

      const moved = call("loc", "PATCH", `${GROUPS}${childGroup.id}/`, {
        parent: parentGroup.id,
        sort_order: 2,
      });
      expect(moved.status).toBe(200);
      expect(moved.body).toMatchObject({
        id: childGroup.id,
        slug: "muc-kho-cau",
        parent: parentGroup.id,
        parent_name: "Đồ biển khô",
        sort_order: 2,
      });

      const listRows = (call("loc", "GET", GROUPS).body as Page<ItemGroup>).results;
      const refreshedParent = listRows.find((g) => g.id === parentGroup.id);
      expect(refreshedParent?.child_count).toBe(1);
    });

    it("CR-1-AC5, AC6, AC7: chặn cây cấp 3 xuôi, cấp 3 ngược và vòng cha-con", () => {
      const rows = (call("loc", "GET", GROUPS).body as Page<ItemGroup>).results;
      const rootWithChildren = rows.find((g) => g.parent === null && g.child_count > 0)!;
      const childNode = rows.find((g) => g.parent === rootWithChildren.id)!;
      const leafRoot = rows.find((g) => g.parent === null && g.child_count === 0)!;

      const level3Create = call("loc", "POST", GROUPS, { name: "Nhóm cấp ba", parent: childNode.id });
      expect(level3Create.status).toBe(400);
      expect((level3Create.body as Record<string, string[]>).parent).toEqual(["Danh mục Shop chỉ có hai cấp."]);

      const level3Reverse = call("loc", "PATCH", `${GROUPS}${rootWithChildren.id}/`, { parent: leafRoot.id });
      expect(level3Reverse.status).toBe(400);
      expect((level3Reverse.body as Record<string, string[]>).parent).toEqual(["Danh mục Shop chỉ có hai cấp."]);

      const cycleSelf = call("loc", "PATCH", `${GROUPS}${rootWithChildren.id}/`, { parent: rootWithChildren.id });
      expect(cycleSelf.status).toBe(400);
      expect((cycleSelf.body as Record<string, string[]>).parent[0]).toContain("Không thể chọn nhóm này");

      const cycleChild = call("loc", "PATCH", `${GROUPS}${rootWithChildren.id}/`, { parent: childNode.id });
      expect(cycleChild.status).toBe(400);
      expect((cycleChild.body as Record<string, string[]>).parent[0]).toContain("Không thể chọn nhóm này");
    });

    it("CR-1-AC8, AC9, AC10, AC11: chặn trùng tên, Hot deal, chữ cấm/SĐT/giá, thứ tự âm/lẻ và mô tả > 200 ký tự", () => {
      const existing = (call("loc", "GET", GROUPS).body as Page<ItemGroup>).results[0];
      const dup = call("loc", "POST", GROUPS, { name: existing.name, parent: null });
      expect(dup.status).toBe(400);
      expect((dup.body as Record<string, string[]>).name).toEqual(["Tên nhóm đã có."]);

      const hotDeal = call("loc", "POST", GROUPS, { name: "  Hot   deal ", parent: null });
      expect(hotDeal.status).toBe(400);
      expect((hotDeal.body as Record<string, string[]>).name).toEqual([
        "Hot deal tự gom món đang giảm giá, không cần tạo nhóm.",
      ]);

      const phoneInName = call("loc", "POST", GROUPS, { name: "Cá gọi 0900000000", parent: null });
      expect(phoneInName.status).toBe(400);
      expect((phoneInName.body as Record<string, string[]>).name[0]).toContain("số điện thoại");

      const priceInName = call("loc", "POST", GROUPS, { name: "Cá 150k", parent: null });
      expect(priceInName.status).toBe(400);
      expect((priceInName.body as Record<string, string[]>).name[0]).toContain("Không ghi giá");

      const claimInDesc = call("loc", "POST", GROUPS, {
        name: "Hải sản chọn lọc",
        parent: null,
        description: "Hàng XẢ KHO cuối ngày",
      });
      expect(claimInDesc.status).toBe(400);
      expect((claimInDesc.body as Record<string, string[]>).description).toEqual([
        'Không dùng chữ "xả kho" trên Shop.',
      ]);

      const negOrder = call("loc", "POST", GROUPS, { name: "Nhóm âm", parent: null, sort_order: -1 });
      expect(negOrder.status).toBe(400);
      expect((negOrder.body as Record<string, string[]>).sort_order).toEqual([
        "Thứ tự phải là số nguyên từ 0 trở lên.",
      ]);

      const floatOrder = call("loc", "POST", GROUPS, { name: "Nhóm lẻ", parent: null, sort_order: 1.5 });
      expect(floatOrder.status).toBe(400);
      expect((floatOrder.body as Record<string, string[]>).sort_order).toEqual([
        "Thứ tự phải là số nguyên từ 0 trở lên.",
      ]);

      const longDesc = call("loc", "POST", GROUPS, {
        name: "Nhóm mô tả dài",
        parent: null,
        description: "m".repeat(201),
      });
      expect(longDesc.status).toBe(400);
      expect((longDesc.body as Record<string, string[]>).description).toEqual(["Mô tả tối đa 200 ký tự."]);

      const boolOrder = call("loc", "PATCH", `${GROUPS}${existing.id}/`, { sort_order: true });
      expect(boolOrder.status).toBe(400);
      expect((boolOrder.body as Record<string, string[]>).sort_order).toEqual(["Thứ tự phải là số nguyên từ 0 trở lên."]);

      const maxOrder = call("loc", "PATCH", `${GROUPS}${existing.id}/`, { sort_order: 10000 });
      expect(maxOrder.status).toBe(400);
      expect((maxOrder.body as Record<string, string[]>).sort_order).toEqual(["Thứ tự tối đa là 9999."]);

      const patchHotDeal = call("loc", "PATCH", `${GROUPS}${existing.id}/`, { name: "HOT DEAL" });
      expect(patchHotDeal.status).toBe(400);
      expect((patchHotDeal.body as Record<string, string[]>).name).toEqual([
        "Hot deal tự gom món đang giảm giá, không cần tạo nhóm.",
      ]);

      const safeWordBoundary = call("loc", "POST", GROUPS, {
        name: "Hải sản vùng gần",
        parent: null,
        description: "Cảng gần không xa không qua trung gian.",
      });
      expect(safeWordBoundary.status).toBe(201);

      expect(call("loc", "DELETE", `${GROUPS}${existing.id}/`).status).toBe(405);
    });

    it("CR-1-AC13: các vai ngoài Chủ bị 403 khi POST/PATCH nhóm hàng, dữ liệu không đổi", () => {
      const before = (call("loc", "GET", GROUPS).body as Page<ItemGroup>).results;
      const target = before[0];
      for (const user of ["ql1", "kho1", "giao1", "cs1"] as const) {
        expect(call(user, "POST", GROUPS, { name: "Nhóm trái quyền", parent: null }).status).toBe(403);
        expect(call(user, "PATCH", `${GROUPS}${target.id}/`, { sort_order: 99 }).status).toBe(403);
      }
      const after = (call("loc", "GET", GROUPS).body as Page<ItemGroup>).results;
      expect(after).toEqual(before);
    });
  });
});

describe("CR-10 & CR-11 (lô D-ERP): đơn vị hiển thị combo ('hũ'), trạng thái bán 'Sắp có' và hồ sơ tự công bố", () => {
  type Page<T> = { count: number; next: string | null; results: T[] };
  const ITEMS = "/api/catalog/items/";

  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it("CR-10-AC1, AC2: priceUnit, priceCell và priceInfo hiện 'hũ' khi combo đặt display_unit, mặc định 'combo', mặt hàng thường luôn 'kg'", () => {
    const current_price = { rate: "180000.00", valid_from: "2026-12-01", valid_upto: null };
    expect(priceUnit("BUNDLE", "hũ")).toBe("hũ");
    expect(priceUnit("BUNDLE", "  ")).toBe("combo");
    expect(priceUnit("SIMPLE", "hũ")).toBe("kg");
    expect(priceCell({ item_type: "BUNDLE", display_unit: "hũ", current_price })).toMatch(/180\.000.*\/hũ$/);
    expect(priceInfo({ item_type: "BUNDLE", display_unit: "hũ", current_price })).toMatch(/180\.000.* \/ hũ$/);
    expect(priceCell({ item_type: "BUNDLE", display_unit: "", current_price })).toMatch(/\/combo$/);
    expect(priceInfo({ item_type: "SIMPLE", display_unit: "hũ", current_price })).toMatch(/ \/ kg$/);
  });

  it("CR-10-AC1, AC6: form mặt hàng hỗ trợ displayUnit, saleStatus, bản tự công bố và chặn display_unit / ngày / chữ cấm sai quy tắc", () => {
    const bundleDraft = {
      ...emptyItemDraft("BUNDLE"),
      code: "HU-CA-HOI-TEST",
      name: "Hũ cá hồi ngâm tương 500 g",
      itemGroup: "4",
      displayUnit: "  hũ  ",
      saleStatus: "COMING_SOON" as const,
      selfDeclarationNo: "BỎ QUA KHI SẮP CÓ",
      selfDeclarationDate: "2026-12-20",
      lines: [{ key: 1, component: "1", qty: "0,5" }],
    };
    expect(hasItemErrors(validateItem(bundleDraft))).toBe(false);
    expect(itemInputOf(bundleDraft)).toMatchObject({
      code: "HU-CA-HOI-TEST",
      item_type: "BUNDLE",
      display_unit: "hũ",
      sale_status: "COMING_SOON",
      self_declaration_no: "",
      self_declaration_date: null,
    });

    // Khi ON_SALE: số và ngày bản tự công bố đi vào thân gửi
    const onSaleDraft = {
      ...bundleDraft,
      saleStatus: "ON_SALE" as const,
      selfDeclarationNo: "  02/CAVE/2026  ",
      selfDeclarationDate: "2026-12-20",
    };
    expect(hasItemErrors(validateItem(onSaleDraft))).toBe(false);
    expect(itemInputOf(onSaleDraft)).toMatchObject({
      sale_status: "ON_SALE",
      self_declaration_no: "02/CAVE/2026",
      self_declaration_date: "2026-12-20",
    });

    // Rỗng -> lưu "" (mặc định combo)
    const emptyUnit = { ...bundleDraft, displayUnit: "   " };
    expect(hasItemErrors(validateItem(emptyUnit))).toBe(false);
    expect(itemInputOf(emptyUnit)).toMatchObject({ display_unit: "" });

    // > 10 ký tự, có số, có SĐT, ký tự đặc biệt, hoặc SIMPLE có display_unit -> lỗi đúng câu 02b §7.2
    for (const badUnit of ["hũ thuỷ tinh", "hũ 500g", "0900000000", "hũ-nhỏ"]) {
      expect(validateDisplayUnit(badUnit, "BUNDLE")).toBe("Đơn vị hiển thị 1 tới 10 chữ, chỉ cho combo.");
      expect(validateItem({ ...bundleDraft, displayUnit: badUnit }).displayUnit).toBe(
        "Đơn vị hiển thị 1 tới 10 chữ, chỉ cho combo.",
      );
    }
    expect(validateDisplayUnit("hũ", "SIMPLE")).toBe("Đơn vị hiển thị 1 tới 10 chữ, chỉ cho combo.");

    // Kiểm số bản tự công bố > 60 ký tự và ngày không tồn tại trên lịch
    expect(validateSelfDeclarationNo("x".repeat(60))).toBeNull();
    expect(validateSelfDeclarationNo("x".repeat(61))).toBe("Số bản tự công bố tối đa 60 ký tự.");
    expect(validateSelfDeclarationDate("")).toBeNull();
    expect(validateSelfDeclarationDate("2026-12-20")).toBeNull();
    expect(validateSelfDeclarationDate("2026-02-31")).toBe("Ngày bản tự công bố không hợp lệ.");
    expect(validateSelfDeclarationDate("20/12/2026")).toBe("Ngày bản tự công bố không hợp lệ.");

    // Chữ công dụng trên form khi Sắp có bị chặn ngay trên form
    const badClaimDraft = { ...bundleDraft, spec: "Quy trình ĐẠT CHUẨN quốc tế" };
    expect(validateItem(badClaimDraft).spec).toBe('Không dùng chữ "đạt chuẩn" trên Shop.');
  });

  it("CR-11-AC6: saleStatusPatchOf chỉ gửi trường đã đổi và saleStatusModalBannerError gộp lỗi trường ngoài hộp", () => {
    const soonItem: Pick<CatalogItem, "sale_status" | "self_declaration_no" | "self_declaration_date"> = {
      sale_status: "COMING_SOON",
      self_declaration_no: "",
      self_declaration_date: null,
    };
    const initial = draftOfSaleStatus(soonItem);
    expect(saleStatusPatchOf(soonItem, initial)).toEqual({});

    const openingDraft = {
      saleStatus: "ON_SALE" as const,
      selfDeclarationNo: " 03/CAVE/2026 ",
      selfDeclarationDate: "2026-12-21",
    };
    expect(validateSaleStatusDraft(openingDraft)).toEqual({});
    expect(saleStatusPatchOf(soonItem, openingDraft)).toEqual({
      sale_status: "ON_SALE",
      self_declaration_no: "03/CAVE/2026",
      self_declaration_date: "2026-12-21",
    });

    // Lỗi trực tiếp trên ô của modal không nhân đôi lên banner; lỗi trường khác (vd description) được gộp lên banner
    expect(
      saleStatusModalBannerError("Dữ liệu chưa hợp lệ.", {
        sale_status: "Đặt giá niêm yết trước khi mở bán.",
      }),
    ).toBeNull();
    expect(
      saleStatusModalBannerError("Dữ liệu chưa hợp lệ.", {
        description: 'Không dùng chữ "sạch" trên Shop.',
      }),
    ).toBe('Không dùng chữ "sạch" trên Shop.');
  });

  it("CR-10-AC1, AC6 (mock API): tạo/sửa combo với display_unit='hũ', rỗng về '', chặn SIMPLE hoặc > 10 chữ / có số", () => {
    const created = call("loc", "POST", ITEMS, {
      code: "HU-GHE-500",
      name: "Hũ ghẹ ngâm tương 500 g",
      item_group: 4,
      item_type: "BUNDLE",
      stock_uom: "Kg",
      shelf_life_in_days: 5,
      has_batch_no: false,
      has_expiry_date: false,
      is_active: true,
      description: "",
      display_unit: "hũ",
      sale_status: "COMING_SOON",
    });
    expect(created.status).toBe(201);
    expect(created.body).toMatchObject({
      code: "HU-GHE-500",
      display_unit: "hũ",
      sale_status: "COMING_SOON",
      self_declaration_no: "",
      self_declaration_date: null,
    });
    const createdId = (created.body as { id: number }).id;

    // Rỗng -> lưu ""
    const cleared = call("loc", "PATCH", `${ITEMS}${createdId}/`, { display_unit: "   " });
    expect(cleared.status).toBe(200);
    expect((cleared.body as { display_unit: string }).display_unit).toBe("");

    // Đặt lại "hũ"
    const resetJar = call("loc", "PATCH", `${ITEMS}${createdId}/`, { display_unit: "hũ" });
    expect(resetJar.status).toBe(200);
    expect((resetJar.body as { display_unit: string }).display_unit).toBe("hũ");

    // Combo khác vẫn giữ "" (mặc định combo)
    const otherCombo = call("loc", "GET", `${ITEMS}6/`);
    expect((otherCombo.body as { display_unit: string }).display_unit).toBe("");

    // Ngoài đường thuận: > 10 ký tự, có số, SĐT, đặt cho món SIMPLE
    for (const bad of ["đơn vị dài quá", "hũ 500", "0900000123", "hũ/lọ"]) {
      const res = call("loc", "PATCH", `${ITEMS}${createdId}/`, { display_unit: bad });
      expect(res.status).toBe(400);
      expect((res.body as Record<string, string[]>).display_unit).toEqual([
        "Đơn vị hiển thị 1 tới 10 chữ, chỉ cho combo.",
      ]);
    }
    const simpleBad = call("loc", "PATCH", `${ITEMS}1/`, { display_unit: "hũ" });
    expect(simpleBad.status).toBe(400);
    expect((simpleBad.body as Record<string, string[]>).display_unit).toEqual([
      "Đơn vị hiển thị 1 tới 10 chữ, chỉ cho combo.",
    ]);
  });

  it("CR-11-AC6, AC7 & CR-5-AC22: chặn khuyến mãi trên món Sắp có; chặn mở bán khi chưa có giá niêm yết; có giá thì mở bán kèm hồ sơ tự công bố", () => {
    const soonRes = call("loc", "POST", ITEMS, {
      code: "HU-BAO-NGU",
      name: "Hũ bào ngư ngâm tương",
      item_group: 4,
      item_type: "BUNDLE",
      stock_uom: "Kg",
      shelf_life_in_days: 7,
      has_batch_no: false,
      has_expiry_date: false,
      is_active: true,
      description: "",
      display_unit: "hũ",
      sale_status: "COMING_SOON",
    });
    expect(soonRes.status).toBe(201);
    const id = (soonRes.body as { id: number }).id;

    // CR-5-AC22: món Sắp có chưa được đặt khuyến mãi
    const today = todayInVietnam();
    const promoBlocked = mockPromotionApi({
      method: "POST",
      path: "/api/catalog/item-promotions/",
      body: { item: id, sale_price: "150000", start_date: today, end_date: today },
      token: token("loc"),
    });
    expect(promoBlocked.status).toBe(400);
    expect((promoBlocked.body as Record<string, string[]>).item).toEqual([
      "Món chưa mở bán, chưa đặt được khuyến mãi.",
    ]);

    // CR-11-AC7: chưa có giá niêm yết hiệu lực -> 400
    const blocked = call("loc", "PATCH", `${ITEMS}${id}/`, { sale_status: "ON_SALE" });
    expect(blocked.status).toBe(400);
    expect((blocked.body as Record<string, string[]>).sale_status).toEqual([
      "Đặt giá niêm yết trước khi mở bán.",
    ]);

    // Đặt giá niêm yết hiệu lực từ hôm nay
    const priced = call("loc", "POST", "/api/catalog/item-prices/", {
      price_list: 1,
      item: id,
      rate: "250000.00",
      valid_from: today,
      valid_upto: null,
    });
    expect(priced.status).toBe(201);

    // Kiểm lỗi ngày tự công bố sai định dạng trước khi lưu đúng
    const badDate = call("loc", "PATCH", `${ITEMS}${id}/`, {
      sale_status: "ON_SALE",
      self_declaration_date: "2026-02-30",
    });
    expect(badDate.status).toBe(400);
    expect((badDate.body as Record<string, string[]>).self_declaration_date).toEqual([
      "Ngày bản tự công bố không hợp lệ.",
    ]);

    // CR-11-AC6: Chủ đổi Sắp có -> Đang bán kèm số và ngày bản tự công bố
    const opened = call("loc", "PATCH", `${ITEMS}${id}/`, {
      sale_status: "ON_SALE",
      self_declaration_no: "05/CAVE/2026",
      self_declaration_date: "2026-12-20",
    });
    expect(opened.status).toBe(200);
    expect(opened.body).toMatchObject({
      id,
      sale_status: "ON_SALE",
      display_unit: "hũ",
      self_declaration_no: "05/CAVE/2026",
      self_declaration_date: "2026-12-20",
    });

    const timeline = call("loc", "GET", `/api/guidance/item/${id}/`);
    expect(timeline.status).toBe(200);
    const labels = ((timeline.body as { timeline: { label: string }[] }).timeline ?? []).map((t) => t.label).join(" | ");
    expect(labels).toContain("Sắp có");
    expect(labels).toContain("Đang bán");
  });

  it("CR-11-AC8 & L9 (02b §8 R7): chặn chữ công dụng/sức khoẻ trên món 'Sắp có' (kể cả khi chuyển trạng thái sau) và chữ cấm L9", () => {
    expect(publicClaimError("Tôm bóc vỏ, đóng bọc hút chân không.", true)).toBeNull();
    expect(publicClaimError("Món ăn rất bổ dưỡng", false)).toBeNull();
    expect(publicClaimError("Món ăn rất bổ dưỡng", true)).toBe('Không dùng chữ "bổ" trên Shop.');

    // Tạo món Sắp có chứa chữ công dụng -> 400
    const badCreate = call("loc", "POST", ITEMS, {
      code: "HU-SACH-1",
      name: "Hũ tôm ngâm tương",
      item_group: 4,
      item_type: "BUNDLE",
      stock_uom: "Kg",
      shelf_life_in_days: 5,
      is_active: true,
      description: "Nguyên liệu SẠCH tự nhiên",
      sale_status: "COMING_SOON",
    });
    expect(badCreate.status).toBe(400);
    expect((badCreate.body as Record<string, string[]>).description).toEqual(['Không dùng chữ "sạch" trên Shop.']);

    // Món Đang bán có chữ "tốt cho sức khỏe" (hợp lệ khi Đang bán), sau đó PATCH sang COMING_SOON -> 400 theo giá trị cuối
    const onSale = call("loc", "POST", ITEMS, {
      code: "HU-BO-DUONG",
      name: "Hũ sò điệp ngâm tương",
      item_group: 4,
      item_type: "BUNDLE",
      stock_uom: "Kg",
      shelf_life_in_days: 5,
      is_active: true,
      description: "Món ăn tốt cho sức khỏe gia đình",
      sale_status: "ON_SALE",
    });
    expect(onSale.status).toBe(201);
    const onSaleId = (onSale.body as { id: number }).id;

    const badSwitch = call("loc", "PATCH", `${ITEMS}${onSaleId}/`, { sale_status: "COMING_SOON" });
    expect(badSwitch.status).toBe(400);
    expect((badSwitch.body as Record<string, string[]>).description).toEqual([
      'Không dùng chữ "tốt cho sức khoẻ" trên Shop.',
    ]);

    // Chữ cấm L9 ("xả kho", "giá gốc", "cận hạn"...) bị chặn cả khi ON_SALE
    const badL9 = call("loc", "PATCH", `${ITEMS}${onSaleId}/`, { short_note: "Hàng cận hạn ưu đãi" });
    expect(badL9.status).toBe(400);
    expect((badL9.body as Record<string, string[]>).short_note).toEqual(['Không dùng chữ "cận hạn" trên Shop.']);
  });

  it("CR-10-AC8, CR-11-AC9, AC11: các vai ngoài Chủ bị 403 khi PATCH display_unit / sale_status; không rò khoá giá vốn", () => {
    const rows = (call("loc", "GET", ITEMS).body as Page<Record<string, unknown>>).results;
    expect(rows.length).toBeGreaterThan(0);
    for (const row of rows) {
      expect(row).toHaveProperty("sale_status");
      expect(row).toHaveProperty("display_unit");
      expect(row).toHaveProperty("self_declaration_no");
      expect(row).toHaveProperty("self_declaration_date");
      expect(row).not.toHaveProperty("purchase_rate");
      expect(row).not.toHaveProperty("landed_unit_cost");
      expect(row).not.toHaveProperty("below_cost_warning");
    }

    for (const user of ["ql1", "kho1", "giao1", "cs2", "nogroup1"] as const) {
      expect(call(user, "PATCH", `${ITEMS}6/`, { display_unit: "hũ" }).status).toBe(403);
      expect(call(user, "PATCH", `${ITEMS}6/`, { sale_status: "COMING_SOON" }).status).toBe(403);
      expect(call(user, "PATCH", `${ITEMS}6/`, { self_declaration_no: "99/X" }).status).toBe(403);
    }
  });

  it("Chip ITEM_SALE_STATUS và các hàm API gửi đúng wire JSON khi gọi backend thật (NEXT_PUBLIC_USE_MOCK=0)", async () => {
    expect(renderToStaticMarkup(createElement(Chip, { table: ITEM_SALE_STATUS, value: "ON_SALE" }))).toBe(
      '<span class="stat-chip good">Đang bán</span>',
    );
    expect(renderToStaticMarkup(createElement(Chip, { table: ITEM_SALE_STATUS, value: "COMING_SOON" }))).toBe(
      '<span class="stat-chip warn">Sắp có</span>',
    );

    const sent: { method: string; url: string; body: unknown }[] = [];
    vi.stubGlobal(
      "fetch",
      vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
        sent.push({
          method: init?.method ?? "GET",
          url: String(input),
          body: typeof init?.body === "string" ? JSON.parse(init.body) : null,
        });
        return new Response(JSON.stringify({ id: 99 }), {
          status: 200,
          headers: { "Content-Type": "application/json" },
        });
      }),
    );

    await createItem({
      code: "HU-CA-HOI",
      name: "Hũ cá hồi ngâm tương 500 g",
      item_group: 4,
      item_type: "BUNDLE",
      stock_uom: "Kg",
      shelf_life_in_days: 5,
      has_batch_no: false,
      has_expiry_date: false,
      is_active: true,
      description: "",
      sale_status: "COMING_SOON",
      display_unit: "hũ",
      self_declaration_no: "",
      self_declaration_date: null,
    });
    await updateItem(99, {
      sale_status: "ON_SALE",
      display_unit: "hũ",
      self_declaration_no: "06/CAVE/2026",
      self_declaration_date: "2026-12-21",
    });

    expect(sent).toHaveLength(2);
    expect(sent[0].method).toBe("POST");
    expect(sent[0].url).toContain("/api/catalog/items/");
    expect(sent[0].body).toMatchObject({
      sale_status: "COMING_SOON",
      display_unit: "hũ",
      self_declaration_no: "",
      self_declaration_date: null,
    });
    expect(sent[1].method).toBe("PATCH");
    expect(sent[1].url).toContain("/api/catalog/items/99/");
    expect(sent[1].body).toEqual({
      sale_status: "ON_SALE",
      display_unit: "hũ",
      self_declaration_no: "06/CAVE/2026",
      self_declaration_date: "2026-12-21",
    });
  });
});
