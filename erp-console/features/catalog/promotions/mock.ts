// Mock API kỳ giá khuyến mãi — CHỈ chạy khi NEXT_PUBLIC_USE_MOCK=1 (bản build thật loại bỏ file này qua nhánh `mock()`).
// Mô phỏng đúng contract 02b §3.6 cho `/api/catalog/item-promotions/` và tham số `?on_promotion=1` của `/api/catalog/items/`:
//  - GET ?item=&status=&page=  → cần `catalog.view_itempromotion` (Chủ, Quản lý); NV kho/giao/gọi xác nhận 403; khách 401.
//  - POST /, POST /preview/    → cần `catalog.add_itempromotion`; preview không ghi DB, trả `id: null`.
//  - PATCH /<id>/              → cần `catalog.change_itempromotion`; kỳ `running` chỉ hạ giá hoặc gia hạn; `scheduled` sửa tự do.
//  - POST /<id>/end/           → cần `catalog.change_itempromotion`; chỉ kỳ `running`, bắt lý do (`other` bắt ghi chú, chặn ≥ 9 số).
//  - POST /<id>/cancel/        → cần `catalog.change_itempromotion`; chỉ kỳ `scheduled`, bản ghi còn.
//  - DELETE                    → 405 METHOD_NOT_ALLOWED (chứng từ không xoá).
//  - `below_cost_warning`: CHỈ gắn khoá khi người gọi có `inventory.view_costprice` (CR-6, bất biến 1).
// Toàn bộ dữ liệu là dữ liệu giả trong bộ nhớ trang, không có dữ liệu cá nhân.

import { MOCK_UNAUTHORIZED, mockRequireUser } from "@/features/auth/mock";
import type { Me } from "@/features/auth/types";
import { dateKeyInVietnam, todayInVietnam } from "@/shared/lib/format";
import type { MockRequest, MockResponse, Paginated } from "@/shared/lib/http";
import { addDays } from "../catalogModel";
import { mockCatalogApi } from "../mock";
import { CATALOG_PERM as P } from "../permissions";
import type { CatalogItem, ItemPrice } from "../types";
import { hasLongDigitRun } from "../voucherModel";
import { PROMOTION_MSG as PM } from "./messages";
import { computePromotionStatus, normalizeMoneyDigits, parseSalePrice } from "./promotionModel";
import type { ItemPromotion, ItemPromotionPreview, PromotionEndReason, PromotionStatus } from "./types";

const PAGE_SIZE = 20;
const ITEMS_PAGE_SIZE = 8;
const COMPARE_AT_DAYS = 7;
const WARN_DISCOUNT_PERCENT = 50;
const VIEW_COST_PERM = "inventory.view_costprice";

const err = (status: number, code: string, detail: string): MockResponse => ({ status, body: { detail, code } });
const FORBIDDEN = err(403, "FORBIDDEN", "Bạn không được cấp quyền để thực hiện hành động này.");
const NOT_FOUND = err(404, "NOT_FOUND", "Không tìm thấy.");
const NOT_ALLOWED = err(405, "METHOD_NOT_ALLOWED", "Phương thức không được chấp nhận.");

const has = (me: Me, perm: string) => me.permissions.includes(perm);

type StoredPromotion = {
  id: number;
  item: number;
  sale_price: string;
  start_date: string;
  end_date: string;
  created_by_name: string;
  created_at: string;
  ended_at: string | null;
  end_reason: "" | PromotionEndReason | null;
  end_reason_note: string;
  cancelled_at: string | null;
};

/** Giá vốn bình quân giả theo id mặt hàng (chỉ dùng nội bộ trong mock để tính cờ `below_cost_warning`; item 4 để trống = chưa có lô). */
const MOCK_AVG_COST_BY_ITEM: Readonly<Record<number, string>> = {
  1: "180000",
  2: "65000",
  3: "290000",
  6: "320000",
  7: "140000",
};

function agoIso(days: number): string {
  return new Date(Date.now() - days * 86_400_000).toISOString();
}

