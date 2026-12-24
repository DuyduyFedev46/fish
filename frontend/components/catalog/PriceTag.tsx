import { formatPriceVnd } from "@/lib/format";
import type { Money, SaleUnit } from "@/lib/types";
import { cx } from "../ui/cx";
import s from "./PriceTag.module.css";

export interface PriceTagProps {
  /** Chuỗi số nguyên đồng; `null` hoặc rỗng khi món "Sắp có" chưa mở bán (CR-11). */
  amount: Money | null;
  /** null: không hiện đơn vị. */
  unit?: SaleUnit | null;
  size?: "card" | "rail" | "detail" | "meta" | "total" | "line" | "suggest";
  /** accent: màu nhấn (tổng tiền, giá chi tiết). muted: hết hàng, đơn đã huỷ. */
  tone?: "default" | "accent" | "muted";
  /** Có thì hiện giá cũ gạch ngang. */
  previousAmount?: Money;
  /**
   * "changed" (mặc định, giỏ hàng báo đổi giá): `<del>cũ</del> → mới / đv`.
   * "compare" (khuyến mãi CR-7, CR-8): `mới / đv` đậm đứng trước, `<del>cũ</del>` và `−X%` (hoặc nhãn Hot deal) đi kèm.
   */
  previousKind?: "changed" | "compare";
  /** Phần trăm giảm nguyên dương từ API (`discount_percent`, CR-7-AC2). */
  discountPercent?: number | null;
  /** Hiện nhãn "Hot deal" khi món đang khuyến mãi nhưng không có giá gạch (CR-7-AC4). */
  hotDealBadge?: boolean;
}

const DEFAULT_TONE: Record<NonNullable<PriceTagProps["size"]>, "default" | "accent"> = {
  card: "default",
  rail: "default",
  detail: "accent",
  meta: "default",
  total: "accent",
  line: "default",
  suggest: "default",
};

/** Giá theo đơn vị: "278.000đ / kg" hoặc "450.000đ / combo". Giá thẻ màu ink; giá chi tiết và tổng tiền màu nhấn. */
export default function PriceTag({
  amount,
  unit = null,
  size = "card",
  tone,
  previousAmount,
  previousKind = "changed",
  discountPercent,
  hotDealBadge = false,
}: PriceTagProps) {
  const effective = tone ?? DEFAULT_TONE[size];
  if (amount === null || amount === "") {
    if (size === "suggest") {
      return (
        <span className={cx(s.price, s.suggest, s.muted)}>
          <span className={s.unit}>Sắp có</span>
        </span>
      );
    }
    return null;
  }
  const prevFormatted = previousAmount ? formatPriceVnd(previousAmount) : null;
  const hasPrev = Boolean(prevFormatted && prevFormatted !== "—");

  if (previousKind === "compare") {
    const pct = hasPrev && typeof discountPercent === "number" && discountPercent > 0 ? discountPercent : null;
    const showBadgeOnly = !hasPrev && hotDealBadge;
    return (
      <span className={cx(s.price, s.compare, s[size], s[effective], "num")}>
        <span className={s.primary}>
          <span className={s.amount}>{formatPriceVnd(amount)}</span>
          {unit ? <span className={s.unit}>/ {unit}</span> : null}
        </span>
        {hasPrev || pct || showBadgeOnly ? (
          <span className={s.compareMeta}>
            {hasPrev ? (
              <del className={s.oldCompare}>
                <span className="visually-hidden">Giá cũ </span>
                {prevFormatted}
              </del>
            ) : null}
            {pct ? <span className={s.discountBadge}>−{pct}%</span> : null}
            {showBadgeOnly ? <span className={s.hotBadge}>Hot deal</span> : null}
          </span>
        ) : null}
      </span>
    );
  }

  return (
    <span className={cx(s.price, s[size], s[effective], "num")}>
      {hasPrev ? (
        <>
          <del className={s.old}>
            <span className="visually-hidden">Giá cũ </span>
            {prevFormatted}
          </del>
          <span className={s.arrow} aria-hidden="true">
            →
          </span>
          <span className="visually-hidden">Giá mới </span>
        </>
      ) : null}
      <span className={s.amount}>{formatPriceVnd(amount)}</span>
      {unit ? <span className={s.unit}>/ {unit}</span> : null}
    </span>
  );
}
