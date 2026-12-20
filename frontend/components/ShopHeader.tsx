"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import type { MouseEvent } from "react";
import LogoSlot from "./LogoSlot";
import { useSearchSuggest } from "@/features/catalog/useSearchSuggest";
import SearchBox from "./search/SearchBox";
import Icon from "./ui/Icon";
import IconButton, { CartBadge } from "./ui/IconButton";
import Popover from "./ui/Popover";
import Skeleton from "./ui/Skeleton";
import { cx } from "./ui/cx";
import {
  ABOUT_HREF,
  CART_HREF,
  HOW_TO_BUY_HREF,
  KITCHEN_HREF,
  ORDERS_HREF,
  telHref,
} from "./shopLinks";
import s from "./ShopHeader.module.css";

export interface NavGroup {
  slug: string;
  label: string;
  href: string;
  /** Nhóm con cấp 2 (CR-2): có thì mới vẽ nút mũi tên mở bảng mục con. */
  children?: { slug?: string; label: string; href: string }[];
}

export interface ShopHeaderProps {
  /** home: H1 (cuộn thì thu về H2). sticky: H2. sub: H3 trang con. checkout: H4 bước đặt hàng. */
  variant: "home" | "sticky" | "sub" | "checkout";
  /** Máy tính: full (2 tầng + menu) hoặc compact (Giỏ, Đặt hàng, Thanh toán). */
  desktopVariant?: "full" | "compact";
  /** Tiêu đề ở H3/H4. */
  title?: string;
  /** Đích khi không có lịch sử để quay lại. H3: /shop/. H4: /shop/cart/. */
  backHref?: string;
  /** Chặn quay lại (rời trang thanh toán). */
  onBack?: (e: MouseEvent) => void;
  onBrandClick?: (e: MouseEvent<HTMLAnchorElement>) => void;
  /** H3 có nút giỏ hay không (giỏ hàng không có). */
  showCart?: boolean;
  /** Số món trong giỏ (không phải kg). */
  cartCount: number;
  hotline?: string;
  /** Menu nhóm máy tính, một cấp. undefined: chưa có (lỗi hoặc đang tải). */
  groups?: NavGroup[];
  groupsLoading?: boolean;
  currentGroupSlug?: string;
  /** Để đặt aria-current cho "Tra cứu đơn", "Góc bếp". */
  currentPath?: string;
  /** Dải chữ trên cùng của máy tính. */
  introText?: string;
}

const PLACEHOLDER_MOBILE = "Tìm cá, tôm, mực, combo…";
const PLACEHOLDER_DESKTOP = "Tìm cá thu, mực ống, tôm sú, combo lẩu…";

// Theo dõi bước điều hướng phía client trong Shop để nút quay lại của header phụ (H3)
// lùi đúng trang trước mà không phụ thuộc `document.referrer` (LD-2).
let lastShopRoute: string | null = null;
let lastLocationPathAndSearch: string | null = null;
let shopNavDepth = 0;
let pendingBackPop = false;
let popListenerBound = false;
let startedFromSameOrigin: boolean | null = null;

function hasInitialSameOriginReferrer(): boolean {
  if (startedFromSameOrigin !== null) return startedFromSameOrigin;
  if (typeof window === "undefined" || typeof document === "undefined") return false;
  try {
    startedFromSameOrigin =
      Boolean(document.referrer) && new URL(document.referrer).origin === window.location.origin;
  } catch {
    startedFromSameOrigin = false;
  }
  return startedFromSameOrigin;
}

function ensurePopStateListener(): void {
  if (popListenerBound || typeof window === "undefined") return;
  popListenerBound = true;
  window.addEventListener("popstate", () => {
    const nowPathAndSearch = `${window.location.pathname}${window.location.search}`;
    if (nowPathAndSearch === lastLocationPathAndSearch) {
      // Chỉ nhảy neo #hash trong cùng trang (vd mục lục chính sách): không tính là lùi trang.
      return;
    }
    lastLocationPathAndSearch = nowPathAndSearch;
    if (pendingBackPop) return;
    pendingBackPop = true;
    if (shopNavDepth > 0) {
      shopNavDepth -= 1;
    }
  });
}

/** Ghi nhận mỗi khi khung trang Shop chuyển sang màn khác (gọi từ `ShopFrame`). */
export function recordShopNavigation(
  normalizedPath: string,
  headerVariant: ShopHeaderProps["variant"]
): void {
  if (typeof window === "undefined") return;
  ensurePopStateListener();
  hasInitialSameOriginReferrer();

  lastLocationPathAndSearch = `${window.location.pathname}${window.location.search}`;
  const queryPart =
    normalizedPath === "/blog" || normalizedPath === "/pages" || normalizedPath === "/shop/item"
      ? window.location.search
      : "";
  const routeKey = `${normalizedPath}${queryPart}|${headerVariant}`;

  if (lastShopRoute === null) {
    lastShopRoute = routeKey;
    pendingBackPop = false;
    return;
  }
  if (routeKey === lastShopRoute) {
    pendingBackPop = false;
    return;
  }

  lastShopRoute = routeKey;
  if (pendingBackPop) {
    pendingBackPop = false;
    return;
  }
  shopNavDepth += 1;
}

