// Hàm thuần của kỳ giá khuyến mãi trong ERP (CR-5, CR-6, CR-7-AC7; 02b §3.6, §6.2):
// nhãn trạng thái, tính trạng thái theo ngày giờ Việt Nam, kiểm form tạo/sửa, dựng PATCH chỉ chứa trường đổi,
// luật chặn sửa bất lợi khi kỳ đang chạy, câu nhắc > 50%, cảnh báo dưới giá vốn theo sự có mặt của khoá,
// và câu nhắc khi đặt giá niêm yết mới ≤ giá khuyến mãi đang chạy. Không gọi mạng, không đụng DOM.

import { enumLabel, enumOf, type EnumEntry, type EnumTable } from "@/shared/lib/enums";
import { vnd } from "@/shared/lib/format";
import { formatMoneyInput, splitFraction } from "@/shared/lib/moneyInput";
import { AMOUNT_MAX_DIGITS, moneyDigits } from "../catalogModel";
import { hasLongDigitRun } from "../voucherModel";
import { PROMOTION_MSG as PM } from "./messages";
import type {
  ItemPromotion,
  ItemPromotionInput,
  ItemPromotionPatch,
  ItemPromotionPreview,
  PromotionEndReason,
  PromotionStatus,
} from "./types";

// ---------------------------------------------------------------- trạng thái & hiển thị

export const PROMOTION_STATUS: EnumTable = {
  running: { label: PM.statusRunning, tone: "good" },
  scheduled: { label: PM.statusScheduled, tone: "info" },
  ended: { label: PM.statusEnded, tone: "mute" },
  ended_early: { label: PM.statusEndedEarly, tone: "warn" },
  cancelled: { label: PM.statusCancelled, tone: "mute" },
};

export const PROMOTION_END_REASON: EnumTable = {
  out_of_stock: { label: PM.reasonOutOfStock, tone: "mute" },
  other: { label: PM.reasonOther, tone: "mute" },
};

export const PROMOTION_ACTIVE_BADGE: EnumEntry = {
  label: PM.badgeOnPromotion,
  tone: "good",
};

export function promotionStatusEntry(status: PromotionStatus | string | null | undefined): EnumEntry {
  return enumOf(PROMOTION_STATUS, status);
}

export function promotionStatusLabel(status: PromotionStatus | string | null | undefined): string {
  return enumLabel(PROMOTION_STATUS, status);
}

/** Tính trạng thái kỳ khuyến mãi tại ngày `today` ("YYYY-MM-DD") theo đúng thứ tự ưu tiên 02b §3.6. */
export function computePromotionStatus(
  promo: Pick<ItemPromotion, "start_date" | "end_date" | "ended_at" | "cancelled_at">,
  today: string,
): PromotionStatus {
  if (promo.cancelled_at) return "cancelled";
  if (promo.ended_at) return "ended_early";
  if (today > promo.end_date) return "ended";
  if (today < promo.start_date) return "scheduled";
  return "running";
}

/** Tóm tắt mức giảm trong form: "Giảm 50.000 đ, −25%". */
export function promotionDiscountSummary(
  promo: Pick<ItemPromotionPreview, "discount_amount" | "discount_percent">,
): string | null {
  if (!promo.discount_amount) return null;
  return PM.discountSummary(vnd(promo.discount_amount), promo.discount_percent);
}

/** Ô mức giảm trong bảng lịch sử: "50.000 đ (−25%)". */
export function promotionDiscountCell(
  promo: Pick<ItemPromotionPreview, "discount_amount" | "discount_percent">,
): string | null {
  if (!promo.discount_amount) return null;
  return PM.discountCell(vnd(promo.discount_amount), promo.discount_percent);
}

