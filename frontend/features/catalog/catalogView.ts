import type { CatalogItem, ItemImage } from "@/lib/types";
import { formatDate, formatPriceVnd, formatTime } from "@/lib/format";
import { foldVietnamese } from "@/lib/text";
import type { SortValue } from "@/components/catalog/SortControl";

export const HOT_DEAL_PARAM = "hot";
export const HOT_DEAL_NAV_KEY = "__hot_deal__";
export const HOT_DEAL_LABEL = "Hot deal";
export const HOT_DEAL_HREF = "/shop/?deal=hot";
export const HOT_DEAL_INTRO =
  "Hot deal hôm nay: món đang giảm giá, giá áp dụng tới giờ ghi trên từng món. Số lượng có hạn.";

export type CatalogFilter = { q: string; group: string; type?: string; deal?: string; sort: SortValue };

export function isHotDealQuery(deal: string | null | undefined): boolean {
  return deal === HOT_DEAL_PARAM;
}

/** Món ở trạng thái "Sắp có" (CR-11, L8): chưa có giá bán và chưa nhận đặt. */
export function isComingSoon(item: { availability?: string | null; price?: string | null }): boolean {
  return item.availability === "coming_soon" || item.price === null;
}

/** Viết hoa chữ đầu đơn vị bán để hiện ở dòng "Đơn vị bán" trang món ("kg" -> "Kg", "hũ" -> "Hũ", 02b §6.1). */
export function capitalizeSaleUnit(unit: string): string {
  const trimmed = (unit ?? "").trim();
  if (!trimmed) return "";
  return trimmed.charAt(0).toLocaleUpperCase("vi") + trimmed.slice(1);
}

/** Món hết hàng hoặc "Sắp có" luôn xuống cuối, giữ thứ tự cũ trong từng nhóm (sắp xếp ổn định, BR-BH-23, CR-11). */
export function rankItems<T extends { stock_level: string; availability?: string | null; price?: string | null }>(
  items: T[]
): T[] {
  const unavailable = (i: T) => i.stock_level === "out" || isComingSoon(i);
  return [...items.filter((i) => !unavailable(i)), ...items.filter(unavailable)];
}

/** Món thuộc mục `groupSlug` khi thuộc trực tiếp mục đó hoặc thuộc mục con của nó (CR-2, CR-4). */
export function matchesGroup(
  item: { group: { slug: string; parent_slug?: string | null } },
  groupSlug: string
): boolean {
  if (!groupSlug) return true;
  return item.group.slug === groupSlug || (item.group.parent_slug ?? null) === groupSlug;
}

/** Chỉ giữ các mục cấp 1 (`parent_slug` là `null` hoặc vắng ở dữ liệu phẳng cũ), giữ nguyên thứ tự máy chủ trả (CR-2-AC1). */
export function topLevelGroups<T extends { parent_slug?: string | null }>(groups: T[]): T[] {
  return groups.filter((g) => !g.parent_slug);
}

/** Các mục con trực tiếp của `parentSlug`, giữ nguyên thứ tự máy chủ trả (CR-2-AC2). */
export function childGroupsOf<T extends { slug: string; parent_slug?: string | null }>(
  groups: T[],
  parentSlug: string
): T[] {
  if (!parentSlug) return [];
  return groups.filter((g) => g.parent_slug === parentSlug);
}

/** Tìm slug mục cấp 1 đang mở từ `currentSlug` (mục cha trả chính nó, mục con trả cha, không khớp trả `""`). */
export function activeRootGroupSlug(
  groups: { slug: string; parent_slug?: string | null }[],
  currentSlug: string
): string {
  if (!currentSlug || currentSlug === HOT_DEAL_NAV_KEY) return "";
  const found = groups.find((g) => g.slug === currentSlug);
  if (!found) return "";
  return found.parent_slug || found.slug;
}

/**
 * Chuẩn hoá tham số lọc trên URL `/shop/` (CR-4-AC2, CR-4-AC3, CR-7):
 * - `?type=combo` (link cũ): khi catalog có mục `combo` thì chuyển hướng sang `?group=combo` (giữ `q`, `sort`);
 *   khi không có mục `combo` thì không chuyển hướng và không lọc theo loại `BUNDLE`.
 * - `?deal=hot` (khi không lọc theo `group`): trả `currentSlug = "__hot_deal__"`; giá trị `deal` khác bị bỏ qua.
 */
