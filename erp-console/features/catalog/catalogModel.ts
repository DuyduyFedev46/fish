// Hàm thuần của màn Danh mục & giá (Lô 13): kiểm form, đổi nháp → thân gửi, câu chữ hiển thị. Không gọi mạng,
// không đụng DOM nên chạy được dưới vitest. Tiền là chuỗi thập phân; ngày hiệu lực là NGÀY THUẦN (YYYY-MM-DD, giờ VN).

import { ApiError } from "@/shared/lib/http";
import type { EnumTable } from "@/shared/lib/enums";
import { dateOnly, kg, vnd } from "@/shared/lib/format";
import { errorText } from "@/shared/lib/messages";
import { fieldErrorsOf } from "@/shared/ui/form/useSubmit";
import { CATALOG_MSG as M } from "./messages";
import type {
  BundleLineInput,
  CatalogItem,
  ItemGroup,
  ItemGroupInput,
  ItemGroupPatch,
  ItemInput,
  ItemPatch,
  ItemSaleStatus,
  ItemType,
  PricingRule,
  PricingRuleInput,
  RuleApplyOn,
  RuleDiscountType,
} from "./types";

// ---------------------------------------------------------------- số và ngày

/** Ô tiền cho giá trị "1.500.000" → "1500000"; không phải chữ số nguyên → null. */
export function moneyDigits(raw: string): string | null {
  const digits = raw.replace(/\./g, "").replace(/\s/g, "");
  return /^\d+$/.test(digits) ? digits.replace(/^0+(?=\d)/, "") : null;
}

/** Ô số thập phân "2,5" hoặc "2.5" → số; trống hoặc không phải số → null. */
export function parseDecimal(raw: string): number | null {
  const text = raw.trim().replace(",", ".");
  if (!/^\d+(\.\d+)?$/.test(text)) return null;
  const n = Number(text);
  return Number.isFinite(n) ? n : null;
}

// ---- Lô 17b G5: đọc số không qua `Number` (không cắt, không làm tròn ngầm) ----
/** Tiền: tối đa 12 chữ số nguyên (cột BE max_digits 14, 2 số lẻ). */
export const AMOUNT_MAX_DIGITS = 12;
/** Số kg: tối đa 9 chữ số nguyên và 3 số lẻ (cột BE max_digits 12, 3 số lẻ). */
export const QTY_MAX_INT_DIGITS = 9;
export const QTY_MAX_DECIMALS = 3;
const PERCENT_MAX_DECIMALS = 2;

export type AmountParse = { kind: "ok"; digits: string } | { kind: "empty" } | { kind: "invalid" } | { kind: "tooBig" };

/** Ô tiền (số nguyên đồng, có thể có dấu chấm nhóm nghìn): chỉ đọc chuỗi chữ số, quá 12 chữ số thì báo `tooBig` thay vì để `Number` làm tròn. */
export function parseAmount(raw: string): AmountParse {
  if (!raw.trim()) return { kind: "empty" };
  const digits = moneyDigits(raw);
  if (digits === null) return { kind: "invalid" };
  return digits.length > AMOUNT_MAX_DIGITS ? { kind: "tooBig" } : { kind: "ok", digits };
}

export type DecimalParse =
  | { kind: "ok"; text: string; value: number }
  | { kind: "empty" }
  | { kind: "invalid" }
  | { kind: "tooPrecise" }
  | { kind: "tooBig" };

/** Số thập phân có giới hạn: quá số chữ số lẻ thì `tooPrecise` (không cắt ngầm), quá số chữ số nguyên thì `tooBig`. `text` dùng dấu chấm, bỏ số 0 thừa phía trước. */
export function parseBoundedDecimal(raw: string, maxInt: number, maxDecimals: number): DecimalParse {
  const text = raw.trim().replace(",", ".");
  if (!text) return { kind: "empty" };
  if (!/^\d+(\.\d+)?$/.test(text)) return { kind: "invalid" };
  const [int, frac = ""] = text.split(".");
  if (frac.length > maxDecimals) return { kind: "tooPrecise" };
  const intClean = int.replace(/^0+(?=\d)/, "");
  if (intClean.length > maxInt) return { kind: "tooBig" };
  const clean = frac ? `${intClean}.${frac}` : intClean;
  return { kind: "ok", text: clean, value: Number(clean) };
}

/** Số kg (định mức, kg tối thiểu). */
export const parseQtyKg = (raw: string): DecimalParse => parseBoundedDecimal(raw, QTY_MAX_INT_DIGITS, QTY_MAX_DECIMALS);

/** "2026-10-02" + 1 ngày → "2026-10-03". Tính theo lịch thuần (UTC), không phụ thuộc múi giờ máy. */
export function addDays(isoDate: string, days: number): string {
  const [y, m, d] = isoDate.split("-").map(Number);
  const t = new Date(Date.UTC(y, m - 1, d + days));
  const two = (n: number) => String(n).padStart(2, "0");
  return `${t.getUTCFullYear()}-${two(t.getUTCMonth() + 1)}-${two(t.getUTCDate())}`;
}

/** Đơn vị tiền cho ô nhập (lấy từ vnd() để chữ "đ" chỉ viết ở shared/lib/format.ts). */
export const CURRENCY_UNIT = vnd(0).replace(/^[\d.,\s]+/, "");

