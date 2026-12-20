// Quyền Django của màn Danh mục & giá (Lô 13). BE là lớp chặn thật (BusinessModelPermissions); FE chỉ ẩn nút cho gọn.
// Chủ có đủ; Quản lý chỉ xem (kể cả giá); NV kho chỉ xem mặt hàng và nhóm hàng, không thấy giá hay ưu đãi (T9).

export const CATALOG_PERM = {
  viewItem: "catalog.view_item",
  addItem: "catalog.add_item",
  changeItem: "catalog.change_item",
  changeItemImage: "catalog.change_item_image",
  viewItemPrice: "catalog.view_itemprice",
  addItemPrice: "catalog.add_itemprice",
  viewPriceList: "catalog.view_pricelist",
  viewPricingRule: "catalog.view_pricingrule",
  addPricingRule: "catalog.add_pricingrule",
  changePricingRule: "catalog.change_pricingrule",
  viewItemGroup: "catalog.view_itemgroup",
  addItemGroup: "catalog.add_itemgroup",
  changeItemGroup: "catalog.change_itemgroup",
  addBundleLine: "catalog.add_bundleline",
  /** SHOP-3b-02: Tầng 2, chỉ Chủ (uỷ được). Cần cho mọi thao tác ở màn Mã giảm giá, kể cả xem. */
  manageVoucher: "catalog.manage_voucher",
  changeItemPrice: "catalog.change_itemprice",
  /** CR-5 (02b §4, §5): kỳ giá khuyến mãi — Chủ xem/thêm/sửa, Quản lý chỉ xem. */
  viewItemPromotion: "catalog.view_itempromotion",
  addItemPromotion: "catalog.add_itempromotion",
  changeItemPromotion: "catalog.change_itempromotion",
} as const;

/**
 * FISH-66 (02b §3.1): nhập mặt hàng từ Excel cần ĐỦ 4 quyền này, đúng `IMPORT_PERMS` ở BE (`item_files/columns.py`).
 * Chỉ xét quyền, không xét tên nhóm.
 */
export const IMPORT_PERMS = [
  CATALOG_PERM.addItem,
  CATALOG_PERM.changeItem,
  CATALOG_PERM.addItemPrice,
  CATALOG_PERM.changeItemPrice,
] as const;

/** Quyền người đang xem có, gom theo việc màn cần quyết định. */
export type CatalogAbility = {
  viewPrices: boolean;
  viewRules: boolean;
  viewGroups: boolean;
  addItem: boolean;
  changeItem: boolean;
  changeImage: boolean;
  setPrice: boolean;
  addRule: boolean;
  changeRule: boolean;
  addGroup: boolean;
  changeGroup: boolean;
  manageVoucher: boolean;
  /** Có đủ cả 4 quyền nhập Excel (IMPORT_PERMS). */
  canImport: boolean;
  viewPromotions: boolean;
  addPromotion: boolean;
  changePromotion: boolean;
};

export function catalogAbility(perms: readonly string[]): CatalogAbility {
  const has = (p: string) => perms.includes(p);
  return {
    viewPrices: has(CATALOG_PERM.viewItemPrice),
    viewRules: has(CATALOG_PERM.viewPricingRule),
    viewGroups: has(CATALOG_PERM.viewItemGroup),
    addItem: has(CATALOG_PERM.addItem),
    changeItem: has(CATALOG_PERM.changeItem),
    changeImage: has(CATALOG_PERM.changeItemImage),
    setPrice: has(CATALOG_PERM.addItemPrice),
    addRule: has(CATALOG_PERM.addPricingRule),
    changeRule: has(CATALOG_PERM.changePricingRule),
    addGroup: has(CATALOG_PERM.addItemGroup),
    changeGroup: has(CATALOG_PERM.changeItemGroup),
    manageVoucher: has(CATALOG_PERM.manageVoucher),
    canImport: IMPORT_PERMS.every(has),
    viewPromotions: has(CATALOG_PERM.viewItemPromotion),
    addPromotion: has(CATALOG_PERM.addItemPromotion),
    changePromotion: has(CATALOG_PERM.changeItemPromotion),
  };
}