/** Chữ hiển thị cho cột Lý do kết thúc (mỗi ô một giá trị, UI-RULES §1.1). */
export function promotionEndReasonText(
  promo: Pick<ItemPromotion, "end_reason" | "end_reason_note">,
): string | null {
  if (!promo.end_reason) return null;
  if (promo.end_reason === "other") {
    const note = promo.end_reason_note.trim();
    return note || PM.reasonOther;
  }
  return enumLabel(PROMOTION_END_REASON, promo.end_reason);
}

// ---------------------------------------------------------------- đọc số tiền nguyên đồng

export type SalePriceParse = { kind: "ok"; digits: string } | { kind: "invalid" } | { kind: "tooBig" };

/**
 * Đọc giá khuyến mãi nguyên đồng > 0:
 * - Chấp nhận nhóm nghìn ("150.000") hoặc đuôi ".00" từ BE ("150000.00").
 * - Từ chối rỗng, 0, âm, phần lẻ khác 0 ("150000.5", "150,5") và chữ.
 */
export function parseSalePrice(raw: string): SalePriceParse {
  const trimmed = raw.trim();
  if (!trimmed || /^[-−]/.test(trimmed)) return { kind: "invalid" };
  const frac = splitFraction(trimmed);
  if (frac.kind === "nonzero") return { kind: "invalid" };
  const source = frac.kind === "zero" ? frac.text : trimmed;
  const digits = moneyDigits(source);
  if (!digits || digits === "0") return { kind: "invalid" };
  if (digits.length > AMOUNT_MAX_DIGITS) return { kind: "tooBig" };
  return { kind: "ok", digits };
}

/** Chuẩn hoá chuỗi tiền BE trả ("150000" hoặc "150000.00") thành chữ số nguyên để so sánh. */
export function normalizeMoneyDigits(raw: string | null | undefined): string | null {
  if (!raw) return null;
  const parsed = parseSalePrice(raw);
  return parsed.kind === "ok" ? parsed.digits : null;
}

// ---------------------------------------------------------------- nháp & kiểm form

export type PromotionDraft = {
  salePrice: string;
  startDate: string;
  endDate: string;
};

export type PromotionErrors = Partial<Record<keyof PromotionDraft, string>>;

/** Mặc định từ hôm nay tới hết hôm nay (23:59 giờ VN — nhu cầu ghim deal theo ngày của Lộc, 05-phap-ly §1.5). */
export function emptyPromotionDraft(today: string): PromotionDraft {
  return {
    salePrice: "",
    startDate: today,
    endDate: today,
  };
}

export function draftOfPromotion(promo: Pick<ItemPromotion, "sale_price" | "start_date" | "end_date">): PromotionDraft {
  const digits = normalizeMoneyDigits(promo.sale_price) ?? promo.sale_price;
  return {
    salePrice: formatMoneyInput(digits),
    startDate: promo.start_date,
    endDate: promo.end_date,
  };
}

const ISO_DATE_RE = /^\d{4}-\d{2}-\d{2}$/;

/** Kiểm form khi tạo mới (hoặc khi sửa kỳ `scheduled` chưa chạy — 02b §3.6.1). */
export function validatePromotionCreate(draft: PromotionDraft, today: string): PromotionErrors {
  const e: PromotionErrors = {};
  const price = parseSalePrice(draft.salePrice);
  if (price.kind === "invalid") e.salePrice = PM.salePricePositive;
  else if (price.kind === "tooBig") e.salePrice = PM.salePriceTooBig;

  if (!draft.startDate || !ISO_DATE_RE.test(draft.startDate)) e.startDate = PM.startDateRequired;
  else if (draft.startDate < today) e.startDate = PM.startDatePast;

  if (!draft.endDate || !ISO_DATE_RE.test(draft.endDate)) e.endDate = PM.endDateRequired;
  else if (draft.startDate && ISO_DATE_RE.test(draft.startDate) && draft.endDate < draft.startDate) {
    e.endDate = PM.endDateBeforeStart;
  }
  return e;
}

