# Giao việc — Cổng chỉ xem cho đội trực osin (S4, S10)

```mermaid
flowchart TD
  A{"Duy duyệt thiết kế và câu hỏi mở?"} -- "duyệt" --> B["Lô 1: máy chủ, cổng chỉ xem và phiên bản"]
  A -- "duyệt" --> C["Lô 2: Shop, file phiên bản"]
  B --> E["Điều phối tự chạy lại kiểm chứng, soát chỗ nhạy cảm"]
  C --> E
  E --> F{"QA kiểm thật, đạt?"}
  F -- "chưa đạt" --> B
  F -- "đạt" --> G["Gộp main, lên staging, cấp mã staging cho đội trực"]
  G --> H{"Duy duyệt lên thật?"}
```

> Tech Lead · 2026-12-28 · Trạng thái: **CHỜ DUY DUYỆT** (đi cùng `02b-tech-design.md`)
> Story: S4, S10 · Contract: `02b-tech-design.md` §1–§9 (dev đọc nguyên văn). Nhánh: worktree riêng từng lô, tách từ `origin/main`.

## Điều kiện đầu vào

- `02b-tech-design.md` Duy duyệt; câu Q1–Q6 có trả lời hoặc Duy chọn mặc định. Q3 = "không" thì bỏ Lô 2 và phần `release`
  của Lô 1 (view `release` khi đó trả 501 như §3.7).
- Không có câu chữ mới cho `doc/business-process-spec.md` (02b đầu file).
- Lô 1 có migration (2 file chỉ thêm chỉ mục) → không chạy song song với hồ sơ khác cũng thêm migration `sales` hoặc `delivery`.
- Lô 2 không phụ thuộc Lô 1 (chỉ file tĩnh). Gộp `main` theo thứ tự: Lô 1 → Lô 2.
- e2e dùng cổng 8000/3000/3100: mỗi lúc một worker chạy e2e (AGENTS.md).

## Lô

| ☐/☑ | Lô | Story / AC | Kiểu | Phụ thuộc | Song song | Commit |
|---|---|---|---|---|---|---|
| ☐ | 1 | S4-AC1 tới AC6; S10 phần máy chủ (`release`) | BE | — | Lô 2 | |
| ☐ | 2 | S10-AC3 (file phiên bản Shop đọc từ ngoài) | FE Shop | 02b §3.6 | Lô 1 | |

---

### Lô 1 — BE (`be-dev`)

**File được sửa**
- Mới: `backend/apps/osin_portal/` gồm `__init__.py`, `apps.py`, `README.md`, `auth.py` (băm, so mã, `PortalUnauthorized`,
  `OsinPortalIpThrottle`), `views.py` (`OsinPortalView`, bảng tên view → hàm dựng), `builders.py` (6 hàm dựng: `health`,
  `payment_mismatches`, `holding_orders`, `call_tasks`, `ordering_pause`, `release`), `heartbeat.py` (`mark_job_run`,
  `last_job_run`), `management/__init__.py`, `management/commands/__init__.py`,
  `management/commands/issue_osin_portal_key.py`, `tests/` (`__init__.py`, `test_auth.py`, `test_views.py`,
  `test_forbidden_data.py`, `test_commands.py`).
- Mới: `backend/apps/sales/orders/job_health.py` (`stale_booked_order_count`), `backend/apps/delivery/confirmation/job_health.py`
  (`stale_confirmation_task_counts`).
- Mới: `backend/apps/sales/migrations/0028_osin_portal_indexes.py`, `backend/apps/delivery/migrations/0012_deliverynote_status_index.py`
  (đúng 2 file, chỉ `AddIndex`; số thứ tự kế tiếp nếu `main` đã có migration mới hơn).
- `backend/apps/sales/models/orders.py`: chỉ thêm `Meta.indexes` `(status, booked_expires_at)` cho `SalesOrder`.
- `backend/apps/sales/models/refunds.py`: chỉ thêm `Meta.indexes` `(status)` cho `Refund`.
- `backend/apps/delivery/models.py`: chỉ thêm `Meta.indexes` `(status)` cho `DeliveryNote`.
- `backend/apps/sales/orders/services.py`: chỉ thêm một dòng `mark_job_run("ttl_job")` ở cuối `cancel_unpaid_expired`
  (không đổi logic huỷ, không đổi giá trị trả).