export function resolveCatalogQuery(
  groups: { slug: string }[] | null | undefined,
  query: { q: string; group: string; type: string; deal?: string; sort: SortValue }
): { currentSlug: string; redirectHref: string | null } {
  if (query.type === "combo" && !query.group) {
    if (!groups) return { currentSlug: "combo", redirectHref: null };
    if (groups.some((g) => g.slug === "combo")) {
      const sp = new URLSearchParams();
      if (query.q) sp.set("q", query.q);
      sp.set("group", "combo");
      if (query.sort !== "default") sp.set("sort", query.sort);
      return { currentSlug: "combo", redirectHref: `/shop/?${sp.toString()}` };
    }
    return { currentSlug: "combo", redirectHref: null };
  }
  if (!query.group && isHotDealQuery(query.deal)) {
    return { currentSlug: HOT_DEAL_NAV_KEY, redirectHref: null };
  }
  return { currentSlug: query.group, redirectHref: null };
}

function compareHotDealRank(
  a: Pick<CatalogItem, "hot_deal_rank" | "name">,
  b: Pick<CatalogItem, "hot_deal_rank" | "name">
): number {
  const ra = typeof a.hot_deal_rank === "number" ? a.hot_deal_rank : Number.MAX_SAFE_INTEGER;
  const rb = typeof b.hot_deal_rank === "number" ? b.hot_deal_rank : Number.MAX_SAFE_INTEGER;
  return ra - rb || a.name.localeCompare(b.name, "vi");
}

function compareItemPrice(
  a: Pick<CatalogItem, "price">,
  b: Pick<CatalogItem, "price">,
  direction: "asc" | "desc"
): number {
  const aNull = a.price === null || a.price === undefined || a.price === "";
  const bNull = b.price === null || b.price === undefined || b.price === "";
  if (aNull && bNull) return 0;
  if (aNull) return 1;
  if (bNull) return -1;
  return direction === "asc" ? Number(a.price) - Number(b.price) : Number(b.price) - Number(a.price);
}

/**
 * Lọc theo từ khoá (bỏ dấu), nhóm (cha gồm cả con; CR-4: không lọc theo loại BUNDLE) hoặc mục ảo Hot deal (`?deal=hot`);
 * sắp xếp theo `hot_deal_rank` (khi ở Hot deal mặc định) hoặc theo giá (`price: null` luôn ở cuối, 02b §6.1); món hết/Sắp có luôn ở cuối.
 */
export function filterAndSort(items: CatalogItem[], f: CatalogFilter): CatalogItem[] {
  const q = foldVietnamese(f.q.trim());
  const groupSlug = f.group || (f.type === "combo" ? "combo" : "");
  const hotDealOnly = !groupSlug && isHotDealQuery(f.deal);
  let list = items.filter((i) => {
    if (hotDealOnly && (!i.is_hot_deal || isComingSoon(i))) return false;
    if (groupSlug && !matchesGroup(i, groupSlug)) return false;
    if (q && !foldVietnamese(i.name).includes(q)) return false;
    return true;
  });
  if (f.sort === "price_asc") {
    list = [...list].sort((a, b) => compareItemPrice(a, b, "asc"));
  } else if (f.sort === "price_desc") {
    list = [...list].sort((a, b) => compareItemPrice(a, b, "desc"));
  } else if (hotDealOnly) {
    list = [...list].sort(compareHotDealRank);
  }
  return rankItems(list);
}

/** Đổi ISO UTC của `promotion_ends_at` sang `"23:59 21/12"` theo giờ Việt Nam (`lib/format.ts`). */
export function formatPromotionDeadline(iso: string | null | undefined): string | null {
  if (!iso) return null;
  const time = formatTime(iso);
  const date = formatDate(iso);
  if (time === "—" || date === "—") return null;
  return `${time} ${date.slice(0, 5)}`;
}

/** Dòng hạn khuyến mãi trên thẻ và trang món: `"Đến 23:59 21/12"` (CR-7-AC2, AC4). */
export function promotionEndsLabel(iso: string | null | undefined): string | null {
  const deadline = formatPromotionDeadline(iso);
  return deadline ? `Đến ${deadline}` : null;
}

