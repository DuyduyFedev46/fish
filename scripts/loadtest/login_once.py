"""
LT-1: đăng nhập ERP staging MỘT lần (giới hạn 10 lần/giờ), ghi token vào file ngoài repo (quyền 600).

Mật khẩu lấy từ biến môi trường `LT_PASSWORD` (gán thẳng từ `gcloud secrets versions access`, không in).
Dùng: LT_PASSWORD="$(gcloud secrets … )" LT_TOKEN_FILE=/đường/ngoài/repo/token python3 login_once.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import STAGING_API, request  # noqa: E402

password = os.environ.pop("LT_PASSWORD", "")
path = os.environ.get("LT_TOKEN_FILE", "")
if not password or not path:
    raise SystemExit("Thiếu LT_PASSWORD hoặc LT_TOKEN_FILE.")
r = request("POST", f"{STAGING_API}/api/auth/token/", body={"username": "qa_owner_staging", "password": password})
if r.status != 200 or not isinstance(r.body, dict) or "token" not in r.body:
    raise SystemExit(f"Đăng nhập lỗi: HTTP {r.status}")
fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
os.write(fd, r.body["token"].encode())
os.close(fd)
print("Đã lưu token (không in).")