- `backend/apps/sales/management/commands/check_ttl_job_health.py`, `backend/apps/delivery/management/commands/check_confirmation_job_health.py`:
  gọi hàm ở `job_health.py`, giữ nguyên thông điệp, logger, exit code.
- `backend/apps/delivery/management/commands/process_confirmation_deadlines.py`: chỉ thêm `mark_job_run("confirmation_job")`
  ở cuối `handle`.
- `backend/apps/ai/policy/rules.py`: chỉ thêm `"/api/osin/"` vào `FORBIDDEN_PREFIXES`.
- `backend/config/settings.py`: thêm `"apps.osin_portal"` vào `INSTALLED_APPS`; khối biến `OSIN_PORTAL_*`, `APP_VERSION`,
  `SHOP_EXPECTED_VERSION` (02b §9); khoá `osin_portal_ip` trong `_DEFAULT_THROTTLE_RATES`.
- `backend/config/api_urls.py`: một `re_path` `^osin/v1/(?P<view_name>[a-z_]{1,40})/?$`, đặt trước `include(router.urls)`.
- `backend/README.md`: thêm dòng `osin_portal` vào bản đồ module.
- `doc/ops/moi-truong.md`: mục mới "Cổng chỉ xem cho đội trực osin" (cấp, xoay, thu hồi mã; bảng biến; đặt `APP_VERSION`
  mỗi lần deploy backend). Cùng mục Deploy: thêm `SHOP_RELEASE_VERSION=<…> node scripts/write-version.mjs` vào 2 lệnh build
  Shop (staging, production) ngay sau `check-no-mock.mjs`, và dòng kiểm sau deploy
  `curl -sI https://cangca-loc-staging.web.app/version.json | grep -i cache-control` (script do Lô 2 làm). Không chạy lệnh
  `gcloud` nào.
- `doc/features/2026-12-28-watch-portal/03-dev-notes.md` (mới).

**Không được đụng**: mọi file khác, đặc biệt `apps/sales/payments/services.py`, `apps/sales/shop_ordering/**`,
`apps/delivery/attention_api.py`, serializer hiện có, `frontend/`, `erp-console/`, `adapter/`, `doc/business-process-spec.md`,
`doc/decisions.md`, `00-yeu-cau.md`, `02b`, `02c`.

**Được thêm**: 2 migration chỉ mục nói trên. Không thư viện mới (`urllib.request`, `hashlib`, `hmac`, `secrets` có sẵn).

**Test bắt buộc** (chi tiết 02b §8)
- Xác thực: thiếu header, sai tiền tố, sai mã, cổng tắt (biến rỗng, `OSIN_PORTAL_ENV` sai), xoay 2 băm; sai mã với view có,
  view lạ, view chưa làm, và với POST/PUT/PATCH/DELETE → cùng 401, cùng thân; mã đúng + phương thức khác GET → 405;
  view lạ → 404; `reported_paid`, `checkout_errors`, `bank_feed` → 501 `complete:false`; throttle → 429; log 401 không chứa mã.
- **Token từng Group** (`owner`, `manager`, `warehouse_staff`, `delivery_staff`, `customer_service`, tạo bằng helper test hiện
  có) gửi `Authorization: Token <t>` và `Bearer <t>` vào `/api/osin/v1/health` → 401.
- **Mã cổng vào API khác**: `Bearer <mã cổng>` gọi `/api/sales/orders/`, `/api/sales/payments/`, `/api/dashboard/attention/`,
  `/api/staff/` → 401.
- Mỗi view: các ca ở 02b §8 (đường thuận + ngoài đường thuận), `assertNumQueries` cố định, trần 200 dòng → `complete:false`,
  lỗi DB → 503 `complete:false`.
- Dữ liệu cấm: lưới quét khoá (`SCRUB_PII_KEYS` ∪ `COST_KEYS` ∪ khoá bổ sung 02b §4) và tập khoá mỗi view bằng đúng danh sách
  cho phép; quét chuỗi giả (tên, SĐT, địa chỉ, email khách, tên nhân viên, tên người chuyển trong `raw_payload`, giá vốn lẻ).