function seed(): StoredPromotion[] {
  const today = todayInVietnam();
  return [
    {
      id: 1,
      item: 1,
      sale_price: "165000",
      start_date: today,
      end_date: addDays(today, 2),
      created_by_name: "Lộc",
      created_at: agoIso(0),
      ended_at: null,
      end_reason: null,
      end_reason_note: "",
      cancelled_at: null,
    },
    {
      id: 2,
      item: 1,
      sale_price: "198000",
      start_date: addDays(today, -17),
      end_date: addDays(today, -15),
      created_by_name: "Lộc",
      created_at: agoIso(18),
      ended_at: null,
      end_reason: null,
      end_reason_note: "",
      cancelled_at: null,
    },
    {
      id: 3,
      item: 1,
      sale_price: "176000",
      start_date: addDays(today, 5),
      end_date: addDays(today, 7),
      created_by_name: "Lộc",
      created_at: agoIso(0),
      ended_at: null,
      end_reason: null,
      end_reason_note: "",
      cancelled_at: null,
    },
    {
      id: 4,
      item: 6,
      sale_price: "350000",
      start_date: today,
      end_date: today,
      created_by_name: "Lộc",
      created_at: agoIso(0),
      ended_at: null,
      end_reason: null,
      end_reason_note: "",
      cancelled_at: null,
    },
  ];
}

let PROMOTIONS: StoredPromotion[] | null = null;
function store(): StoredPromotion[] {
  PROMOTIONS ??= seed();
  return PROMOTIONS;
}

export function resetPromotions(): void {
  PROMOTIONS = null;
}

/** Token superuser nội bộ để mock đọc mặt hàng và lịch sử giá niêm yết đang có trong `catalog/mock.ts` mà không sửa file đó. */
function internalToken(): string {
  return `mock-token-admin-${Date.now() + 1000}`;
}

function readCatalogItem(itemId: number): CatalogItem | null {
  const res = mockCatalogApi({ method: "GET", path: `/api/catalog/items/${itemId}/`, token: internalToken() }) as MockResponse;
  if (res.status !== 200) return null;
  return res.body as CatalogItem;
}

function readItemPrices(itemId: number): ItemPrice[] {
  const out: ItemPrice[] = [];
  const token = internalToken();
  for (let page = 1; page <= 20; page += 1) {
    const res = mockCatalogApi({
      method: "GET",
      path: `/api/catalog/item-prices/?item=${itemId}&page=${page}`,
      token,
    }) as MockResponse;
    if (res.status !== 200) break;
    const body = res.body as Paginated<ItemPrice>;
    out.push(...body.results);
    if (!body.next) break;
  }
  return out;
}

function listPriceOn(prices: readonly ItemPrice[], day: string): string | null {
  const live = prices
    .filter((p) => p.valid_from <= day && (p.valid_upto === null || p.valid_upto >= day))
    .sort((a, b) => b.valid_from.localeCompare(a.valid_from) || b.id - a.id);
  const top = live[0];
  return top ? normalizeMoneyDigits(top.rate) : null;
}

/** Các ngày cần kiểm trong `[startDate, endDate]`: dưới 400 ngày thì quét từng ngày; dài hơn thì quét mọi mốc biên của `ItemPrice`. */
function sampleDaysInRange(prices: readonly ItemPrice[], startDate: string, endDate: string): string[] {
  const days = new Set<string>([startDate, endDate]);
  let cursor = startDate;
  let count = 0;
  while (cursor <= endDate && count < 400) {
    days.add(cursor);
    cursor = addDays(cursor, 1);
    count += 1;
  }
  if (cursor <= endDate) {
    for (const p of prices) {
      for (const candidate of [addDays(p.valid_from, -1), p.valid_from, p.valid_upto, p.valid_upto ? addDays(p.valid_upto, 1) : null]) {
        if (candidate && candidate >= startDate && candidate <= endDate) days.add(candidate);
      }
    }
  }
  return Array.from(days).sort();
}

function effectiveEndDate(p: StoredPromotion): string {
  if (p.ended_at) {
    const endedDay = dateKeyInVietnam(p.ended_at);
    if (endedDay && endedDay < p.end_date) return endedDay;
  }
  return p.end_date;
}