/** Ngày mai theo giờ Việt Nam, nhận `today` (từ todayInVietnam()) để kiểm thử không phụ thuộc đồng hồ. */
export function tomorrowOf(today: string): string {
  return addDays(today, 1);
}

// ---------------------------------------------------------------- đặt giá mới

export type PriceDraft = { itemId: string; priceListId: string; rate: string; validFrom: string; validUpto: string };
export type PriceErrors = Partial<Record<keyof PriceDraft, string>>;

/** Kiểm sớm trên form. "Từ ngày" trước hôm nay bị chặn ở đây, vì BE chỉ từ chối lùi ngày khi đã có đơn trong khoảng đó. */
export function validatePrice(draft: PriceDraft, today: string): PriceErrors {
  const e: PriceErrors = {};
  if (!draft.itemId) e.itemId = M.itemRequired;
  if (!draft.priceListId) e.priceListId = M.priceListRequired;
  const digits = moneyDigits(draft.rate);
  if (!draft.rate.trim()) e.rate = M.rateRequired;
  else if (digits === null || Number(digits) <= 0) e.rate = M.rateMustBePositive;
  else if (digits.length > 10) e.rate = M.rateTooLarge;
  if (!draft.validFrom) e.validFrom = M.validFromRequired;
  else if (draft.validFrom < today) e.validFrom = M.validFromPast(dateOnly(tomorrowOf(today)));
  if (draft.validUpto && draft.validFrom && draft.validUpto < draft.validFrom) e.validUpto = M.validUptoBeforeFrom;
  return e;
}

// ---------------------------------------------------------------- hiển thị giá & trạng thái bán

/** Bảng nhãn trạng thái bán của mặt hàng (CR-11, 02b §3.7, §6.2). */
export const ITEM_SALE_STATUS: EnumTable = {
  ON_SALE: { label: M.saleStatusOnSale, tone: "good" },
  COMING_SOON: { label: M.saleStatusComingSoon, tone: "warn" },
};

export const SALE_STATUS_OPTIONS: { value: ItemSaleStatus; label: string }[] = [
  { value: "ON_SALE", label: M.saleStatusOnSale },
  { value: "COMING_SOON", label: M.saleStatusComingSoon },
];

/** Đơn vị bán trên nhãn giá (BR-DM-43, 02b §7.2): SIMPLE luôn "kg"; BUNDLE dùng `display_unit` hoặc mặc định "combo". */
export function priceUnit(type: ItemType, displayUnit?: string): string {
  if (type !== "BUNDLE") return "kg";
  const cleaned = (displayUnit ?? "").trim();
  return cleaned || "combo";
}

/** "260.000 đ/kg" hoặc "180.000 đ/hũ" — dùng trong ô bảng. */
export function priceCell(item: Pick<CatalogItem, "item_type" | "current_price"> & { display_unit?: string }): string | null {
  if (!item.current_price) return null;
  return `${vnd(item.current_price.rate)}/${priceUnit(item.item_type, item.display_unit)}`;
}

/** "420.000 đ / combo" hoặc "180.000 đ / hũ" — dùng trong ô thông tin chi tiết. */
export function priceInfo(item: Pick<CatalogItem, "item_type" | "current_price"> & { display_unit?: string }): string | null {
  if (!item.current_price) return null;
  return `${vnd(item.current_price.rate)} / ${priceUnit(item.item_type, item.display_unit)}`;
}

export function shelfLifeText(days: number): string | null {
  return days > 0 ? `${days} ngày` : null;
}

// ---------------------------------------------------------------- kiểm chữ cấm công khai, đơn vị & tự công bố (CR-10, CR-11)

export const ALWAYS_BANNED_PUBLIC_CLAIMS = [
  "rẻ nhất",
  "giá sốc nhất thị trường",
  "giá gốc",
  "xả kho",
  "cận hạn",
] as const;

export const COMING_SOON_BANNED_PUBLIC_CLAIMS = [
  "an toàn",
  "sạch",
  "đạt chuẩn",
  "đã kiểm nghiệm",
  "tốt cho sức khoẻ",
  "chữa",
  "bổ",
] as const;

function foldClaimWords(raw: string): string {
  const folded = (raw || "")
    .normalize("NFD")
    .replace(/\p{Mn}/gu, "")
    .replace(/[đĐ]/g, "d")
    .toLowerCase();
  const words = folded.replace(/[^a-z0-9]+/g, " ").trim();
  return words ? ` ${words} ` : "";
}

const ALWAYS_CLAIM_RULES = ALWAYS_BANNED_PUBLIC_CLAIMS.map((phrase) => [phrase, foldClaimWords(phrase)] as const);
const COMING_SOON_CLAIM_RULES = COMING_SOON_BANNED_PUBLIC_CLAIMS.map((phrase) => [phrase, foldClaimWords(phrase)] as const);

/** Khớp `public_claim_error` ở BE (`backend/apps/catalog/items/public_text.py:74`, 02b §8 R7). */
export function publicClaimError(raw: string, comingSoon = false): string | null {
  const haystack = foldClaimWords(raw);
  if (!haystack) return null;
  const rules = comingSoon ? [...ALWAYS_CLAIM_RULES, ...COMING_SOON_CLAIM_RULES] : ALWAYS_CLAIM_RULES;
  for (const [phrase, needle] of rules) {
    if (haystack.includes(needle)) return M.forbiddenPublicClaim(phrase);
  }
  return null;
}

