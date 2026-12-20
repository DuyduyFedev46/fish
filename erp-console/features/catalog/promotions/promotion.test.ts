// Kiểm thử lô B-ERP (CR-5, CR-6, CR-7-AC7): quyền kỳ khuyến mãi, nhãn trạng thái, kiểm form, dựng PATCH,
// chặn sửa bất lợi kỳ đang chạy, câu nhắc > 50%, cảnh báo dưới giá vốn theo khoá phản hồi, câu nhắc đặt giá niêm yết,
// và hợp đồng mock API /api/catalog/item-promotions/.
import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { mockLogin, mockUsers, saveMockUsers } from "@/features/auth/mock";
import type { Paginated } from "@/shared/lib/http";
import { installFakeBackendFetch } from "@/shared/lib/testing/fakeBackendFetch";
import { Chip } from "@/shared/ui/Chip";
import { CATALOG_PERM, catalogAbility } from "../permissions";
import { EMPTY_ITEM_PARAMS, type CatalogItem } from "../types";
import {
  cancelPromotion,
  catalogItemsWithPromotionQuery,
  createPromotion,
  endPromotion,
  listItemsWithPromotion,
  listPromotions,
  previewPromotion,
  promotionQuery,
  updatePromotion,
} from "./api";
import { PROMOTION_MSG as PM } from "./messages";
import { mockItemsWithPromotionApi, mockPromotionApi, resetPromotions } from "./mock";
import {
  computePromotionStatus,
  draftOfPromotion,
  emptyPromotionDraft,
  listPriceBelowRunningPromoWarning,
  PROMOTION_ACTIVE_BADGE,
  PROMOTION_STATUS,
  promotionDiscountSummary,
  promotionEndReasonText,
  promotionInputOf,
  promotionPatchOf,
  promotionStatusLabel,
  promotionWarningsOf,
  validateEndPromotion,
  validatePromotionCreate,
  validatePromotionUpdate,
} from "./promotionModel";
import type { ItemPromotion, ItemPromotionPreview } from "./types";

function tokenOf(username: string): string {
  const res = mockLogin({ method: "POST", path: "/api/auth/token/", body: { username, password: "demo1234" }, token: null });
  if (res.status !== 200) throw new Error(`login failed for ${username}: ${res.status}`);
  return (res.body as { token: string }).token;
}

function callPromo(username: string | null, method: "GET" | "POST" | "PATCH" | "DELETE", path: string, body?: unknown) {
  const token = username ? tokenOf(username) : null;
  return mockPromotionApi({ method, path, body, token });
}

const SAMPLE_RUNNING: ItemPromotion = {
  id: 31,
  item: 1,
  item_code: "CA-THU",
  sale_price: "150000",
  start_date: "2026-12-21",
  end_date: "2026-12-23",
  status: "running",
  list_price: "200000",
  discount_amount: "50000",
  discount_percent: 25,
  compare_at_price: "200000",
  over_half_warning: false,
  below_cost_warning: true,
  created_by_name: "Lộc",
  created_at: "2026-12-21T02:00:00Z",
  ended_at: null,
  end_reason: null,
  end_reason_note: "",
  cancelled_at: null,
};

const SAMPLE_SCHEDULED: ItemPromotion = {
  ...SAMPLE_RUNNING,
  id: 32,
  sale_price: "160000",
  start_date: "2026-12-24",
  end_date: "2026-12-26",
  status: "scheduled",
  discount_amount: "40000",
  discount_percent: 20,
  below_cost_warning: false,
};

describe("quyền kỳ khuyến mãi (CR-5-AC20, 02b §5)", () => {
  it("Chủ có xem/thêm/sửa kỳ; Quản lý chỉ xem; NV kho không có quyền nào", () => {
    const owner = catalogAbility(Object.values(CATALOG_PERM));
    expect(owner.viewPromotions).toBe(true);
    expect(owner.addPromotion).toBe(true);
    expect(owner.changePromotion).toBe(true);

    const manager = catalogAbility([CATALOG_PERM.viewItem, CATALOG_PERM.viewItemPrice, CATALOG_PERM.viewItemPromotion]);
    expect(manager.viewPromotions).toBe(true);
    expect(manager.addPromotion).toBe(false);
    expect(manager.changePromotion).toBe(false);

    const warehouse = catalogAbility([CATALOG_PERM.viewItem, CATALOG_PERM.viewItemGroup]);
    expect(warehouse.viewPromotions).toBe(false);
    expect(warehouse.addPromotion).toBe(false);
    expect(warehouse.changePromotion).toBe(false);
  });
});