/**
 * Kiểm form khi sửa kỳ đã có (02b §3.6.2, BR-DM-44):
 * - `scheduled`: sửa tự do giá và ngày, áp luật như tạo mới.
 * - `running`: chỉ được hạ `sale_price` hoặc kéo dài `end_date`; đổi `start_date`, nâng giá hoặc rút `end_date` bị chặn.
 * - trạng thái đã kết thúc/huỷ: không cho sửa.
 */
export function validatePromotionUpdate(
  original: Pick<ItemPromotion, "sale_price" | "start_date" | "end_date" | "status">,
  draft: PromotionDraft,
  today: string,
): PromotionErrors {
  if (original.status === "scheduled") {
    return validatePromotionCreate(draft, today);
  }
  if (original.status !== "running") {
    return { salePrice: PM.alreadyEndedError };
  }

  const e: PromotionErrors = {};
  const price = parseSalePrice(draft.salePrice);
  const origDigits = normalizeMoneyDigits(original.sale_price);
  if (price.kind === "invalid") e.salePrice = PM.salePricePositive;
  else if (price.kind === "tooBig") e.salePrice = PM.salePriceTooBig;
  else if (origDigits && BigInt(price.digits) > BigInt(origDigits)) e.salePrice = PM.runningUnfavorable;

  if (draft.startDate !== original.start_date) {
    e.startDate = PM.runningUnfavorable;
  }

  if (!draft.endDate || !ISO_DATE_RE.test(draft.endDate)) e.endDate = PM.endDateRequired;
  else if (draft.endDate < original.end_date) e.endDate = PM.runningUnfavorable;

  return e;
}

/** Thân POST `/api/catalog/item-promotions/` sau khi đã qua `validatePromotionCreate`. */
export function promotionInputOf(itemId: number, draft: PromotionDraft): ItemPromotionInput {
  const price = parseSalePrice(draft.salePrice);
  return {
    item: itemId,
    sale_price: price.kind === "ok" ? price.digits : "0",
    start_date: draft.startDate,
    end_date: draft.endDate,
  };
}

/** Thân PATCH: chỉ gửi những trường thật sự khác bản gốc; rỗng nghĩa là chưa đổi gì. */
export function promotionPatchOf(
  original: Pick<ItemPromotion, "sale_price" | "start_date" | "end_date" | "status">,
  draft: PromotionDraft,
): ItemPromotionPatch {
  const patch: ItemPromotionPatch = {};
  const nextPrice = parseSalePrice(draft.salePrice);
  const origPrice = normalizeMoneyDigits(original.sale_price);
  if (nextPrice.kind === "ok" && nextPrice.digits !== origPrice) {
    patch.sale_price = nextPrice.digits;
  }
  if (original.status !== "running" && draft.startDate !== original.start_date) {
    patch.start_date = draft.startDate;
  }
  if (draft.endDate !== original.end_date) {
    patch.end_date = draft.endDate;
  }
  return patch;
}

/** Tính tạm mức giảm từ `list_price` công khai khi đang sửa kỳ (tránh gọi `preview/` tự đụng chính kỳ đó). Không bao giờ đụng giá vốn. */
export function localEditSummaryOf(
  original: Pick<ItemPromotion, "list_price" | "compare_at_price" | "sale_price" | "below_cost_warning">,
  draft: PromotionDraft,
): Pick<ItemPromotionPreview, "list_price" | "discount_amount" | "discount_percent" | "compare_at_price" | "over_half_warning" | "below_cost_warning"> | null {
  const listDigits = normalizeMoneyDigits(original.list_price);
  const sale = parseSalePrice(draft.salePrice);
  if (!listDigits || sale.kind !== "ok") return null;
  const listVal = BigInt(listDigits);
  const saleVal = BigInt(sale.digits);
  if (saleVal >= listVal) return null;
  const diff = listVal - saleVal;
  const pct = Number((diff * BigInt(100)) / listVal);
  const overHalf = diff * BigInt(100) > listVal * BigInt(50);
  const origSale = normalizeMoneyDigits(original.sale_price);
  const out: Pick<
    ItemPromotionPreview,
    "list_price" | "discount_amount" | "discount_percent" | "compare_at_price" | "over_half_warning" | "below_cost_warning"
  > = {
    list_price: listDigits,
    discount_amount: String(diff),
    discount_percent: pct,
    compare_at_price:
      original.compare_at_price && normalizeMoneyDigits(original.compare_at_price) && BigInt(normalizeMoneyDigits(original.compare_at_price)!) > saleVal
        ? original.compare_at_price
        : null,
    over_half_warning: overHalf,
  };
  // Chỉ giữ `below_cost_warning` nếu chính bản ghi máy chủ trả có khoá này và giá không cao hơn bản gốc (hạ giá hơn giá đã dưới vốn thì vẫn dưới vốn; không tự đoán chiều ngược).
  if ("below_cost_warning" in original && original.below_cost_warning === true && origSale && saleVal <= BigInt(origSale)) {
    out.below_cost_warning = true;
  }
  return out;
}