/** Kiểm `display_unit` (CR-10-AC6, 02b §7.2): rỗng hợp lệ (về ""); có giá trị thì chỉ cho BUNDLE, 1..10 chữ cái/khoảng trắng, không có số/ký tự lạ. */
export function validateDisplayUnit(raw: string, itemType: ItemType): string | null {
  const cleaned = raw.trim();
  if (!cleaned) return null;
  if (itemType !== "BUNDLE" || cleaned.length > ITEM_LIMITS.displayUnit || !/^[\p{L}\p{M}\s]+$/u.test(cleaned)) {
    return M.displayUnitInvalid;
  }
  return null;
}

/** Kiểm ngày thuần YYYY-MM-DD có thật trên lịch (dùng UTC thuần, không gọi giờ máy). */
export function isValidIsoCalendarDate(raw: string): boolean {
  if (!/^\d{4}-\d{2}-\d{2}$/.test(raw)) return false;
  const [y, m, d] = raw.split("-").map(Number);
  if (!y || m < 1 || m > 12 || d < 1 || d > 31) return false;
  const dt = new Date(Date.UTC(y, m - 1, d));
  return dt.getUTCFullYear() === y && dt.getUTCMonth() + 1 === m && dt.getUTCDate() === d;
}

export function validateSelfDeclarationNo(raw: string): string | null {
  return raw.trim().length > ITEM_LIMITS.selfDeclarationNo ? M.selfDeclarationNoTooLong : null;
}

export function validateSelfDeclarationDate(raw: string): string | null {
  const cleaned = raw.trim();
  if (!cleaned) return null;
  return isValidIsoCalendarDate(cleaned) ? null : M.selfDeclarationDateInvalid;
}

// ---------------------------------------------------------------- form mặt hàng

export type LineDraft = { key: number; component: string; qty: string };
export type ItemDraft = {
  code: string;
  name: string;
  itemGroup: string;
  itemType: ItemType;
  shelfLife: string;
  hasBatch: boolean;
  hasExpiry: boolean;
  isActive: boolean;
  saleStatus: ItemSaleStatus;
  displayUnit: string;
  selfDeclarationNo: string;
  selfDeclarationDate: string;
  description: string;
  shortNote: string;
  spec: string;
  storage: string;
  origin: string;
  lines: LineDraft[];
};

/** Giới hạn khớp BE (02b §3.10, §4, §7.2): ghi chú ngắn 60; quy cách/bảo quản/nguồn hàng 500; mô tả 2000; đơn vị 10; số công bố 60. */
export const ITEM_LIMITS = {
  code: 40,
  name: 200,
  shortNote: 60,
  text: 500,
  description: 2000,
  displayUnit: 10,
  selfDeclarationNo: 60,
} as const;

/** Bốn ô chữ hiển thị trên Shop, sửa tại chỗ ở trang chi tiết. */
export const SHOP_TEXT_FIELDS = ["short_note", "spec", "storage", "origin"] as const;
export type ShopTextField = (typeof SHOP_TEXT_FIELDS)[number];

export function shopTextLimit(field: ShopTextField): number {
  return field === "short_note" ? ITEM_LIMITS.shortNote : ITEM_LIMITS.text;
}

export function emptyItemDraft(type: ItemType): ItemDraft {
  return {
    code: "",
    name: "",
    itemGroup: "",
    itemType: type,
    shelfLife: type === "BUNDLE" ? "0" : "3",
    hasBatch: type !== "BUNDLE",
    hasExpiry: type !== "BUNDLE",
    isActive: true,
    saleStatus: "ON_SALE",
    displayUnit: "",
    selfDeclarationNo: "",
    selfDeclarationDate: "",
    description: "",
    shortNote: "",
    spec: "",
    storage: "",
    origin: "",
    lines: type === "BUNDLE" ? [{ key: 1, component: "", qty: "" }] : [],
  };
}

export type ItemErrors = {
  code?: string;
  name?: string;
  itemGroup?: string;
  shelfLife?: string;
  saleStatus?: string;
  displayUnit?: string;
  selfDeclarationNo?: string;
  selfDeclarationDate?: string;
  description?: string;
  shortNote?: string;
  spec?: string;
  storage?: string;
  origin?: string;
  /** Lỗi chung của công thức (chưa có dòng nào). */
  lines?: string;
  /** Lỗi theo từng dòng, khoá = `key` của dòng. */
  line: Record<number, { component?: string; qty?: string }>;
};

