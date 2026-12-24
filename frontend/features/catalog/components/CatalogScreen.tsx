"use client";

import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { getCatalog } from "@/lib/api";
import { formatQty } from "@/lib/quantity";
import type { CatalogResponse, GroupIcon, ItemImage } from "@/lib/types";
import ShopFrame from "@/components/ShopFrame";
import { useHotline } from "@/components/useHotline";
import { groupHref, contactTarget } from "@/components/shopLinks";
import ProductCard from "@/components/catalog/ProductCard";
import SideFilter from "@/components/catalog/SideFilter";
import SortControl, { type SortValue } from "@/components/catalog/SortControl";
import SearchBox from "@/components/search/SearchBox";
import CartBar from "@/components/cart/CartBar";
import MiniCart from "@/components/cart/MiniCart";
import RemoveItemDialog from "@/components/cart/RemoveItemDialog";
import Breadcrumb from "@/components/ui/Breadcrumb";
import Chip from "@/components/ui/Chip";
import EmptyState from "@/components/ui/EmptyState";
import ErrorState from "@/components/ui/ErrorState";
import Icon from "@/components/ui/Icon";
import { ChipRowSkeleton, ProductCardSkeleton } from "@/components/ui/Skeleton";
import { cx } from "@/components/ui/cx";
import { useCartActions } from "@/features/cart/useCartActions";
import { itemHref, toCardItem } from "../cardItem";
import {
  HOT_DEAL_INTRO,
  HOT_DEAL_LABEL,
  HOT_DEAL_NAV_KEY,
  HOT_DEAL_PARAM,
  activeRootGroupSlug,
  childGroupsOf,
  emptyCatalogSuggestions,
  filterAndSort,
  groupImageMap,
  hotDealRepresentativeImage,
  resolveCatalogQuery,
  rulesText,
  topLevelGroups,
} from "../catalogView";
import { groupIconOf } from "../groupIcon";
import { useSearchSuggest } from "../useSearchSuggest";
import s from "./CatalogScreen.module.css";

const SORTS: SortValue[] = ["default", "price_asc", "price_desc"];

