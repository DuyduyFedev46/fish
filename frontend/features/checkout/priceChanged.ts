/**
 * Xử lý thuần cho luồng so giá lúc đặt hàng (`items[].expected_rate` và lỗi `400 PRICE_CHANGED`, CR-8, 02b §3.2 & §6.1).
 * Không đọc DOM hay storage; test bằng `scripts/test-cart-reconcile.mjs`.
 */
import { formatPriceVnd } from "@/lib/format";
import { qtyToApiString } from "@/lib/quantity";
import {
  ApiError,
  type CreateOrderItemInput,
  type Money,
  type PriceChangedErrorData,
  type PriceChangedReason,
  type SaleUnit,
} from "@/lib/types";

export type OrderableCartLine = {
  item_code: string;
  name: string;
  unit: SaleUnit;
  price: Money;
  qty: number;
};

export type ParsedPriceChangedItem = {
  itemCode: string;
  name: string;
  unit: SaleUnit;
  oldPrice: Money;
  newPrice: Money;
  reason: PriceChangedReason;
  message: string;
};

export type ParsedPriceChanged = {
  detail: string;
  lines: ParsedPriceChangedItem[];
  newTotal: Money;
};

/** Dựng mảng `items` gửi `POST /api/shop/orders/` kèm `expected_rate` nguyên đồng mà khách đang thấy (CR-8, 02b §3.2). */
export function buildOrderItemsWithExpectedRate(
  lines: Pick<OrderableCartLine, "item_code" | "qty" | "price">[]
): CreateOrderItemInput[] {
  return lines.map((l) => ({
    item_code: l.item_code,
    qty: qtyToApiString(l.qty),
    expected_rate: String(Math.max(0, Math.round(Number(l.price) || 0))),
  }));
}

function buildPriceChangedLineMessage(
  name: string,
  unit: SaleUnit,
  oldPrice: Money,
  newPrice: Money,
  reason: PriceChangedReason
): string {
  if (reason === "PROMOTION_ENDED") {
    return `Giá món ${name} đã đổi vì Hot deal kết thúc lúc 23:59.`;
  }
  return `Giá món ${name} vừa đổi từ ${formatPriceVnd(oldPrice)} sang ${formatPriceVnd(newPrice)} / ${unit}.`;
}

/** Tách lỗi `400 PRICE_CHANGED` thành dữ liệu hộp thoại; trả `null` nếu là lỗi khác. */
export function parsePriceChangedError(
  err: unknown,
  cartLines: OrderableCartLine[]
): ParsedPriceChanged | null {
  if (!(err instanceof ApiError) || err.code !== "PRICE_CHANGED") return null;
  const data = (err.data ?? {}) as Partial<PriceChangedErrorData>;
  const rawLines = Array.isArray(data.lines) ? data.lines : [];
  if (rawLines.length === 0) return null;

  const byCode = new Map(cartLines.map((l) => [l.item_code, l]));
  const lines: ParsedPriceChangedItem[] = rawLines.map((raw) => {
    const matched = byCode.get(raw.item_code);
    const name = matched?.name ?? raw.item_code;
    const unit: SaleUnit = matched?.unit ?? "kg";
    const reason: PriceChangedReason =
      raw.reason === "PROMOTION_ENDED" ? "PROMOTION_ENDED" : "PRICE_UPDATED";
    const oldPrice = String(raw.old_price ?? matched?.price ?? "0");
    const newPrice = String(raw.new_price ?? "0");
    return {
      itemCode: raw.item_code,
      name,
      unit,
      oldPrice,
      newPrice,
      reason,
      message: buildPriceChangedLineMessage(name, unit, oldPrice, newPrice, reason),
    };
  });

  const fallbackTotal = String(
    cartLines.reduce((sum, l) => {
      const changed = lines.find((c) => c.itemCode === l.item_code);
      const rate = Number(changed ? changed.newPrice : l.price) || 0;
      return sum + Math.round(rate * l.qty);
    }, 0)
  );

  return {
    detail: typeof data.detail === "string" && data.detail ? data.detail : "Giá một số món vừa đổi.",
    lines,
    newTotal: typeof data.new_total === "string" && data.new_total ? data.new_total : fallbackTotal,
  };
}

/** Cập nhật đơn giá các món bị lệch trong giỏ theo `newPrice` máy chủ vừa báo, giữ nguyên số lượng và món khác. */
export function applyPriceChangedToCart<T extends { item_code: string; price: Money }>(
  entries: T[],
  changedLines: Pick<ParsedPriceChangedItem, "itemCode" | "newPrice">[]
): T[] {
  const nextByCode = new Map(changedLines.map((l) => [l.itemCode, l.newPrice]));
  let touched = false;
  const next = entries.map((e) => {
    const newPrice = nextByCode.get(e.item_code);
    if (newPrice === undefined || e.price === newPrice) return e;
    touched = true;
    return { ...e, price: newPrice };
  });
  return touched ? next : entries;
}