/**
 * Câu giải thích giá cũ trên trang chi tiết món (CR-7-AC3, 05-phap-ly §1.4):
 * chỉ trả khi món đang là Hot deal VÀ có `compare_at_price` hợp lệ (CR-7-AC4 không có giá gạch thì trả `null`).
 */
export function promotionDetailNote(
  item: Pick<CatalogItem, "is_hot_deal" | "compare_at_price" | "promotion_ends_at"> & {
    availability?: string | null;
    price?: string | null;
  }
): string | null {
  if (isComingSoon(item) || !item.is_hot_deal || !item.compare_at_price) return null;
  const deadline = formatPromotionDeadline(item.promotion_ends_at);
  const oldPrice = formatPriceVnd(item.compare_at_price);
  if (!deadline || oldPrice === "—") return null;
  return `Giá Hot deal áp dụng tới ${deadline}. Giá cũ ${oldPrice} là giá bán ngay trước đợt giảm.`;
}

/** Ảnh đại diện cho ô Hot deal: lấy từ món Hot deal đầu tiên có ảnh (ưu tiên còn hàng); không có thì `null` (02b §6.1). */
export function hotDealRepresentativeImage(items: CatalogItem[]): ItemImage | null {
  const hotItems = rankItems(items.filter((i) => i.is_hot_deal && !isComingSoon(i)).sort(compareHotDealRank));
  const matched = hotItems.find((i) => {
    if (!i.image) return false;
    const u = i.image.urls;
    return Boolean(u && (u.thumb || u.card || u.detail));
  });
  return matched?.image ?? null;
}

/** Danh sách chip gợi ý ở trang danh mục trống: Hot deal (khi `hotDealCount > 0`) rồi các mục cấp 1 (CR-7-AC10, 02b §6.1). */
export function emptyCatalogSuggestions(
  rootGroups: { slug: string; name: string }[],
  hotDealCount: number
): { key: string; label: string; href: string }[] {
  const list: { key: string; label: string; href: string }[] = [];
  if (hotDealCount > 0) {
    list.push({ key: HOT_DEAL_NAV_KEY, label: HOT_DEAL_LABEL, href: HOT_DEAL_HREF });
  }
  for (const g of rootGroups) {
    list.push({ key: g.slug, label: g.name, href: `/shop/?group=${encodeURIComponent(g.slug)}` });
  }
  return list;
}

/** Câu luật mua dựng từ min_qty/qty_step của catalog (không hard-code). */
export function rulesText(items: CatalogItem[]): string {
  const kg = items.find((i) => i.unit === "kg");
  const fmt = (v: string) => Number(v).toString().replace(".", ",");
  if (!kg) return "Combo tính theo combo.";
  return `Giá tính theo kg. Mua tối thiểu ${fmt(kg.min_qty)} kg, tăng từng ${fmt(kg.qty_step)} kg. Combo tính theo combo.`;
}

/**
 * Lấy ảnh đại diện cho một mục danh mục từ món đầu tiên có ảnh thuộc mục đó hoặc mục con của nó
 * (ưu tiên món còn hàng nhờ rankItems; CR-4: mục `combo` cũng lọc theo nhóm, không lấy theo loại `BUNDLE`).
 */
export function groupRepresentativeImage(items: CatalogItem[], groupSlug: string): ItemImage | null {
  const ranked = rankItems(items);
  const matched = ranked.find((i) => {
    const inGroup = groupSlug === "" || groupSlug === "all" ? true : matchesGroup(i, groupSlug);
    if (!inGroup || !i.image) return false;
    const u = i.image.urls;
    return Boolean(u && (u.thumb || u.card || u.detail));
  });
  return matched?.image ?? null;
}

/** Tạo bảng tra cứu ảnh đại diện theo danh sách `groupSlugs`. */
export function groupImageMap(items: CatalogItem[], groupSlugs?: string[]): Record<string, ItemImage | null> {
  const slugs = groupSlugs ?? Array.from(new Set(["", "all", ...items.map((i) => i.group.slug)]));
  const out: Record<string, ItemImage | null> = {};
  for (const slug of slugs) {
    out[slug] = groupRepresentativeImage(items, slug);
  }
  return out;
}
