// Kiểu dữ liệu kỳ giá khuyến mãi của mặt hàng (CR-5, CR-6; 02b §3.6).
// Tiền là chuỗi số nguyên đồng ("150000"); ngày là ngày thuần giờ Việt Nam ("2026-12-21");
// thời điểm tạo/kết thúc/huỷ là ISO UTC có `Z`. Khoá `below_cost_warning` CHỈ có mặt khi người gọi
// có quyền `inventory.view_costprice` (bất biến 1).

import type { ItemListParams } from "../types";

export type PromotionStatus = "scheduled" | "running" | "ended" | "ended_early" | "cancelled";

export type PromotionEndReason = "out_of_stock" | "other";

export type ItemPromotion = {
  id: number;
  item: number;
  item_code: string;
  sale_price: string;
  start_date: string;
  end_date: string;
  status: PromotionStatus;
  list_price: string | null;
  discount_amount: string | null;
  discount_percent: number | null;
  compare_at_price: string | null;
  over_half_warning: boolean;
  /** Chỉ có khoá khi người xem có `inventory.view_costprice` (CR-6, 02b §3.6). */
  below_cost_warning?: boolean;
  created_by_name: string | null;
  created_at: string | null;
  ended_at: string | null;
  end_reason: "" | PromotionEndReason | null;
  end_reason_note: string;
  cancelled_at: string | null;
};

/** Phản hồi của `POST /api/catalog/item-promotions/preview/`: cùng khoá với `ItemPromotion` nhưng `id` là `null`. */
export type ItemPromotionPreview = Omit<ItemPromotion, "id"> & { id: number | null };

export type ItemPromotionInput = {
  item: number;
  sale_price: string;
  start_date: string;
  end_date: string;
};

/** PATCH `/api/catalog/item-promotions/<id>/`: chỉ gửi trường đã đổi; `item` không đổi sau khi tạo. */
export type ItemPromotionPatch = Partial<Pick<ItemPromotionInput, "sale_price" | "start_date" | "end_date">>;

export type EndPromotionInput = {
  end_reason: PromotionEndReason;
  end_reason_note: string;
};

export type PromotionListParams = {
  item?: number | null;
  status?: "" | PromotionStatus;
};

/** Tham số danh sách mặt hàng mở rộng thêm lọc `on_promotion=1` (02b §3.6) mà không đụng `catalog/types.ts` (lô A). */
export type CatalogListParams = ItemListParams & {
  /** "" | "1": chỉ lấy mặt hàng đang có kỳ khuyến mãi chạy hôm nay. */
  onPromotion?: string;
};