describe("nhãn trạng thái và tính trạng thái theo ngày giờ VN (CR-5-AC1, AC2, AC13, AC14, AC17)", () => {
  it("đủ 5 nhãn trạng thái chuẩn tiếng Việt, không lộ mã thô", () => {
    expect(Object.keys(PROMOTION_STATUS).sort()).toEqual(["cancelled", "ended", "ended_early", "running", "scheduled"]);
    expect(promotionStatusLabel("running")).toBe("Đang chạy");
    expect(promotionStatusLabel("scheduled")).toBe("Sắp chạy");
    expect(promotionStatusLabel("ended")).toBe("Đã kết thúc");
    expect(promotionStatusLabel("ended_early")).toBe("Đã kết thúc sớm");
    expect(promotionStatusLabel("cancelled")).toBe("Đã huỷ");
  });

  it("tính trạng thái theo ưu tiên cancelled > ended_early > ended > scheduled > running", () => {
    const base = { start_date: "2026-12-21", end_date: "2026-12-23", ended_at: null, cancelled_at: null };
    expect(computePromotionStatus(base, "2026-12-20")).toBe("scheduled");
    expect(computePromotionStatus(base, "2026-12-21")).toBe("running");
    expect(computePromotionStatus(base, "2026-12-23")).toBe("running");
    expect(computePromotionStatus(base, "2026-12-24")).toBe("ended");
    expect(computePromotionStatus({ ...base, ended_at: "2026-12-21T03:00:00Z" }, "2026-12-21")).toBe("ended_early");
    expect(computePromotionStatus({ ...base, cancelled_at: "2026-12-20T03:00:00Z" }, "2026-12-20")).toBe("cancelled");
  });

  it("hiển thị mức giảm và lý do kết thúc sớm", () => {
    expect(promotionDiscountSummary({ discount_amount: "50000", discount_percent: 25 })).toBe("Giảm 50.000 đ, −25%");
    expect(promotionDiscountSummary({ discount_amount: "50000", discount_percent: null })).toBe("Giảm 50.000 đ");
    expect(promotionEndReasonText({ end_reason: null, end_reason_note: "" })).toBeNull();
    expect(promotionEndReasonText({ end_reason: "out_of_stock", end_reason_note: "" })).toBe("Hết hàng");
    expect(promotionEndReasonText({ end_reason: "other", end_reason_note: "Đổi thực đơn ngày lễ" })).toBe("Đổi thực đơn ngày lễ");
  });
});

describe("kiểm form tạo kỳ khuyến mãi (CR-5-AC1, AC5, AC6, AC7)", () => {
  const TODAY = "2026-12-21";

  it("nháp mặc định lấy từ hôm nay tới hôm nay và tạo thân POST nguyên đồng", () => {
    const draft = { ...emptyPromotionDraft(TODAY), salePrice: "150.000" };
    expect(validatePromotionCreate(draft, TODAY)).toEqual({});
    expect(promotionInputOf(7, draft)).toEqual({
      item: 7,
      sale_price: "150000",
      start_date: "2026-12-21",
      end_date: "2026-12-21",
    });
  });

  it("từ chối giá 0, âm, có phần lẻ đồng hoặc chữ (CR-5-AC5)", () => {
    for (const bad of ["", "0", "-1000", "150000.5", "150,5", "abc"]) {
      expect(validatePromotionCreate({ salePrice: bad, startDate: TODAY, endDate: TODAY }, TODAY).salePrice).toBe(PM.salePricePositive);
    }
    expect(validatePromotionCreate({ salePrice: "150000.00", startDate: TODAY, endDate: TODAY }, TODAY)).toEqual({});
  });

  it("bắt buộc ngày kết thúc, chặn kết thúc trước bắt đầu và bắt đầu ở quá khứ (CR-5-AC6, AC7)", () => {
    expect(validatePromotionCreate({ salePrice: "150.000", startDate: TODAY, endDate: "" }, TODAY).endDate).toBe(PM.endDateRequired);
    expect(validatePromotionCreate({ salePrice: "150.000", startDate: "2026-12-24", endDate: "2026-12-23" }, TODAY).endDate).toBe(
      PM.endDateBeforeStart,
    );
    expect(validatePromotionCreate({ salePrice: "150.000", startDate: "2026-12-20", endDate: TODAY }, TODAY).startDate).toBe(
      PM.startDatePast,
    );
  });
});

