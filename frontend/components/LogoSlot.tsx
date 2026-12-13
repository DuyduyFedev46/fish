"use client";

import Link from "next/link";
import { useCallback, useEffect, useRef, useState } from "react";
import type { MouseEvent } from "react";
import { cx } from "./ui/cx";
import s from "./LogoSlot.module.css";

const DEFAULT_LOGO_SRC = "/brand/logo-mark-160.png";

export interface LogoSlotProps {
  /** Cỡ logo: 28 (H2) · 30 (H1 điện thoại) · 36 (rút gọn, footer máy tính) · 40 (H1 máy tính). */
  size?: 28 | 30 | 36 | 40;
  /** light: nền trắng. brand: nền accent hoặc brand-deep. */
  tone?: "light" | "brand";
  showTagline?: boolean;
  /** Đường dẫn file logo trong frontend/public (mặc định `/brand/logo-mark-160.png`; truyền `""` để chỉ hiện chữ). */
  src?: string;
  href?: string;
  onClick?: (e: MouseEvent<HTMLAnchorElement>) => void;
}

/** Chỗ logo + chữ "Cá Về". Mặc định hiện hình logo thật; ảnh lỗi tải thì lùi về chỉ còn chữ "Cá Về". */
export default function LogoSlot({
  size = 28,
  tone = "light",
  showTagline = false,
  src = DEFAULT_LOGO_SRC,
  href = "/",
  onClick,
}: LogoSlotProps) {
  const imgRef = useRef<HTMLImageElement | null>(null);
  const detachListenerRef = useRef<(() => void) | null>(null);
  const [failedSrc, setFailedSrc] = useState<string | null>(null);
  const broken = Boolean(src) && failedSrc === src;

  // Khi ảnh tĩnh lỗi đúng lúc concurrent hydration đang dở (isDehydrated = true), React DOM bỏ qua sự kiện
  // `error` không thuộc discreteReplayableEvents. Kiểm ngay ở pha commitAttachRef (trước khi vẽ) và gắn trực tiếp
  // listener DOM gốc lên thẻ <img> để không phụ thuộc hàng đợi sự kiện tổng hợp hay thứ tự passive useEffect (LOGO-AC5).
  const handleImgRef = useCallback(
    (el: HTMLImageElement | null) => {
      if (detachListenerRef.current) {
        detachListenerRef.current();
        detachListenerRef.current = null;
      }
      imgRef.current = el;
      if (!el || !src) return;

      const markBroken = () => setFailedSrc(src);
      if (el.complete && el.naturalWidth === 0) {
        markBroken();
        return;
      }

      const handleNativeLoad = () => {
        if (el.naturalWidth === 0) markBroken();
      };
      el.addEventListener("error", markBroken);
      el.addEventListener("load", handleNativeLoad);
      detachListenerRef.current = () => {
        el.removeEventListener("error", markBroken);
        el.removeEventListener("load", handleNativeLoad);
      };
    },
    [src],
  );

  useEffect(() => {
    const el = imgRef.current;
    if (src && el && el.complete && el.naturalWidth === 0) {
      setFailedSrc(src);
    }
  }, [src]);

  return (
    <Link
      href={href}
      className={cx(s.logo, tone === "brand" ? s.brand : s.light, s[`size${size}`])}
      aria-label="Cá Về — trang chủ"
      onClick={onClick}
    >
      {src && !broken ? (
        <img
          ref={handleImgRef}
          src={src}
          width={size}
          height={size}
          alt=""
          decoding="async"
          className={s.mark}
          onError={() => setFailedSrc(src)}
        />
      ) : null}
      <span className={s.words}>
        <span className={s.name}>Cá Về</span>
        {showTagline ? <span className={s.tagline}>Từ cảng về bếp nhà bạn</span> : null}
      </span>
    </Link>
  );
}
