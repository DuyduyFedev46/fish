"""Đăng tài liệu HDSD (HD-1) lên đường dẫn /guide/ của site ERP trên Firebase Hosting (HD-2).

Cách làm: chép nguyên phiên bản đang chạy của site (versions:clone), thêm các file /guide/** rồi phát hành. Mọi trang
ERP và cấu hình header giữ nguyên. `firebase deploy` thay toàn bộ site nên làm mất /guide/: deploy ERP xong thì chạy lại
script này. Quay lại: Firebase console → Hosting → site → Rollback về phiên bản in ở dòng "rollback version".

Dùng (token gán thẳng vào biến môi trường, không in ra):
    TOKEN=$(gcloud auth print-access-token) python3 -u scripts/guide_doc/publish_guide.py --site cangca-erp-staging
    TOKEN=$(gcloud auth print-access-token) python3 -u scripts/guide_doc/publish_guide.py --site cangca-erp
Thư mục nguồn mặc định ~/Documents/CaVe-HDSD (đầu ra của render_doc.py), đổi bằng --src.
"""
import argparse, urllib.error, gzip, hashlib, json, os, sys, time, urllib.request

parser = argparse.ArgumentParser()
parser.add_argument("--site", required=True, choices=["cangca-erp", "cangca-erp-staging"])
parser.add_argument("--src", default=os.path.expanduser("~/Documents/CaVe-HDSD"))
args = parser.parse_args()

SITE = f"projects/keolai-63ec1/sites/{args.site}"
API = "https://firebasehosting.googleapis.com/v1beta1/"
SRC = args.src
TOKEN = os.environ["TOKEN"]
HDR = {"Authorization": f"Bearer {TOKEN}", "x-goog-user-project": "keolai-63ec1",
       "Content-Type": "application/json"}


def call(method, url, body=None, raw=None, headers=None):
    data = raw if raw is not None else (json.dumps(body).encode() if body is not None else None)
    req = urllib.request.Request(url if url.startswith("http") else API + url, data=data,
                                 method=method, headers=headers or HDR)
    for attempt in range(6):
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                txt = r.read()
            return json.loads(txt) if txt else {}
        except urllib.error.HTTPError:
            raise
        except Exception as e:  # mạng chập chờn: thử lại
            print("  retry", attempt + 1, type(e).__name__, flush=True)
            time.sleep(5 * (attempt + 1))
    raise SystemExit("network failed")


# Chặn đăng nhầm bản có chuỗi cấm (cùng luật với render_doc.py).
import re
html = open(os.path.join(SRC, "HDSD-Ca-Ve.html"), encoding="utf-8").read()
if re.search(r"run\.app|web\.app|cave_erp_token|QaVideoPass", html):
    sys.exit("HTML còn chuỗi cấm, không đăng")

current = call("GET", f"{SITE}/releases?pageSize=1")["releases"][0]["version"]["name"]
print("live version:", current)

files = {"/guide/index.html": os.path.join(SRC, "HDSD-Ca-Ve.html"),
         "/guide/HDSD-Ca-Ve.pdf": os.path.join(SRC, "HDSD-Ca-Ve.pdf")}
for root, _, names in os.walk(os.path.join(SRC, "img")):
    for n in names:
        if n.startswith("."):
            continue
        p = os.path.join(root, n)
        files["/guide/" + os.path.relpath(p, SRC)] = p

blobs = {}
for path, p in files.items():
    gz = gzip.compress(open(p, "rb").read(), mtime=0)
    blobs[path] = (hashlib.sha256(gz).hexdigest(), gz)
print("new files:", len(blobs))

op = call("POST", f"{SITE}/versions:clone", {"sourceVersion": current, "finalize": False})
while not op.get("done"):
    time.sleep(3)
    op = call("GET", op["name"])
if "error" in op:
    sys.exit(f"clone error: {op['error']}")
version = op["response"]["name"]
print("new version:", version, "files:", op["response"].get("fileCount"))

res = call("POST", f"{version}:populateFiles", {"files": {k: v[0] for k, v in blobs.items()}})
need = set(res.get("uploadRequiredHashes", []))
upload_url = res["uploadUrl"]
print("upload needed:", len(need))
by_hash = {h: gz for h, gz in blobs.values()}
from concurrent.futures import ThreadPoolExecutor
def up(h):
    call("POST", f"{upload_url}/{h}", raw=by_hash[h],
         headers={"Authorization": HDR["Authorization"], "Content-Type": "application/octet-stream"})
    return h
with ThreadPoolExecutor(8) as ex:
    for i, _ in enumerate(ex.map(up, need), 1):
        if i % 50 == 0 or i == len(need):
            print("  uploaded", i, "/", len(need), flush=True)

call("PATCH", f"{version}?update_mask=status", {"status": "FINALIZED"})
rel = call("POST", f"{SITE}/releases?versionName={version}", {"message": "HDSD /guide/ (HD-2)"})
print("released:", rel["name"], "rollback version:", current)
