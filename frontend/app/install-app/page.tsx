import type { Metadata } from "next";
import InstallAppScreen from "@/features/install-prompt/InstallAppScreen";
import { DEFAULT_OPEN_GRAPH_IMAGES } from "@/lib/siteUrl";

// Màn hướng dẫn cài app Cá Về (shop-install-topbar IT-2-AC1…AC9).
const TITLE = "Cài app Cá Về";
const DESCRIPTION =
  "Hướng dẫn thêm Cá Về vào màn hình chính điện thoại để mở nhanh và đặt hải sản tươi và cấp đông giao tận nhà.";

export const metadata: Metadata = {
  title: { absolute: TITLE },
  description: DESCRIPTION,
  openGraph: {
    title: TITLE,
    description: DESCRIPTION,
    type: "website",
    locale: "vi_VN",
    ...(DEFAULT_OPEN_GRAPH_IMAGES ? { images: DEFAULT_OPEN_GRAPH_IMAGES } : {}),
  },
};

export default function InstallAppPage() {
  return <InstallAppScreen />;
}