function useGoBack(backHref: string) {
  const router = useRouter();
  return (e?: MouseEvent) => {
    e?.preventDefault();
    // Đã đi trong Shop (chuyển trang phía client hoặc từ trang cùng origin) thì lùi lịch sử;
    // mở thẳng từ link chia sẻ / tab mới thì về trang dự phòng để không rời Shop (LD-2).
    if (
      typeof window !== "undefined" &&
      window.history.length > 1 &&
      (shopNavDepth > 0 || hasInitialSameOriginReferrer())
    ) {
      if (shopNavDepth > 0) {
        pendingBackPop = true;
        shopNavDepth -= 1;
      }
      router.back();
    } else {
      router.push(backHref);
    }
  };
}

/** Ô tìm của header kèm gợi ý khi gõ (SHOP-2-04). Header được phép đọc catalog (cache sẵn). */
function HeaderSearch({ placeholder }: { placeholder: string }) {
  const search = useSearchSuggest({ lazy: true });
  return <SearchBox variant="brand" placeholder={placeholder} {...search} />;
}

function cartLabel(count: number) {
  return count > 0 ? `Giỏ hàng, ${count} món` : "Giỏ hàng";
}

/* ------------------------------------------------------------------ điện thoại */

/** Dải chữ xanh đầu trang trên điện thoại (A2, A4, A5, A6); cuộn đi cùng trang. */
function MobileStrip({ text }: { text?: string }) {
  return text ? <p className={s.mobileStrip}>{text}</p> : null;
}

function MobileHome({ cartCount, hotline, onBrandClick }: ShopHeaderProps) {
  const sentinelRef = useRef<HTMLDivElement>(null);
  const [stuck, setStuck] = useState(false);

  // H1 thu về H2 dính khi cuộn qua ô tìm.
  useEffect(() => {
    const el = sentinelRef.current;
    if (!el || typeof IntersectionObserver === "undefined") return;
    const observer = new IntersectionObserver(([entry]) => {
      setStuck(!entry.isIntersecting && entry.boundingClientRect.top < 0);
    });
    observer.observe(el);
    return () => observer.disconnect();
  }, []);

  return (
    <>
      <header className={cx(s.mobile, s.h1)}>
        <div className={s.h1Row}>
          <LogoSlot size={30} tone="brand" showTagline onClick={onBrandClick} />
          <nav className={s.actions} aria-label="Tài khoản và giỏ">
            {hotline ? (
              <IconButton label="Gọi hotline Cá Về" icon="phone" variant="on-brand" href={telHref(hotline)} />
            ) : null}
            <IconButton label="Tra cứu đơn hàng" icon="receipt" variant="on-brand" href={ORDERS_HREF} />
            <IconButton
              label={cartLabel(cartCount)}
              icon="cart"
              variant="on-brand"
              href={CART_HREF}
              badgeCount={cartCount}
            />
          </nav>
        </div>
        <HeaderSearch placeholder={PLACEHOLDER_MOBILE} />
        <div ref={sentinelRef} className={s.sentinel} aria-hidden="true" />
      </header>
      <header className={cx(s.mobile, s.bar, s.fixedBar, stuck && s.fixedBarShown)}>
        <div className={s.barLogo}>
          <LogoSlot size={28} onClick={onBrandClick} />
        </div>
        <IconButton label="Tìm sản phẩm" icon="search" href="/shop/?focus=search" />
        <IconButton label={cartLabel(cartCount)} icon="cart" href={CART_HREF} badgeCount={cartCount} />
      </header>
    </>
  );
}

function MobileSticky({ cartCount, onBrandClick, introText }: ShopHeaderProps) {
  return (
    <>
      <MobileStrip text={introText} />
      <header className={cx(s.mobile, s.bar, s.stickyBar)}>
        <div className={s.barLogo}>
          <LogoSlot size={28} onClick={onBrandClick} />
        </div>
        <IconButton label="Tìm sản phẩm" icon="search" href="/shop/?focus=search" />
        <IconButton label={cartLabel(cartCount)} icon="cart" href={CART_HREF} badgeCount={cartCount} />
      </header>
    </>
  );
}