function computeCompareAt(
  prices: readonly ItemPrice[],
  itemId: number,
  startDate: string,
  salePriceDigits: string,
  selfId: number | null,
): string | null {
  const refDay = addDays(startDate, -1);
  const candidate = listPriceOn(prices, refDay);
  if (!candidate || BigInt(candidate) <= BigInt(salePriceDigits)) return null;
  const others = store().filter((p) => p.item === itemId && p.id !== selfId && !p.cancelled_at);
  for (let k = 1; k <= COMPARE_AT_DAYS; k += 1) {
    const d = addDays(startDate, -k);
    if (listPriceOn(prices, d) !== candidate) return null;
    if (others.some((o) => o.start_date <= d && effectiveEndDate(o) >= d)) return null;
  }
  return candidate;
}

function serializePromotion(
  p: StoredPromotion | Omit<StoredPromotion, "id">,
  id: number | null,
  me: Me,
): ItemPromotion | ItemPromotionPreview {
  const today = todayInVietnam();
  const item = readCatalogItem(p.item);
  const prices = readItemPrices(p.item);
  const refDate = p.start_date > today ? p.start_date : today;
  const listPrice = listPriceOn(prices, refDate);
  const saleDigits = normalizeMoneyDigits(p.sale_price) ?? p.sale_price;
  let discountAmount: string | null = null;
  let discountPercent: number | null = null;
  let overHalf = false;
  if (listPrice && BigInt(listPrice) > BigInt(saleDigits)) {
    const diff = BigInt(listPrice) - BigInt(saleDigits);
    discountAmount = String(diff);
    discountPercent = Number((diff * BigInt(100)) / BigInt(listPrice));
    overHalf = diff * BigInt(100) > BigInt(listPrice) * BigInt(WARN_DISCOUNT_PERCENT);
  }
  const compareAt = computeCompareAt(prices, p.item, p.start_date, saleDigits, id);
  const status = computePromotionStatus(p, today);

  const payload: ItemPromotionPreview = {
    id,
    item: p.item,
    item_code: item?.code ?? "",
    sale_price: saleDigits,
    start_date: p.start_date,
    end_date: p.end_date,
    status,
    list_price: listPrice,
    discount_amount: discountAmount,
    discount_percent: discountPercent,
    compare_at_price: compareAt,
    over_half_warning: overHalf,
    created_by_name: p.created_by_name,
    created_at: p.created_at,
    ended_at: p.ended_at,
    end_reason: p.end_reason,
    end_reason_note: p.end_reason_note,
    cancelled_at: p.cancelled_at,
  };
  if (has(me, VIEW_COST_PERM)) {
    const avgCost = MOCK_AVG_COST_BY_ITEM[p.item] ?? null;
    payload.below_cost_warning = avgCost !== null && BigInt(saleDigits) < BigInt(avgCost);
  }
  return payload;
}

function bodyOf(req: MockRequest): Record<string, unknown> {
  return req.body && typeof req.body === "object" ? (req.body as Record<string, unknown>) : {};
}

const ISO_DATE_RE = /^\d{4}-\d{2}-\d{2}$/;