export function validateItem(draft: ItemDraft): ItemErrors {
  const e: ItemErrors = { line: {} };
  const saleStatus: ItemSaleStatus = draft.saleStatus ?? "ON_SALE";
  const comingSoon = saleStatus === "COMING_SOON";
  const code = draft.code.trim();
  if (!code) e.code = M.codeRequired;
  else if (code.length > ITEM_LIMITS.code) e.code = M.codeTooLong;
  const name = draft.name.trim();
  if (!name) e.name = M.nameRequired;
  else if (name.length > ITEM_LIMITS.name) e.name = M.nameTooLong;
  else {
    const badClaim = publicClaimError(name, comingSoon);
    if (badClaim) e.name = badClaim;
  }
  if (!draft.itemGroup) e.itemGroup = M.groupRequired;
  if (!/^\d{1,5}$/.test(draft.shelfLife.trim())) e.shelfLife = M.shelfLifeInvalid;

  const badDisplayUnit = validateDisplayUnit(draft.displayUnit ?? "", draft.itemType);
  if (badDisplayUnit) e.displayUnit = badDisplayUnit;

  if (saleStatus === "ON_SALE") {
    const badDeclNo = validateSelfDeclarationNo(draft.selfDeclarationNo ?? "");
    if (badDeclNo) e.selfDeclarationNo = badDeclNo;
    const badDeclDate = validateSelfDeclarationDate(draft.selfDeclarationDate ?? "");
    if (badDeclDate) e.selfDeclarationDate = badDeclDate;
  }

  if (draft.description.length > ITEM_LIMITS.description) e.description = M.descriptionTooLong;
  else {
    const badClaim = publicClaimError(draft.description, comingSoon);
    if (badClaim) e.description = badClaim;
  }
  if (draft.shortNote.trim().length > ITEM_LIMITS.shortNote) e.shortNote = M.shortNoteTooLong;
  else {
    const badClaim = publicClaimError(draft.shortNote, comingSoon);
    if (badClaim) e.shortNote = badClaim;
  }
  if (draft.spec.trim().length > ITEM_LIMITS.text) e.spec = M.textTooLong;
  else {
    const badClaim = publicClaimError(draft.spec, comingSoon);
    if (badClaim) e.spec = badClaim;
  }
  if (draft.storage.trim().length > ITEM_LIMITS.text) e.storage = M.textTooLong;
  else {
    const badClaim = publicClaimError(draft.storage, comingSoon);
    if (badClaim) e.storage = badClaim;
  }
  if (draft.origin.trim().length > ITEM_LIMITS.text) e.origin = M.textTooLong;
  else {
    const badClaim = publicClaimError(draft.origin, comingSoon);
    if (badClaim) e.origin = badClaim;
  }

  if (draft.itemType === "BUNDLE") {
    // Dòng còn trống hoàn toàn (chưa chọn mặt hàng, chưa nhập kg) coi như chưa có dòng nào (ED-30-AC3, QA B13-1).
    const filledLines = draft.lines.filter((l) => l.component || l.qty.trim());
    if (filledLines.length === 0) e.lines = M.linesRequired;
    const seen = new Set<string>();
    for (const line of e.lines ? [] : draft.lines) {
      const le: { component?: string; qty?: string } = {};
      if (!line.component) le.component = M.lineComponentRequired;
      else if (seen.has(line.component)) le.component = M.lineComponentDuplicate;
      else seen.add(line.component);
      const qty = parseQtyKg(line.qty);
      if (qty.kind === "empty") le.qty = M.lineQtyRequired;
      else if (qty.kind === "tooPrecise") le.qty = M.qtyTooPrecise;
      else if (qty.kind === "tooBig") le.qty = M.qtyTooBig;
      else if (qty.kind === "invalid" || qty.value < 0.001) le.qty = M.lineQtyMin;
      if (le.component || le.qty) e.line[line.key] = le;
    }
  }
  return e;
}

export function hasItemErrors(e: ItemErrors): boolean {
  return !!(
    e.code ||
    e.name ||
    e.itemGroup ||
    e.shelfLife ||
    e.saleStatus ||
    e.displayUnit ||
    e.selfDeclarationNo ||
    e.selfDeclarationDate ||
    e.description ||
    e.shortNote ||
    e.spec ||
    e.storage ||
    e.origin ||
    e.lines ||
    Object.keys(e.line).length
  );
}

export function itemInputOf(draft: ItemDraft): ItemInput {
  const saleStatus: ItemSaleStatus = draft.saleStatus ?? "ON_SALE";
  const declDate = (draft.selfDeclarationDate ?? "").trim();
  return {
    code: draft.code.trim(),
    name: draft.name.trim(),
    item_group: Number(draft.itemGroup),
    item_type: draft.itemType,
    stock_uom: "Kg",
    shelf_life_in_days: Number(draft.shelfLife.trim()),
    has_batch_no: draft.hasBatch,
    has_expiry_date: draft.hasExpiry,
    is_active: draft.isActive,
    description: draft.description.trim(),
    short_note: draft.shortNote.trim(),
    spec: draft.spec.trim(),
    storage: draft.storage.trim(),
    origin: draft.origin.trim(),
    sale_status: saleStatus,
    display_unit: draft.itemType === "BUNDLE" ? (draft.displayUnit ?? "").trim() : "",
    self_declaration_no: saleStatus === "ON_SALE" ? (draft.selfDeclarationNo ?? "").trim() : "",
    self_declaration_date: saleStatus === "ON_SALE" && declDate ? declDate : null,
  };
}

// ---------------------------------------------------------------- hộp đổi trạng thái bán & hồ sơ tự công bố (CR-11-AC6, AC7)

export type SaleStatusDraft = {
  saleStatus: ItemSaleStatus;
  selfDeclarationNo: string;
  selfDeclarationDate: string;
};

