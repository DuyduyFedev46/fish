"""
LT-1: các ca tranh chấp (race) trên STAGING — R1 tranh mua, R2 IPN trùng/trả 2 lần, R3 IPN khi hết giữ chỗ/đang huỷ,
R4 voucher giới hạn lượt. R5 (mã đơn không trùng) kiểm trong `audit_staging.py` trên mọi đơn của mọi kịch bản.

Mọi yêu cầu đồng thời được phát bằng `threading.Barrier` để chạm máy chủ cùng lúc nhất có thể.
Dùng:
  LT_TOKEN_FILE=… LT_SEPAY_SANDBOX_KEY=… python3 races.py r1 --phone-base 500000
  … python3 races.py r2 --phone-base 510000
  … python3 races.py r3-expired --phone-base 520000 --codes-file out/R3_pending.json   (đơn đã quá giờ giữ chỗ)
  … python3 races.py r3-prepare --phone-base 520000                                     (tạo đơn chờ quá giờ)
  … python3 races.py r3-cancel --phone-base 530000
  … python3 races.py r4 --phone-base 540000 --voucher LTVC…
Kết quả in ra và ghi `out/<ca>.json` (danh sách mã đơn để audit).
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import json
import os
import sys
import threading
import time
import uuid

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import (  # noqa: E402
    STAGING_API, Erp, order_body, policy_version_id, request, save_json, send_ipn, sepay_key,
)

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")


def burst(fns: list) -> list:
    """Chạy các hàm cùng lúc (barrier), trả kết quả theo thứ tự."""
    barrier = threading.Barrier(len(fns))

    def wrap(fn):
        barrier.wait()
        return fn()

    with cf.ThreadPoolExecutor(max_workers=len(fns)) as pool:
        return [f.result() for f in [pool.submit(wrap, fn) for fn in fns]]


def create(n: int, items: list[dict], voucher: str | None = None):
    return request("POST", f"{STAGING_API}/api/shop/orders/", body=order_body(n, items, voucher), timeout=60)


def checkout(code: str):
    return request("POST", f"{STAGING_API}/api/shop/orders/{code}/checkout/", timeout=60)


def batch_state(erp: Erp, item_code: str) -> list[dict]:
    rows = erp.get_all("/api/inventory/batches/")
    return [
        {k: b.get(k) for k in ("batch_id", "status", "qty_received", "qty_available", "qty_reserved", "qty_sellable")}
        for b in rows if b.get("item_code") == item_code
    ]


def order_detail(erp: Erp, code: str) -> dict:
    found = erp.get(f"/api/sales/orders/?q={code}")
    rows = found["results"] if isinstance(found, dict) else found
    row = next(r for r in rows if r["code"] == code)
    d = erp.get(f"/api/sales/orders/{row['id']}/")
    return {
        "id": d["id"], "code": d["code"], "status": d["status"], "total": d["total_amount"],
        "invoice": (d.get("invoice") or {}).get("code"),
        "payments": [(p["bank_txn_id"], p["amount"], p["match_status"]) for p in d.get("payments", [])],
        "allocations": [(a["batch_id"], a["qty_kg"]) for a in d.get("allocations", [])],
        "refunds": len(d.get("refunds") or []),
    }


def new_paid_ready_order(n: int, item="LT-CA1", qty="1"):
    r = create(n, [{"item_code": item, "qty": qty}])
    assert r.status == 201, (r.status, r.body)
    c = checkout(r.body["order_code"])
    assert c.status == 200, (c.status, c.body)
    return r.body["order_code"], c.body["order_invoice_number"], c.body["order_amount"]


# --- R1 ---------------------------------------------------------------------------------------------

def r1(args, erp: Erp) -> dict:
    before = batch_state(erp, "LT-HIEM")
    results = burst([
        (lambda i=i: create(args.phone_base + i, [{"item_code": "LT-HIEM", "qty": args.qty}]))
        for i in range(args.clients)
    ])
    after = batch_state(erp, "LT-HIEM")
    ok = [r for r in results if r.status == 201]
    codes = [r.body["order_code"] for r in ok]
    statuses = {}
    for r in results:
        key = f"{r.status} {r.body.get('code') if isinstance(r.body, dict) else str(r.body)[:40]}"
        statuses[key] = statuses.get(key, 0) + 1
    reserved_by_orders = sum(float(a[1]) for c in codes for a in order_detail(erp, c)["allocations"])
    return {
        "clients": args.clients, "qty_each": args.qty, "before": before, "after": after,
        "status_counts": statuses, "orders": codes, "reserved_by_orders_kg": reserved_by_orders,
        "p50_s": sorted(r.seconds for r in results)[len(results) // 2], "max_s": max(r.seconds for r in results),
    }


# --- R2 ---------------------------------------------------------------------------------------------

def r2(args, erp: Erp) -> dict:
    key = sepay_key()
    out = {"orders": []}
    # R2a: cùng một mã giao dịch gửi 10 lần đồng thời.
    code, inv, amount = new_paid_ready_order(args.phone_base + 1)
    txn = f"LTDUP{uuid.uuid4().hex[:12].upper()}"
    res = burst([(lambda: send_ipn(inv, amount, txn, key)) for _ in range(args.dup)])
    out["r2a"] = {"order": code, "txn": txn, "http": [r.status for r in res],
                  "bodies": sorted({json.dumps(r.body, ensure_ascii=False)[:160] for r in res}),
                  "detail": order_detail(erp, code)}
    out["orders"].append(code)
    # R2b: 2 mã giao dịch KHÁC nhau cho cùng đơn, gửi tuần tự (trả 2 lần).
    code, inv, amount = new_paid_ready_order(args.phone_base + 2)
    seq = [send_ipn(inv, amount, f"LTTWO{uuid.uuid4().hex[:12].upper()}", key) for _ in range(2)]
    out["r2b_sequential"] = {"order": code, "http": [r.status for r in seq], "bodies": [r.body for r in seq],
                             "detail": order_detail(erp, code)}
    out["orders"].append(code)
    # R2c: 2 mã giao dịch KHÁC nhau cho cùng đơn, gửi ĐỒNG THỜI.
    code, inv, amount = new_paid_ready_order(args.phone_base + 3)
    par = burst([(lambda: send_ipn(inv, amount, f"LTPAR{uuid.uuid4().hex[:12].upper()}", key)) for _ in range(2)])
    out["r2c_concurrent"] = {"order": code, "http": [r.status for r in par], "bodies": [r.body for r in par],
                             "detail": order_detail(erp, code)}
    out["orders"].append(code)
    return out


# --- R3 ---------------------------------------------------------------------------------------------

def r3_prepare(args, erp: Erp) -> dict:
    """Tạo đơn (đã lập thanh toán) để chờ quá `booked_expires_at` rồi mới trả tiền ở `r3-expired`."""
    orders = []
    for i in range(args.count):
        code, inv, amount = new_paid_ready_order(args.phone_base + i, item="LT-CA2", qty="1")
        orders.append({"order": code, "invoice_number": inv, "amount": amount})
    return {"created_at": time.time(), "pending": orders, "orders": [o["order"] for o in orders]}


def r3_expired(args, erp: Erp) -> dict:
    key = sepay_key()
    with open(args.codes_file, encoding="utf-8") as fh:
        pending = json.load(fh)["pending"]
    before = {p["order"]: order_detail(erp, p["order"]) for p in pending}
    res = burst([
        (lambda p=p: send_ipn(p["invoice_number"], p["amount"], f"LTEXP{uuid.uuid4().hex[:12].upper()}", key))
        for p in pending
    ])
    after = {p["order"]: order_detail(erp, p["order"]) for p in pending}
    return {"before": before, "http": [r.status for r in res], "bodies": [r.body for r in res], "after": after,
            "orders": [p["order"] for p in pending]}


def r3_cancel(args, erp: Erp) -> dict:
    """Đơn chuyển THIẾU (giữ chờ xử lý, OS-2) — Chủ bấm huỷ ĐÚNG LÚC IPN trả đủ đến."""
    key = sepay_key()
    out = {"cases": [], "orders": []}
    for i in range(args.count):
        code, inv, amount = new_paid_ready_order(args.phone_base + i, item="LT-CA3", qty="1")
        half = str(int(float(amount)) // 2)
        first = send_ipn(inv, half, f"LTHALF{uuid.uuid4().hex[:12].upper()}", key)
        oid = order_detail(erp, code)["id"]
        res = burst([
            lambda: erp.call("POST", f"/api/sales/orders/{oid}/cancel-underpaid/",
                             {"reason_code": "CUSTOMER_NO_TOP_UP", "request_id": str(uuid.uuid4())}),
            lambda: (time.sleep(args.ipn_delay), send_ipn(inv, amount, f"LTFULL{uuid.uuid4().hex[:12].upper()}", key))[1],
        ])
        out["cases"].append({
            "order": code, "half_ipn": [first.status, first.body],
            "cancel": [res[0].status, res[0].body], "full_ipn": [res[1].status, res[1].body],
            "detail": order_detail(erp, code),
        })
        out["orders"].append(code)
    return out


# --- R4 ---------------------------------------------------------------------------------------------

def r4(args, erp: Erp) -> dict:
    vouchers = erp.get_all("/api/catalog/vouchers/")
    before = next((v for v in vouchers if v.get("code") == args.voucher), None)
    results = burst([
        (lambda i=i: create(args.phone_base + i, [{"item_code": "LT-CA4", "qty": "1"}], args.voucher))
        for i in range(args.clients)
    ])
    vouchers = erp.get_all("/api/catalog/vouchers/")
    after = next((v for v in vouchers if v.get("code") == args.voucher), None)
    ok = [r for r in results if r.status == 201]
    with_code = [r.body["order_code"] for r in ok
                 if isinstance(r.body, dict) and (r.body.get("discount") or {}).get("code")]
    counts = {}
    for r in results:
        k = f"{r.status} {r.body.get('code') if isinstance(r.body, dict) else ''}"
        counts[k] = counts.get(k, 0) + 1
    return {"voucher": args.voucher, "before": before, "after": after, "status_counts": counts,
            "orders_with_voucher": with_code, "orders": [r.body["order_code"] for r in ok]}


# --- R6: deadlock khi 2 đơn khoá cùng các lô theo thứ tự ngược nhau ------------------------------------------

def r6(args, erp: Erp) -> dict:
    """
    Mỗi lượt: `--clients` khách bấm cùng lúc; `--mode reverse` thì nửa giỏ [LT-CA1, LT-CA2], nửa [LT-CA2, LT-CA1]
    (thứ tự khoá lô ngược nhau); `--mode same` (đối chứng) thì mọi giỏ cùng thứ tự. Lặp `--rounds` lượt.
    """
    out = {"mode": args.mode, "rounds": [], "orders": []}
    base = args.phone_base
    for rnd in range(args.rounds):
        fns = []
        for i in range(args.clients):
            items = [{"item_code": "LT-CA1", "qty": "0.5"}, {"item_code": "LT-CA2", "qty": "0.5"}]
            if args.mode == "reverse" and i % 2:
                items.reverse()
            n = base + rnd * args.clients + i
            fns.append(lambda n=n, items=items: create(n, items))
        res = burst(fns)
        counts = {}
        for r in res:
            code = r.body.get("code") if isinstance(r.body, dict) else (str(r.body)[:20] if r.status >= 400 else "")
            key = f"{r.status} {code}".strip() if r.status != 201 else "201"
            counts[key] = counts.get(key, 0) + 1
        out["rounds"].append({"round": rnd, "counts": counts,
                              "slow_500_s": [round(r.seconds, 2) for r in res if r.status >= 500]})
        out["orders"] += [r.body["order_code"] for r in res if r.status == 201]
        time.sleep(2)
    total = {}
    for rd in out["rounds"]:
        for k, v in rd["counts"].items():
            total[k] = total.get(k, 0) + v
    out["total"] = total
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("case", choices=["r1", "r2", "r3-prepare", "r3-expired", "r3-cancel", "r4", "r6"])
    ap.add_argument("--mode", choices=["reverse", "same"], default="reverse")
    ap.add_argument("--rounds", type=int, default=5)
    ap.add_argument("--ipn-delay", type=float, default=0.0, help="r3-cancel: IPN trễ hơn lệnh huỷ (giây)")
    ap.add_argument("--phone-base", type=int, required=True)
    ap.add_argument("--clients", type=int, default=50)
    ap.add_argument("--qty", default="1")
    ap.add_argument("--dup", type=int, default=10)
    ap.add_argument("--count", type=int, default=5)
    ap.add_argument("--voucher", default="")
    ap.add_argument("--codes-file", default=os.path.join(OUT, "R3_pending.json"))
    args = ap.parse_args()
    erp = Erp()
    policy_version_id()  # lấy trước, không để 50 luồng cùng hỏi lúc bắn
    fn = {"r1": r1, "r2": r2, "r3-prepare": r3_prepare, "r3-expired": r3_expired, "r3-cancel": r3_cancel,
          "r4": r4, "r6": r6}[args.case]
    result = fn(args, erp)
    name = {"r3-prepare": "R3_pending"}.get(args.case, args.case.upper().replace("-", "_"))
    if args.case == "r3-cancel" and args.ipn_delay:
        name = f"R3_CANCEL_delay{args.ipn_delay:g}"
    if args.case == "r6":
        name = f"R6_{args.mode}" + (f"_x{args.clients}" if args.clients != 20 else "")
    save_json(os.path.join(OUT, f"{name}.json"), result)
    print(json.dumps(result, ensure_ascii=False, indent=1, default=str)[:6000])


if __name__ == "__main__":
    main()
