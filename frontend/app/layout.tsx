import type { Metadata, Viewport } from "next";
import { Inter } from "next/font/google";
import "./globals.css";
import { CartProvider } from "@/components/CartContext";
import { ToastProvider } from "@/components/ui/Toast";
import { buildInstallPromptReserveScript } from "@/features/install-prompt/reserveScript";
import { APP_SHORT_NAME, MANIFEST_HREF, PWA_ENABLED, THEME_COLOR } from "@/features/pwa/config";
import PwaRegister from "@/features/pwa/PwaRegister";
import { DEFAULT_OPEN_GRAPH_IMAGES, SITE_METADATA_BASE } from "@/lib/siteUrl";

// Inter tải lúc build và tự host trong out/_next/static/media: lúc chạy không có request nào tới
// fonts.googleapis.com hay fonts.gstatic.com (SHOP-1-01 AC2).
const inter = Inter({
  subsets: ["latin", "vietnamese"],
  weight: ["400", "500", "600"],
  display: "swap",
  variable: "--font-inter",
});

export const metadata: Metadata = {
  ...(SITE_METADATA_BASE ? { metadataBase: SITE_METADATA_BASE } : {}),
  title: {
    default: "Cá Về — Hải sản tươi và cấp đông theo lô, giao tận nhà",
    template: "%s | Cá Về",
  },
  description:
    "Hải sản tươi và cấp đông theo kg, từ 0,5 kg: cá, tôm, mực, cua ghẹ và combo nấu nhanh. Thanh toán quét mã QR, giao tận nhà.",
  icons: {
    icon: [
      { url: "/brand/favicon.ico" },
      { url: "/brand/favicon-64.png", type: "image/png", sizes: "64x64" },
    ],
    apple: [{ url: "/brand/apple-touch-icon.png", type: "image/png", sizes: "180x180" }],
  },
  ...(DEFAULT_OPEN_GRAPH_IMAGES
    ? {
        openGraph: {
          type: "website",
          locale: "vi_VN",
          siteName: "Cá Về",
          images: DEFAULT_OPEN_GRAPH_IMAGES,
        },
      }
    : {}),
  ...(PWA_ENABLED
    ? {
        manifest: MANIFEST_HREF,
        appleWebApp: { capable: true, title: APP_SHORT_NAME, statusBarStyle: "default" },
      }
    : {}),
};

export const viewport: Viewport = {
  themeColor: THEME_COLOR,
};

const INSTALL_PROMPT_RESERVE_SCRIPT = buildInstallPromptReserveScript(PWA_ENABLED);

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="vi" className={inter.variable} suppressHydrationWarning>
      <body>
        {PWA_ENABLED ? (
          <script dangerouslySetInnerHTML={{ __html: INSTALL_PROMPT_RESERVE_SCRIPT }} />
        ) : null}
        <PwaRegister />
        <CartProvider>
          <ToastProvider>{children}</ToastProvider>
        </CartProvider>
      </body>
    </html>
  );
}