export type SaleStatusErrors = Partial<Record<keyof SaleStatusDraft, string>>;

export function draftOfSaleStatus(
  item: Pick<CatalogItem, "sale_status" | "self_declaration_no" | "self_declaration_date">,
): SaleStatusDraft {
  return {
    saleStatus: item.sale_status,
    selfDeclarationNo: item.self_declaration_no,
    selfDeclarationDate: item.self_declaration_date ?? "",
  };
}

export function validateSaleStatusDraft(draft: SaleStatusDraft): SaleStatusErrors {
  const errors: SaleStatusErrors = {};
  if (draft.saleStatus === "ON_SALE") {
    const badNo = validateSelfDeclarationNo(draft.selfDeclarationNo);
    if (badNo) errors.selfDeclarationNo = badNo;
    const badDate = validateSelfDeclarationDate(draft.selfDeclarationDate);
    if (badDate) errors.selfDeclarationDate = badDate;
  }
  return errors;
}

/** Dựng PATCH chỉ chứa trường đã đổi khi Chủ cập nhật trạng thái bán / hồ sơ tự công bố (CR-11-AC6). */
export function saleStatusPatchOf(
  original: Pick<CatalogItem, "sale_status" | "self_declaration_no" | "self_declaration_date">,
  draft: SaleStatusDraft,
): ItemPatch {
  const patch: ItemPatch = {};
  if (draft.saleStatus !== original.sale_status) {
    patch.sale_status = draft.saleStatus;
  }
  if (draft.saleStatus === "ON_SALE") {
    const nextNo = draft.selfDeclarationNo.trim();
    if (nextNo !== original.self_declaration_no) {
      patch.self_declaration_no = nextNo;
    }
    const nextDate = draft.selfDeclarationDate.trim() || null;
    if (nextDate !== original.self_declaration_date) {
      patch.self_declaration_date = nextDate;
    }
  }
  return patch;
}

const MODAL_DIRECT_FIELDS = new Set(["sale_status", "self_declaration_no", "self_declaration_date"]);

/** Nếu BE trả lỗi 400 ở trường ngoài hộp thoại (vd `description` chứa chữ công dụng khi chuyển sang Sắp có, CR-11-AC8), gộp lên banner đầu hộp. */
export function saleStatusModalBannerError(
  submitError: string | null,
  fieldErrors: Readonly<Record<string, string>>,
): string | null {
  const outsideMessages = Object.entries(fieldErrors)
    .filter(([key]) => !MODAL_DIRECT_FIELDS.has(key))
    .map(([, msg]) => msg)
    .filter(Boolean);
  if (outsideMessages.length > 0) return outsideMessages.join(" ");
  if (Object.keys(fieldErrors).length > 0) return null;
  return submitError;
}

/** Thân gửi cho một dòng công thức: định mức luôn 3 chữ số thập phân như BE lưu. */
export function lineInputOf(bundleId: number, line: LineDraft): BundleLineInput {
  const qty = parseQtyKg(line.qty);
  // Đã qua validateItem: ô hợp lệ nên `text` luôn có; giữ nguyên chữ số người dùng gõ, chỉ đệm cho đủ 3 số lẻ (không cắt, không làm tròn).
  const text = qty.kind === "ok" ? qty.text : "0";
  const [int, frac = ""] = text.split(".");
  return { bundle: bundleId, component: Number(line.component), qty_per_bundle: `${int}.${frac.padEnd(QTY_MAX_DECIMALS, "0")}` };
}

// ---------------------------------------------------------------- form ưu đãi

export type RuleDraft = {
  name: string;
  applyOn: RuleApplyOn;
  item: string;
  minQty: string;
  minAmount: string;
  discountType: RuleDiscountType;
  discountValue: string;
  validFrom: string;
  validUpto: string;
  isActive: boolean;
};
export type RuleErrors = Partial<Record<keyof RuleDraft, string>>;

export function emptyRuleDraft(): RuleDraft {
  return { name: "", applyOn: "ITEM", item: "", minQty: "", minAmount: "", discountType: "PERCENT", discountValue: "", validFrom: "", validUpto: "", isActive: true };
}

/** Số của ô "Mức giảm": kiểu tiền là số nguyên có dấu chấm nhóm nghìn, kiểu phần trăm có thể lẻ ("7,5"). */
export function discountNumber(draft: Pick<RuleDraft, "discountType" | "discountValue">): number | null {
  if (draft.discountType === "AMOUNT") {
    const digits = moneyDigits(draft.discountValue);
    return digits === null ? null : Number(digits);
  }
  return parseDecimal(draft.discountValue);
}