describe("sửa kỳ đang chạy và sắp chạy, dựng PATCH (CR-5-AC11, AC12, AC13)", () => {
  const TODAY = "2026-12-22";

  it("kỳ đang chạy: cho phép hạ giá và gia hạn, PATCH chỉ gửi trường đổi (CR-5-AC11)", () => {
    const base = draftOfPromotion(SAMPLE_RUNNING);
    expect(promotionPatchOf(SAMPLE_RUNNING, base)).toEqual({});

    const lowered = { ...base, salePrice: "140.000" };
    expect(validatePromotionUpdate(SAMPLE_RUNNING, lowered, TODAY)).toEqual({});
    expect(promotionPatchOf(SAMPLE_RUNNING, lowered)).toEqual({ sale_price: "140000" });

    const extended = { ...base, endDate: "2026-12-25" };
    expect(validatePromotionUpdate(SAMPLE_RUNNING, extended, TODAY)).toEqual({});
    expect(promotionPatchOf(SAMPLE_RUNNING, extended)).toEqual({ end_date: "2026-12-25" });
  });

  it("kỳ đang chạy: chặn nâng giá, rút ngày kết thúc hoặc đổi ngày bắt đầu (CR-5-AC12)", () => {
    const base = draftOfPromotion(SAMPLE_RUNNING);
    expect(validatePromotionUpdate(SAMPLE_RUNNING, { ...base, salePrice: "160.000" }, TODAY).salePrice).toBe(PM.runningUnfavorable);
    expect(validatePromotionUpdate(SAMPLE_RUNNING, { ...base, endDate: "2026-12-22" }, TODAY).endDate).toBe(PM.runningUnfavorable);
    expect(validatePromotionUpdate(SAMPLE_RUNNING, { ...base, startDate: "2026-12-22" }, TODAY).startDate).toBe(PM.runningUnfavorable);
  });

  it("kỳ sắp chạy: cho sửa tự do giá và ngày trong luật tạo mới (CR-5-AC13)", () => {
    const base = draftOfPromotion(SAMPLE_SCHEDULED);
    const raisedAndMoved = { salePrice: "175.000", startDate: "2026-12-25", endDate: "2026-12-25" };
    expect(validatePromotionUpdate(SAMPLE_SCHEDULED, raisedAndMoved, TODAY)).toEqual({});
    expect(promotionPatchOf(SAMPLE_SCHEDULED, raisedAndMoved)).toEqual({
      sale_price: "175000",
      start_date: "2026-12-25",
      end_date: "2026-12-25",
    });
    expect(validatePromotionUpdate(SAMPLE_SCHEDULED, { ...base, startDate: "2026-12-21" }, TODAY).startDate).toBe(PM.startDatePast);
  });
});