function MobileSub({ title, backHref = "/shop/", onBack, showCart = true, cartCount }: ShopHeaderProps) {
  const goBack = useGoBack(backHref);
  return (
    <header className={cx(s.mobile, s.bar, s.sub)}>
      <IconButton label="Quay lại" icon="chevron-left" iconSize={22} onClick={(e) => (onBack ? onBack(e) : goBack(e))} />
      <span className={s.subTitle}>{title}</span>
      {showCart ? (
        <IconButton label={cartLabel(cartCount)} icon="cart" href={CART_HREF} badgeCount={cartCount} />
      ) : (
        <span className={s.spacer} aria-hidden="true" />
      )}
    </header>
  );
}

function MobileCheckout({ title, backHref = "/shop/cart/", onBack }: ShopHeaderProps) {
  const router = useRouter();
  return (
    <header className={cx(s.mobile, s.bar, s.checkout)}>
      <IconButton
        label="Quay lại giỏ hàng"
        icon="chevron-left"
        iconSize={22}
        onClick={(e) => (onBack ? onBack(e) : router.push(backHref))}
      />
      <h1 className={s.checkoutTitle}>{title}</h1>
      <span className={s.secure}>
        <Icon name="lock" size={14} strokeWidth={2} />
        Bảo mật
      </span>
    </header>
  );
}

/* ------------------------------------------------------------------ máy tính */

function DesktopMenuGroup({
  group,
  currentGroupSlug,
}: {
  group: NavGroup;
  currentGroupSlug?: string;
}) {
  const [open, setOpen] = useState(false);
  const btnRef = useRef<HTMLButtonElement>(null);
  const closeTimer = useRef<number | null>(null);
  const hoverOpenedAt = useRef<number>(0);

  useEffect(
    () => () => {
      if (closeTimer.current) window.clearTimeout(closeTimer.current);
    },
    []
  );

  const hasChildren = Boolean(group.children && group.children.length > 0);
  const isExact = group.slug === currentGroupSlug;
  const isChildActive = Boolean(
    hasChildren && group.children!.some((child) => child.slug && child.slug === currentGroupSlug)
  );

  if (!hasChildren) {
    return (
      <Link
        href={group.href}
        className={s.menuLink}
        aria-current={isExact ? "page" : undefined}
      >
        {group.label}
      </Link>
    );
  }

  const labelId = `nav-group-${group.slug}`;
  const panelId = `nav-sub-${group.slug}`;

  return (
    <div
      className={s.menuGroup}
      onPointerEnter={(e) => {
        if (e.pointerType !== "mouse") return;
        if (closeTimer.current) window.clearTimeout(closeTimer.current);
        setOpen((wasOpen) => {
          if (!wasOpen) hoverOpenedAt.current = Date.now();
          return true;
        });
      }}
      onPointerLeave={(e) => {
        if (e.pointerType !== "mouse") return;
        closeTimer.current = window.setTimeout(() => setOpen(false), 160);
      }}
    >
      <Link
        id={labelId}
        href={group.href}
        className={cx(
          s.menuLink,
          s.menuLinkWithSub,
          isChildActive && !isExact && s.menuLinkParentActive
        )}
        aria-current={isExact ? "page" : undefined}
        onClick={() => setOpen(false)}
      >
        {group.label}
      </Link>
      <button
        ref={btnRef}
        type="button"
        className={cx(
          s.menuToggle,
          (isExact || isChildActive) && s.menuToggleActive,
          open && s.menuToggleOpen
        )}
        aria-label={`Mục con của ${group.label}`}
        aria-expanded={open}
        aria-controls={open ? panelId : undefined}
        onClick={() => {
          setOpen((wasOpen) => {
            if (wasOpen && Date.now() - hoverOpenedAt.current < 400) {
              hoverOpenedAt.current = 0;
              return true;
            }
            hoverOpenedAt.current = 0;
            return !wasOpen;
          });
        }}
      >
        <Icon name="chevron-down" size={14} strokeWidth={2} />
      </button>
      <Popover
        open={open}
        onOpenChange={setOpen}
        anchorRef={btnRef}
        placement="bottom-start"
        width={220}
        openOnHover
        labelledBy={labelId}
      >
        <ul id={panelId} className={s.subMenu}>
          {group.children!.map((child) => (
            <li key={child.href}>
              <Link
                href={child.href}
                className={s.subMenuLink}
                aria-current={child.slug && child.slug === currentGroupSlug ? "page" : undefined}
                onClick={() => setOpen(false)}
              >
                {child.label}
              </Link>
            </li>
          ))}
        </ul>
      </Popover>
    </div>
  );
}