/** Cùng luật với serializer BE (apps/catalog/pricing): ITEM cần mặt hàng + số kg, ORDER cần giá trị đơn, mức giảm > 0, phần trăm ≤ 100. */
export function validateRule(draft: RuleDraft): RuleErrors {
  const e: RuleErrors = {};
  if (!draft.name.trim()) e.name = M.ruleNameRequired;
  if (draft.applyOn === "ITEM") {
    if (!draft.item) e.item = M.ruleItemRequired;
    const qty = parseQtyKg(draft.minQty);
    if (qty.kind === "empty") e.minQty = M.minQtyRequired;
    else if (qty.kind === "tooPrecise") e.minQty = M.qtyTooPrecise;
    else if (qty.kind === "tooBig") e.minQty = M.qtyTooBig;
    else if (qty.kind === "invalid" || qty.value <= 0) e.minQty = M.minQtyPositive;
  } else {
    const amount = parseAmount(draft.minAmount);
    if (amount.kind === "tooBig") e.minAmount = M.amountTooBig;
    else if (amount.kind !== "ok" || Number(amount.digits) <= 0) e.minAmount = M.minAmountRequired;
  }
  if (draft.discountType === "AMOUNT") {
    const amount = parseAmount(draft.discountValue);
    if (amount.kind === "empty") e.discountValue = M.discountRequired;
    else if (amount.kind === "tooBig") e.discountValue = M.amountTooBig;
    else if (amount.kind === "invalid" || Number(amount.digits) <= 0) e.discountValue = M.discountPositive;
  } else {
    const pct = parseBoundedDecimal(draft.discountValue, 3, PERCENT_MAX_DECIMALS);
    if (pct.kind === "empty") e.discountValue = M.discountRequired;
    else if (pct.kind === "tooPrecise") e.discountValue = M.percentTooPrecise;
    else if (pct.kind === "tooBig") e.discountValue = M.discountPercentMax;
    else if (pct.kind === "invalid" || pct.value <= 0) e.discountValue = M.discountPositive;
    else if (pct.value > 100) e.discountValue = M.discountPercentMax;
  }
  if (draft.validFrom && draft.validUpto && draft.validUpto < draft.validFrom) e.validUpto = M.validUptoBeforeFrom;
  return e;
}

export function ruleInputOf(draft: RuleDraft): PricingRuleInput {
  const isItem = draft.applyOn === "ITEM";
  // Đã qua validateRule: chuyển thẳng chuỗi chữ số, không đi qua Number.
  const money = (raw: string) => {
    const a = parseAmount(raw);
    return a.kind === "ok" ? a.digits : "0";
  };
  const fixed = (raw: string, int: number, dec: number) => {
    const d = parseBoundedDecimal(raw, int, dec);
    const [i, f = ""] = (d.kind === "ok" ? d.text : "0").split(".");
    return `${i}.${f.padEnd(dec, "0")}`;
  };
  return {
    name: draft.name.trim(),
    is_active: draft.isActive,
    apply_on: draft.applyOn,
    item: isItem ? Number(draft.item) : null,
    min_qty: isItem ? fixed(draft.minQty, QTY_MAX_INT_DIGITS, QTY_MAX_DECIMALS) : null,
    min_amount: isItem ? null : `${money(draft.minAmount)}.00`,
    discount_type: draft.discountType,
    discount_value: draft.discountType === "AMOUNT" ? `${money(draft.discountValue)}.00` : fixed(draft.discountValue, 3, PERCENT_MAX_DECIMALS),
    valid_from: draft.validFrom || null,
    valid_upto: draft.validUpto || null,
  };
}

/** Điều kiện ngắn của ưu đãi cho ô bảng: "Cá thu, mua từ 5 kg" hoặc "Đơn từ 500.000 đ". */
export function ruleCondition(rule: Pick<PricingRule, "apply_on" | "item_name" | "min_qty" | "min_amount">): string | null {
  if (rule.apply_on === "ITEM") {
    if (!rule.item_name || rule.min_qty === null) return null;
    return M.ruleConditionItem(rule.item_name, kg(rule.min_qty));
  }
  return rule.min_amount === null ? null : M.ruleConditionOrder(vnd(rule.min_amount));
}

/** Mức giảm cho ô bảng: "10%" hoặc "50.000 đ". */
export function ruleDiscountText(rule: Pick<PricingRule, "discount_type" | "discount_value">): string {
  if (rule.discount_type === "PERCENT") {
    const n = Number(rule.discount_value);
    return `${Number.isFinite(n) ? String(Math.round(n * 100) / 100).replace(".", ",") : rule.discount_value}%`;
  }
  return vnd(rule.discount_value);
}

// ---------------------------------------------------------------- nhóm hàng (CR-1, CR-3)

export const GROUP_LIMITS = {
  name: 120,
  slug: 80,
  description: 200,
  maxSortOrder: 9999,
} as const;

export type GroupDraft = {
  name: string;
  parent: string;
  sortOrder: string;
  slug: string;
  description: string;
};

export type GroupErrors = Partial<Record<keyof GroupDraft, string>>;

export function emptyGroupDraft(): GroupDraft {
  return { name: "", parent: "", sortOrder: "0", slug: "", description: "" };
}

export function draftOfGroup(group: ItemGroup): GroupDraft {
  return {
    name: group.name,
    parent: group.parent !== null ? String(group.parent) : "",
    sortOrder: String(group.sort_order),
    slug: group.slug,
    description: group.description,
  };
}

/** Tên nhóm trùng mục ảo "Hot deal" (gộp khoảng trắng, không phân biệt hoa thường). */
export function isReservedHotDealName(raw: string): boolean {
  return raw.trim().replace(/\s+/g, " ").toLowerCase() === "hot deal";
}