describe("câu nhắc > 50%, cảnh báo dưới giá vốn theo khoá, và câu nhắc đặt giá niêm yết (CR-5-AC10, CR-6, CR-7-AC7)", () => {
  it("hiện câu nhắc > 50% khi over_half_warning = true, không chặn lưu (CR-5-AC10)", () => {
    const preview: Pick<ItemPromotionPreview, "over_half_warning" | "below_cost_warning"> = {
      over_half_warning: true,
      below_cost_warning: false,
    };
    expect(promotionWarningsOf(preview)).toEqual({
      overHalf: "Mức giảm trên 50% giá niêm yết. Anh kiểm lại trước khi lưu.",
      belowCost: null,
    });
  });

  it("chỉ hiện cảnh báo dưới giá vốn khi phản hồi CÓ khoá below_cost_warning = true (CR-6-AC1, AC2, AC3)", () => {
    expect(promotionWarningsOf({ over_half_warning: false, below_cost_warning: true }).belowCost).toBe(
      "Giá khuyến mãi thấp hơn giá vốn bình quân lô đang bán.",
    );
    expect(promotionWarningsOf({ over_half_warning: false, below_cost_warning: false }).belowCost).toBeNull();
    // Người không có view_cost: phản hồi không có khoá below_cost_warning → tuyệt đối không hiện câu cảnh báo.
    const withoutCostKey: Pick<ItemPromotionPreview, "over_half_warning"> = { over_half_warning: false };
    expect("below_cost_warning" in withoutCostKey).toBe(false);
    expect(promotionWarningsOf(withoutCostKey).belowCost).toBeNull();
  });

  it("SetPriceModal: nhắc khi giá niêm yết mới ≤ giá khuyến mãi đang chạy (CR-7-AC7)", () => {
    const promos = [{ sale_price: "240000", status: "running" as const }];
    expect(listPriceBelowRunningPromoWarning("230.000", promos)).toBe("Giá niêm yết mới thấp hơn giá khuyến mãi đang chạy.");
    expect(listPriceBelowRunningPromoWarning("240.000", promos)).toBe("Giá niêm yết mới thấp hơn giá khuyến mãi đang chạy.");
    expect(listPriceBelowRunningPromoWarning("250.000", promos)).toBeNull();
    expect(listPriceBelowRunningPromoWarning("230.000", [{ sale_price: "240000", status: "scheduled" as const }])).toBeNull();
  });
});

describe("kiểm hộp kết thúc sớm khuyến mãi (CR-5-AC14, AC15, 02b §3.6.2)", () => {
  it("bắt chọn lý do; Hết hàng không bắt ghi chú; Lý do khác bắt ghi chú và chặn số điện thoại", () => {
    expect(validateEndPromotion({ endReason: "", endReasonNote: "" }).endReason).toBeTruthy();
    expect(validateEndPromotion({ endReason: "out_of_stock", endReasonNote: "" })).toEqual({});
    expect(validateEndPromotion({ endReason: "other", endReasonNote: "   " }).endReasonNote).toBe("Ghi lý do kết thúc sớm.");
    expect(validateEndPromotion({ endReason: "other", endReasonNote: "Khách hỏi 0900000001" }).endReasonNote).toBeTruthy();
    expect(validateEndPromotion({ endReason: "other", endReasonNote: "x".repeat(201) }).endReasonNote).toBeTruthy();
    expect(validateEndPromotion({ endReason: "other", endReasonNote: "Đợt giảm lễ kết thúc sớm" })).toEqual({});
  });
});

describe("chuỗi truy vấn API kỳ khuyến mãi và lọc mặt hàng on_promotion", () => {
  it("promotionQuery và catalogItemsWithPromotionQuery giữ đúng tham số contract", () => {
    expect(promotionQuery({}, 1)).toBe("");
    expect(promotionQuery({ item: 7 }, 1)).toBe("?item=7");
    expect(promotionQuery({ status: "running" }, 2)).toBe("?status=running&page=2");
    expect(catalogItemsWithPromotionQuery({ ...EMPTY_ITEM_PARAMS, onPromotion: "" }, 1)).toBe("");
    expect(catalogItemsWithPromotionQuery({ ...EMPTY_ITEM_PARAMS, group: "3", onPromotion: "1" }, 2)).toBe(
      "?item_group=3&on_promotion=1&page=2",
    );
  });
});

