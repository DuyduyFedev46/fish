import type { Metadata } from "next";
import InstallAppScreen from "@/features/install-prompt/InstallAppScreen";

// Trang hướng dẫn cài app Cá Về Quản lý — đặt ngoài nhóm (console) để mở được khi chưa đăng nhập (EI-1 AC4, 02b §4.3).
export const metadata: Metadata = {
  title: { absolute: "Cài app Cá Về Quản lý" },
  description: "Hướng dẫn cài trang quản lý Cá Về lên màn hình chính điện thoại và máy tính.",
  robots: { index: false, follow: false },
};

export default function InstallAppPage() {
  return <InstallAppScreen />;
}