export function validateGroupName(raw: string): string | null {
  const name = raw.trim();
  if (!name) return M.groupNameRequired;
  if (name.length > GROUP_LIMITS.name) return M.groupNameTooLong;
  if (isReservedHotDealName(name)) return M.groupHotDealReserved;
  return null;
}

/** Đường dẫn nhóm: chữ thường không dấu, số, dấu gạch ngang (khớp BE). `required`: sửa nhóm có sẵn thì không được để trống. */
export const GROUP_SLUG_RE = /^[a-z0-9]+(?:-[a-z0-9]+)*$/;
export function validateGroupSlug(raw: string, required: boolean): string | null {
  const slug = raw.trim();
  if (!slug) return required ? M.slugRequired : null;
  if (slug.length > GROUP_LIMITS.slug) return M.slugTooLong;
  if (!GROUP_SLUG_RE.test(slug)) return M.slugInvalid;
  return null;
}

/** Thứ tự hiển thị: số nguyên từ 0 tới 9999. */
export function validateGroupSortOrder(raw: string): string | null {
  const text = raw.trim();
  if (!/^\d+$/.test(text)) return M.groupSortOrderInvalid;
  const value = Number(text);
  if (!Number.isSafeInteger(value) || value < 0) return M.groupSortOrderInvalid;
  if (value > GROUP_LIMITS.maxSortOrder) return M.groupSortOrderTooLarge;
  return null;
}

/** Mô tả mục trên Shop: tối đa 200 ký tự. */
export function validateGroupDescription(raw: string): string | null {
  if (raw.length > GROUP_LIMITS.description) return M.groupDescriptionTooLong;
  return null;
}

/** Chuỗi đếm ký tự mô tả nhóm ("12/200"). */
export function groupDescriptionCountText(raw: string): string {
  return `${raw.length}/${GROUP_LIMITS.description}`;
}

export function validateGroupDraft(draft: GroupDraft, editing: boolean): GroupErrors {
  const errors: GroupErrors = {};
  const badName = validateGroupName(draft.name);
  if (badName) errors.name = badName;
  const badSortOrder = validateGroupSortOrder(draft.sortOrder);
  if (badSortOrder) errors.sortOrder = badSortOrder;
  const badSlug = validateGroupSlug(draft.slug, editing);
  if (badSlug) errors.slug = badSlug;
  const badDescription = validateGroupDescription(draft.description);
  if (badDescription) errors.description = badDescription;
  return errors;
}

export function hasGroupErrors(errors: GroupErrors): boolean {
  return Object.values(errors).some(Boolean);
}

/** Nhóm đang có nhóm con thì bắt buộc là nhóm cấp 1, khoá ô chọn nhóm cha (02b §6.2). */
export function isGroupParentLocked(editing?: Pick<ItemGroup, "child_count"> | null): boolean {
  return Boolean(editing && editing.child_count > 0);
}

function resolveGroupRoot<T extends Pick<ItemGroup, "id" | "parent" | "sort_order" | "name">>(
  group: T,
  byId: Map<number, T>,
): T {
  let current = group;
  const seen = new Set<number>([group.id]);
  while (current.parent !== null) {
    const parent = byId.get(current.parent);
    if (!parent || seen.has(parent.id)) break;
    seen.add(parent.id);
    current = parent;
  }
  return current;
}

/**
 * Sắp danh sách nhóm thành cây 2 cấp khớp thứ tự BE (02b §3.5):
 * cấp 1 theo (`sort_order`, `name`, `id`), theo ngay sau mỗi cha là các nhóm con theo (`sort_order`, `name`, `id`).
 * Chịu được dữ liệu cũ nhiều cấp hoặc vòng nhờ tập `seen`.
 */
export function sortGroupsAsTree<T extends Pick<ItemGroup, "id" | "parent" | "sort_order" | "name">>(
  groups: readonly T[],
): T[] {
  const byId = new Map<number, T>(groups.map((g) => [g.id, g]));
  return [...groups].sort((a, b) => {
    const rootA = resolveGroupRoot(a, byId);
    const rootB = resolveGroupRoot(b, byId);
    if (rootA.id !== rootB.id) {
      return (
        rootA.sort_order - rootB.sort_order ||
        rootA.name.localeCompare(rootB.name, "vi") ||
        rootA.id - rootB.id
      );
    }
    const childA = a.id === rootA.id ? 0 : 1;
    const childB = b.id === rootB.id ? 0 : 1;
    return (
      childA - childB ||
      a.sort_order - b.sort_order ||
      a.name.localeCompare(b.name, "vi") ||
      a.id - b.id
    );
  });
}

/** Ô chọn nhóm cha ở modal nhóm: chỉ nhóm cấp 1 (`parent === null`) khác chính nhóm đang sửa. */
export function eligibleParentGroups(groups: readonly ItemGroup[], editingId?: number | null): ItemGroup[] {
  const selfId = editingId ?? null;
  return sortGroupsAsTree(groups).filter((g) => g.parent === null && g.id !== selfId);
}

export function groupInputOf(draft: GroupDraft): ItemGroupInput {
  const slug = draft.slug.trim();
  return {
    name: draft.name.trim(),
    parent: draft.parent ? Number(draft.parent) : null,
    sort_order: Number(draft.sortOrder.trim()),
    description: draft.description.trim(),
    ...(slug ? { slug } : {}),
  };
}

