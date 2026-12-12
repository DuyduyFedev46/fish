"use client";

import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import type { MouseEvent } from "react";
import { cx } from "./ui/cx";
import s from "./LogoSlot.module.css";

const DEFAULT_LOGO_SRC = "/brand/logo-mark.png";

export interface LogoSlotProps {
  /** Cỡ logo: 28 (H2) · 30 (H1 điện thoại) · 36 (rút gọn, footer máy tính) · 40 (H1 máy tính). */
  size?: 28 | 30 | 36 | 40;
  /** light: nền trắng. brand: nền accent hoặc brand-deep. */
  tone?: "light" | "brand";
  showTagline?: boolean;
  /** Đường dẫn file logo trong frontend/public (mặc định `/brand/logo-mark.png`; truyền `""` để chỉ hiện chữ). */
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
  const imgRef = useRef<HTMLImageElement>(null);
  const [broken, setBroken] = useState(false);

  useEffect(() => {
    setBroken(false);
  }, [src]);

  // Ảnh tĩnh trong HTML có thể thất bại trước khi React gắn onError lúc hydrate (LOGO-AC5).
  useEffect(() => {
    const el = imgRef.current;
    if (el && el.complete && el.naturalWidth === 0) {
      setBroken(true);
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
          ref={imgRef}
          src={src}
          width={size}
          height={size}
          alt=""
          decoding="async"
          className={s.mark}
          onError={() => setBroken(true)}
        />
      ) : null}
      <span className={s.words}>
        <span className={s.name}>Cá Về</span>
        {showTagline ? <span className={s.tagline}>Từ cảng về bếp nhà bạn</span> : null}
      </span>
    </Link>
  );
}
