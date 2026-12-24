"use client";

import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import { getCatalog, getCatalogItem } from "@/lib/api";
import { formatKg } from "@/lib/format";
import type { CatalogGroup, CatalogItemDetail } from "@/lib/types";
import ShopFrame from "@/components/ShopFrame";
import { useHotline } from "@/components/useHotline";
import AddToCart from "@/components/catalog/AddToCart";
import ImageFrame from "@/components/catalog/ImageFrame";
import PriceTag from "@/components/catalog/PriceTag";
import StockBadge from "@/components/catalog/StockBadge";
import MiniCart from "@/components/cart/MiniCart";
import Banner from "@/components/ui/Banner";
import Breadcrumb from "@/components/ui/Breadcrumb";
import EmptyState from "@/components/ui/EmptyState";
import ErrorState from "@/components/ui/ErrorState";
import Skeleton from "@/components/ui/Skeleton";
import { cx } from "@/components/ui/cx";
import { CART_HREF, groupHref } from "@/components/shopLinks";
import { formatQty } from "@/lib/quantity";
import { useCartActions } from "@/features/cart/useCartActions";
import { getPolicySummaries, type PolicySummaries } from "@/features/content/policySummary";
import { toCardItem } from "../cardItem";
import { capitalizeSaleUnit, isComingSoon, promotionDetailNote, promotionEndsLabel } from "../catalogView";
import { groupIconOf } from "../groupIcon";
import s from "./ItemDetailScreen.module.css";

