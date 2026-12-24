import type { ItemAvailability, StockLevel } from "@/lib/types";
import Icon from "../ui/Icon";
import { cx } from "../ui/cx";
import s from "./StockBadge.module.css";

export interface StockBadgeProps {
  /** Chỉ nhận mức tồn từ `stock_level`. Không có prop nào nhận số kg (BR-BH-23). */
  level: StockLevel;
  /** Trạng thái mở bán từ `availability` (CR-11): `"coming_soon"` hiện nhãn "Sắp có" thay cho mức tồn. */
  availability?: ItemAvailability;
  /** overlay: nhãn trên ảnh (chỉ "Sắp hết", "Hết hàng", "Sắp có"). inline: dưới tên/giá, hiện cả "Còn hàng". */
  placement?: "overlay" | "inline";
  size?: "sm" | "md";
}

const LABEL: Record<StockLevel, string> = {
  in: "Còn hàng",
  low: "Sắp hết",
  out: "Hết hàng",
};

/** Nhãn mức tồn hoặc sắp mở bán: Còn hàng, Sắp hết, Hết hàng, Sắp có. Chữ luôn hiện (không chỉ màu). Không bấm được. */
export default function StockBadge({
  level,
  availability = "available",
  placement = "overlay",
  size = "sm",
}: StockBadgeProps) {
  const iconSize = placement === "inline" ? 14 : size === "md" ? 14 : 12;
  if (availability === "coming_soon") {
    return (
      <span className={cx(s.badge, s[placement], s[size], s.low)}>
        <Icon name="clock" size={iconSize} strokeWidth={2} />
        Sắp có
      </span>
    );
  }
  if (placement === "overlay" && level === "in") return null;
  const icon = level === "in" ? "check" : level === "low" ? "hourglass" : "ban";
  return (
    <span className={cx(s.badge, s[placement], s[size], s[level])}>
      <Icon name={icon} size={iconSize} strokeWidth={2} />
      {LABEL[level]}
    </span>
  );
}
