import type { CatalogItem } from "@/lib/types";
import { parseQtyRule } from "@/lib/quantity";
import type { ProductCardItem } from "@/components/catalog/ProductCard";
import { isComingSoon, promotionEndsLabel } from "./catalogView";
import { groupIconOf } from "./groupIcon";

/** Dữ liệu catalog -> dữ liệu thẻ trình bày. Số kg tồn không có trong catalog nên không thể lọt vào thẻ. */
export function toCardItem(it: CatalogItem): ProductCardItem {
  const comingSoon = isComingSoon(it);
  const rule = parseQtyRule(it.min_qty, it.qty_step, it.unit);
  const hotDeal = !comingSoon && Boolean(it.is_hot_deal);
  return {
    itemCode: it.item_code,
    name: it.name,
    unit: it.unit,
    price: comingSoon ? null : it.price,
    availability: comingSoon ? "coming_soon" : "available",
    compareAtPrice: comingSoon ? null : (it.compare_at_price ?? null),
    discountPercent: comingSoon ? null : (it.discount_percent ?? null),
    isHotDeal: hotDeal,
    promotionEndsText: hotDeal ? promotionEndsLabel(it.promotion_ends_at) : null,
    stockLevel: comingSoon ? "out" : it.stock_level,
    shortNote: it.short_note,
    image: it.image,
    group: groupIconOf(it.group.slug, it.item_type),
    isCombo: it.item_type === "BUNDLE" && it.unit === "combo",
    minQty: rule.minQty,
    qtyStep: rule.step,
  };
}

export const itemHref = (code: string) => `/shop/item/?code=${encodeURIComponent(code)}`;
