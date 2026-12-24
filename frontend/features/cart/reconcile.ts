/**
 * So giỏ trong trình duyệt với catalog hiện hành (SHOP-2-06): đổi giá, món hết, số lượng lẻ từ Shop cũ.
 * File thuần TypeScript, chỉ import lib/quantity (test bằng `scripts/test-cart-reconcile.mjs`).
 */
import { isValidQty, parseQtyRule, snapUp, type QtyRule } from "@/lib/quantity";

/** Tên hiện cho món có mã không còn trong danh mục (giỏ bị sửa tay); không hiện mã thô làm tên (TD-06). */
export const MISSING_ITEM_NAME = "Món không còn bán";

export type ReconcileEntry = { item_code: string; name: string; unit: string; price: string; qty: number };
export type ReconcileItem = {
  item_code: string;
  price: string | null;
  compare_at_price?: string | null;
  availability?: "available" | "coming_soon";
  stock_level: "in" | "low" | "out";
  min_qty: string;
  qty_step: string;
  unit: string;
};

export type ReconciledLine = {
  entry: ReconcileEntry;
  /** Số lượng đã làm tròn lên mức hợp lệ. */
  qty: number;
  qtyAdjusted: boolean;
  status: "ok" | "price-changed" | "out" | "coming-soon";
  /** Giá hiện hành (giá lúc thêm nếu chưa có catalog hoặc món Sắp có). */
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
  /** Tổng số dòng không đặt được lúc này (hết hàng hoặc chuyển sang "Sắp có"). */
  outCount: number;
  /** Số dòng chuyển sang trạng thái "Sắp có, chưa nhận đặt" (CR-11-AC5). */
  comingSoonCount: number;
  priceChangedCount: number;
  /** Tạm tính các món còn hàng đang bán theo giá hiện hành (số nguyên đồng). */
  subtotal: number;
};

/**
 * `catalog` null = chưa so được giá (đang tải hoặc lỗi): giữ giá cũ, chỉ chỉnh số lượng.
 * Món không còn trong catalog coi như đã hết; món chuyển sang "Sắp có" đánh dấu `coming-soon` và không tính tạm tính (CR-11-AC5).
 */
export function reconcileCart(entries: ReconcileEntry[], catalog: ReconcileItem[] | null): Reconciled {
  const byCode = new Map((catalog ?? []).map((i) => [i.item_code, i]));
  let adjustedCount = 0;
  let outCount = 0;
  let comingSoonCount = 0;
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
      if (!item) {
        status = "out";
        shown = { ...entry, name: MISSING_ITEM_NAME };
      } else {
        if (item.unit && item.unit !== entry.unit) {
          shown = { ...entry, unit: item.unit };
        }
        if (item.availability === "coming_soon" || item.price === null) {
          status = "coming-soon";
        } else if (item.stock_level === "out") {
          status = "out";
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
    }
    if (status === "out" || status === "coming-soon") {
      outCount += 1;
      if (status === "coming-soon") comingSoonCount += 1;
    } else {
      subtotal += Math.round((Number(unitPrice) || 0) * qty);
    }
    if (status === "price-changed") priceChangedCount += 1;
    return { entry: shown, qty, qtyAdjusted, status, unitPrice, previousUnitPrice, compareAtUnitPrice, rule };
  });

  return { lines, adjustedCount, outCount, comingSoonCount, priceChangedCount, subtotal };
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
