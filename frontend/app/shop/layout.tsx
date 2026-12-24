import type { Metadata } from "next";

// Khung trang (header, footer, thanh đáy) do từng màn tự bọc bằng <ShopFrame>; CartProvider đã ở app/layout.tsx.
export const metadata: Metadata = {
  // Gốc đã có template "%s | Cá Về" nên đây chỉ ghi phần đầu, không để lặp tên.
  title: "Bảng hàng hải sản tươi và cấp đông",
  description: "Đặt mua hải sản tươi và cấp đông: cá, tôm, mực, cua ghẹ và combo — giao tận nhà.",
};

export default function ShopLayout({ children }: { children: React.ReactNode }) {
  return <>{children}</>;
}
