"""
LT-1 (2027-01-01-load-test): thư viện chung cho script chịu tải Cá Về — chỉ dùng Python stdlib.

- HTTP bằng `urllib.request`, đo thời gian từng yêu cầu, gom p50/p95/p99.
- Token ERP đọc từ file ngoài repo (biến môi trường `LT_TOKEN_FILE`), không in, không commit.
- Dữ liệu khách toàn bộ là GIẢ: tên "Khách thử tải NN", SĐT dạng 0900000xxx (bất biến 9).
"""
from __future__ import annotations

import json
import os
import ssl
import statistics
import threading
import time
import urllib.error
import urllib.request
import uuid
from dataclasses import dataclass, field

STAGING_API = "https://cangca-api-staging-675411800433.asia-southeast1.run.app"
STAGING_ADAPTER = "https://cangca-adapter-staging-675411800433.asia-southeast1.run.app"
PRODUCTION_API = "https://cangca-api-675411800433.asia-southeast1.run.app"
USER_AGENT = "caveve-loadtest/1.0"


def _ssl_context() -> ssl.SSLContext:
    """Python cài từ python.org trên macOS không có kho chứng chỉ: dùng certifi nếu có."""
    try:
        import certifi  # type: ignore

        return ssl.create_default_context(cafile=certifi.where())
    except ImportError:
        return ssl.create_default_context()


SSL_CONTEXT = _ssl_context()


@dataclass
class Result:
    name: str
    status: int
    seconds: float
    body: object = None
    error: str = ""
    started: float = 0.0


def request(method: str, url: str, *, body=None, headers=None, timeout: float = 30.0, name: str = "") -> Result:
    """Một yêu cầu HTTP; không ném lỗi, trả `Result` (status 0 khi lỗi mạng/timeout)."""
    data = json.dumps(body).encode("utf-8") if body is not None else None
    all_headers = {"User-Agent": USER_AGENT, "Accept": "application/json"}
    if data is not None:
        all_headers["Content-Type"] = "application/json"
    all_headers.update(headers or {})
    req = urllib.request.Request(url, data=data, method=method, headers=all_headers)
    started = time.time()
    t0 = time.perf_counter()
    try:
        with urllib.request.urlopen(req, timeout=timeout, context=SSL_CONTEXT) as resp:
            raw = resp.read()
            status = resp.status
    except urllib.error.HTTPError as exc:
        raw = exc.read()
        status = exc.code
    except Exception as exc:  # noqa: BLE001 - lỗi mạng/timeout là một kết quả đo
        return Result(name or url, 0, time.perf_counter() - t0, None, type(exc).__name__, started)
    elapsed = time.perf_counter() - t0
    try:
        parsed = json.loads(raw.decode("utf-8")) if raw else None
    except ValueError:
        parsed = raw[:200].decode("utf-8", "replace")
    return Result(name or url, status, elapsed, parsed, "", started)


def read_token() -> str:
    path = os.environ.get("LT_TOKEN_FILE", "")
    if not path or not os.path.exists(path):
        raise SystemExit("Thiếu LT_TOKEN_FILE (file token ERP staging, ngoài repo).")
    with open(path, encoding="utf-8") as fh:
        return fh.read().strip()


class Erp:
    """Gọi API ERP staging bằng token của `qa_owner_staging` (đã đăng nhập một lần)."""

    def __init__(self, base: str = STAGING_API, token: str | None = None):
        self.base = base.rstrip("/")
        self.token = token or read_token()

    def call(self, method: str, path: str, body=None, timeout: float = 60.0) -> Result:
        return request(
            method, f"{self.base}{path}", body=body, timeout=timeout,
            headers={"Authorization": f"Token {self.token}"}, name=path,
        )

    def get(self, path: str) -> object:
        r = self.call("GET", path)
        if r.status != 200:
            raise RuntimeError(f"GET {path} -> {r.status} {str(r.body)[:300]}")
        return r.body

    def get_all(self, path: str) -> list:
        """Đi hết các trang (DRF pagination `results`/`next`) hoặc trả list thẳng."""
        out, url = [], path
        while url:
            body = self.get(url)
            if isinstance(body, list):
                return out + body
            out.extend(body.get("results", []))
            nxt = body.get("next")
            url = nxt[len(self.base):] if nxt and nxt.startswith(self.base) else (nxt or "")
        return out


def fake_phone(n: int) -> str:
    """SĐT giả 0900000xxx … 0900xxxxxx (10 chữ số, bắt đầu bằng 0)."""
    return f"0900{n:06d}"


def fake_customer(n: int) -> dict:
    return {"name": f"Khách thử tải {n:02d}", "phone": fake_phone(n)}


FAKE_ADDRESS = "Số 1 đường Thử Tải, phường Thử, quận Thử, TP Thử (địa chỉ giả)"


