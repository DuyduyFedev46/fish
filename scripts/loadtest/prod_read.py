"""
LT-1: thử tải CHỈ ĐỌC trên PRODUCTION — chỉ GET công khai (catalog, chi tiết món, 3 trang nội dung).

Tăng dần theo bậc (mặc định 5, 10, 15, 20 yêu cầu/giây, tổng 5 phút). Trang nội dung bị giới hạn 600/phút/IP
(`public_content`, backend/config/settings.py:270) nên phần nội dung giữ tối đa `--content-max-rps` (mặc định 8/giây);
phần còn lại là catalog/chi tiết món. 429 đếm riêng, không coi là lỗi máy chủ. Dừng ngay khi lỗi (5xx/mạng) > 2%.
KHÔNG gửi POST, không đăng nhập, không tạo dữ liệu.

Dùng: python3 prod_read.py [--steps 5,10,15,20] [--step-seconds 75]
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import os
import sys
import time
import urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import PRODUCTION_API, Recorder, print_table, request, save_json  # noqa: E402

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--steps", default="5,10,15,20")
    ap.add_argument("--step-seconds", type=float, default=75)
    ap.add_argument("--content-max-rps", type=float, default=8)
    ap.add_argument("--stop-error-pct", type=float, default=2.0)
    args = ap.parse_args()

    catalog = request("GET", f"{PRODUCTION_API}/api/shop/catalog/")
    items = []
    if isinstance(catalog.body, dict):
        for key in ("items", "results"):
            items = [i.get("code") or i.get("item_code") for i in catalog.body.get(key, []) if isinstance(i, dict)]
            if items:
                break
    items = [c for c in items if c][:10]
    content = [
        "/api/public/site-info/",
        "/api/public/content/pages/by-role/privacy/",
        "/api/public/content/footer-links/",
    ]
    # Mã món có thể có dấu/khoảng trắng: mã hoá như Shop (encodeURIComponent, frontend/lib/api.ts:142).
    # Catalog chiếm 1/3 phần không phải nội dung, phần còn lại chia đều các trang chi tiết món.
    detail_paths = [f"/api/shop/catalog/{urllib.parse.quote(c, safe='')}/" for c in items]
    catalog_paths = ["/api/shop/catalog/"] * max(1, len(detail_paths) // 2) + detail_paths

    rec = Recorder()
    steps = [float(x) for x in args.steps.split(",")]
    step_recs: dict[str, Recorder] = {}
    stopped = ""
    with cf.ThreadPoolExecutor(max_workers=200) as pool:
        for rps in steps:
            srec = step_recs.setdefault(f"{rps:g} rps", Recorder())
            content_rps = min(args.content_max_rps, rps * 0.4)
            t_end = time.perf_counter() + args.step_seconds
            i = 0
            j = 0
            next_at = time.perf_counter()
            futs = []
            while time.perf_counter() < t_end:
                is_content = (i % int(max(1, round(rps / content_rps)))) == 0 if content_rps else False
                if is_content:
                    path = content[i % len(content)]
                else:
                    path = catalog_paths[j % len(catalog_paths)]
                    j += 1
                name = "content" if is_content else ("catalog" if path == "/api/shop/catalog/" else "item_detail")

                def job(p=path, n=name):
                    r = request("GET", f"{PRODUCTION_API}{p}", name=n, timeout=20)
                    rec.add(r)
                    srec.add(r)
                futs.append(pool.submit(job))
                i += 1
                next_at += 1.0 / rps
                time.sleep(max(0.0, next_at - time.perf_counter()))
                if i % 50 == 0:
                    s = rec.summary()
                    if s["count"] >= 100 and s["5xx_or_net"] * 100 / s["count"] > args.stop_error_pct:
                        stopped = f"dừng ở {rps:g} rps: lỗi {s['5xx_or_net']}/{s['count']}"
                        break
            cf.wait(futs)
            print(f"Bậc {rps:g} rps xong", flush=True)
            print_table([srec.summary(n) for n in ("catalog", "item_detail", "content")] + [srec.summary()])
            if stopped:
                print(stopped)
                break
    print("TỔNG")
    print_table([rec.summary(n) for n in rec.names()] + [rec.summary()])
    save_json(os.path.join(OUT, "PROD_read.json"), {
        "args": vars(args), "stopped": stopped,
        "steps": {k: [v.summary(n) for n in ("catalog", "item_detail", "content")] + [v.summary()]
                  for k, v in step_recs.items()},
        "total": [rec.summary(n) for n in rec.names()] + [rec.summary()],
    })


if __name__ == "__main__":
    main()
