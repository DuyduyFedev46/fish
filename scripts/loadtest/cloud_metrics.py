"""
LT-1: đọc số liệu Cloud Run của một khoảng thời gian (CHỈ ĐỌC) — Cloud Monitoring API + `gcloud logging read`.

- CPU, RAM (phân vị 50/95/99 của phân bố, lấy max theo phút), số instance, số yêu cầu theo mã trả về, độ trễ phía máy chủ.
- Log: đếm dòng severity>=ERROR, yêu cầu HTTP 5xx, chuỗi gợi ý lỗi kết nối DB (OperationalError, "too many connections",
  "server closed the connection", "timeout").
Token gọi API lấy bằng `gcloud auth print-access-token` (không in). Không đổi cấu hình gì.

Dùng: python3 cloud_metrics.py --service cangca-api-staging --start 2027-01-01T12:50:00Z --end 2027-01-01T13:25:00Z
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import urllib.parse
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import request, save_json  # noqa: E402

PROJECT = "keolai-63ec1"
METRICS = {
    "cpu": "run.googleapis.com/container/cpu/utilizations",
    "mem": "run.googleapis.com/container/memory/utilizations",
    "latency": "run.googleapis.com/request_latencies",
    "instances": "run.googleapis.com/container/instance_count",
    "requests": "run.googleapis.com/request_count",
}
DB_PATTERNS = ["OperationalError", "too many connections", "server closed the connection",
               "could not connect", "connection timed out", "canceling statement", "deadlock"]


def token() -> str:
    return subprocess.run(["gcloud", "auth", "print-access-token"], capture_output=True, text=True, check=True).stdout.strip()


def series(tok, metric, service, start, end, aligner, reducer=None, group_by=None, per_series_aligner_period="60s"):
    params = [
        ("filter", f'metric.type="{metric}" AND resource.labels.service_name="{service}"'),
        ("interval.startTime", start), ("interval.endTime", end),
        ("aggregation.alignmentPeriod", per_series_aligner_period),
        ("aggregation.perSeriesAligner", aligner),
    ]
    if reducer:
        params.append(("aggregation.crossSeriesReducer", reducer))
    for g in group_by or []:
        params.append(("aggregation.groupByFields", g))
    url = f"https://monitoring.googleapis.com/v3/projects/{PROJECT}/timeSeries?" + urllib.parse.urlencode(params)
    r = request("GET", url, headers={"Authorization": f"Bearer {tok}"}, timeout=60)
    if r.status != 200:
        return {"error": r.status, "body": str(r.body)[:300]}
    return r.body.get("timeSeries", []) if isinstance(r.body, dict) else []


def values(ts_list):
    out = []
    for ts in ts_list if isinstance(ts_list, list) else []:
        labels = {**ts.get("metric", {}).get("labels", {})}
        for p in ts.get("points", []):
            v = p["value"]
            num = v.get("doubleValue", v.get("int64Value"))
            out.append({"t": p["interval"]["endTime"], "v": float(num) if num is not None else None, **labels})
    return out


def log_count(service, start, end, extra) -> int:
    flt = (f'resource.type="cloud_run_revision" AND resource.labels.service_name="{service}" '
           f'AND timestamp>="{start}" AND timestamp<="{end}" AND ({extra})')
    res = subprocess.run(
        ["gcloud", "logging", "read", flt, "--project", PROJECT, "--format=value(timestamp)", "--limit=5000"],
        capture_output=True, text=True,
    )
    if res.returncode != 0:
        return -1
    return len([ln for ln in res.stdout.splitlines() if ln.strip()])


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--service", default="cangca-api-staging")
    ap.add_argument("--start", required=True)
    ap.add_argument("--end", required=True)
    ap.add_argument("--save", default="")
    args = ap.parse_args()
    tok = token()
    out = {"service": args.service, "start": args.start, "end": args.end}
    for key, aligner in (("cpu", "ALIGN_PERCENTILE_99"), ("mem", "ALIGN_PERCENTILE_99")):
        vals = [v["v"] for v in values(series(tok, METRICS[key], args.service, args.start, args.end, aligner,
                                               "REDUCE_MAX")) if v["v"] is not None]
        out[f"{key}_p99_per_min_max"] = round(max(vals), 3) if vals else None
        out[f"{key}_p99_per_min_median"] = round(sorted(vals)[len(vals) // 2], 3) if vals else None
    for aligner in ("ALIGN_PERCENTILE_50", "ALIGN_PERCENTILE_95", "ALIGN_PERCENTILE_99"):
        vals = [v["v"] for v in values(series(tok, METRICS["latency"], args.service, args.start, args.end, aligner,
                                               "REDUCE_MAX")) if v["v"] is not None]
        out[f"latency_ms_{aligner[-2:]}_per_min_max"] = round(max(vals), 1) if vals else None
    inst = [v["v"] for v in values(series(tok, METRICS["instances"], args.service, args.start, args.end,
                                          "ALIGN_MAX", "REDUCE_SUM")) if v["v"] is not None]
    out["instances_max"] = max(inst) if inst else None
    req = values(series(tok, METRICS["requests"], args.service, args.start, args.end, "ALIGN_SUM", "REDUCE_SUM",
                        ["metric.labels.response_code_class"]))
    by_class = {}
    for v in req:
        by_class[v.get("response_code_class", "?")] = by_class.get(v.get("response_code_class", "?"), 0) + (v["v"] or 0)
    out["requests_by_class"] = by_class
    out["log_errors"] = log_count(args.service, args.start, args.end, "severity>=ERROR")
    out["log_http_5xx"] = log_count(args.service, args.start, args.end, "httpRequest.status>=500")
    out["log_db_errors"] = log_count(args.service, args.start, args.end,
                                     " OR ".join(f'textPayload:"{p}"' for p in DB_PATTERNS))
    out["log_worker_timeout"] = log_count(args.service, args.start, args.end,
                                          'textPayload:"WORKER TIMEOUT" OR textPayload:"Worker was sent"')
    print(json.dumps(out, ensure_ascii=False, indent=1))
    if args.save:
        save_json(args.save, out)


if __name__ == "__main__":
    main()