- Chỉ xem: mã đúng + POST vào từng view, đếm dòng `SalesOrder`, `PaymentTransaction`, `Refund`, `AuditLog` trước/sau bằng nhau.
- Hồi quy: test cũ của `check_ttl_job_health`, `check_confirmation_job_health`, `cancel_unpaid_expired`,
  `process_confirmation_deadlines` xanh nguyên; `mark_job_run` lỗi cache không làm job hỏng.
- Lệnh `issue_osin_portal_key`: in mã + băm khớp, không tạo file.
- Chỉ dữ liệu giả (bất biến 9).

**Cổng kiểm chứng**
```bash
cd backend && DJANGO_SECRET_KEY=test DJANGO_DEBUG=1 .venv/bin/python manage.py collectstatic --noinput
cd backend && DJANGO_SECRET_KEY=test .venv/bin/python manage.py test --parallel 1 && .venv/bin/python manage.py makemigrations --check --dry-run
python3 scripts/check_naming.py && python3 scripts/sync_ai_workspace.py --check && python3 scripts/test_ai_guard.py
git status --short
```
Phải thấy `Ran N tests … OK` và `No changes detected`.

---

### Lô 2 — FE Shop (`fe-dev`)

**File được sửa**
- Mới: `frontend/scripts/write-version.mjs`: đọc `SHOP_RELEASE_VERSION` (thiếu hoặc rỗng → exit 1 kèm thông điệp), kiểm
  `out/` tồn tại, ghi `out/version.json` đúng `{"version": "<giá trị>"}`; không đọc biến nào khác, không ghi gì khác.
- Mới: `frontend/scripts/test-write-version.mjs` (chạy bằng `node`, như các `test-*.mjs` sẵn có): có biến → file đúng nội
  dung; thiếu biến → exit 1; không có `out/` → exit 1.
- `frontend/firebase.json`, `frontend/firebase.staging.json`: chỉ thêm khối header `"source": "/version.json"` →
  `Cache-Control: no-cache, max-age=0`, đặt cạnh khối `/sw.js`. Không đổi CSP hay khối khác.
- `doc/features/2026-12-28-watch-portal/03-dev-notes-shop.md` (mới; tách file để không trùng phạm vi với Lô 1).
- Runbook `doc/ops/moi-truong.md` **không** sửa ở lô này (Lô 1 giữ file đó, xem Lô 1).

**Không được đụng**: `frontend/package.json` (không thêm `postbuild`), `frontend/public/sw.js`, mọi trang và component,
`erp-console/`, `backend/`.

**Cổng kiểm chứng**
```bash
cd frontend && npm ci && npx tsc --noEmit && NEXT_PUBLIC_USE_MOCK=0 NEXT_PUBLIC_API_BASE=http://localhost:8000 npm run build
cd frontend && SHOP_RELEASE_VERSION=test-1 node scripts/write-version.mjs && cat out/version.json && node scripts/test-write-version.mjs
python3 scripts/check_naming.py
git status --short
```
`npm ci` sạch, không `--legacy-peer-deps`. `out/version.json` không được commit.

---

## QA (`qa-tester`, sau khi gộp cả hai lô lên staging)

- Kiểm thật bằng `curl` trên staging với mã staging (Duy cấp theo runbook, mã không ghi vào báo cáo): đủ 6 view, 3 view 501,
  sai mã, POST, view lạ; mỗi view đo 60 lần, p95 < 1 s.
- Trong lúc gọi liên tục mỗi giây vào cả 6 view, đặt một đơn trên Shop staging: thời gian tạo đơn không khác lúc không gọi
  (S4-AC6).
- `curl https://cangca-loc-staging.web.app/version.json` trả đúng giá trị đã build, header `no-cache`; so với
  `release.frontend_version_expected`.
- Quét thân trả về thật trên staging: không có tên, SĐT, địa chỉ, email, giá vốn, số tài khoản (dữ liệu staging là dữ liệu giả).
- Không PASS bằng đọc code.