function DesktopFull(props: ShopHeaderProps) {
  const {
    cartCount,
    hotline,
    groups,
    groupsLoading,
    currentGroupSlug,
    currentPath = "",
    introText,
    onBrandClick,
  } = props;
  const onOrders = currentPath.startsWith("/shop/orders");
  const onKitchen = currentPath.startsWith("/blog");

  return (
    // display: contents: các tầng là con trực tiếp của khung trang, nên chỉ tầng chính dính được (position: sticky).
    <header className={cx(s.desktop, s.full)}>
      <div className={s.strip}>
        <div className={cx("container", s.stripInner)}>
          <span>{introText}</span>
          <span className={s.stripLinks}>
            <Link href={HOW_TO_BUY_HREF} className={s.stripLink}>
              Cách mua hàng
            </Link>
            <Link href={ABOUT_HREF} className={s.stripLink}>
              Về Cá Về
            </Link>
          </span>
        </div>
      </div>
      <div className={s.main}>
        <div className={cx("container", s.mainInner)}>
          <LogoSlot size={40} tone="brand" showTagline onClick={onBrandClick} />
          <div className={s.search}>
            <HeaderSearch placeholder={PLACEHOLDER_DESKTOP} />
          </div>
          <nav className={s.mainNav} aria-label="Tài khoản và giỏ">
            {hotline ? (
              <a href={telHref(hotline)} className={s.mainLink}>
                <Icon name="phone" size={20} />
                <span className={s.hotline}>
                  <span className={s.hotlineLabel}>Hotline</span>
                  <span className={s.hotlineNumber}>{hotline}</span>
                </span>
              </a>
            ) : null}
            <Link
              href={ORDERS_HREF}
              className={cx(s.mainLink, onOrders && s.mainLinkCurrent)}
              aria-current={onOrders ? "page" : undefined}
            >
              <Icon name="receipt" size={20} />
              Tra cứu đơn
            </Link>
            <Link href={CART_HREF} className={cx(s.mainLink, s.cartLink)} aria-label={cartLabel(cartCount)}>
              <Icon name="cart" size={20} />
              Giỏ hàng
              <CartBadgeInline count={cartCount} />
            </Link>
          </nav>
        </div>
      </div>
      <nav className={s.menu} aria-label="Danh mục sản phẩm">
        <div className={cx("container", s.menuInner)}>
          {groupsLoading ? (
            <span className={s.menuSkeleton} aria-hidden="true">
              {[56, 48, 52, 72, 64].map((w, i) => (
                <Skeleton key={i} width={w} height={14} />
              ))}
            </span>
          ) : (
            (groups ?? []).map((g) => (
              <DesktopMenuGroup key={g.slug} group={g} currentGroupSlug={currentGroupSlug} />
            ))
          )}
          <Link href={KITCHEN_HREF} className={s.menuLink} aria-current={onKitchen ? "page" : undefined}>
            Góc bếp
          </Link>
          <Link href={ABOUT_HREF} className={cx(s.menuLink, s.menuEnd)}>
            Về Cá Về
          </Link>
        </div>
      </nav>
    </header>
  );
}

function CartBadgeInline({ count }: { count: number }) {
  if (count <= 0) return null;
  return (
    <span key={count} className={cx(s.inlineBadge, "num")} aria-hidden="true">
      {count > 99 ? "99+" : count}
    </span>
  );
}

function DesktopCompact({ hotline, onBrandClick }: ShopHeaderProps) {
  return (
    <header className={cx(s.desktop, s.compact)}>
      <div className={cx("container", s.compactInner)}>
        <LogoSlot size={36} onClick={onBrandClick} />
        <span className={s.compactDivider} aria-hidden="true" />
        <span className={s.safe}>
          <Icon name="lock" size={16} strokeWidth={2} />
          Đặt hàng an toàn
        </span>
        {hotline ? (
          <a href={telHref(hotline)} className={s.help}>
            Cần hỗ trợ? <span className={s.helpNumber}>{hotline}</span>
          </a>
        ) : null}
      </div>
    </header>
  );
}

/**
 * Header Shop: điện thoại H1–H4 (trang chủ, khi cuộn/danh mục, trang con, bước đặt hàng), máy tính 2 tầng hoặc rút gọn.
 * Thành phần trình bày: mọi dữ liệu (hotline, nhóm, số món) do ShopFrame truyền vào.
 * Badge giỏ là số món, ẩn khi 0. Không có dải chip "Tìm nhiều" (Duy chốt 10/10).
 */
export default function ShopHeader(props: ShopHeaderProps) {
  const desktopVariant = props.desktopVariant ?? (props.variant === "checkout" ? "compact" : "full");
  return (
    <>
      {props.variant === "home" ? <MobileHome {...props} /> : null}
      {props.variant === "sticky" ? <MobileSticky {...props} /> : null}
      {props.variant === "sub" ? <MobileSub {...props} /> : null}
      {props.variant === "checkout" ? <MobileCheckout {...props} /> : null}
      {desktopVariant === "full" ? <DesktopFull {...props} /> : <DesktopCompact {...props} />}
    </>
  );
}