function validateRangeAndPrice(
  itemId: number,
  rawSalePrice: unknown,
  rawStartDate: unknown,
  rawEndDate: unknown,
  selfId: number | null,
  checkStartNotPast: boolean,
): { errors: Record<string, string[]>; saleDigits: string; startDate: string; endDate: string } {
  const f: Record<string, string[]> = {};
  const today = todayInVietnam();

  let saleDigits = "";
  if (typeof rawSalePrice === "boolean" || rawSalePrice === null || rawSalePrice === undefined) {
    f.sale_price = [PM.salePricePositive];
  } else {
    const parsed = parseSalePrice(String(rawSalePrice));
    if (parsed.kind !== "ok") f.sale_price = [PM.salePricePositive];
    else saleDigits = parsed.digits;
  }

  const startDate = typeof rawStartDate === "string" ? rawStartDate.trim() : "";
  const endDate = typeof rawEndDate === "string" ? rawEndDate.trim() : "";

  if (!endDate) f.end_date = [PM.endDateRequired];
  else if (!ISO_DATE_RE.test(endDate)) f.end_date = [PM.endDateBeforeStart];

  if (!startDate || !ISO_DATE_RE.test(startDate)) f.start_date = [PM.startDateRequired];
  else if (checkStartNotPast && startDate < today) f.start_date = [PM.startDatePast];

  if (!f.start_date && !f.end_date && endDate < startDate) {
    f.end_date = [PM.endDateBeforeStart];
  }

  const item = Number.isInteger(itemId) && itemId > 0 ? readCatalogItem(itemId) : null;
  const saleStatus = (item as (CatalogItem & { sale_status?: string }) | null)?.sale_status;
  if (!item || !item.is_active || saleStatus === "COMING_SOON") {
    f.item = [PM.itemNotSellable];
  }

  if (Object.keys(f).length === 0 && item) {
    const prices = readItemPrices(item.id);
    const days = sampleDaysInRange(prices, startDate, endDate);
    let missingPrice = false;
    let notLower = false;
    for (const d of days) {
      const lp = listPriceOn(prices, d);
      if (!lp) {
        missingPrice = true;
        break;
      }
      if (BigInt(saleDigits) >= BigInt(lp)) {
        notLower = true;
      }
    }
    if (missingPrice) f.end_date = [PM.missingListPriceError];
    else if (notLower) f.sale_price = [PM.salePriceBelowList];

    if (Object.keys(f).length === 0) {
      // Kỳ đã huỷ hoặc kết thúc sớm không chặn tạo kỳ mới (02b §3.6.1, §9 TL-5).
      const conflict = store().some(
        (o) =>
          o.item === item.id &&
          o.id !== selfId &&
          !o.cancelled_at &&
          !o.ended_at &&
          o.start_date <= endDate &&
          o.end_date >= startDate,
      );
      if (conflict) f.start_date = [PM.overlapError];
    }
  }

  return { errors: f, saleDigits, startDate, endDate };
}

function paged<T>(rows: T[], query: URLSearchParams, size: number): Paginated<T> {
  const page = Math.max(1, Number(query.get("page")) || 1);
  return {
    count: rows.length,
    next: page * size < rows.length ? `?page=${page + 1}` : null,
    previous: page > 1 ? `?page=${page - 1}` : null,
    results: rows.slice((page - 1) * size, page * size),
  };
}

function sortedStore(): StoredPromotion[] {
  return [...store()].sort((a, b) => b.start_date.localeCompare(a.start_date) || b.id - a.id);
}

