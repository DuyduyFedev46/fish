"""
LT-1: chịu tải luồng Shop thật trên STAGING (K1 đều, K2 dồn, K3 tăng dần).

Mỗi "khách ảo" đi đúng luồng Shop (frontend/lib/api.ts:90-204):
  xem catalog -> xem trạng thái nhận đơn -> chi tiết 1-2 món -> tạo đơn -> lập thanh toán SePay ->
  (tỉ lệ `--pay-ratio`) trả tiền: IPN sandbox giả gửi vào adapter staging -> hỏi trạng thái đơn
  (tra đơn bằng mã tra đơn) `--polls` lần, cách nhau `--poll-gap` giây (FE hỏi mỗi 5 s, orderState.ts:53).
Khách đến theo mô hình "mở" (đúng giờ hẹn, không chờ khách trước xong), giờ hẹn rải đều có nhiễu.

Dùng:
  K1: python3 shop_load.py --label K1 --orders 200 --duration 1800 --phone-base 100000
  K2: python3 shop_load.py --label K2 --orders 200 --duration 300 --phone-base 200000
  K3: python3 shop_load.py --label K3 --steps 60,120,240,480 --step-seconds 120 --phone-base 300000
Kết quả: JSON ở `--out` (mặc định scripts/loadtest/out/<label>.json, thư mục out/ không commit).
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import os
import random
import sys
import threading
import time
import uuid

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import (  # noqa: E402
    STAGING_API, Recorder, order_body, policy_version_id, print_table, request, save_json, send_ipn, sepay_key,
)

BULK_CODES = ["LT-CA1", "LT-CA2", "LT-CA3", "LT-CA4"]


class Customer:
    def __init__(self, n: int, rec: Recorder, args, key: str | None):
        self.n, self.rec, self.args, self.key = n, rec, args, key
        self.rng = random.Random(n)

    def hit(self, name, method, path, body=None):
        return self.rec.add(request(method, f"{STAGING_API}{path}", body=body, name=name, timeout=self.args.timeout))

    def run(self) -> dict:
        out = {"n": self.n, "order_code": None, "created": False, "paid": None, "final_status": None, "error": ""}
        t0 = time.perf_counter()
        self.hit("catalog", "GET", "/api/shop/catalog/")
        self.hit("ordering_status", "GET", "/api/shop/ordering-status/")
        codes = self.rng.sample(BULK_CODES, self.rng.choice([1, 2]))
        for code in codes:
            self.hit("item_detail", "GET", f"/api/shop/catalog/{code}/")
        items = [{"item_code": c, "qty": self.rng.choice(["0.5", "1", "1.5", "2"])} for c in codes]
        r = self.hit("order_create", "POST", "/api/shop/orders/", order_body(self.n, items))
        if r.status not in (200, 201) or not isinstance(r.body, dict):
            out["error"] = f"create {r.status} {str(r.body)[:160]}"
            out["seconds"] = time.perf_counter() - t0
            return out
        code, token = r.body["order_code"], r.body.get("lookup_token")
        out.update(order_code=code, created=r.status == 201, total=r.body.get("total_amount"))
        c = self.hit("checkout", "POST", f"/api/shop/orders/{code}/checkout/")
        if c.status != 200 or not isinstance(c.body, dict):
            out["error"] = f"checkout {c.status} {str(c.body)[:160]}"
        elif self.key and self.rng.random() < self.args.pay_ratio:
            time.sleep(self.rng.uniform(2, 6))  # khách quét QR
            ipn = self.rec.add(send_ipn(c.body["order_invoice_number"], c.body["order_amount"],
                                        f"LT{uuid.uuid4().hex[:16].upper()}", self.key, timeout=self.args.timeout))
            out["paid"] = ipn.status
            if ipn.status != 200:
                out["error"] = f"ipn {ipn.status} {str(ipn.body)[:160]}"
        for _ in range(self.args.polls):
            time.sleep(self.args.poll_gap)
            lk = self.hit("lookup", "POST", "/api/shop/orders/lookup/", {"order_code": code, "token": token})
            if lk.status == 200 and isinstance(lk.body, dict):
                out["final_status"] = lk.body.get("status")
        out["seconds"] = time.perf_counter() - t0
        return out


def schedule(args) -> list[float]:
    """Giờ hẹn (giây từ lúc bắt đầu) của từng khách."""
    rng = random.Random(42)
    if args.steps:
        times, start = [], 0.0
        for per_min in [int(x) for x in args.steps.split(",")]:
            count = int(per_min * args.step_seconds / 60)
            gap = args.step_seconds / count
            times += [start + i * gap + rng.uniform(0, gap) for i in range(count)]
            start += args.step_seconds
        return times
    gap = args.duration / args.orders
    return [i * gap + rng.uniform(0, gap) for i in range(args.orders)]


def step_of(args, t: float) -> str:
    if not args.steps:
        return args.label
    idx = int(t // args.step_seconds)
    rates = args.steps.split(",")
    return f"{rates[min(idx, len(rates) - 1)]}/phút"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--label", required=True)
    ap.add_argument("--orders", type=int, default=200)
    ap.add_argument("--duration", type=float, default=1800)
    ap.add_argument("--steps", default="", help="K3: số đơn/phút từng bậc, vd 60,120,240")
    ap.add_argument("--step-seconds", type=float, default=120)
    ap.add_argument("--phone-base", type=int, required=True, help="SĐT giả 0900<base+n> — mỗi kịch bản một dải")
    ap.add_argument("--pay-ratio", type=float, default=0.7)
    ap.add_argument("--polls", type=int, default=3)
    ap.add_argument("--poll-gap", type=float, default=5)
    ap.add_argument("--timeout", type=float, default=30)
    ap.add_argument("--workers", type=int, default=400)
    ap.add_argument("--stop-error-pct", type=float, default=0, help="K3: dừng bậc sau khi lỗi vượt ngưỡng")
    ap.add_argument("--out", default="")
    args = ap.parse_args()

    key = sepay_key() if args.pay_ratio > 0 else None
    policy_version_id()  # lấy trước khi phát khách, không tính vào số đo
    rec = Recorder()
    times = schedule(args)
    customers, futures = [], []
    stop = threading.Event()
    start = time.perf_counter()
    wall_start = time.time()
    with cf.ThreadPoolExecutor(max_workers=args.workers) as pool:
        for i, t in enumerate(times):
            delay = t - (time.perf_counter() - start)
            if delay > 0:
                time.sleep(delay)
            if stop.is_set():
                break
            cust = Customer(args.phone_base + i, rec, args, key)
            customers.append((t, cust))
            futures.append((t, pool.submit(cust.run)))
            if args.stop_error_pct and i % 20 == 19:
                s = rec.summary()
                if s["count"] > 50 and (s["5xx_or_net"] / s["count"]) * 100 > args.stop_error_pct * 3:
                    print(f"Dừng sớm: lỗi {s['5xx_or_net']}/{s['count']}", flush=True)
                    stop.set()
            if i % 25 == 0:
                print(f"[{time.perf_counter() - start:7.1f}s] đã phát {i + 1}/{len(times)} khách", flush=True)
        flows = []
        for t, fut in futures:
            try:
                res = fut.result()
            except Exception as exc:  # noqa: BLE001
                res = {"error": f"crash {type(exc).__name__}: {exc}"}
            res["arrival"] = round(t, 2)
            res["step"] = step_of(args, t)
            flows.append(res)
    elapsed = time.perf_counter() - start

    rows = [rec.summary(n) for n in rec.names()] + [rec.summary()]
    print_table(rows)
    created = [f for f in flows if f.get("order_code")]
    codes = [f["order_code"] for f in created]
    print(f"Khách: {len(flows)} · có đơn: {len(created)} · mã trùng: {len(codes) - len(set(codes))} · "
          f"thời gian chạy: {elapsed:.0f}s · đơn/phút: {len(created) / (elapsed / 60):.1f}")
    per_step = {}
    if args.steps:
        for f in flows:
            per_step.setdefault(f["step"], []).append(f)
        step_rows = {}
        for step, fl in per_step.items():
            ok = sum(1 for f in fl if f.get("order_code") and not f.get("error"))
            step_rows[step] = {"customers": len(fl), "ok_flows": ok, "errors": len(fl) - ok}
        print(step_rows)
    # Chia số đo theo bậc (K3) bằng mốc thời gian bắt đầu của từng yêu cầu.
    step_stats = {}
    if args.steps:
        for r in rec.results:
            t = r.started - wall_start
            step_stats.setdefault(step_of(args, t), Recorder()).add(r)
        for step, sr in step_stats.items():
            print("Bậc", step)
            print_table([sr.summary(n) for n in ("order_create", "checkout", "ipn", "lookup", "catalog")] + [sr.summary()])
    out = args.out or os.path.join(os.path.dirname(os.path.abspath(__file__)), "out", f"{args.label}.json")
    save_json(out, {
        "label": args.label, "args": vars(args), "elapsed": elapsed, "wall_start": wall_start,
        "summary": rows, "flows": flows,
        "step_summary": {s: [sr.summary(n) for n in sr.names()] + [sr.summary()] for s, sr in step_stats.items()},
        "raw": [(r.name, r.status, round(r.seconds, 4), round(r.started - wall_start, 2)) for r in rec.results],
    })
    print("Đã ghi", out)


if __name__ == "__main__":
    main()
