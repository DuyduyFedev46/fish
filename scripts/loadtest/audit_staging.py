"""
LT-1: kiểm nhất quán sau kịch bản trên STAGING qua API ERP (chỉ đọc).

Đầu vào: các file `out/*.json` (khoá `flows[].order_code` hoặc `orders`). Với từng đơn lấy chi tiết ERP, rồi kiểm:
- R5: mã đơn không trùng; mọi mã Shop trả về đều tìm thấy trong ERP (không đơn mồ côi/mất).
- Mỗi đơn PROCESSING có đúng 1 hoá đơn và đúng 1 giao dịch MATCHED; đơn BOOKED không có hoá đơn.
- Tồn từng lô LT-*: đã nhập − còn (qty_available) == tổng phân bổ của đơn đã có hoá đơn;
  đang giữ (qty_reserved) == tổng phân bổ của đơn BOOKED chưa hoá đơn; không số nào âm.
Không in tên/SĐT/địa chỉ (bất biến 9): chỉ mã đơn, trạng thái, số kg, mã giao dịch giả.

Dùng: LT_TOKEN_FILE=… python3 audit_staging.py out/K1.json out/R1.json … [--save out/AUDIT.json]
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import glob
import json
import os
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import Erp, save_json  # noqa: E402
from races import order_detail  # noqa: E402

LT_PREFIX = "LT-"


def codes_from(path: str) -> list[str]:
    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)
    codes = [f["order_code"] for f in data.get("flows", []) if f.get("order_code")]
    codes += list(data.get("orders", []))
    for key in ("r2a", "r2b_sequential", "r2c_concurrent"):
        if key in data:
            codes.append(data[key]["order"])
    return codes


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="*")
    ap.add_argument("--save", default="")
    ap.add_argument("--since", default="", help="ISO UTC: quét thêm mọi đơn ERP tạo từ mốc này")
    args = ap.parse_args()
    files = args.files or sorted(glob.glob(os.path.join(os.path.dirname(os.path.abspath(__file__)), "out", "*.json")))
    # R3_EXPIRED chỉ trả tiền cho đơn đã có ở R3_pending (không tạo đơn mới) -> bỏ khỏi đếm trùng mã (R5).
    files = [f for f in files if not os.path.basename(f).startswith(("AUDIT", "PROD", "METRICS", "R3_EXPIRED"))]

    all_codes: list[str] = []
    for f in files:
        all_codes += codes_from(f)
    unique = sorted(set(all_codes))
    dup_in_responses = [c for c, n in Counter(all_codes).items() if n > 1]

    erp = Erp()
    # Đơn máy chủ đã tạo nhưng client không nhận được mã (hết giờ chờ): quét danh sách ERP hôm nay, lấy đơn lạ.
    listed = erp.get_all(f"/api/sales/orders/?date_from={args.since[:10]}") if args.since else []
    known = set(unique)
    extra = sorted({o["code"] for o in listed if o["code"] not in known and str(o.get("created_at", "")) >= args.since})
    unique = sorted(known | set(extra))
    details, missing = {}, []
    with cf.ThreadPoolExecutor(max_workers=6) as pool:
        futs = {pool.submit(order_detail, erp, c): c for c in unique}
        for fut in cf.as_completed(futs):
            code = futs[fut]
            try:
                details[code] = fut.result()
            except Exception as exc:  # noqa: BLE001
                missing.append((code, type(exc).__name__))

    status_counts = Counter(d["status"] for d in details.values())
    problems = []
    sold, reserved = defaultdict(float), defaultdict(float)
    for d in details.values():
        matched = [p for p in d["payments"] if p[2] == "MATCHED"]
        alloc = sum(float(a[1]) for a in d["allocations"])
        if d["status"] == "PROCESSING":
            if not d["invoice"] or len(matched) != 1:
                problems.append((d["code"], "PROCESSING nhưng hoá đơn/giao dịch khớp không đúng 1", d["payments"]))
        if d["status"] == "BOOKED" and d["invoice"]:
            problems.append((d["code"], "BOOKED mà đã có hoá đơn"))
        if d["status"] in ("AUTO_CANCELLED", "CANCELLED") and matched and d["invoice"]:
            problems.append((d["code"], "đã huỷ nhưng còn hoá đơn + tiền khớp", d["payments"]))
        if d["status"] in ("AUTO_CANCELLED",) and any(p[2] == "MATCHED" for p in d["payments"]):
            problems.append((d["code"], "AUTO_CANCELLED mà giao dịch MATCHED (tiền im lặng)", d["payments"]))
        if alloc <= 0 and d["status"] in ("BOOKED", "PROCESSING"):
            problems.append((d["code"], "đơn sống không có phân bổ lô"))
        for batch_id, qty in d["allocations"]:
            if d["invoice"]:
                sold[batch_id] += float(qty)
            elif d["status"] == "BOOKED":
                reserved[batch_id] += float(qty)

    batches = [b for b in erp.get_all("/api/inventory/batches/") if str(b.get("item_code", "")).startswith(LT_PREFIX)]
    stock_rows = []
    for b in batches:
        bid = b["batch_id"]
        received, available, res = float(b["qty_received"]), float(b["qty_available"]), float(b["qty_reserved"])
        row = {
            "batch_id": bid, "received": received, "available": available, "reserved": res,
            "sold_by_orders": round(sold[bid], 3), "reserved_by_orders": round(reserved[bid], 3),
            "ok_sold": abs((received - available) - sold[bid]) < 1e-6,
            "ok_reserved": abs(res - reserved[bid]) < 1e-6,
            "non_negative": available >= 0 and res >= 0 and available - res >= -1e-9,
        }
        stock_rows.append(row)
    report = {
        "files": [os.path.basename(f) for f in files],
        "orders_in_responses": len(all_codes), "unique_codes": len(unique),
        "extra_orders_not_seen_by_client": extra,
        "extra_on_lt_batches": [c for c in extra if c in details and any(
            a[0].startswith(LT_PREFIX) for a in details[c]["allocations"])],
        "duplicate_codes": dup_in_responses, "missing_in_erp": missing,
        "status_counts": dict(status_counts), "problems": problems, "stock": stock_rows,
    }
    print(json.dumps({k: v for k, v in report.items()}, ensure_ascii=False, indent=1, default=str))
    if args.save:
        save_json(args.save, {**report, "orders": details})


if __name__ == "__main__":
    main()