// ---------------------------------------------------------------- cảnh báo & nhắc (không chặn lưu)

export type PromotionWarnings = {
  overHalf: string | null;
  belowCost: string | null;
};

/**
 * Đọc câu nhắc từ phản hồi máy chủ (CR-5-AC10, CR-6-AC1..AC4):
 * - `overHalf`: giảm > 50% giá niêm yết.
 * - `belowCost`: CHỈ hiện khi phản hồi thật sự CÓ khoá `below_cost_warning` và giá trị là `true`.
 */
export function promotionWarningsOf(
  preview: Pick<ItemPromotionPreview, "over_half_warning" | "below_cost_warning"> | null | undefined,
): PromotionWarnings {
  if (!preview) return { overHalf: null, belowCost: null };
  const overHalf = preview.over_half_warning === true ? PM.overHalfWarning : null;
  const belowCost = "below_cost_warning" in preview && preview.below_cost_warning === true ? PM.belowCostWarning : null;
  return { overHalf, belowCost };
}

/**
 * CR-7-AC7 (02b §6.2): tại hộp Đặt giá mới (`SetPriceModal`), khi món có kỳ `running`
 * mà giá niêm yết mới ≤ giá khuyến mãi đang chạy thì hiện câu nhắc (không chặn lưu).
 */
export function listPriceBelowRunningPromoWarning(
  newListRateRaw: string,
  promotions: readonly Pick<ItemPromotion, "sale_price" | "status">[],
): string | null {
  const parsed = parseSalePrice(newListRateRaw);
  if (parsed.kind !== "ok") return null;
  const nextVal = BigInt(parsed.digits);
  for (const promo of promotions) {
    if (promo.status !== "running") continue;
    const promoDigits = normalizeMoneyDigits(promo.sale_price);
    if (promoDigits && nextVal <= BigInt(promoDigits)) {
      return PM.listPriceBelowPromoWarning;
    }
  }
  return null;
}

// ---------------------------------------------------------------- kết thúc sớm (L7, CR-5-AC14, AC15)

export type EndPromotionDraft = {
  endReason: "" | PromotionEndReason;
  endReasonNote: string;
};

export type EndPromotionErrors = Partial<Record<keyof EndPromotionDraft, string>>;

export function validateEndPromotion(draft: EndPromotionDraft): EndPromotionErrors {
  const e: EndPromotionErrors = {};
  if (!draft.endReason) e.endReason = PM.endReasonRequired;
  if (draft.endReason === "other" && !draft.endReasonNote.trim()) {
    e.endReasonNote = PM.endReasonNoteRequired;
  }
  if (draft.endReasonNote.length > 200) {
    e.endReasonNote = PM.endReasonNoteTooLong;
  } else if (hasLongDigitRun(draft.endReasonNote)) {
    e.endReasonNote = PM.endReasonNoteDigits;
  }
  return e;
}

export function asOnPromotionFilter(value: string): string {
  return value === "1" ? "1" : "";
}