describe("mock API /api/catalog/item-promotions/ theo contract 02b §3.6", () => {
  beforeEach(() => {
    resetPromotions();
  });

  it("phân quyền: khách 401; NV kho/giao/gọi xác nhận 403; Quản lý GET 200 nhưng POST/PATCH/end/cancel/preview 403; DELETE 405", () => {
    expect(callPromo(null, "GET", "/api/catalog/item-promotions/").status).toBe(401);
    for (const roleUser of ["kho1", "giao1", "cs1"]) {
      expect(callPromo(roleUser, "GET", "/api/catalog/item-promotions/").status).toBe(403);
      expect(callPromo(roleUser, "POST", "/api/catalog/item-promotions/", {}).status).toBe(403);
    }
    expect(callPromo("ql1", "GET", "/api/catalog/item-promotions/?item=1").status).toBe(200);
    expect(callPromo("ql1", "POST", "/api/catalog/item-promotions/", { item: 2, sale_price: "80000", start_date: "2099-01-01", end_date: "2099-01-02" }).status).toBe(403);
    expect(callPromo("ql1", "POST", "/api/catalog/item-promotions/preview/", { item: 2, sale_price: "80000", start_date: "2099-01-01", end_date: "2099-01-02" }).status).toBe(403);
    expect(callPromo("ql1", "PATCH", "/api/catalog/item-promotions/1/", { sale_price: "150000" }).status).toBe(403);
    expect(callPromo("ql1", "POST", "/api/catalog/item-promotions/1/end/", { end_reason: "out_of_stock" }).status).toBe(403);
    expect(callPromo("ql1", "POST", "/api/catalog/item-promotions/3/cancel/", {}).status).toBe(403);

    // DELETE luôn 405, bản ghi còn nguyên (CR-5-AC16).
    const beforeCount = (callPromo("loc", "GET", "/api/catalog/item-promotions/").body as Paginated<ItemPromotion>).count;
    expect(callPromo("loc", "DELETE", "/api/catalog/item-promotions/1/").status).toBe(405);
    const afterCount = (callPromo("loc", "GET", "/api/catalog/item-promotions/").body as Paginated<ItemPromotion>).count;
    expect(afterCount).toBe(beforeCount);
  });

  it("preview không ghi DB, tạo kỳ mới kiểm đủ ràng buộc giá, chồng kỳ, món ẩn (CR-5-AC1..AC10, AC22)", () => {
    const before = (callPromo("loc", "GET", "/api/catalog/item-promotions/?item=2").body as Paginated<ItemPromotion>).count;
    // Item 2 (CA-BASA) giá niêm yết seed = 95.000
    const prev = callPromo("loc", "POST", "/api/catalog/item-promotions/preview/", {
      item: 2,
      sale_price: "40000",
      start_date: "2099-05-01",
      end_date: "2099-05-03",
    });
    expect(prev.status).toBe(200);
    const prevBody = prev.body as ItemPromotionPreview;
    expect(prevBody.id).toBeNull();
    expect(prevBody.over_half_warning).toBe(true);
    expect((callPromo("loc", "GET", "/api/catalog/item-promotions/?item=2").body as Paginated<ItemPromotion>).count).toBe(before);

    // Giá >= niêm yết -> 400 (CR-5-AC4)
    const tooHigh = callPromo("loc", "POST", "/api/catalog/item-promotions/", {
      item: 2,
      sale_price: "95000",
      start_date: "2099-05-01",
      end_date: "2099-05-03",
    });
    expect(tooHigh.status).toBe(400);
    expect((tooHigh.body as Record<string, string[]>).sale_price?.[0]).toBe("Giá khuyến mãi phải thấp hơn giá niêm yết.");

    // Tạo kỳ hợp lệ (> 50% vẫn 201, CR-5-AC10)
    const created = callPromo("loc", "POST", "/api/catalog/item-promotions/", {
      item: 2,
      sale_price: "40000",
      start_date: "2099-05-01",
      end_date: "2099-05-03",
    });
    expect(created.status).toBe(201);

    // Chồng kỳ -> 400 (CR-5-AC8)
    const overlap = callPromo("loc", "POST", "/api/catalog/item-promotions/", {
      item: 2,
      sale_price: "70000",
      start_date: "2099-05-03",
      end_date: "2099-05-05",
    });
    expect(overlap.status).toBe(400);
    expect((overlap.body as Record<string, string[]>).start_date?.[0]).toBe("Đã có kỳ khuyến mãi khác trong khoảng ngày này.");

    // Món đang ẩn (item 5: GHEO-BIEN is_active = false) -> 400 (CR-5-AC22)
    const inactive = callPromo("loc", "POST", "/api/catalog/item-promotions/", {
      item: 5,
      sale_price: "200000",
      start_date: "2099-05-01",
      end_date: "2099-05-02",
    });
    expect(inactive.status).toBe(400);
    expect((inactive.body as Record<string, string[]>).item?.[0]).toBe("Món chưa mở bán, chưa đặt được khuyến mãi.");
  });

  it("sửa kỳ đang chạy, kết thúc sớm và huỷ kỳ sắp chạy đúng luật (CR-5-AC11..AC15)", () => {
    const list = (callPromo("loc", "GET", "/api/catalog/item-promotions/?item=1").body as Paginated<ItemPromotion>).results;
    const running = list.find((p) => p.status === "running")!;
    const scheduled = list.find((p) => p.status === "scheduled")!;

    // Nâng giá kỳ đang chạy -> 400 (CR-5-AC12)
    const badRaise = callPromo("loc", "PATCH", `/api/catalog/item-promotions/${running.id}/`, { sale_price: "180000" });
    expect(badRaise.status).toBe(400);

    // Hạ giá kỳ đang chạy -> 200 (CR-5-AC11)
    const lowered = callPromo("loc", "PATCH", `/api/catalog/item-promotions/${running.id}/`, { sale_price: "150000" });
    expect(lowered.status).toBe(200);
    expect((lowered.body as ItemPromotion).sale_price).toBe("150000");

    // Kết thúc sớm với lý do other thiếu ghi chú -> 400 (CR-5-AC15)
    const missingNote = callPromo("loc", "POST", `/api/catalog/item-promotions/${running.id}/end/`, {
      end_reason: "other",
      end_reason_note: "",
    });
    expect(missingNote.status).toBe(400);

    // Kết thúc sớm với out_of_stock -> 200 ended_early (CR-5-AC14)
    const ended = callPromo("loc", "POST", `/api/catalog/item-promotions/${running.id}/end/`, {
      end_reason: "out_of_stock",
      end_reason_note: "",
    });
    expect(ended.status).toBe(200);
    expect((ended.body as ItemPromotion).status).toBe("ended_early");

    // Huỷ kỳ sắp chạy -> 200 cancelled, bản ghi còn (CR-5-AC13)
    const cancelled = callPromo("loc", "POST", `/api/catalog/item-promotions/${scheduled.id}/cancel/`, {});
    expect(cancelled.status).toBe(200);
    expect((cancelled.body as ItemPromotion).status).toBe("cancelled");
  });

  it("không rò giá vốn: người thiếu view_costprice không nhận khoá below_cost_warning ở mọi mức giá (CR-6-AC1..AC5)", () => {
    // 1. GET lịch sử: Quản lý mặc định có view_itempromotion nhưng không có view_costprice → không có khoá below_cost_warning.
    const ownerList = (callPromo("loc", "GET", "/api/catalog/item-promotions/?item=1").body as Paginated<ItemPromotion>).results;
    const mgrList = (callPromo("ql1", "GET", "/api/catalog/item-promotions/?item=1").body as Paginated<ItemPromotion>).results;
    expect(ownerList[0]).toHaveProperty("below_cost_warning");
    expect(mgrList[0]).not.toHaveProperty("below_cost_warning");

    // 2. Gán trực tiếp add/change_itempromotion cho ql1 (vẫn không có view_costprice, 02b §9 TL-1): thử nhiều mức giá → cùng tập khoá.
    const mem = new Map<string, string>();
    vi.stubGlobal("window", {
      localStorage: {
        getItem: (k: string) => mem.get(k) ?? null,
        setItem: (k: string, v: string) => void mem.set(k, v),
        removeItem: (k: string) => void mem.delete(k),
      },
    });
    try {
      const users = mockUsers();
      const mgr = users.find((u) => u.username === "ql1")!;
      mgr.extra_perms = [CATALOG_PERM.addItemPromotion, CATALOG_PERM.changeItemPromotion, CATALOG_PERM.viewItemPromotion];
      saveMockUsers(users);

      const ownerPreview = callPromo("loc", "POST", "/api/catalog/item-promotions/preview/", {
        item: 2,
        sale_price: "50000",
        start_date: "2099-06-01",
        end_date: "2099-06-02",
      });
      expect(ownerPreview.status).toBe(200);
      expect((ownerPreview.body as ItemPromotionPreview).below_cost_warning).toBe(true);
      const ownerKeys = Object.keys(ownerPreview.body as Record<string, unknown>).sort();
      expect(ownerKeys).toContain("below_cost_warning");

      const mgrLow = callPromo("ql1", "POST", "/api/catalog/item-promotions/preview/", {
        item: 2,
        sale_price: "50000",
        start_date: "2099-06-01",
        end_date: "2099-06-02",
      });
      const mgrHigh = callPromo("ql1", "POST", "/api/catalog/item-promotions/preview/", {
        item: 2,
        sale_price: "90000",
        start_date: "2099-06-01",
        end_date: "2099-06-02",
      });
      expect(mgrLow.status).toBe(200);
      expect(mgrHigh.status).toBe(200);
      const lowKeys = Object.keys(mgrLow.body as Record<string, unknown>).sort();
      const highKeys = Object.keys(mgrHigh.body as Record<string, unknown>).sort();
      expect(lowKeys).toEqual(highKeys);
      expect(lowKeys).not.toContain("below_cost_warning");
      expect(ownerKeys.filter((k) => !lowKeys.includes(k))).toEqual(["below_cost_warning"]);
    } finally {
      vi.unstubAllGlobals();
    }
  });

  it("lọc danh sách mặt hàng ?on_promotion=1 chỉ trả mặt hàng đang có kỳ running (CR-5-AC18)", () => {
    const token = tokenOf("loc");
    const res = mockItemsWithPromotionApi({
      method: "GET",
      path: "/api/catalog/items/?on_promotion=1",
      token,
    });
    expect(res.status).toBe(200);
    const items = (res.body as Paginated<CatalogItem>).results;
    expect(items.length).toBeGreaterThan(0);
    const runningPromos = (callPromo("loc", "GET", "/api/catalog/item-promotions/?status=running").body as Paginated<ItemPromotion>).results;
    const runningIds = new Set(runningPromos.map((p) => p.item));
    expect(items.every((it) => runningIds.has(it.id))).toBe(true);
  });
});