export function mockPromotionApi(req: MockRequest): MockResponse {
  const me = mockRequireUser(req);
  if (!me) return MOCK_UNAUTHORIZED;

  const url = new URL(req.path, "http://mock.local");
  const { pathname, searchParams } = url;

  if (req.method === "DELETE") return NOT_ALLOWED;

  // POST /api/catalog/item-promotions/preview/
  if (pathname === "/api/catalog/item-promotions/preview/") {
    if (req.method !== "POST") return NOT_ALLOWED;
    if (!has(me, P.addItemPromotion)) return FORBIDDEN;
    const body = bodyOf(req);
    const check = validateRangeAndPrice(Number(body.item), body.sale_price, body.start_date, body.end_date, null, true);
    if (Object.keys(check.errors).length > 0) return { status: 400, body: check.errors };
    const temp: Omit<StoredPromotion, "id"> = {
      item: Number(body.item),
      sale_price: check.saleDigits,
      start_date: check.startDate,
      end_date: check.endDate,
      created_by_name: me.display_name,
      created_at: new Date().toISOString(),
      ended_at: null,
      end_reason: null,
      end_reason_note: "",
      cancelled_at: null,
    };
    return { status: 200, body: serializePromotion(temp, null, me) };
  }

  // GET / POST /api/catalog/item-promotions/
  if (pathname === "/api/catalog/item-promotions/") {
    if (req.method === "GET") {
      if (!has(me, P.viewItemPromotion)) return FORBIDDEN;
      const itemFilter = searchParams.get("item");
      const statusFilter = (searchParams.get("status") || "").trim();
      const today = todayInVietnam();
      let rows = sortedStore();
      if (itemFilter) rows = rows.filter((p) => String(p.item) === itemFilter);
      if (statusFilter) rows = rows.filter((p) => computePromotionStatus(p, today) === statusFilter);
      const serialized = rows.map((p) => serializePromotion(p, p.id, me) as ItemPromotion);
      return { status: 200, body: paged(serialized, searchParams, PAGE_SIZE) };
    }
    if (req.method === "POST") {
      if (!has(me, P.addItemPromotion)) return FORBIDDEN;
      const body = bodyOf(req);
      const check = validateRangeAndPrice(Number(body.item), body.sale_price, body.start_date, body.end_date, null, true);
      if (Object.keys(check.errors).length > 0) return { status: 400, body: check.errors };
      const id = Math.max(0, ...store().map((p) => p.id)) + 1;
      const created: StoredPromotion = {
        id,
        item: Number(body.item),
        sale_price: check.saleDigits,
        start_date: check.startDate,
        end_date: check.endDate,
        created_by_name: me.display_name,
        created_at: new Date().toISOString(),
        ended_at: null,
        end_reason: null,
        end_reason_note: "",
        cancelled_at: null,
      };
      store().push(created);
      return { status: 201, body: serializePromotion(created, created.id, me) };
    }
    return NOT_ALLOWED;
  }

  // POST /api/catalog/item-promotions/<id>/end/
  const endMatch = /^\/api\/catalog\/item-promotions\/(\d+)\/end\/$/.exec(pathname);
  if (endMatch) {
    if (req.method !== "POST") return NOT_ALLOWED;
    if (!has(me, P.changeItemPromotion)) return FORBIDDEN;
    const rec = store().find((p) => p.id === Number(endMatch[1]));
    if (!rec) return NOT_FOUND;
    const status = computePromotionStatus(rec, todayInVietnam());
    if (status !== "running") return err(400, "INVALID_STATE", PM.alreadyEndedError);
    const body = bodyOf(req);
    const reason = body.end_reason;
    const note = typeof body.end_reason_note === "string" ? body.end_reason_note.trim() : "";
    const f: Record<string, string[]> = {};
    if (reason !== "out_of_stock" && reason !== "other") f.end_reason = [PM.endReasonRequired];
    if (reason === "other" && !note) f.end_reason_note = [PM.endReasonNoteRequired];
    else if (note.length > 200) f.end_reason_note = [PM.endReasonNoteTooLong];
    else if (hasLongDigitRun(note)) f.end_reason_note = [PM.endReasonNoteDigits];
    if (Object.keys(f).length > 0) return { status: 400, body: f };
    rec.ended_at = new Date().toISOString();
    rec.end_reason = reason as PromotionEndReason;
    rec.end_reason_note = note;
    return { status: 200, body: serializePromotion(rec, rec.id, me) };
  }

  // POST /api/catalog/item-promotions/<id>/cancel/
  const cancelMatch = /^\/api\/catalog\/item-promotions\/(\d+)\/cancel\/$/.exec(pathname);
  if (cancelMatch) {
    if (req.method !== "POST") return NOT_ALLOWED;
    if (!has(me, P.changeItemPromotion)) return FORBIDDEN;
    const rec = store().find((p) => p.id === Number(cancelMatch[1]));
    if (!rec) return NOT_FOUND;
    const status: PromotionStatus = computePromotionStatus(rec, todayInVietnam());
    if (status !== "scheduled") return err(400, "INVALID_STATE", PM.alreadyEndedError);
    rec.cancelled_at = new Date().toISOString();
    return { status: 200, body: serializePromotion(rec, rec.id, me) };
  }

  // GET / PATCH /api/catalog/item-promotions/<id>/
  const detailMatch = /^\/api\/catalog\/item-promotions\/(\d+)\/$/.exec(pathname);
  if (detailMatch) {
    const rec = store().find((p) => p.id === Number(detailMatch[1]));
    if (req.method === "GET") {
      if (!has(me, P.viewItemPromotion)) return FORBIDDEN;
      return rec ? { status: 200, body: serializePromotion(rec, rec.id, me) } : NOT_FOUND;
    }
    if (req.method === "PATCH") {
      if (!has(me, P.changeItemPromotion)) return FORBIDDEN;
      if (!rec) return NOT_FOUND;
      const today = todayInVietnam();
      const status = computePromotionStatus(rec, today);
      if (status !== "scheduled" && status !== "running") {
        return { status: 400, body: { detail: PM.alreadyEndedError } };
      }
      const body = bodyOf(req);
      const nextPriceRaw = "sale_price" in body ? body.sale_price : rec.sale_price;
      const nextStartRaw = "start_date" in body ? body.start_date : rec.start_date;
      const nextEndRaw = "end_date" in body ? body.end_date : rec.end_date;

      if (status === "running") {
        const uf: Record<string, string[]> = {};
        if ("start_date" in body && String(body.start_date) !== rec.start_date) uf.start_date = [PM.runningUnfavorable];
        if ("sale_price" in body) {
          const parsed = parseSalePrice(String(body.sale_price ?? ""));
          if (parsed.kind === "ok" && BigInt(parsed.digits) > BigInt(rec.sale_price)) {
            uf.sale_price = [PM.runningUnfavorable];
          }
        }
        if ("end_date" in body && typeof body.end_date === "string" && body.end_date < rec.end_date) {
          uf.end_date = [PM.runningUnfavorable];
        }
        if (Object.keys(uf).length > 0) return { status: 400, body: uf };
      }

      const checkStartDate = status === "running" ? (rec.start_date > today ? rec.start_date : today) : nextStartRaw;
      const check = validateRangeAndPrice(rec.item, nextPriceRaw, checkStartDate, nextEndRaw, rec.id, status === "scheduled");
      if (Object.keys(check.errors).length > 0) return { status: 400, body: check.errors };
      rec.sale_price = check.saleDigits;
      if (status === "scheduled") rec.start_date = String(nextStartRaw).trim();
      rec.end_date = check.endDate;
      return { status: 200, body: serializePromotion(rec, rec.id, me) };
    }
    return NOT_ALLOWED;
  }

  return NOT_FOUND;
}

