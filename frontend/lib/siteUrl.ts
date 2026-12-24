/**
 * Đọc URL gốc công khai của Shop lúc build tĩnh (LOGO-AC3).
 *
 * Chỉ nhận URL http/https từ biến môi trường `NEXT_PUBLIC_SITE_URL` (bỏ dấu `/` cuối).
 * Khi biến không được truyền: trả `undefined` để không đặt `metadataBase` và không xuất thẻ `og:image`,
 * tránh lọt `http://localhost:3000` hay nhầm tên miền giữa staging và production.
 */
const RAW_SITE_URL = (process.env.NEXT_PUBLIC_SITE_URL ?? "").trim().replace(/\/+$/, "");

function parseSiteOrigin(raw: string): URL | undefined {
  if (!raw) return undefined;
  try {
    const parsed = new URL(raw);
    if (parsed.protocol !== "http:" && parsed.protocol !== "https:") return undefined;
    return new URL(parsed.origin);
  } catch {
    return undefined;
  }
}

export const SITE_METADATA_BASE: URL | undefined = parseSiteOrigin(RAW_SITE_URL);

export const DEFAULT_OPEN_GRAPH_IMAGES = SITE_METADATA_BASE
  ? [
      {
        url: "/brand/og-image.png",
        width: 1200,
        height: 630,
        alt: "Cá Về — Hải sản tươi và cấp đông theo lô, giao tận nhà",
      },
    ]
  : undefined;