describe("kết xuất Chip trạng thái và gọi mạng thật (NEXT_PUBLIC_USE_MOCK=0)", () => {
  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it("Chip kết xuất đúng nhãn và tông màu của kỳ khuyến mãi và huy hiệu danh sách", () => {
    const runningChip = renderToStaticMarkup(createElement(Chip, { table: PROMOTION_STATUS, value: "running" }));
    expect(runningChip).toBe('<span class="stat-chip good">Đang chạy</span>');
    const earlyChip = renderToStaticMarkup(createElement(Chip, { table: PROMOTION_STATUS, value: "ended_early" }));
    expect(earlyChip).toBe('<span class="stat-chip warn">Đã kết thúc sớm</span>');
    const badgeChip = renderToStaticMarkup(createElement(Chip, { entry: PROMOTION_ACTIVE_BADGE }));
    expect(badgeChip).toBe('<span class="stat-chip good">Đang khuyến mãi</span>');
  });

  it("các hàm API gửi đúng URL và thân JSON một lớp khi gọi backend thật", async () => {
    const { sent } = installFakeBackendFetch({ count: 0, next: null, previous: null, results: [] });
    await listPromotions({ item: 7, status: "running" }, 2);
    await listItemsWithPromotion({ ...EMPTY_ITEM_PARAMS, group: "3", onPromotion: "1" }, 1);
    await createPromotion({ item: 7, sale_price: "150000", start_date: "2026-12-21", end_date: "2026-12-22" });
    await previewPromotion({ item: 7, sale_price: "150000", start_date: "2026-12-21", end_date: "2026-12-22" });
    await updatePromotion(31, { sale_price: "140000" });
    await endPromotion(31, { end_reason: "out_of_stock", end_reason_note: "" });
    await cancelPromotion(32);

    expect(sent.map((r) => `${r.method} ${r.path}`)).toEqual([
      "GET /api/catalog/item-promotions/?item=7&status=running&page=2",
      "GET /api/catalog/items/?item_group=3&on_promotion=1",
      "POST /api/catalog/item-promotions/",
      "POST /api/catalog/item-promotions/preview/",
      "PATCH /api/catalog/item-promotions/31/",
      "POST /api/catalog/item-promotions/31/end/",
      "POST /api/catalog/item-promotions/32/cancel/",
    ]);
    expect(sent[2].parsedBody).toEqual({ item: 7, sale_price: "150000", start_date: "2026-12-21", end_date: "2026-12-22" });
    expect(sent[4].parsedBody).toEqual({ sale_price: "140000" });
    expect(sent[5].parsedBody).toEqual({ end_reason: "out_of_stock", end_reason_note: "" });
    expect(sent[6].parsedBody).toEqual({});
  });
});
