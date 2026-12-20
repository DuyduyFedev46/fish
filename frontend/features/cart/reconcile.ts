/**
 * So giỏ trong trình duyệt với catalog hiện hành (SHOP-2-06): đổi giá, món hết, số lượng lẻ từ Shop cũ.
 * File thuần TypeScript, chỉ import lib/quantity (test bằng `scripts/test-cart-reconcile.mjs`).
 */
import { isValidQty, parseQtyRule, snapUp, type QtyRule } from "@/lib/quantity";

/** Tên hiện cho món có mã không còn trong danh mục (giỏ bị sửa tay); không hiện mã thô làm tên (TD-06). */
export const MISSING_ITEM_NAME = "Món không còn bán";

export type ReconcileEntry = { item_code: string; name: string; unit: "kg" | "combo"; price: string; qty: number };
export type ReconcileItem = {
  item_code: string;
  price: string;
  compare_at_price?: string | null;
  stock_level: "in" | "low" | "out";
  min_qty: string;
  qty_step: string;
  unit: "kg" | "combo";
};

export type ReconciledLine = {
  entry: ReconcileEntry;
  /** Số lượng đã làm tròn lên mức hợp lệ. */
  qty: number;
  qtyAdjusted: boolean;
  status: "ok" | "price-changed" | "out";
  /** Giá hiện hành (giá lúc thêm nếu chưa có catalog). */
  unitPrice: string;
  /** Giá cũ lúc thêm vào giỏ khi `status === "price-changed"`. */
  previousUnitPrice?: string;
  /** Giá gạch niêm yết của món đang khuyến mãi khi `status === "ok"` (CR-8-AC1). */
  compareAtUnitPrice?: string;
  rule: QtyRule;
};

export type Reconciled = {
  lines: ReconciledLine[];
  adjustedCount: number;
  outCount: number;
  priceChangedCount: number;
  /** Tạm tính các món còn hàng theo giá hiện hành (số nguyên đồng). */
  subtotal: number;
};

/**
 * `catalog` null = chưa so được giá (đang tải hoặc lỗi): giữ giá cũ, chỉ chỉnh số lượng.
 * Món không còn trong catalog (ngưng bán, mất giá) coi như đã hết.
 */
export function reconcileCart(entries: ReconcileEntry[], catalog: ReconcileItem[] | null): Reconciled {
  const byCode = new Map((catalog ?? []).map((i) => [i.item_code, i]));
  let adjustedCount = 0;
  let outCount = 0;
  let priceChangedCount = 0;
  let subtotal = 0;

  const lines = entries.map((entry): ReconciledLine => {
    const item = byCode.get(entry.item_code);
    const rule = item ? parseQtyRule(item.min_qty, item.qty_step, item.unit) : parseQtyRule(undefined, undefined, entry.unit);
    const qty = isValidQty(entry.qty, rule) ? entry.qty : snapUp(entry.qty, rule);
    const qtyAdjusted = qty !== entry.qty;
    if (qtyAdjusted) adjustedCount += 1;

    let status: ReconciledLine["status"] = "ok";
    let unitPrice = entry.price;
    let previousUnitPrice: string | undefined;
    let compareAtUnitPrice: string | undefined;
    let shown = entry;
    if (catalog) {
      if (!item || item.stock_level === "out") {
        status = "out";
        if (!item) shown = { ...entry, name: MISSING_ITEM_NAME };
      } else {
        unitPrice = item.price;
        if (Number(item.price) !== Number(entry.price)) {
          status = "price-changed";
          previousUnitPrice = entry.price;
        } else if (item.compare_at_price && Number(item.compare_at_price) > Number(item.price)) {
          compareAtUnitPrice = item.compare_at_price;
        }
      }
    }
    if (status === "out") outCount += 1;
    else subtotal += Math.round((Number(unitPrice) || 0) * qty);
    if (status === "price-changed") priceChangedCount += 1;
    return { entry: shown, qty, qtyAdjusted, status, unitPrice, previousUnitPrice, compareAtUnitPrice, rule };
  });

  return { lines, adjustedCount, outCount, priceChangedCount, subtotal };
}

/**
 * GUI-12: số lượng làm tròn chỉ được ghi vào giỏ đã lưu khi đã có catalog thật (`catalogReady`).
 * Chưa có catalog (đang tải hoặc lỗi mạng) thì giỏ giữ nguyên, kẻo ghi đè theo luật dự phòng.
 * Trả danh sách [mã món, số lượng mới], hoặc null khi không có gì để ghi.
 */
export function qtyFixesToPersist(result: Reconciled, catalogReady: boolean): [string, number][] | null {
  if (!catalogReady || result.adjustedCount === 0) return null;
  return result.lines.map((l) => [l.entry.item_code, l.qty]);
}
