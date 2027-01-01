"""
LT-1: dựng dữ liệu GIẢ trên STAGING qua API ERP (token `qa_owner_staging`).

Tạo nếu chưa có (chạy lại không tạo trùng món/giá; lô thì chỉ nhập khi tồn bán được còn thấp hơn mục tiêu):
- Món thường `LT-CA1`…`LT-CA4` "Cá thử tải N (thử tải)", giá 100 000đ/kg, mỗi món một lô lớn (mặc định 2 000 kg).
- `LT-HIEM` "Cá hiếm (thử tải)", tồn bán được ĐÚNG 5 kg (ca tranh mua R1).
- Voucher `LTVC<ngày>` giảm 1 000đ, tổng 3 lượt (ca R4).
In ra JSON mã món/lô/voucher để ghi vào báo cáo. Không động tới món thật.

Dùng: LT_TOKEN_FILE=… python3 setup_staging_data.py [--bulk-kg 2000] [--rare-kg 5]
"""
from __future__ import annotations

import argparse
import datetime
import json
import os
import sys
import uuid

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import Erp  # noqa: E402

BULK_CODES = ["LT-CA1", "LT-CA2", "LT-CA3", "LT-CA4"]
RARE_CODE = "LT-HIEM"
PRICE = "100000"
PURCHASE_RATE = "60000"


def ensure(erp: Erp, r, what: str):
    if r.status not in (200, 201):
        raise SystemExit(f"{what} lỗi HTTP {r.status}: {json.dumps(r.body, ensure_ascii=False)[:600]}")
    return r.body


def find_item(erp: Erp, code: str):
    rows = erp.get_all(f"/api/catalog/items/?search={code}")
    return next((i for i in rows if i["code"] == code), None)


def ensure_item(erp: Erp, code: str, name: str, group_id: int, price_list_id: int, today: str) -> dict:
    item = find_item(erp, code)
    if item is None:
        item = ensure(erp, erp.call("POST", "/api/catalog/items/", {
            "code": code, "name": name, "item_group": group_id, "item_type": "SIMPLE",
            "shelf_life_in_days": 30, "sale_status": "COMING_SOON",
            "short_note": "Món thử tải, không bán", "origin": "Dữ liệu thử",
        }), f"tạo món {code}")
    prices = erp.get_all(f"/api/catalog/item-prices/?item={item['id']}")
    if not any(p.get("item") == item["id"] for p in prices):
        ensure(erp, erp.call("POST", "/api/catalog/item-prices/", {
            "price_list": price_list_id, "item": item["id"], "rate": PRICE, "valid_from": today,
        }), f"giá {code}")
    if item.get("sale_status") != "ON_SALE" or not item.get("is_active"):
        item = ensure(erp, erp.call("PATCH", f"/api/catalog/items/{item['id']}/", {
            "sale_status": "ON_SALE", "is_active": True,
        }), f"mở bán {code}")
    return item


def sellable_kg(erp: Erp, code: str) -> float:
    rows = erp.get_all(f"/api/inventory/batches/?search={code}")
    total = 0.0
    for b in rows:
        if b.get("item_code", code) == code and b.get("status") == "SELLING":
            total += float(b.get("qty_available") or 0) - float(b.get("qty_reserved") or 0)
    return total


def receive(erp: Erp, supplier_id: int, warehouse_id: int, code: str, qty: float) -> list[str]:
    body = ensure(erp, erp.call("POST", "/api/purchasing/receipts/receive-batches/", {
        "supplier": supplier_id, "warehouse": warehouse_id, "idempotency_key": f"lt-{uuid.uuid4().hex[:20]}",
        "lines": [{"item_code": code, "qty": f"{qty:.3f}", "rate": PURCHASE_RATE, "shelf_life_days": 30}],
    }), f"nhập lô {code}")
    batches = body.get("batches") if isinstance(body, dict) else None
    ids = [b["batch_id"] for b in (batches or [])]
    for bid in ids:
        ensure(erp, erp.call("POST", f"/api/inventory/batches/{bid}/publish/"), f"mở bán lô {bid}")
    return ids


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--bulk-kg", type=float, default=2000.0)
    ap.add_argument("--rare-kg", type=float, default=5.0)
    ap.add_argument("--voucher-uses", type=int, default=3)
    args = ap.parse_args()

    erp = Erp()
    today = datetime.date.today().isoformat()
    groups = erp.get_all("/api/catalog/item-groups/")
    group_id = next(g["id"] for g in groups if g["name"] == "Cá")
    price_list_id = next(p["id"] for p in erp.get_all("/api/catalog/price-lists/") if p.get("is_default"))
    supplier_id = erp.get_all("/api/purchasing/suppliers/")[0]["id"]
    warehouse_id = erp.get_all("/api/inventory/warehouses/")[0]["id"]

    report = {"items": {}, "batches": {}, "voucher": None}
    for n, code in enumerate(BULK_CODES, start=1):
        ensure_item(erp, code, f"Cá thử tải {n} (thử tải)", group_id, price_list_id, today)
        have = sellable_kg(erp, code)
        report["items"][code] = {"sellable_before": have}
        if have < args.bulk_kg:
            report["batches"][code] = receive(erp, supplier_id, warehouse_id, code, args.bulk_kg - have)

    ensure_item(erp, RARE_CODE, "Cá hiếm (thử tải)", group_id, price_list_id, today)
    have = sellable_kg(erp, RARE_CODE)
    report["items"][RARE_CODE] = {"sellable_before": have}
    if have < args.rare_kg:
        report["batches"][RARE_CODE] = receive(erp, supplier_id, warehouse_id, RARE_CODE, args.rare_kg - have)

    code = f"LTVC{datetime.date.today():%m%d}{uuid.uuid4().hex[:4].upper()}"
    now = datetime.datetime.now(datetime.timezone.utc)
    r = erp.call("POST", "/api/catalog/vouchers/", {
        "code": code, "name": "Mã thử tải (thử tải)", "kind": "AMOUNT", "value": "1000",
        "min_order_amount": "0", "starts_at": (now - datetime.timedelta(minutes=5)).isoformat(),
        "ends_at": (now + datetime.timedelta(days=2)).isoformat(), "total_uses": args.voucher_uses,
        "is_active": True,
    })
    report["voucher"] = {"code": code, "status": r.status, "body": r.body if r.status >= 400 else None}

    for c in BULK_CODES + [RARE_CODE]:
        report["items"][c]["sellable_after"] = sellable_kg(erp, c)
    print(json.dumps(report, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