_POLICY_CACHE: dict = {}


def policy_version_id(base: str = STAGING_API) -> int | None:
    """Phiên bản chính sách bảo mật hiện hành, lấy như Shop (CheckoutScreen.tsx:559), nhớ một lần."""
    if base not in _POLICY_CACHE:
        r = request("GET", f"{base}/api/public/content/pages/by-role/privacy/")
        _POLICY_CACHE[base] = r.body.get("version_id") if r.status == 200 and isinstance(r.body, dict) else None
    return _POLICY_CACHE[base]


def order_body(n: int, items: list[dict], voucher_code: str | None = None) -> dict:
    body = {
        "client_request_id": str(uuid.uuid4()),
        "customer": fake_customer(n),
        "delivery_address": FAKE_ADDRESS,
        "items": items,
        "privacy_consent": {"accepted": True, "policy_version_id": policy_version_id()},
    }
    if voucher_code:
        body["voucher_code"] = voucher_code
    return body


def percentile(values: list[float], pct: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    k = (len(ordered) - 1) * pct / 100.0
    lo = int(k)
    hi = min(lo + 1, len(ordered) - 1)
    return ordered[lo] + (ordered[hi] - ordered[lo]) * (k - lo)


@dataclass
class Recorder:
    """Gom kết quả đo (an toàn đa luồng)."""

    results: list[Result] = field(default_factory=list)
    lock: threading.Lock = field(default_factory=threading.Lock)

    def add(self, result: Result) -> Result:
        with self.lock:
            self.results.append(result)
        return result

    def summary(self, name: str | None = None) -> dict:
        rows = [r for r in self.results if name is None or r.name == name]
        times = [r.seconds for r in rows]
        server_errors = [r for r in rows if r.status == 0 or r.status >= 500]
        throttled = [r for r in rows if r.status == 429]
        return {
            "name": name or "ALL",
            "count": len(rows),
            "ok_2xx": sum(1 for r in rows if 200 <= r.status < 300),
            "4xx": sum(1 for r in rows if 400 <= r.status < 500 and r.status != 429),
            "429": len(throttled),
            "5xx_or_net": len(server_errors),
            "p50": round(percentile(times, 50), 3),
            "p95": round(percentile(times, 95), 3),
            "p99": round(percentile(times, 99), 3),
            "max": round(max(times), 3) if times else 0.0,
            "mean": round(statistics.fmean(times), 3) if times else 0.0,
        }

    def names(self) -> list[str]:
        seen: list[str] = []
        for r in self.results:
            if r.name not in seen:
                seen.append(r.name)
        return seen


def print_table(rows: list[dict]) -> None:
    cols = ["name", "count", "ok_2xx", "4xx", "429", "5xx_or_net", "p50", "p95", "p99", "max"]
    print("| " + " | ".join(cols) + " |")
    print("|" + "---|" * len(cols))
    for row in rows:
        print("| " + " | ".join(str(row.get(c, "")) for c in cols) + " |")


def save_json(path: str, data) -> None:
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=1, default=str)


def ipn_payload(order_invoice_number: str, amount: str, transaction_id: str) -> dict:
    """IPN `ORDER_PAID` giả theo mẫu SePay (adapter/app/schemas.py:130-211): CAPTURED, VND, APPROVED."""
    now = time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime(time.time() + 7 * 3600))  # giờ VN, như SePay
    return {
        "timestamp": int(time.time()),
        "notification_type": "ORDER_PAID",
        "order": {
            "id": str(uuid.uuid4()),
            "order_id": f"LTSANDBOX{uuid.uuid4().hex[:10].upper()}",
            "order_status": "CAPTURED",
            "order_currency": "VND",
            "order_amount": f"{amount}",
            "order_invoice_number": order_invoice_number,
            "custom_data": [],
        },
        "transaction": {
            "id": str(uuid.uuid4()),
            "payment_method": "BANK_TRANSFER",
            "transaction_id": transaction_id,
            "transaction_type": "PAYMENT",
            "transaction_date": now,
            "transaction_status": "APPROVED",
        },
    }


def sepay_key() -> str:
    key = os.environ.get("LT_SEPAY_SANDBOX_KEY", "")
    if not key:
        raise SystemExit("Thiếu LT_SEPAY_SANDBOX_KEY (khoá SePay SANDBOX, gán thẳng từ Secret Manager).")
    return key


def send_ipn(order_invoice_number: str, amount: str, transaction_id: str, key: str, timeout: float = 60.0) -> Result:
    return request(
        "POST", f"{STAGING_ADAPTER}/ipn/sepay", body=ipn_payload(order_invoice_number, amount, transaction_id),
        headers={"X-Secret-Key": key}, timeout=timeout, name="ipn",
    )
