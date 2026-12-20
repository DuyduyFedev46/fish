// API kỳ giá khuyến mãi của mặt hàng trong ERP (CR-5, CR-6; 02b §3.6):
//   GET    /api/catalog/item-promotions/?item=<id>&status=<status>&page=
//   POST   /api/catalog/item-promotions/
//   POST   /api/catalog/item-promotions/preview/
//   PATCH  /api/catalog/item-promotions/<id>/
//   POST   /api/catalog/item-promotions/<id>/end/
//   POST   /api/catalog/item-promotions/<id>/cancel/
//   GET    /api/catalog/items/?...&on_promotion=1
// Không có DELETE (BE trả 405). Mọi cuộc gọi đi qua `apiFetch` và tự loại bỏ mock khỏi bản build thật khi NEXT_PUBLIC_USE_MOCK !== "1".

import { apiFetch, type Paginated } from "@/shared/lib/http";
import { itemListQuery, listItems } from "../api";
import type { CatalogItem } from "../types";
import { mockItemsWithPromotionApi, mockPromotionApi } from "./mock";
import type {
  CatalogListParams,
  EndPromotionInput,
  ItemPromotion,
  ItemPromotionInput,
  ItemPromotionPatch,
  ItemPromotionPreview,
  PromotionListParams,
} from "./types";

const PROMOTIONS = "/api/catalog/item-promotions/";
const ITEMS = "/api/catalog/items/";

const promoMock = () => (process.env.NEXT_PUBLIC_USE_MOCK === "1" ? mockPromotionApi : undefined);
const itemsPromoMock = () => (process.env.NEXT_PUBLIC_USE_MOCK === "1" ? mockItemsWithPromotionApi : undefined);

/** Chuỗi query của `/api/catalog/item-promotions/`; bỏ tham số rỗng. */
export function promotionQuery(params: PromotionListParams, page = 1): string {
  const qs = new URLSearchParams();
  if (params.item !== undefined && params.item !== null) qs.set("item", String(params.item));
  if (params.status) qs.set("status", params.status);
  if (page > 1) qs.set("page", String(page));
  const text = qs.toString();
  return text ? `?${text}` : "";
}

/** Chuỗi query của `/api/catalog/items/` có kèm `on_promotion=1` khi lọc mặt hàng đang khuyến mãi. */
export function catalogItemsWithPromotionQuery(params: CatalogListParams, page = 1): string {
  const base = itemListQuery(params, 1).replace(/^\?/, "");
  const qs = new URLSearchParams(base);
  if (params.onPromotion) qs.set("on_promotion", params.onPromotion);
  if (page > 1) qs.set("page", String(page));
  const text = qs.toString();
  return text ? `?${text}` : "";
}

/** GET `/api/catalog/items/` hỗ trợ thêm `on_promotion=1` mà không sửa `catalog/api.ts` (lô A). */
export function listItemsWithPromotion(
  params: CatalogListParams,
  page = 1,
  signal?: AbortSignal,
): Promise<Paginated<CatalogItem>> {
  if (!params.onPromotion) return listItems(params, page, signal);
  return apiFetch<Paginated<CatalogItem>>(ITEMS + catalogItemsWithPromotionQuery(params, page), {
    signal,
    mock: itemsPromoMock(),
  });
}

/** GET `/api/catalog/item-promotions/?item=&status=&page=` — mới nhất trước (`-start_date`, `-id`). Cần `catalog.view_itempromotion`. */
export function listPromotions(
  params: PromotionListParams,
  page = 1,
  signal?: AbortSignal,
): Promise<Paginated<ItemPromotion>> {
  return apiFetch<Paginated<ItemPromotion>>(PROMOTIONS + promotionQuery(params, page), {
    signal,
    mock: promoMock(),
  });
}

/** Đọc hết các trang kỳ khuyến mãi đang chạy (`?status=running`, trần 20 trang an toàn) để gắn huy hiệu ở danh sách món và nhắc ở hộp đặt giá. */
export async function listAllRunningPromotions(signal?: AbortSignal): Promise<ItemPromotion[]> {
  const all: ItemPromotion[] = [];
  for (let page = 1; page <= 20; page += 1) {
    const res = await listPromotions({ status: "running" }, page, signal);
    all.push(...res.results);
    if (!res.next) break;
  }
  return all;
}

/** POST `/api/catalog/item-promotions/` → 201. Cần `catalog.add_itempromotion`. */
export function createPromotion(input: ItemPromotionInput): Promise<ItemPromotion> {
  return apiFetch<ItemPromotion>(PROMOTIONS, { method: "POST", body: input, mock: promoMock() });
}

/** POST `/api/catalog/item-promotions/preview/` → 200 (không ghi DB, không ghi nhật ký, `id: null`). Cần `catalog.add_itempromotion`. */
export function previewPromotion(input: ItemPromotionInput, signal?: AbortSignal): Promise<ItemPromotionPreview> {
  return apiFetch<ItemPromotionPreview>(`${PROMOTIONS}preview/`, {
    method: "POST",
    body: input,
    signal,
    mock: promoMock(),
  });
}

/** PATCH `/api/catalog/item-promotions/<id>/` → 200. Cần `catalog.change_itempromotion`. */
export function updatePromotion(id: number, patch: ItemPromotionPatch): Promise<ItemPromotion> {
  return apiFetch<ItemPromotion>(`${PROMOTIONS}${id}/`, { method: "PATCH", body: patch, mock: promoMock() });
}

/** POST `/api/catalog/item-promotions/<id>/end/` → 200 (chỉ kỳ `running`). Cần `catalog.change_itempromotion`. */
export function endPromotion(id: number, input: EndPromotionInput): Promise<ItemPromotion> {
  return apiFetch<ItemPromotion>(`${PROMOTIONS}${id}/end/`, { method: "POST", body: input, mock: promoMock() });
}

/** POST `/api/catalog/item-promotions/<id>/cancel/` → 200 (chỉ kỳ `scheduled`). Cần `catalog.change_itempromotion`. */
export function cancelPromotion(id: number): Promise<ItemPromotion> {
  return apiFetch<ItemPromotion>(`${PROMOTIONS}${id}/cancel/`, { method: "POST", body: {}, mock: promoMock() });
}