/**
 * Bản bọc mock cho `GET /api/catalog/items/?...&on_promotion=1` mà không sửa `catalog/mock.ts` (lô A).
 * Khi không có `on_promotion`, uỷ quyền nguyên vẹn sang `mockCatalogApi`.
 */
export function mockItemsWithPromotionApi(req: MockRequest): MockResponse {
  const url = new URL(req.path, "http://mock.local");
  const rawFlag = (url.searchParams.get("on_promotion") || "").trim().toLowerCase();
  if (!rawFlag) return mockCatalogApi(req) as MockResponse;
  if (!["1", "true", "yes", "0", "false", "no"].includes(rawFlag)) {
    return err(400, "INVALID_FILTER", "Tham số on_promotion phải là 1 hoặc 0.");
  }
  const wantPromo = ["1", "true", "yes"].includes(rawFlag);
  const today = todayInVietnam();
  const runningItemIds = new Set(
    store()
      .filter((p) => computePromotionStatus(p, today) === "running")
      .map((p) => p.item),
  );

  // Gom toàn bộ các trang từ `mockCatalogApi` (giữ nguyên kiểm quyền & bộ lọc nhóm/loại/trạng thái/ảnh của mock gốc).
  const baseParams = new URLSearchParams(url.searchParams);
  baseParams.delete("on_promotion");
  const all: CatalogItem[] = [];
  for (let page = 1; page <= 20; page += 1) {
    baseParams.set("page", String(page));
    const sub = mockCatalogApi({
      ...req,
      path: `${url.pathname}?${baseParams.toString()}`,
    }) as MockResponse;
    if (sub.status !== 200) return sub;
    const body = sub.body as Paginated<CatalogItem>;
    all.push(...body.results);
    if (!body.next) break;
  }

  const filtered = all.filter((it) => runningItemIds.has(it.id) === wantPromo);
  return { status: 200, body: paged(filtered, url.searchParams, ITEMS_PAGE_SIZE) };
}
