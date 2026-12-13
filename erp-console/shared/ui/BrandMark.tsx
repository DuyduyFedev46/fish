"use client";

// Ô hình logo thật Cá Về (/brand/logo-mark-160.png) trên nền sáng, tự ẩn gọn khi ảnh lỗi tải (LOGO-AC4, LOGO-AC5, LOGO-AC6).
import { useEffect, useRef, useState } from "react";

export const BRAND_MARK_SRC = "/brand/logo-mark-160.png";

type BrandMarkProps = {
  size?: number;
  alt?: string;
  title?: string;
};

export function BrandMark({ size = 44, alt = "", title }: BrandMarkProps) {
  const [failed, setFailed] = useState(false);
  const imgRef = useRef<HTMLImageElement>(null);

  useEffect(() => {
    const el = imgRef.current;
    if (el && el.complete && el.naturalWidth === 0) setFailed(true);
  }, []);

  if (failed) return null;

  return (
    <div className="mark mark-logo" title={title}>
      {/* eslint-disable-next-line @next/next/no-img-element */}
      <img
        ref={imgRef}
        src={BRAND_MARK_SRC}
        alt={alt}
        width={size}
        height={size}
        decoding="async"
        onError={() => setFailed(true)}
      />
    </div>
  );
}