/** Thân PATCH nhóm hàng: chỉ gửi những trường thật sự khác bản gốc; khoá `parent` khi nhóm đang có con. */
export function groupPatchOf(original: ItemGroup, draft: GroupDraft): ItemGroupPatch {
  const patch: ItemGroupPatch = {};
  const nextName = draft.name.trim();
  if (nextName !== original.name) patch.name = nextName;
  if (!isGroupParentLocked(original)) {
    const nextParent = draft.parent ? Number(draft.parent) : null;
    if (nextParent !== original.parent) patch.parent = nextParent;
  }
  const nextSortOrder = Number(draft.sortOrder.trim());
  if (nextSortOrder !== original.sort_order) patch.sort_order = nextSortOrder;
  const nextSlug = draft.slug.trim();
  if (nextSlug !== original.slug) patch.slug = nextSlug;
  const nextDescription = draft.description.trim();
  if (nextDescription !== original.description) patch.description = nextDescription;
  return patch;
}

const GROUP_SERVER_FIELD_MAP: Record<string, keyof GroupDraft> = {
  name: "name",
  parent: "parent",
  sort_order: "sortOrder",
  slug: "slug",
  description: "description",
};

/** Ánh xạ lỗi 400 theo trường của DRF sang khoá của `GroupDraft`. */
export function groupServerErrors(err: unknown): GroupErrors {
  const out: GroupErrors = {};
  for (const [field, message] of Object.entries(fieldErrorsOf(err))) {
    const key = GROUP_SERVER_FIELD_MAP[field];
    if (key) out[key] = message;
  }
  return out;
}

/** Nhãn hiển thị khi chọn nhóm cho mặt hàng: nhóm con hiện "Cha › Con", nhóm cấp 1 hiện tên nhóm (CR-3-AC1). */
export function formatGroupOptionLabel(group: Pick<ItemGroup, "name" | "parent" | "parent_name">): string {
  return group.parent !== null && group.parent_name ? `${group.parent_name} › ${group.name}` : group.name;
}

/** Danh sách lựa chọn nhóm cho form mặt hàng, đã sắp theo cây và gắn nhãn "Cha › Con". */
export function groupSelectOptions(groups: readonly ItemGroup[]): { value: string; label: string }[] {
  const ordered = sortGroupsAsTree(groups);
  const byId = new Map(ordered.map((g) => [g.id, g]));
  return ordered.map((g) => {
    const parentName = g.parent !== null ? (g.parent_name ?? byId.get(g.parent)?.name ?? null) : null;
    return {
      value: String(g.id),
      label: formatGroupOptionLabel({ name: g.name, parent: g.parent, parent_name: parentName }),
    };
  });
}

/** Câu nhắc khi Chủ gắn mặt hàng thẳng vào nhóm cha đang có nhóm con (CR-3-AC2, AC3). */
export function parentGroupNotice(groupId: string | number, groups: readonly ItemGroup[]): string | null {
  const raw = typeof groupId === "number" ? String(groupId) : groupId.trim();
  if (!raw || !/^\d+$/.test(raw)) return null;
  const id = Number(raw);
  const ordered = sortGroupsAsTree(groups);
  const selected = ordered.find((g) => g.id === id);
  if (!selected) return null;
  const children = ordered.filter((g) => g.parent === selected.id);
  if (selected.child_count <= 0 && children.length === 0) return null;
  if (children.length > 0) {
    return M.parentGroupWithChildrenNotice(selected.name, children.map((c) => c.name).join(", "));
  }
  return M.parentGroupWithChildrenFallbackNotice(selected.name);
}

// ---------------------------------------------------------------- lỗi và URL

/** Câu hiện cho người dùng khi lưu lỗi: nguyên văn `detail` của BE nếu có, không thì câu chung. */
export function saveErrorMessage(err: unknown): string {
  if (err instanceof ApiError && err.status === 0) return err.message;
  return errorText(err);
}

/**
 * Câu lỗi khi lưu MỘT ô tại chỗ: ưu tiên câu BE trả đúng cho ô đó (400 `{spec:["Không ghi giá…"]}`),
 * không thì câu chung. Để Chủ biết vì sao bị từ chối.
 */
export function fieldSaveErrorMessage(err: unknown, field: string): string {
  return fieldErrorsOf(err)[field] ?? saveErrorMessage(err);
}

/** `?id=12` → 12; thiếu hoặc không phải số nguyên dương → null. URL chỉ chứa id số. */
export function parseItemId(search: string): number | null {
  const raw = new URLSearchParams(search).get("id");
  if (!raw || !/^\d{1,12}$/.test(raw)) return null;
  const n = Number(raw);
  return n > 0 ? n : null;
}

/** `?type=BUNDLE` → "BUNDLE"; còn lại là mặt hàng thường. */
export function parseItemTypeParam(search: string): ItemType {
  return new URLSearchParams(search).get("type") === "BUNDLE" ? "BUNDLE" : "SIMPLE";
}

export function asActiveFilter(v: string): string {
  return v === "1" || v === "0" ? v : "";
}

export function asTypeFilter(v: string): "" | ItemType {
  return v === "SIMPLE" || v === "BUNDLE" ? v : "";
}
