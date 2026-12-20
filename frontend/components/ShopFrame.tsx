"use client";

import { usePathname } from "next/navigation";
import { useEffect, useMemo, useState } from "react";
import type { MouseEvent, ReactNode } from "react";
import { getCatalog } from "@/lib/api";
import { pickHotline, zaloNumberOf, zaloUrlOf } from "@/lib/phone";
import { getFooterLinks, getSiteInfo } from "@/features/site/api";
import type { FooterLinkItem, SiteInfoResponse } from "@/features/site/types";
import {
  HOT_DEAL_HREF,
  HOT_DEAL_LABEL,
  HOT_DEAL_NAV_KEY,
  childGroupsOf,
  topLevelGroups,
} from "@/features/catalog/catalogView";
import { fallbackStripText, stripTextOf } from "@/features/home/homeBlocks";
import { loadHomeBanner } from "@/features/home/homeContent";
import InstallPrompt from "@/features/install-prompt/InstallPrompt";
import type { InstallPromptContext } from "@/features/install-prompt/promptRules";
import BottomNav, { type BottomNavTab } from "./BottomNav";
import ShopFooter, { type FooterLinkEntry } from "./ShopFooter";
import ShopHeader, { recordShopNavigation, type NavGroup } from "./ShopHeader";
import ZaloFloatingButton from "./ZaloFloatingButton";
import { groupHref } from "./shopLinks";
import { useCart } from "./CartContext";
import s from "./ShopFrame.module.css";

export interface ShopFrameProps {
  /** home: H1 · sticky: H2 · sub: H3 · checkout: H4 (điện thoại). */
  header: "home" | "sticky" | "sub" | "checkout";
  /** Tiêu đề H3/H4. */
  title?: string;
  /** full: F1 · compact: F2. */
  footer: "full" | "compact";
  /** Có thanh điều hướng đáy (điện thoại) hay không. */
  bottomNav: boolean;
  /** Đích khi không có lịch sử để quay lại. */
  backHref?: string;
  /** Máy tính: mặc định compact cho checkout, full cho còn lại. Giỏ hàng truyền "compact". */
  desktopHeader?: "full" | "compact";
  /** H3 có nút giỏ hay không (Giỏ hàng: không). */
  showCart?: boolean;
  /** Chặn quay lại / bấm logo (rời trang thanh toán). */
  onBack?: (e: MouseEvent) => void;
  onBrandClick?: (e: MouseEvent<HTMLAnchorElement>) => void;
  /** Nhóm đang xem, để đánh dấu menu nhóm. */
  currentGroupSlug?: string;
  /** Nền khung trang: canvas (mặc định) hoặc muted (xám nhạt, trang chủ). */
  tone?: "canvas" | "muted";
  /** Chế độ gợi ý cài app: default (mặc định), order_paid (đơn đã trả xong), off (ẩn). */
  installPrompt?: InstallPromptContext;
  children: ReactNode;
}

// Dải chữ đầu trang máy tính (06-marketing K2): tóm tắt của trang CMS `home-banner` (SHOP-5-03; rỗng thì ẩn).
// CMS chưa có trang này hoặc lỗi mạng thì dùng câu dự phòng, số kg tối thiểu đọc từ site-info (review lô 1, L7).