/** Chi tiết món `/shop/item/?code=` (A3), món hết (A7), combo (A10). Khối thông tin chỉ hiện khi có chữ. */
export default function ItemDetailScreen() {
  const router = useRouter();
  const code = useSearchParams().get("code") ?? "";
  const [item, setItem] = useState<CatalogItemDetail | null>(null);
  const [groups, setGroups] = useState<CatalogGroup[]>([]);
  const [state, setState] = useState<"loading" | "ready" | "missing" | "error">("loading");
  const [retrying, setRetrying] = useState(false);
  const [policies, setPolicies] = useState<PolicySummaries | null>(null);
  const { hotline, zaloUrl } = useHotline();
  const actions = useCartActions();
  const { cart } = actions;

  const load = useCallback(() => {
    if (!code) {
      setState("missing");
      return Promise.resolve();
    }
    return getCatalogItem(code)
      .then((d) => {
        setItem(d);
        setState(d ? "ready" : "missing");
      })
      .catch(() => setState("error"));
  }, [code]);

  // Tóm tắt chính sách (SHOP-5-04 AC5): dòng chưa có tóm tắt thì ẩn; nạp sẵn danh mục để dựng breadcrumb nhóm cha.
  useEffect(() => {
    let active = true;
    getPolicySummaries().then((p) => active && setPolicies(p));
    getCatalog()
      .then((c) => active && setGroups(c.groups))
      .catch(() => {});
    return () => {
      active = false;
    };
  }, []);

  useEffect(() => {
    setState("loading");
    load();
  }, [load]);

  useEffect(() => {
    if (item) document.title = `${item.name} | Cá Về`;
  }, [item]);

  const comingSoon = Boolean(item && isComingSoon(item));
  // Thanh mua dính đáy (điện thoại): toast phải nổi phía trên nó. Món "Sắp có" không có thanh mua.
  const hasBar = state === "ready" && !comingSoon;
  useEffect(() => {
    if (!hasBar) return;
    document.body.dataset.buyBar = "1";
    return () => {
      delete document.body.dataset.buyBar;
    };
  }, [hasBar]);

  const isComboUnit = item?.item_type === "BUNDLE" && item?.unit === "combo";
  const frameTitle = isComboUnit ? "Chi tiết combo" : "Chi tiết sản phẩm";
  const out = Boolean(item && !comingSoon && item.stock_level === "out");
  const parentGroup = item?.group.parent_slug
    ? groups.find((g) => g.slug === item.group.parent_slug)
    : undefined;

  let body;
  if (state === "loading") {
    body = (
      <div className={s.skeleton} aria-busy="true">
        <span className="visually-hidden" role="status">Đang tải</span>
        <Skeleton width="100%" height={260} radius="lg" />
        <Skeleton width="60%" height={24} />
        <Skeleton width="40%" height={28} />
      </div>
    );
  } else if (state === "error") {
    body = (
      <ErrorState
        hotline={hotline}
        title="Chưa tải được món này"
        description="Kiểm tra kết nối mạng rồi thử lại"
        showGhostGrid={false}
        retrying={retrying}
        onRetry={async () => {
          setRetrying(true);
          await load();
          setRetrying(false);
        }}
      />
    );
  } else if (state === "missing" || !item) {
    body = (
      <EmptyState
        icon="search"
        title="Không tìm thấy món này"
        primaryAction={{ label: "Xem hàng đang có", href: "/shop/" }}
      />
    );
  } else {
    const card = toCardItem(item);
    const promoEnds = !comingSoon && item.is_hot_deal ? promotionEndsLabel(item.promotion_ends_at) : null;
    const promoDetail = comingSoon ? null : promotionDetailNote(item);
    const infoRows = [
      { label: "Quy cách", value: item.spec },
      { label: "Bảo quản", value: item.storage },
      { label: "Nguồn hàng", value: item.origin },
      { label: "Đơn vị bán", value: capitalizeSaleUnit(item.unit) },
    ].filter((r) => r.value.trim() !== "");
    const policyRows = [
      { label: "Giao hàng", line: policies?.shipping ?? null },
      { label: "Đổi trả", line: policies?.returns ?? null },
    ].filter((r) => r.line !== null);
    body = (
      <div className={s.layout}>
        <div className={s.media}>
          <ImageFrame
            image={item.image}
            alt={item.name}
            group={groupIconOf(item.group.slug, item.item_type)}
            ratio="1/1"
            loadingPriority="eager"
            dimmed={out}
            topLeft={isComboUnit ? <span className={s.comboTag}>Combo</span> : undefined}
            topRight={out ? <StockBadge level="out" /> : undefined}
          />
        </div>
        <div className={s.info}>
          <p className={s.meta}>
            {item.group.name} · Mã {item.item_code}
          </p>
          <h1 className={s.name}>{item.name}</h1>
          {!comingSoon && item.price !== null ? (
            <PriceTag
              amount={item.price}
              unit={item.unit}
              size="detail"
              tone={out ? "muted" : "accent"}
              previousAmount={item.compare_at_price ?? undefined}
              previousKind="compare"
              discountPercent={item.discount_percent}
              hotDealBadge={Boolean(item.is_hot_deal && !item.compare_at_price)}
            />
          ) : null}
          {promoEnds || promoDetail ? (
            <div className={s.promoBox}>
              {promoEnds ? <p className={cx(s.promoDeadline, "num")}>{promoEnds}</p> : null}
              {promoDetail ? <p className={cx(s.promoExplain, "num")}>{promoDetail}</p> : null}
            </div>
          ) : null}
          <div>
            <StockBadge
              level={item.stock_level}
              availability={comingSoon ? "coming_soon" : "available"}
              placement="inline"
              size="md"
            />
          </div>
          {item.short_note ? <p className={s.note}>{item.short_note}</p> : null}

          {comingSoon ? (
            <Banner tone="info">Món này sắp mở bán, hiện chưa nhận đặt.</Banner>
          ) : out ? (
            <Banner tone="info">Món này đang hết. Liên hệ để hỏi khi nào có hàng.</Banner>
          ) : null}

          {isComboUnit && item.bundle_components && item.bundle_components.length > 0 ? (
            <section className={s.block} aria-labelledby="combo-parts">
              <h2 id="combo-parts" className={s.blockTitle}>
                Trong combo có
              </h2>
              <table className={s.table}>
                <thead>
                  <tr>
                    <th scope="col">Món</th>
                    <th scope="col">Số lượng</th>
                  </tr>
                </thead>
                <tbody>
                  {item.bundle_components.map((c) => (
                    <tr key={c.item_code}>
                      <td>{c.name}</td>
                      <td className="num">{formatKg(c.qty_per_bundle)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
              <p className={s.caption}>Nếu một món trong combo hết, combo tạm ngưng bán.</p>
            </section>
          ) : null}

          <AddToCart
            item={card}
            variant="detail"
            quantityInCart={actions.qtyOf(item.item_code)}
            hotline={hotline}
            zaloUrl={zaloUrl}
            onAdd={(qty) => actions.add(item, qty)}
            onChangeQty={() => {}}
            onRequestRemove={() => {}}
            onBuyNow={(qty) => {
              if (comingSoon || item.price === null) return;
              cart.addItem(
                { item_code: item.item_code, name: item.name, unit: item.unit, price: item.price },
                qty
              );
              router.push(CART_HREF);
            }}
          />

          <section className={s.block} aria-labelledby="item-info">
            <h2 id="item-info" className={s.blockTitle}>
              Thông tin sản phẩm
            </h2>
            <dl className={s.dl}>
              {item.group.name.trim() ? (
                <div className={s.dlRow}>
                  <dt>Danh mục</dt>
                  <dd>
                    {parentGroup ? (
                      <>
                        <Link href={groupHref(parentGroup.slug)}>{parentGroup.name}</Link>
                        {" › "}
                      </>
                    ) : null}
                    <Link href={groupHref(item.group.slug)}>{item.group.name}</Link>
                  </dd>
                </div>
              ) : null}
              {infoRows.map((r) => (
                <div key={r.label} className={s.dlRow}>
                  <dt>{r.label}</dt>
                  <dd>{r.value}</dd>
                </div>
              ))}
              {policyRows.map((r) => (
                <div key={r.label} className={s.dlRow}>
                  <dt>{r.label}</dt>
                  <dd>
                    <a href={r.line!.href}>{r.line!.text}</a>
                  </dd>
                </div>
              ))}
            </dl>
            {item.description.trim() ? <p className={s.description}>{item.description}</p> : null}
          </section>
        </div>
      </div>
    );
  }

  const crumbs = item
    ? [
        { label: "Trang chủ", href: "/" },
        { label: "Hàng đang có", href: "/shop/" },
        ...(parentGroup ? [{ label: parentGroup.name, href: groupHref(parentGroup.slug) }] : []),
        {
          label: item.group.name,
          href: groupHref(item.group.slug),
        },
        { label: item.name },
      ]
    : null;

  const miniLines = cart.lines.map((l) => ({
    itemCode: l.item_code,
    name: l.name,
    qtyText: `${formatQty(l.qty)} ${l.unit}`,
    amount: String(Math.round(l.qty * (Number(l.price) || 0))),
    group: groupIconOf("", l.unit !== "kg" ? "BUNDLE" : "SIMPLE"),
    image: item && item.item_code === l.item_code ? item.image : null,
  }));

  return (
    <ShopFrame
      header="sub"
      title={frameTitle}
      footer="full"
      bottomNav={false}
      currentGroupSlug={item?.group.slug}
    >
      <div className={cx(s.page, !hasBar && s.pageNoBar)}>
        {crumbs ? (
          <div className={s.crumbs}>
            <Breadcrumb items={crumbs} />
          </div>
        ) : null}
        {body}
      </div>
      <div className="visually-hidden" role="status" aria-live="polite">
        {actions.live}
      </div>
      <MiniCart
        open={actions.miniOpen}
        onClose={actions.closeMini}
        lines={miniLines}
        itemCount={cart.lineCount}
        subtotal={String(Math.round(cart.totalAmount))}
      />
    </ShopFrame>
  );
}