/** Danh mục `/shop/` (A2, CR-2, CR-4): lọc cây nhóm 2 cấp, sắp xếp, tìm, thêm theo bước. */
export default function CatalogScreen() {
  const router = useRouter();
  const params = useSearchParams();
  const q = params.get("q") ?? "";
  const group = params.get("group") ?? "";
  const type = params.get("type") === "combo" ? "combo" : "";
  const deal = params.get("deal") ?? "";
  const sortParam = params.get("sort") as SortValue | null;
  const sort: SortValue = sortParam && SORTS.includes(sortParam) ? sortParam : "default";
  const focusSearch = params.get("focus") === "search";

  const [catalog, setCatalog] = useState<CatalogResponse | null>(null);
  const [state, setState] = useState<"loading" | "ready" | "error">("loading");
  const [retrying, setRetrying] = useState(false);
  const headingRef = useRef<HTMLHeadingElement>(null);
  const { hotline } = useHotline();
  const search = useSearchSuggest();
  const actions = useCartActions();
  const { cart } = actions;

  const load = useCallback((fresh: boolean) => {
    return getCatalog({ fresh })
      .then((c) => {
        setCatalog(c);
        setState("ready");
        return true;
      })
      .catch(() => {
        setState("error");
        return false;
      });
  }, []);

  useEffect(() => {
    load(false);
  }, [load]);

  // Có CartBar thì thanh đáy và Toast phải nhường chỗ.
  const showBar = cart.lineCount > 0;
  useEffect(() => {
    if (!showBar) return;
    document.body.dataset.cartBar = "1";
    return () => {
      delete document.body.dataset.cartBar;
    };
  }, [showBar]);

  async function retry() {
    setRetrying(true);
    const ok = await load(true);
    setRetrying(false);
    if (ok) headingRef.current?.focus();
  }

  const allGroups = useMemo(() => catalog?.groups ?? [], [catalog?.groups]);
  const hotDealCount = catalog?.hot_deal_count ?? 0;
  const { currentSlug, redirectHref } = useMemo(
    () => resolveCatalogQuery(state === "ready" ? allGroups : null, { q, group, type, deal, sort }),
    [state, allGroups, q, group, type, deal, sort]
  );

  // CR-4-AC2: link cũ `/shop/?type=combo` chuyển về `/shop/?group=combo` khi có mục `combo`.
  useEffect(() => {
    if (redirectHref) router.replace(redirectHref);
  }, [redirectHref, router]);

  const items = useMemo(() => catalog?.items ?? [], [catalog?.items]);
  const isHotDeal = currentSlug === HOT_DEAL_NAV_KEY;
  const currentGroup = useMemo(
    () => (isHotDeal ? undefined : allGroups.find((g) => g.slug === currentSlug)),
    [allGroups, currentSlug, isHotDeal]
  );
  const unknownGroup = Boolean(currentSlug) && !isHotDeal && !currentGroup && state === "ready";
  const visible = useMemo(
    () =>
      unknownGroup
        ? []
        : filterAndSort(items, {
            q,
            group: isHotDeal ? "" : currentSlug,
            deal: isHotDeal ? HOT_DEAL_PARAM : "",
            sort,
          }),
    [items, q, currentSlug, isHotDeal, sort, unknownGroup]
  );

  const topGroups = useMemo(() => topLevelGroups(allGroups), [allGroups]);
  const rootSlug = useMemo(() => activeRootGroupSlug(allGroups, currentSlug), [allGroups, currentSlug]);
  const activeRoot = useMemo(() => topGroups.find((g) => g.slug === rootSlug), [topGroups, rootSlug]);
  const childChips = useMemo(() => (rootSlug ? childGroupsOf(allGroups, rootSlug) : []), [allGroups, rootSlug]);
  const parentGroup = useMemo(
    () => (currentGroup?.parent_slug ? allGroups.find((g) => g.slug === currentGroup.parent_slug) : undefined),
    [allGroups, currentGroup]
  );

  const heading = q
    ? `Kết quả cho “${q}”`
    : isHotDeal
      ? HOT_DEAL_LABEL
      : currentGroup
        ? currentGroup.name
        : unknownGroup
          ? "Không tìm thấy nhóm hàng"
          : "Tất cả hải sản";
  const groupDescription = !q
    ? isHotDeal
      ? visible.length > 0
        ? HOT_DEAL_INTRO
        : ""
      : (currentGroup?.description?.trim() ?? "")
    : "";

  const hrefWith = (next: Record<string, string>) => {
    const sp = new URLSearchParams();
    const merged = { q, sort: sort === "default" ? "" : sort, ...next };
    for (const [k, v] of Object.entries(merged)) if (v) sp.set(k, v);
    const qs = sp.toString();
    return qs ? `/shop/?${qs}` : "/shop/";
  };
  const groupLink = (slug: string) => hrefWith({ group: slug, deal: "" });
  const hotDealLink = hrefWith({ group: "", deal: HOT_DEAL_PARAM });

  function changeSort(v: SortValue) {
    router.replace(
      hrefWith(
        isHotDeal
          ? { group: "", deal: HOT_DEAL_PARAM, sort: v === "default" ? "" : v }
          : { group: currentSlug, deal: "", sort: v === "default" ? "" : v }
      )
    );
  }

  const groupChips = useMemo(
    () => [
      { key: "all", slug: "", label: "Tất cả", isHot: false },
      ...(hotDealCount > 0
        ? [{ key: HOT_DEAL_NAV_KEY, slug: HOT_DEAL_NAV_KEY, label: HOT_DEAL_LABEL, isHot: true }]
        : []),
      ...topGroups.map((g) => ({ key: g.slug, slug: g.slug, label: g.name, isHot: false })),
    ],
    [topGroups, hotDealCount]
  );
  const groupImages = useMemo(
    () => groupImageMap(items, ["", ...topGroups.map((g) => g.slug)]),
    [items, topGroups]
  );
  const hotDealImage = useMemo(() => hotDealRepresentativeImage(items), [items]);
  const busy = state === "loading";
  const miniLines = cart.lines.map((l) => {
    const it = items.find((i) => i.item_code === l.item_code);
    return {
      itemCode: l.item_code,
      name: l.name,
      qtyText: `${formatQty(l.qty)} ${l.unit}`,
      amount: String(Math.round(l.qty * (Number(l.price) || 0))),
      group: groupIconOf(it?.group.slug ?? "", it?.item_type ?? (l.unit !== "kg" ? "BUNDLE" : "SIMPLE")),
      image: it?.image,
    };
  });

  const crumbs = [
    { label: "Trang chủ", href: "/" },
    { label: "Hàng đang có", href: currentGroup || isHotDeal || q ? "/shop/" : undefined },
    ...(parentGroup ? [{ label: parentGroup.name, href: groupLink(parentGroup.slug) }] : []),
    ...(isHotDeal
      ? [{ label: HOT_DEAL_LABEL }]
      : currentGroup
        ? [{ label: currentGroup.name }]
        : q
          ? [{ label: `Tìm “${q}”` }]
          : []),
  ];

  // CR-2-AC6, CR-4-AC3, CR-7-AC10: trang trống gợi ý Hot deal (nếu có) + các mục cấp 1 hiện có và nút liên hệ.
  const emptyAction = {
    suggestions: emptyCatalogSuggestions(topGroups, hotDealCount).map(({ label, href }) => ({ label, href })),
    contactHref: contactTarget(hotline),
  };

  return (
    <ShopFrame header="sticky" footer="full" bottomNav currentGroupSlug={currentSlug || undefined}>
      <div className={s.page} aria-busy={busy || undefined}>
        <div className={s.mobileSearch}>
          <SearchBox key={q} variant="page" defaultValue={q} placeholder="Tìm cá, tôm, mực…" autoFocus={focusSearch} {...search} />
        </div>

        <nav className={s.chips} aria-label="Danh mục">
          {busy ? (
            <ChipRowSkeleton />
          ) : (
            groupChips.map((g) => (
              <CatalogCategoryChip
                key={g.key}
                label={g.label}
                href={g.isHot ? hotDealLink : groupLink(g.slug)}
                icon={g.isHot ? "combo" : groupIconOf(g.slug || "combo")}
                image={g.isHot ? hotDealImage : (groupImages[g.slug] ?? null)}
                selected={g.isHot ? isHotDeal : g.slug ? g.slug === rootSlug : currentSlug === ""}
                isCurrentPage={g.isHot ? isHotDeal : (g.slug || "") === currentSlug}
              />
            ))
          )}
        </nav>

        {!busy && activeRoot && childChips.length > 0 ? (
          <nav className={s.subChips} aria-label={`Mục con ${activeRoot.name}`}>
            {childChips.map((child) => (
              <Chip
                key={child.slug}
                label={child.name}
                href={groupLink(child.slug)}
                selected={child.slug === currentSlug}
              />
            ))}
          </nav>
        ) : null}

        <div className={s.container}>
          <div className={s.crumbs}>
            <Breadcrumb items={crumbs} />
          </div>
          <div className={s.layout}>
            {!busy && state === "ready" ? (
              <div className={s.side}>
                <SideFilter
                  currentSlug={currentSlug || "all"}
                  rulesText={rulesText(items)}
                  groups={[
                    { slug: "all", label: "Tất cả hải sản", count: items.length, href: groupLink("") },
                    ...(hotDealCount > 0
                      ? [
                          {
                            slug: HOT_DEAL_NAV_KEY,
                            label: HOT_DEAL_LABEL,
                            count: hotDealCount,
                            href: hotDealLink,
                          },
                        ]
                      : []),
                    ...topGroups.map((g) => ({
                      slug: g.slug,
                      label: g.name,
                      count: g.item_count,
                      href: groupLink(g.slug),
                      children: childGroupsOf(allGroups, g.slug).map((c) => ({
                        slug: c.slug,
                        label: c.name,
                        count: c.item_count,
                        href: groupLink(c.slug),
                      })),
                    })),
                  ]}
                />
              </div>
            ) : null}
            <div className={s.content}>
              <div className={s.headRow}>
                <div className={s.headText}>
                  <h1 ref={headingRef} tabIndex={-1} className={s.title}>
                    {heading}
                    {state === "ready" && !unknownGroup ? <span className={s.titleCount}> · {visible.length} món</span> : null}
                  </h1>
                  {state === "ready" && groupDescription ? (
                    <p className={s.groupDescription}>{groupDescription}</p>
                  ) : null}
                </div>
                {state === "ready" ? <SortControl value={sort} onChange={changeSort} resultCount={visible.length} /> : null}
              </div>

              {busy ? (
                <>
                  <span className="visually-hidden" role="status">
                    Đang tải hàng
                  </span>
                  <div className={s.grid}>
                    <ProductCardSkeleton count={6} />
                  </div>
                </>
              ) : state === "error" ? (
                <ErrorState
                  hotline={hotline}
                  title="Chưa tải được hàng"
                  description="Kiểm tra kết nối mạng rồi thử lại"
                  onRetry={retry}
                  retrying={retrying}
                />
              ) : visible.length === 0 ? (
                <EmptyState
                  icon="search"
                  title={
                    q
                      ? `Không tìm thấy “${q}”`
                      : isHotDeal
                        ? "Hiện chưa có món Hot deal"
                        : unknownGroup
                          ? "Không tìm thấy nhóm hàng này"
                          : "Nhóm này chưa có món"
                  }
                  description="Thử từ khoá khác hoặc xem các nhóm hàng bên dưới"
                  {...emptyAction}
                />
              ) : (
                <ul className={s.grid} aria-label="Danh sách sản phẩm">
                  {visible.map((it) => (
                    <li key={it.item_code} className={s.cell}>
                      <ProductCard
                        item={toCardItem(it)}
                        variant="grid"
                        href={itemHref(it.item_code)}
                        hotline={hotline}
                        quantityInCart={actions.qtyOf(it.item_code)}
                        onAdd={(qty) => actions.add(it, qty)}
                        onChangeQty={(qty) => actions.change(it, qty)}
                        onRequestRemove={() => actions.askRemove(it)}
                      />
                    </li>
                  ))}
                </ul>
              )}
            </div>
          </div>
        </div>
      </div>

      <div className="visually-hidden" role="status" aria-live="polite">
        {actions.live}
      </div>
      {showBar ? <CartBar itemCount={cart.lineCount} subtotal={String(Math.round(cart.totalAmount))} /> : null}
      <MiniCart
        open={actions.miniOpen}
        onClose={actions.closeMini}
        lines={miniLines}
        itemCount={cart.lineCount}
        subtotal={String(Math.round(cart.totalAmount))}
      />
      <RemoveItemDialog item={actions.pendingView} onKeep={actions.keep} onRemove={actions.confirmRemove} />
    </ShopFrame>
  );
}