/** Khung trang Shop: header, nội dung, footer, thanh đáy. Mỗi màn tự bọc (02b §1.4). */
export default function ShopFrame({
  header,
  title,
  footer,
  bottomNav,
  backHref,
  desktopHeader,
  showCart,
  onBack,
  onBrandClick,
  currentGroupSlug,
  tone = "canvas",
  installPrompt = "default",
  children,
}: ShopFrameProps) {
  const pathname = usePathname() || "/";
  const { lineCount } = useCart();
  const [info, setInfo] = useState<SiteInfoResponse | null>(null);
  const [footerLinks, setFooterLinks] = useState<FooterLinkItem[]>([]);
  const [groups, setGroups] = useState<NavGroup[] | undefined>(undefined);
  const [groupsLoading, setGroupsLoading] = useState(true);
  // undefined: đang tải; string: tóm tắt CMS (có thể rỗng); null: không có trang hoặc lỗi -> câu dự phòng.
  const [bannerStrip, setBannerStrip] = useState<string | null | undefined>(undefined);

  // Ba nguồn độc lập, gọi song song. Lỗi nguồn nào thì ẩn khối liên quan, không vỡ bố cục (1-03 AC7, 1-05 AC6).
  useEffect(() => {
    let active = true;
    getSiteInfo()
      .then((v) => active && setInfo(v))
      .catch(() => {});
    loadHomeBanner()
      .then((entry) => active && setBannerStrip(entry ? stripTextOf(entry.excerpt) : null))
      .catch(() => active && setBannerStrip(null));
    getFooterLinks()
      .then((v) => active && setFooterLinks(Array.isArray(v) ? v : []))
      .catch(() => {});
    // Menu nhóm chỉ có ở header máy tính đầy đủ; header rút gọn (giỏ, đặt hàng, thanh toán) không cần catalog.
    if ((desktopHeader ?? (header === "checkout" ? "compact" : "full")) === "compact") {
      setGroupsLoading(false);
    } else {
      getCatalog()
        .then((c) => {
          if (!active) return;
          const top = topLevelGroups(c.groups);
          const hotDealNav: NavGroup[] =
            (c.hot_deal_count ?? 0) > 0
              ? [{ slug: HOT_DEAL_NAV_KEY, label: HOT_DEAL_LABEL, href: HOT_DEAL_HREF }]
              : [];
          setGroups([
            ...hotDealNav,
            ...top.map((g) => {
              const children = childGroupsOf(c.groups, g.slug).map((child) => ({
                slug: child.slug,
                label: child.name,
                href: groupHref(child.slug),
              }));
              return {
                slug: g.slug,
                label: g.name,
                href: groupHref(g.slug),
                ...(children.length > 0 ? { children } : {}),
              };
            }),
          ]);
        })
        .catch(() => {})
        .finally(() => active && setGroupsLoading(false));
    }
    return () => {
      active = false;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // Báo cho Toast biết có thanh đáy để nổi phía trên nó.
  useEffect(() => {
    if (!bottomNav) return;
    document.body.dataset.bottomNav = "1";
    return () => {
      delete document.body.dataset.bottomNav;
    };
  }, [bottomNav]);

  const seller = info?.seller;
  // Ưu tiên số của người bán, rồi mới tới số trong cấu hình xác nhận đơn (02b §6.5).
  const hotline = pickHotline(seller?.phone, info?.confirmation_policy?.hotline);
  const zaloUrl = zaloUrlOf(seller?.zalo);
  const zaloNumber = zaloNumberOf(seller?.zalo);

  const introText =
    bannerStrip === undefined ? "" : bannerStrip === null ? fallbackStripText(info?.policies?.min_qty_kg) : bannerStrip;

  const policyLinks: FooterLinkEntry[] = useMemo(
    () =>
      footerLinks.map((l) => ({
        // Tên link lấy đúng tiêu đề CMS (lệnh nạp đặt trang `terms` là "Điều kiện giao dịch chung").
        label: l.title,
        href: `/pages/?slug=${encodeURIComponent(l.slug)}`,
      })),
    [footerLinks]
  );

  const normalized = pathname.length > 1 ? pathname.replace(/\/+$/, "") : pathname;

  // Ghi nhận bước điều hướng trong Shop để nút quay lại của header phụ biết đã có trang trước (LD-2).
  useEffect(() => {
    recordShopNavigation(normalized, header);
  });

  const tab: BottomNavTab | null =
    normalized === "/"
      ? "home"
      : normalized === "/shop"
        ? "catalog"
        : normalized === "/shop/cart"
          ? "cart"
          : normalized === "/shop/orders"
            ? "orders"
            : null;

  return (
    <div className={tone === "muted" ? `${s.frame} ${s.muted}` : s.frame}>
      <a href="#main-content" className={s.skip}>
        Bỏ qua tới nội dung chính
      </a>
      <InstallPrompt context={installPrompt} />
      <ShopHeader
        variant={header}
        desktopVariant={desktopHeader}
        title={title}
        backHref={backHref}
        onBack={onBack}
        onBrandClick={onBrandClick}
        showCart={showCart}
        cartCount={lineCount}
        hotline={hotline}
        groups={groups}
        groupsLoading={groupsLoading}
        currentGroupSlug={currentGroupSlug}
        currentPath={normalized}
        introText={introText}
      />
      <main id="main-content" className={s.main} tabIndex={-1}>
        {children}
      </main>
      <ShopFooter
        variant={footer}
        seller={{
          name: seller?.name,
          taxCode: seller?.tax_code,
          address: seller?.address,
          businessLicense: seller?.registration_no,
          licenseIssuedBy: seller?.registration_issued_by,
          licenseIssuedOn: seller?.registration_issued_on,
          email: seller?.email,
        }}
        hotline={hotline}
        zaloUrl={zaloUrl}
        zaloNumber={zaloNumber}
        facebook={seller?.facebook}
        policyLinks={policyLinks}
        noticeUrl={seller?.website_notice_url?.trim() || undefined}
        noticeImage={seller?.website_notice_image?.trim() || undefined}
        currentPath={normalized}
        reserveBottomNav={bottomNav}
      />
      {bottomNav ? <BottomNav current={tab} cartCount={lineCount} /> : null}
      <ZaloFloatingButton zaloUrl={zaloUrl ?? ""} hidden={header === "checkout"} />
    </div>
  );
}
