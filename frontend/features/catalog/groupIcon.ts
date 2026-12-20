import type { GroupIcon, ItemType } from "@/lib/types";

/**
 * Icon nhóm dùng làm ảnh dự phòng và ô nhóm (CR-2-AC11). FE suy từ slug nhóm: API không trả icon.
 * Slug lạ luôn rơi về `"fish"` để không phát sinh lỗi hiển thị hay console.
 */
export function groupIconOf(slug: string, itemType?: ItemType): GroupIcon {
  const key = (slug ?? "").toLowerCase();
  if (key === "cap-dong" || key.startsWith("cap-dong-")) return "snowflake";
  if (key === "ngam-tuong" || key.startsWith("ngam-tuong-")) return "package";
  if (itemType === "BUNDLE") return "combo";
  if (key.startsWith("combo")) return "combo";
  if (key.startsWith("tom") || key.startsWith("hai-san")) return "shrimp"; // naming: allow - tiền tố slug nhóm hàng trong dữ liệu
  if (key.startsWith("muc") || key.startsWith("bach-tuoc")) return "squid";
  if (key.startsWith("cua") || key.startsWith("ghe")) return "crab"; // naming: allow - tiền tố slug nhóm hàng trong dữ liệu
  if (key.startsWith("ca")) return "fish";
  return "fish";
}
