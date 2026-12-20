import type { CatalogItem, ItemImage } from "@/lib/types";
import { foldVietnamese } from "@/lib/text";
import type { SortValue } from "@/components/catalog/SortControl";

export type CatalogFilter = { q: string; group: string; type?: string; sort: SortValue };

/** Món hết luôn xuống cuối, giữ thứ tự cũ trong từng nhóm (sắp xếp ổn định, BR-BH-23). */
export function rankItems<T extends { stock_level: string }>(items: T[]): T[] {
  return [...items.filter((i) => i.stock_level !== "out"), ...items.filter((i) => i.stock_level === "out")];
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
  if (!currentSlug) return "";
  const found = groups.find((g) => g.slug === currentSlug);
  if (!found) return "";
  return found.parent_slug || found.slug;
}

/**
 * Chuẩn hoá tham số lọc trên URL `/shop/` (CR-4-AC2, CR-4-AC3):
 * - `?type=combo` (link cũ): khi catalog có mục `combo` thì chuyển hướng sang `?group=combo` (giữ `q`, `sort`);
 *   khi không có mục `combo` thì không chuyển hướng và không lọc theo loại `BUNDLE`.
 */
export function resolveCatalogQuery(
  groups: { slug: string }[] | null | undefined,
  query: { q: string; group: string; type: string; sort: SortValue }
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
  return { currentSlug: query.group, redirectHref: null };
}

/** Lọc theo từ khoá (bỏ dấu) và nhóm (cha gồm cả con; CR-4: không lọc theo loại BUNDLE); sắp xếp theo giá; món hết luôn ở cuối. */
export function filterAndSort(items: CatalogItem[], f: CatalogFilter): CatalogItem[] {
  const q = foldVietnamese(f.q.trim());
  const groupSlug = f.group || (f.type === "combo" ? "combo" : "");
  let list = items.filter((i) => {
    if (groupSlug && !matchesGroup(i, groupSlug)) return false;
    if (q && !foldVietnamese(i.name).includes(q)) return false;
    return true;
  });
  if (f.sort === "price_asc") list = [...list].sort((a, b) => Number(a.price) - Number(b.price));
  if (f.sort === "price_desc") list = [...list].sort((a, b) => Number(b.price) - Number(a.price));
  return rankItems(list);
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