/** Ô mục danh mục cấp 1 ở đầu trang `/shop/`: hiện ảnh đại diện món (hoặc khung icon dự phòng) kèm tên mục. */
function CatalogCategoryChip({
  label,
  href,
  icon,
  image,
  selected,
  isCurrentPage,
}: {
  label: string;
  href: string;
  icon: GroupIcon;
  image: ItemImage | null;
  selected: boolean;
  isCurrentPage: boolean;
}) {
  const src = image?.urls?.thumb || image?.urls?.card || image?.urls?.detail || "";
  const [broken, setBroken] = useState(false);

  useEffect(() => {
    setBroken(false);
  }, [src]);

  const showImage = Boolean(src) && !broken;

  return (
    <Link
      href={href}
      className={cx(s.catChip, selected && s.catChipSelected)}
      aria-label={label}
      aria-current={isCurrentPage ? "page" : undefined}
    >
      <span className={cx(s.catThumb, showImage && s.catThumbHasImg)}>
        {showImage ? (
          <img
            src={src}
            alt={image?.alt || label}
            loading="lazy"
            className={s.catThumbImg}
            onError={() => setBroken(true)}
          />
        ) : (
          <Icon name={icon} size={18} strokeWidth={1.6} />
        )}
      </span>
      <span className={s.catChipLabel}>{label}</span>
    </Link>
  );
}
