"use client";

// Các danh sách phân trang của màn Danh mục & giá — dùng khung chung `usePagedList` (trang 1 khi bộ lọc đổi, "Tải thêm" nối
// trang kế, bỏ kết quả về trễ). `GET /api/catalog/*` là phân trang DRF thật ({count,next,previous,results}), không phải mảng trần.
// Bộ lọc chạy PHÍA SERVER; riêng ô tìm chữ là lọc phía máy trong phần đã tải (BE chưa có tham số `q`).

import { usePagedList } from "@/shared/lib/usePagedList";
import { useResource } from "@/shared/lib/useResource";
import { listItemGroups, listItemPrices, listPricingRules, listVouchers } from "./api";
import { listAllRunningPromotions, listItemsWithPromotion, listPromotions } from "./promotions/api";
import type { CatalogListParams, ItemPromotion } from "./promotions/types";
import type { CatalogItem, ItemGroup, ItemPrice, PricingRule, PricingRuleListParams, Voucher, VoucherListParams } from "./types";

const RUNNING_PROMOTIONS_KEY = "catalog:running-promotions";

export function useCatalogList(params: CatalogListParams, enabled: boolean) {
  return usePagedList<CatalogItem, CatalogListParams>((p, page) => listItemsWithPromotion(p, page), params, enabled);
}

/** Mọi mức giá của mọi mặt hàng (tab Bảng giá). Cần catalog.view_itemprice. */
export function usePriceList(enabled: boolean) {
  return usePagedList<ItemPrice, { scope: "all" }>((_p, page) => listItemPrices(null, page), { scope: "all" }, enabled);
}

/** Lịch sử giá của MỘT mặt hàng; `version` đổi (sau khi đặt giá mới) → tải lại từ trang 1. */
export function useItemPriceHistory(itemId: number, enabled: boolean, version: number) {
  return usePagedList<ItemPrice, { item: number; version: number }>((p, page) => listItemPrices(p.item, page), { item: itemId, version }, enabled);
}

export function usePricingRules(params: PricingRuleListParams, enabled: boolean) {
  return usePagedList<PricingRule, PricingRuleListParams>((p, page) => listPricingRules(p, page), params, enabled);
}

export function useItemGroups(enabled: boolean) {
  return usePagedList<ItemGroup, { scope: "all" }>((_p, page) => listItemGroups(page), { scope: "all" }, enabled);
}

/** Danh sách mã giảm giá (SHOP-3b-02). Lọc trạng thái chạy phía máy chủ. */
export function useVouchers(params: VoucherListParams, enabled: boolean) {
  return usePagedList<Voucher, VoucherListParams>((p, page) => listVouchers(p, page), params, enabled);
}

/** Lịch sử các kỳ giá khuyến mãi của MỘT mặt hàng (CR-5-AC18). Cần `catalog.view_itempromotion`. */
export function useItemPromotions(itemId: number, enabled: boolean, version: number) {
  return usePagedList<ItemPromotion, { item: number; version: number }>(
    (p, page) => listPromotions({ item: p.item }, page),
    { item: itemId, version },
    enabled,
  );
}

/** Danh sách kỳ khuyến mãi đang chạy (`?status=running`) dùng chung một request cho `ItemListTab` và `SetPriceModal` (02b §6.2). */
export function useRunningPromotions(enabled: boolean) {
  return useResource<ItemPromotion[]>(enabled ? RUNNING_PROMOTIONS_KEY : null, () => listAllRunningPromotions());
}
