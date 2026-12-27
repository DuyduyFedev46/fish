# Thiết kế kỹ thuật — Cổng chỉ xem cho đội trực osin (S4, S10)

```mermaid
flowchart TD
  A["Đội trực osin hỏi mỗi phút một lần"] --> B{"Mã chỉ xem đúng?"}
  B -- "sai hoặc thiếu" --> C["Từ chối, không nói có gì bên trong"]
  B -- "đúng" --> D{"Chỉ đọc?"}
  D -- "không, định sửa" --> E["Từ chối thao tác"]
  D -- "đúng, chỉ đọc" --> F["Đọc bảng có chỉ mục, giới hạn dưới 1 giây"]
  F --> G["Chỉ lấy các trường cho phép: mã đơn, tiền, giờ, trạng thái"]
  G --> H{"Đọc trọn vẹn?"}
  H -- "trọn" --> I["Trả danh sách, ghi rõ là đủ"]
  H -- "thiếu hoặc lỗi" --> J["Báo không xem được, không giả vờ trống"]
  I --> K{"Duy duyệt thiết kế?"}
  J --> K
```

> Tech Lead · 2026-12-28 · Trạng thái: **CHỜ DUY DUYỆT**
> Story: S4, S10 (Duy duyệt 27/12 bên `osin-factory`) · Hợp đồng `portal_v1` chép ở `00-yeu-cau.md` (bản nhà máy là gốc).
> Hợp đồng cố định: tên view, tên trường, mã lỗi giữ nguyên. Chỗ thấy cần đổi ghi ở §11 "Đề xuất đổi hợp đồng".
> Không có rule nghiệp vụ mới: cổng chỉ đọc lại dữ liệu đã có. Không đề xuất câu nào cho `doc/business-process-spec.md`.

## 0. Tóm tắt quyết định

| # | Quyết định | Lý do ngắn |
|---|---|---|
| D1 | App Django mới `apps.osin_portal` (không model), route `/api/osin/v1/<view>` | Mọi route đều qua `config/api_urls.py` (`config/urls.py:13-15` chỉ mount `api/`). `base_url` nhà máy = `https://cangca-api-…run.app/api` |
| D2 | Mã chỉ xem: chuỗi ngẫu nhiên 256 bit, Cá Về **chỉ lưu SHA-256** ở biến môi trường `OSIN_PORTAL_KEY_SHA256` (tối đa 2 băm để xoay mã). Cấp bằng lệnh `manage.py issue_osin_portal_key` chạy trên máy Duy | Không cần bảng mới, không migration cho xác thực, mỗi môi trường một biến riêng, thu hồi = gỡ biến. Không dính tài khoản nhân viên |
| D3 | Kiểm theo thứ tự: giới hạn tần suất theo IP → mã → phương thức → tên view | Sai mã luôn 401 dù view có hay không, dù phương thức gì (S4-AC3). Đúng mã mà không phải GET thì 405 (S4-AC4) |
| D4 | Mỗi view dựng dict bằng tay theo **danh sách trường cho phép**, không dùng serializer model, không dùng `scrub_data` của AI | `scrub_data` là danh sách cấm, phụ thuộc user và sẽ xoá khoá `reason` của `ordering_pause` (`apps/ai/execution/scrub.py:23-44`, `apps/ai/policy/rules.py:130-140`). Các tập khoá cấm của AI dùng lại **trong test** làm lưới quét |
| D5 | Mỗi lời gọi chạy trong transaction chỉ đọc có `statement_timeout` 800 ms (Postgres), mỗi view tối đa 200 dòng | Bảo đảm < 1 giây (S4-AC6). Quá hạn hoặc quá 200 dòng → `complete:false` |
| D6 | Lỗi hay chưa làm thì **không bao giờ** trả `200` với `items: []` và `complete:true` | Nhà máy không nhầm "không có gì" (S4-AC5) |
| D7 | Thêm 3 chỉ mục (migration chỉ thêm, 2 file): `SalesOrder(status, booked_expires_at)`, `Refund(status)`, `DeliveryNote(status)` | Hợp đồng ghi "đọc từ bảng có chỉ mục"; ba cột này hiện chưa có chỉ mục |
| D8 | Nhịp chạy job: ghi mốc vào bộ nhớ đệm DB sẵn có (`django_cache`) khi job chạy xong | Hai lệnh tự khám hiện không lưu mốc (`check_ttl_job_health.py:7` "Không cần lưu heartbeat riêng"); hợp đồng cần `*_last_run_at` |
| D9 | Không ghi `AuditLog` mỗi lần đọc. Chỉ một dòng log máy chủ khi từ chối mã (không chép mã) | `AuditLog` là append-only, 6 view × 1 lần/phút = ~8.600 dòng/ngày, phình bảng không có ích |
| D10 | `release` (S10) làm luôn ở lát này, phần BE chỉ đọc biến môi trường; Shop thêm `version.json` tĩnh (lô 2 nhỏ) | Gọn, không đụng DB. Cần Duy chốt Q3 |

## 1. Đặt cổng ở đâu, đường dẫn

### 1.1 Routing hiện có

- `config/urls.py:13-15`: chỉ có `path("api/", include("config.api_urls"))` (+ `admin/` khi bật). Mọi API, kể cả nội bộ
  (`api/internal/…`, `config/api_urls.py:191-195`), đều dưới `/api/`.
- Tiền lệ nhận cả dạng có và không có `/` cuối: `config/api_urls.py:196-201` (S11, S12).

### 1.2 Thiết kế

- App mới `backend/apps/osin_portal/` (thêm vào `INSTALLED_APPS` ở `config/settings.py:57-68` để có lệnh quản trị). **Không
  có model, không migration riêng.** Tên tiếng Anh, `osin` là tên sản phẩm, không phải viết tắt tiếng Việt.
- Một route duy nhất, đặt **trước** `path("", include(router.urls))` (`config/api_urls.py:232`):

  ```python
  re_path(r"^osin/v1/(?P<view_name>[a-z_]{1,40})/?$", OsinPortalView.as_view(), name="osin-portal")
  ```

  Một route bắt mọi tên view, nên Django **không** trả 404 riêng cho view lạ trước khi kiểm mã: tên view chỉ được xét
  sau khi mã đúng (S4-AC3). Đường dẫn ngoài mẫu `[a-z_]` (vd `/api/osin/v1/../x`) thì Django trả 404 như mọi URL lạ,
  không lộ gì.
- **`base_url` nhà máy cấu hình:**
  - staging: `https://cangca-api-staging-675411800433.asia-southeast1.run.app/api`
  - production: `https://cangca-api-675411800433.asia-southeast1.run.app/api`
  (URL từ `doc/ops/moi-truong.md:31`). Khi có tên miền riêng cho API thì chỉ đổi `base_url`.

### 1.3 Thứ tự kiểm và mã trả về

DRF chạy `initial()` (xác thực → quyền → tần suất, `rest_framework/views.py:419-421`) **trước** khi chọn hàm theo phương
thức (`views.py:514-519`). Vì vậy:

```python
class OsinPortalView(APIView):
    authentication_classes = []          # không nhận Token/Session của nhân viên
    permission_classes = [AllowAny]      # tự kiểm mã ở initial()
    throttle_classes = [OsinPortalIpThrottle]
    renderer_classes = [JSONRenderer]

    def initial(self, request, *args, **kwargs):
        super().initial(request, *args, **kwargs)   # chạy throttle trước (chống dò mã)
        if not portal_key_ok(request.headers.get("Authorization", "")):
            raise PortalUnauthorized()              # 401 cho MỌI phương thức, MỌI tên view

    def get(self, request, view_name):
        ...                                         # tên view lạ -> 404, view chưa làm -> 501
```

- `PortalUnauthorized(APIException)`: `status_code = 401`, `default_code = "unauthorized"`, `render_code = True`. Không dùng
  `NotAuthenticated` vì `handle_exception` đổi nó thành 403 khi view không có lớp xác thực (`views.py:458-466`).
  `apps.common.api.exception_handler` trả `{"detail","code"}` cho lớp có `render_code` (`apps/common/api.py:176-179`).
  Thân 401: `{"detail": "Không có quyền.", "code": "unauthorized"}`, giống hệt nhau với mọi đường dẫn.
- Đúng mã, phương thức khác `GET` (`POST`, `PUT`, `PATCH`, `DELETE`): DRF tự trả **405** qua `http_method_not_allowed`
  (`views.py:518-519`). `HEAD`/`OPTIONS`: DRF có sẵn; `OPTIONS` chỉ khi mã đúng (vẫn qua `initial`), không lộ gì ngoài tên view.
- Đúng mã, tên view không thuộc 9 tên của hợp đồng → **404** `{"detail": "Không có view này.", "code": "unknown_view"}`.
- Đúng mã, view có trong hợp đồng nhưng Cá Về chưa làm (`reported_paid`, `checkout_errors`, `bank_feed`) → **501**, thân
  chuẩn với `complete:false`, `items: []` (xem §3.7).
- Quá tần suất → 429 (`apps/common/api.py:156-164` đã đổi thông điệp).
- Không cần CORS: nhà máy gọi máy-tới-máy. Không thêm origin vào `CORS_ALLOWED_ORIGINS` (`config/settings.py:179`).
  *(Sửa 28/12 theo QA lô F1, QA tổng G3: origin Shop/ERP đã có sẵn trong `CORS_ALLOWED_ORIGINS` và `CORS_URLS_REGEX` mặc định `^.*$`
  nên trình duyệt từ Shop/ERP **không** bị chặn CORS khi gọi cổng. Không có rủi ro thật vì cổng không dùng cookie
  (`CORS_ALLOW_CREDENTIALS` mặc định False) và bắt buộc mã chỉ xem không có trong trình duyệt nào.)*

## 2. Xác thực bằng mã chỉ xem

### 2.1 Lưu mã

| Thứ | Ở đâu | Ghi chú |
|---|---|---|
| Mã gốc (raw) | Chỉ ở phía nhà máy (kho bí mật của nhà máy) | Cá Về **không lưu** mã gốc ở đâu cả |
| Băm SHA-256 (hex) | Biến môi trường `OSIN_PORTAL_KEY_SHA256` của `cangca-api-staging` / `cangca-api` | Tối đa 2 giá trị cách nhau dấu phẩy, để xoay mã không gián đoạn |
| Nhãn môi trường | Biến `OSIN_PORTAL_ENV` = `staging` hoặc `production` | §6 |

- Băm là SHA-256 của chuỗi 256 bit ngẫu nhiên nên không cần muối hay hàm chậm (không dò ngược được); băm lộ ra cũng không
  dùng để gọi cổng được.
- So khớp: băm mã gửi lên rồi so **từng** băm đã cấu hình bằng `hmac.compare_digest` (cùng cách `_token_ok` ở
  `apps/sales/payments/internal_api.py:28-33`), không dừng sớm khi khớp cái đầu.
- Header: `Authorization: Bearer <mã>`. Chấp nhận đúng tiền tố `Bearer ` (không phân biệt hoa thường), mã dài 40–100 ký tự
  thuộc bảng base64url; sai định dạng → 401 luôn, không băm.
- Biến rỗng, thiếu, hoặc `OSIN_PORTAL_ENV` không hợp lệ → **cổng tắt**: mọi lời gọi 401 (giống sai mã). Mặc định khi deploy
  bản này mà chưa cấp mã là cổng tắt.
- Đọc biến trong `config/settings.py` (bất biến 7):
  `OSIN_PORTAL_KEY_SHA256 = [h.strip().lower() for h in os.getenv("OSIN_PORTAL_KEY_SHA256", "").split(",") if h.strip()][:2]`,
  mỗi phần tử phải đúng 64 ký tự hex, sai thì bỏ.

### 2.2 Cấp, xoay, thu hồi

Lệnh quản trị mới `python manage.py issue_osin_portal_key` (chạy trên máy Duy, **không cần DB**):
- Sinh `secrets.token_urlsafe(32)` (43 ký tự), in ra **một lần** mã gốc và băm SHA-256 kèm câu nhắc: mã gốc dán vào kho bí
  mật nhà máy, băm đặt vào biến Cloud Run. Không ghi file, không log.
- Cấp cho staging: `gcloud run services update cangca-api-staging … --update-env-vars OSIN_PORTAL_KEY_SHA256=<băm>,OSIN_PORTAL_ENV=staging`.
  Production tương tự, **mã khác**, chỉ khi Duy duyệt lên thật.
- Xoay mã: đặt `<băm mới>,<băm cũ>` → nhà máy đổi sang mã mới → gỡ băm cũ.
- Thu hồi khẩn: đặt biến rỗng (một lệnh `gcloud run services update`, có hiệu lực khi revision mới chạy, khoảng 1 phút).
- Lệnh `gcloud` là việc deploy, Duy làm hoặc duyệt (luật chốt chặn). Runbook thêm vào `doc/ops/moi-truong.md` ở lô 1.

So với cấp qua màn ERP cho Chủ: phải thêm model + migration + màn hình + quyền mới, và Chủ (Lộc) không phải người cấu hình
nhà máy. Đề xuất làm sau nếu cần (Q1).

### 2.3 Không dùng tài khoản nhân viên, mã cổng không vào được API khác

- `authentication_classes = []` ở cổng: Token ERP (`Authorization: Token …`) và session không có tác dụng. Gửi
  `Bearer <token ERP>` → băm không khớp → 401.
- Mã cổng gửi tới API khác: `TokenAuthentication` của DRF chỉ nhận từ khoá `Token` (`rest_framework/authentication.py:161,180`),
  nên `Bearer …` bị bỏ qua → người dùng ẩn danh → 401 ở `IsAuthenticated` (mặc định `config/settings.py:234-236`). API công
  khai `AllowAny` (Shop) vẫn trả như với khách, không hơn. Test chứng minh ở §8.

### 2.4 Giới hạn tần suất

- Lớp `OsinPortalIpThrottle(SettingsRateThrottle)` scope `osin_portal_ip`, thêm vào `_DEFAULT_THROTTLE_RATES`
  (`config/settings.py:253-268`) với `THROTTLE_OSIN_PORTAL_IP` mặc định **`60/min`** theo IP (`get_ident` dùng
  `NUM_PROXIES=1`, `config/settings.py:241`). Nhà máy gọi 6 view × 1 lần/phút = 6/phút, dư nhiều.
- Throttle chạy **trước** kiểm mã nên đếm cả lần sai: dò mã bị chặn ở 60 lần/phút/IP; mã 256 bit thì dò vô vọng.
- Bộ đếm nằm ở `DatabaseCache` (`config/settings.py:211-221`) như mọi throttle khác: mỗi lời gọi một lần ghi `django_cache`,
  ~6 lần ghi/phút, không đáng kể.

### 2.5 Nhật ký

- **Không ghi `AuditLog` mỗi lần đọc** (D9). Cloud Run đã có access log (đường dẫn, mã trả, thời gian) từ gunicorn
  `--access-logfile -` (`backend/Dockerfile`), đủ để tra ai gọi lúc nào.
- Khi 401 vì mã sai: `logger.warning("osin portal rejected key view=%s", view_name)` với logger `cangca.osin_portal`. Không
  chép header, mã hay IP thô. Có throttle nên log không phình.
- Không có thao tác ghi nào qua cổng, nên không có gì phải ghi `AuditLog` theo BR-PQ-04/05.

## 3. Từng view

### 3.0 Khung chung

```json
{
  "schema": "osin.portal/v1",
  "view": "holding_orders",
  "env": "staging",
  "generated_at": "2026-12-28T08:00:00Z",
  "complete": true,
  "items": []
}
```

- `generated_at`: `iso_utc(timezone.now())` (`apps/common/formatting.py:43-47`), dạng `…Z`. Mọi mốc giờ trong `items` cũng
  dùng `iso_utc` (DB lưu UTC; nhà máy tự đổi sang giờ VN).
- Tiền: chuỗi thập phân bằng `money_str` (`apps/sales/utils.py`) như mọi API khác, không float (bất biến 7).
- `health` và `ordering_pause`, `release` là một đối tượng chứ không phải danh sách: đặt các trường của hợp đồng **ở cấp
  trên cùng** cạnh khung chung, và `items: []` không dùng (giữ khoá cho đồng dạng). Xem mẫu từng view.
- Mỗi lời gọi bọc trong `transaction.atomic()` + (chỉ Postgres) `SET LOCAL statement_timeout = '800ms'` và
  `SET TRANSACTION READ ONLY`. Kiểm `connection.vendor == "postgresql"` trước khi chạy (test cục bộ dùng SQLite,
  `config/settings.py:113-116`). Lỗi DB (`OperationalError`, `DatabaseError` gồm cả hết `statement_timeout`) → **503**,
  thân chuẩn `complete:false`, `items: []`, không kèm chi tiết lỗi.
- Trần dòng: `OSIN_PORTAL_MAX_ITEMS` (settings, mặc định 200). Lấy `[:MAX+1]`; nhiều hơn MAX → trả MAX dòng đầu và
  `complete:false`.
- `Cache-Control: no-store` (dùng `NoStoreMixin` sẵn có ở `apps/common/api.py`, như `SalesInvoiceViewSet`).
- Ước lượng thời gian bên dưới tính cho quy mô hiện tại (vài nghìn đơn, vài chục dòng đang mở mỗi bảng), Supabase cùng
  vùng: một truy vấn có chỉ mục ~2–10 ms, vòng mạng tới DB ~2–5 ms. Đo thật ở QA (§8, ca hiệu năng).

### 3.1 `health`

```json
{
  "schema": "osin.portal/v1", "view": "health", "env": "production",
  "generated_at": "2026-12-28T08:00:00Z", "complete": true, "items": [],
  "ok": true,
  "app_version": "api:v36",
  "checks": {
    "db": true,
    "ttl_job_last_run_at": "2026-12-28T07:50:00Z",
    "confirmation_job_last_run_at": "2026-12-28T07:55:00Z",
    "payment_adapter_ok": true,
    "last_backup_at": null
  }
}
```

| Trường | Nguồn | Ghi chú |
|---|---|---|
| `checks.db` | `SELECT 1` qua `connection.cursor()` | Lỗi → `false`, view vẫn trả 200 với `ok:false` (đây là view duy nhất trả 200 khi DB hỏng, để nhà máy phân biệt "cổng sống, DB chết" với "cổng chết") |
| `checks.ttl_job_last_run_at` | Mốc ghi ở cache khoá `osin_portal:ttl_job_last_run_at` | Ghi ở cuối `cancel_unpaid_expired` (`apps/sales/orders/services.py:696-726`), nơi chung của cả 3 đường chạy: `PeriodicTickInternalView` (`apps/sales/orders/internal_tick.py:34`), lệnh `cancel_expired_orders`, task Celery (`apps/sales/orders/tasks.py:21`). Chưa chạy lần nào hoặc cache mất → `null` |
| `checks.confirmation_job_last_run_at` | Khoá `osin_portal:confirmation_job_last_run_at` | Ghi ở cuối `process_confirmation_deadlines.handle` (`apps/delivery/management/commands/process_confirmation_deadlines.py:15-21`). Job này là Cloud Run Job (`doc/ops/moi-truong.md` bảng lịch job); nếu chưa tạo lịch thì luôn `null`, đó là thông tin đúng |
| `checks.payment_adapter_ok` | `GET <OSIN_PORTAL_ADAPTER_HEALTHZ_URL>` (adapter `/healthz` trả `{"status":"ok"}`, `adapter/app/main.py:63-65`), `urllib.request.urlopen` timeout 0,5 s (cùng cách `apps/common/address_search/vietmap.py:63-66`), **cache 60 s** | Biến rỗng → `null`. Lỗi/timeout/khác 200 → `false`. Cache 60 s nên tối đa 1 lời gọi ra ngoài mỗi phút |
| `checks.last_backup_at` | **`null` ở lát này** | Bản sao lưu đêm 02:00 chạy ngoài Django (`doc/ops/bang-viec.md:28`); đọc mốc phải gọi GCS (liệt kê bucket), tức thêm quyền và một lời gọi mạng mỗi lần. Hợp đồng ghi "sau mở bán" (S13). Khi làm: job sao lưu ghi mốc vào cache như D8 |
| `ok` | `db` đúng **và** không có đơn giữ chỗ treo **và** không có việc gọi xác nhận treo **và** `OSIN_PORTAL_ENV` khớp `SEPAY_ENV` (production ↔ `PRODUCTION`, staging ↔ `SANDBOX`, `config/settings.py:291`) | "Treo" dùng đúng điều kiện của hai lệnh tự khám (`check_ttl_job_health.py:31-38`, `check_confirmation_job_health.py:33-65`), tách thành hàm dùng chung (§3.1a) |
| `app_version` | `APP_VERSION` (biến môi trường, §3.6) | Rỗng → `null` |
| `complete` | `false` khi `db` lỗi, hoặc khi không đếm được đơn/việc treo | `null` ở `last_backup_at` **không** làm `complete:false` vì đã ghi rõ là chưa có nguồn (§11 đề xuất ghi vào hợp đồng) |

**§3.1a Tách hàm dùng chung (không đổi hành vi lệnh):**
- `apps/sales/orders/job_health.py`: `stale_booked_order_count(now, grace_minutes)` = nguyên truy vấn ở
  `check_ttl_job_health.py:31-38`. Lệnh gọi lại hàm này, giữ nguyên thông điệp và exit code.
- `apps/delivery/confirmation/job_health.py`: `stale_confirmation_task_counts(now, grace_minutes)` trả
  `(stale_pending, stale_escalated)` = nguyên truy vấn ở `check_confirmation_job_health.py:33-65`. Lệnh gọi lại, giữ nguyên.
- Hàm ghi mốc chung `apps/osin_portal/heartbeat.py`: `mark_job_run(name)` = `cache.set(f"osin_portal:{name}_last_run_at",
  iso_utc(now), timeout=7 ngày)`, bọc `try/except Exception` để lỗi cache **không bao giờ** làm hỏng job (log cảnh báo).

Truy vấn: `SELECT 1` + 2 `COUNT` có chỉ mục (`SalesOrder(status, booked_expires_at)` mới; `ConfirmationTask.state` có
`db_index` `apps/delivery/models.py:111`, `Index(state, escalated_at)` `models.py:142-143`) + 2 lần đọc cache (1 truy vấn
`django_cache` mỗi lần) + 0–1 lời gọi adapter. Ước ~30 ms, xấu nhất (adapter timeout, cache hết) ~550 ms < 1 s.

### 3.2 `payment_mismatches`

Nguồn: `PaymentTransaction` với `resolution_status = OPEN` (đúng hàng chờ lệch S12, `apps/sales/payments/api.py:66-75`;
cột có `db_index`, `apps/sales/models/payments.py:69-72`). `select_related("sales_order")`, sắp `received_at, id`.

| Trường | Lấy từ | Ghi chú |
|---|---|---|
| `order_code` | `sales_order.code` hoặc `null` (giao dịch không khớp đơn) | Mã dạng `SO<yymmdd>-<6 ký tự hex ngẫu nhiên>` (`apps/sales/utils.py:33-38`), là mã Lộc và khách đọc cho nhau, **không** phải `id` tăng dần |
| `kind` | `duplicate_warning != ""` → `duplicate`; còn lại theo `match_status`: `UNDERPAID`→`short`, `OVERPAID`→`over`, `ORPHAN`→`after_cancel`, `UNMATCHED`→`unmatched` | `MATCHED` không bao giờ ở hàng chờ; gặp thì bỏ qua và `complete:false` |
| `expected_amount` | `sales_order.total_amount` hoặc `null` | |
| `received_amount` | `amount` của giao dịch | Với `over`: là **phần thừa** đã tách thành giao dịch riêng (`services.overpaid_amount`, `apps/sales/payments/services.py:697-706`), không phải tổng khách chuyển |
| `received_at` | `received_at` | |
| `order_state` | `sales_order.status` (mã `BOOKED`, `PAID`, `PROCESSING`, `COMPLETED`, `CANCELLED`, `AUTO_CANCELLED`, `apps/sales/models/orders.py:13-19`) hoặc `null` | Mã máy, không nhãn tiếng Việt |
| `hold_expires_at` | `sales_order.booked_expires_at` khi đơn `BOOKED` và **chưa** quá hạn; `null` khi đơn đang được giữ chờ Lộc (đã quá hạn mà có tiền về, `is_order_held_for_payment`, `services.py:288-298`), hoặc đơn không ở `BOOKED`, hoặc không có đơn | Đúng câu của hợp đồng "null nếu đơn được giữ chờ Lộc theo Q2" |

**Không bao giờ trả:** `bank_txn_id`, `raw_payload` (chứa nội dung chuyển khoản, tên người chuyển), `resolution_note`,
`resolved_by`, `source`, `environment` của giao dịch. Truy vấn: 1 câu có chỉ mục + join PK. Ước ~10 ms.

### 3.3 `holding_orders`

Nguồn hai phần, gộp và sắp theo `created_at`:
1. Đơn `status = BOOKED` (mọi đơn đang giữ hàng, gồm cả đơn chuyển thiếu đang giữ chờ Lộc).
2. Đơn `status = AUTO_CANCELLED` có `booked_expires_at >= now − OSIN_PORTAL_RECENT_RELEASE_MINUTES` (mặc định 60): đơn
   vừa hết giờ, đã nhả hàng, để nhà máy thấy `stock_released:true` (S8-AC3). Model không có cột "huỷ lúc"; job huỷ ngay sau
   `booked_expires_at` (`services.py:706-709`) nên dùng mốc này là đủ gần.

| Trường | Lấy từ | Ghi chú |
|---|---|---|
| `order_code` | `code` | |
| `created_at` | `created_at` | |
| `hold_expires_at` | `booked_expires_at`; **`null`** khi đơn đang giữ chờ Lộc (BOOKED, quá hạn, có tiền về) | Cùng nghĩa với §3.2. Đơn BOOKED quá hạn mà **không** có tiền về vẫn trả mốc cũ: đó là dấu hiệu job TTL chết, nhà máy cần thấy |
| `payment_started_at` | `payment_started_at` (`orders.py:61-63`, ghi ở `apps/sales/payments/services.py:345`) | `null` nếu khách chưa mở cổng |
| `amount` | `total_amount` | Giá bán của đơn, không phải giá vốn |
| `stock_released` | `false` với phần 1, `true` với phần 2 | |

Đánh dấu "đang giữ chờ Lộc" bằng một `annotate(_has_countable_payment=received_payment_exists())`
(`services.py:259-275`), đúng cách `is_order_held_for_payment` đọc sẵn (`services.py:295-297`), không N+1. Truy vấn: 1 câu
`WHERE status IN ('BOOKED','AUTO_CANCELLED') AND (status='BOOKED' OR booked_expires_at >= …)` dùng chỉ mục mới
`(status, booked_expires_at)` + subquery `EXISTS` theo FK `sales_order_id` (FK có chỉ mục mặc định). Ước ~10–20 ms.

### 3.4 `call_tasks`

Bốn nguồn, mỗi nguồn một truy vấn có chỉ mục, gộp rồi sắp theo `due_at` (null cuối), cắt trần chung.

| `kind` | Điều kiện | `since` | `due_at` | `assigned_role` |
|---|---|---|---|---|
| `confirm` | `ConfirmationTask.state IN (PENDING, CALLBACK)` và `note.status = CONFIRMING` | `note.sales_invoice.issued_at` (giờ đơn được xác nhận tiền, như `attention_api.py:51-56`) | `CALLBACK` → `callback_at`; `PENDING` → `issued_at + CONFIRMATION_QUEUE_ALERT_MINUTES` (`settings.py:360`) | `customer_service` |
| `decision` | `state = ESCALATED` | `escalated_at` | `escalated_at + CONFIRMATION_MANAGER_DECISION_MINUTES` (`settings.py:353`) | `manager` |
| `delivery_failed` | `DeliveryNote.status = FAILED` | `failed_at` | `null` (không có hạn trong rule) | `manager` |
| `refund` | `Refund.status = PENDING` **và** `ConfirmationTask.state = REFUND_CALL` | Refund: `created_at`; REFUND_CALL: `updated_at` của task | Refund: `created_at + REFUND_DEADLINE_DAYS` (`settings.py:362`); REFUND_CALL: `null` | Refund: `owner` (xác nhận tiền rời túi, `confirm_refund`); REFUND_CALL: `customer_service` (gọi báo khách) |

- `order_code`: `ConfirmationTask` → `note.sales_invoice.sales_order.code`; `DeliveryNote` → `sales_invoice.sales_order.code`;
  `Refund` → `sales_invoice.sales_order.code` hoặc `payment_transaction.sales_order.code`, không có đơn thì `null`
  (`apps/sales/models/refunds.py:33-40`). Dùng `select_related` theo đúng chuỗi FK, `.only(...)` các cột cần.
- `assigned_role` là mã Group (`apps/accounts/roles.py:9-13`). **Không** trả người cụ thể (`claimed_by`, `assigned_to`).
- **Không bao giờ trả:** `recipient_name`, `recipient_phone`, `failure_note`, `note`, `reason`, `failure_reason` (chữ tự do),
  `bank_txn_ref`, số tiền hoàn (hợp đồng không có trường tiền ở view này).
- Chỉ mục: `ConfirmationTask.state` có sẵn; `DeliveryNote.status` và `Refund.status` **chưa có** (`apps/delivery/models.py:31`,
  `apps/sales/models/refunds.py:50-52`) → thêm (D7). Ước 4 truy vấn × ~5 ms = ~20–30 ms.

### 3.5 `ordering_pause`

Nguồn: `apps.sales.shop_ordering.services.current_status()` (`apps/sales/shop_ordering/services.py:37-43`, đọc thẳng DB
pk=1, `select_related("paused_by__staff_profile")`). Không có dòng → đang nhận đơn.

```json
{ "...khung chung...": "", "items": [],
  "paused": true, "since": "2026-12-28T07:30:00Z", "reason": "PAYMENT_ISSUE", "by_staff_alias": "manager" }
```

| Trường | Lấy từ | Ghi chú |
|---|---|---|
| `paused` | `is_paused` | |
| `since` | `iso_utc(paused_at)`; không tạm ngưng → `null` | |
| `reason` | `reason_code` (một trong 5 mã cố định, `apps/sales/models/shop_ordering.py:9-14`); không tạm ngưng → `null` | Lý do là danh sách cố định, không có chữ tự do (`shop_ordering/services.py:7`) |
| `by_staff_alias` | **Mã vai cao nhất** của người bấm: `owner` nếu thuộc Group `owner`, không thì `manager`, không thì `staff` | Không trả `display_name`, `username`, `id` (là dữ liệu cá nhân của nhân viên). Chỉ Chủ và Quản lý có quyền `pause_shop_ordering` nên thực tế chỉ ra `owner`/`manager`. Đủ cho nhà máy biết "Lộc bấm hay quản lý bấm" (Q2) |

Truy vấn: 1 câu theo PK + 1 câu lấy Group của người bấm. Ước ~5 ms.

### 3.6 `release` (S10)

```json
{ "...khung chung...": "", "items": [],
  "backend_version": "api:v36", "frontend_version_expected": "a1b2c3d", "deploying": null, "started_at": null }
```

| Trường | Lấy từ | Ghi chú |
|---|---|---|
| `backend_version` | `APP_VERSION` (settings, biến môi trường). Người deploy đặt cùng lệnh `gcloud run deploy … --update-env-vars APP_VERSION=api:v36,…` | Ảnh không có `.git` (`Dockerfile` chỉ `COPY . .` thư mục backend) nên không tự lấy được mã commit. Rỗng → `null` |
| `frontend_version_expected` | `SHOP_EXPECTED_VERSION` (biến môi trường), rỗng thì bằng `APP_VERSION` | Người deploy Shop đặt cùng giá trị khi build Shop (lô 2). Đổi Shop mà không đổi backend thì cập nhật biến này (runbook) |
| `deploying`, `started_at` | **`null` ở lát này** | Cá Về không có chỗ biết "đang lên bản": người lên bản báo nhà máy trực tiếp (S10-AC1, phía nhà máy). Muốn Cá Về tự báo thì cần công tắc mới, ghi ở §11 |
| `complete` | `false` nếu `backend_version` rỗng | `deploying`/`started_at` null không làm `complete:false` (đã ghi rõ là chưa có nguồn, §11) |

Không đụng DB. Ước < 2 ms.

**File phiên bản Shop (S10-AC3):** `https://<shop>/version.json` → `{"version": "<SHOP_RELEASE_VERSION>"}`.
- Script mới `frontend/scripts/write-version.mjs`: đọc biến `SHOP_RELEASE_VERSION` (bắt buộc khi build deploy, thiếu thì
  exit 1), ghi `out/version.json`. Chạy ngay sau `npm run build` trong lệnh deploy (`doc/ops/moi-truong.md` mục Deploy,
  cạnh `check-no-mock.mjs`). Không đổi `package.json` `build` (dev và e2e không cần biến).
- `frontend/firebase.json` và `frontend/firebase.staging.json`: thêm khối header `"/version.json"` → `Cache-Control:
  no-cache, max-age=0` (như `/sw.js`, `firebase.json:47-54`).
- Lớp chạy nền Shop chỉ chặn yêu cầu điều hướng (`frontend/public/sw.js:31`), nên không bao giờ giữ `version.json` cũ.
- Nhà máy so `version.json` (http_probe) với `frontend_version_expected`: lệch → "chưa đạt: khách chưa dùng bản mới".

### 3.7 View chưa có: `reported_paid`, `checkout_errors`, `bank_feed`

- Trả **501** với thân chuẩn: `complete:false`, `items: []`. Không trả 404 (dễ nhầm với sai `base_url`) và không trả 200
  rỗng (nhầm "không có gì", S4-AC5).
- Quy ước cho nhà máy: **chỉ** tin `items` khi HTTP 200 **và** `complete:true`. Mọi trường hợp khác là "không xem được".
- Làm ở S6 (`reported_paid`), S7 (`checkout_errors`), tuỳ Q6 (`bank_feed`): khi đó chỉ đổi bảng tên view → hàm dựng.

### 3.8 Bảng tóm tắt hiệu năng (S4-AC6)

| View | Truy vấn DB | Chỉ mục | Ước tính | Trần |
|---|---|---|---|---|
| `health` | 3 + 2 đọc cache | mới `(status, booked_expires_at)`; có sẵn `ConfirmationTask.state` | ~30 ms (xấu nhất ~550 ms do adapter) | timeout adapter 0,5 s, cache 60 s |
| `payment_mismatches` | 1 | có sẵn `resolution_status` | ~10 ms | 800 ms, 200 dòng |
| `holding_orders` | 1 (+ EXISTS) | mới `(status, booked_expires_at)` | ~15 ms | 800 ms, 200 dòng |
| `call_tasks` | 4 | có sẵn `state`; mới `DeliveryNote.status`, `Refund.status` | ~25 ms | 800 ms, 200 dòng |
| `ordering_pause` | 2 | PK | ~5 ms | 800 ms |
| `release` | 0 | — | < 2 ms | — |

Tải lên DB: nhà máy gọi ≤ 6 lời/phút → ≤ ~15 truy vấn đọc ngắn + 6 lần ghi bộ đếm throttle mỗi phút. Khách đặt hàng không
tranh khoá với các câu này (chỉ đọc, không `select_for_update`). Gunicorn 3 worker (`Dockerfile`), một lời gọi cổng chiếm
một worker < 50 ms.

## 4. Lọc dữ liệu cấm (S4-AC2)

- **Danh sách cho phép từng view = đúng bảng trường ở §3**. Mỗi view dựng dict bằng tay từ `.values()`/`.only()` các cột
  cần, không serializer model, không `fields="__all__"`, không chép nguyên object.
- **Không dùng lại `scrub_data` lúc chạy** (D4): nó là danh sách cấm theo khoá và theo quyền user (`scrub.py:23-44`), cổng
  không có user, và tập `SCRUB_FREE_TEXT_KEYS` chứa `reason` (`rules.py:131-132`) sẽ xoá trường hợp lệ của `ordering_pause`.
  `backend/apps/ai/README.md:15` còn nhắc module `context/` "allowlist default-deny" nhưng thư mục này **không tồn tại** trong
  code hiện tại; lớp lọc thật là `apps/ai/execution/scrub.py`. Câu trong hợp đồng "dựng trên lớp đọc đã che dữ liệu ở
  `backend/apps/ai/`": đội Cá Về xác nhận **không dựng trên đó**, thay bằng danh sách cho phép riêng, an toàn hơn (§11).
- **Lưới quét trong test** (dùng lại tập khoá cấm có sẵn): duyệt đệ quy thân trả về của mọi view, khẳng định không khoá nào
  thuộc `SCRUB_PII_KEYS` (`rules.py:89-127`) ∪ `COST_KEYS` (`apps/common/cost_keys.py:12-25`) ∪
  `{"bank_txn_id","bank_txn_ref","account_number","bank_account","username","display_name","user_id","id"}`.
  Đồng thời tập khoá của mỗi view phải **bằng đúng** danh sách cho phép (thêm khoá là đỏ).
- **Quét giá trị**: dữ liệu test dùng chuỗi giả dễ nhận (tên khách "Khách Giả Quét", SĐT `0900000999`, địa chỉ "Số 9 Đường
  Giả Quét", email `quet@example.invalid`, tên hiển thị nhân viên "NV Giả Quét", `raw_payload` có tên người chuyển giả,
  `landed_unit_cost` một số lẻ dễ nhận). Khẳng định không chuỗi nào xuất hiện trong `response.content`.
- `order_code` là `SalesOrder.code` (unique, `orders.py:21`), không bao giờ là `pk`.
- `by_staff_alias`: mã vai (§3.5), không phải tên.
- Thêm `"/api/osin/"` vào `FORBIDDEN_PREFIXES` của AI (`apps/ai/policy/rules.py:8-22`) để lớp lệnh AI không bao giờ gọi vào
  cổng (phòng thủ nhiều lớp; cổng vốn không `AiDeclarable`).

## 5. `health.checks` — nguồn thật

Đã ghi ở §3.1. Tóm lại: `db` đo trực tiếp; hai mốc job ghi vào cache khi job chạy (lệnh tự khám không có mốc để đọc,
`check_ttl_job_health.py:7`); `payment_adapter_ok` gọi `/healthz` của adapter (`adapter/app/main.py:63-65`) qua biến
`OSIN_PORTAL_ADAPTER_HEALTHZ_URL`; `last_backup_at` là `null` ở lát này vì đọc được phải thêm quyền GCS và lời gọi mạng.

## 6. `env`

- Biến mới `OSIN_PORTAL_ENV` (bắt buộc `staging` hoặc `production`), đặt tường minh khi cấp mã (§2.2).
- Không suy từ `SEPAY_ENV` vì `SEPAY_ENV` mặc định `SANDBOX` khi vắng (`config/settings.py:291`): production quên đặt sẽ bị
  dán nhãn staging, nhà máy bỏ qua tiền thật. Thay vào đó `health.ok = false` khi hai biến lệch nhau (§3.1), để lỗi cấu hình
  lộ ra ngay.
- Thiếu hoặc sai giá trị → cổng tắt (401) (§2.1).

## 7. Bảng rủi ro

| Rủi ro | Cơ chế chặn | Test bắt |
|---|---|---|
| Rò giá vốn, lãi lỗ (bất biến 1) | Danh sách cho phép; không đọc bảng `*LineBatch`, `Batch`, báo cáo; `amount` là giá bán đơn | Quét khoá `COST_KEYS` + quét giá trị `landed_unit_cost` giả |
| Rò dữ liệu khách (bất biến 9, Critical) | Không đọc cột `phone`, `delivery_address*`, `recipient_*`, `raw_payload`, chữ tự do; `.only()` cột cần | Quét khoá `SCRUB_PII_KEYS` + quét chuỗi giả tên/SĐT/địa chỉ/email/tên người chuyển |
| Rò thông tin nhân viên | `by_staff_alias` là mã vai; `assigned_role` là mã Group; không `claimed_by`, `assigned_to` | Quét chuỗi "NV Giả Quét", username |
| Vượt quyền: tài khoản nhân viên vào cổng | `authentication_classes = []`; chỉ băm mã cổng | Token từng Group (`owner`, `manager`, `warehouse_staff`, `delivery_staff`, `customer_service`) gửi `Token …` và `Bearer …` → 401 |
| Mã cổng vào API khác | DRF Token chỉ nhận từ khoá `Token` | Mã cổng gọi `/api/sales/orders/`, `/api/sales/payments/`, `/api/dashboard/attention/`, `/api/staff/` → 401 |
| Lộ "view có tồn tại" khi sai mã | Một route bắt mọi tên; kiểm mã trước tên và phương thức | Sai mã với view có, view lạ, view chưa làm, POST/DELETE → cùng 401, cùng thân |
| Ghi dữ liệu qua cổng (S4-AC4) | Chỉ có `get`; transaction `READ ONLY` (Postgres) | Mã đúng + POST/PUT/PATCH/DELETE → 405; đếm số dòng `SalesOrder`, `PaymentTransaction`, `AuditLog` trước/sau bằng nhau |
| Tải lên DB làm khách chậm (S4-AC6) | Chỉ mục mới; `statement_timeout` 800 ms; trần 200 dòng; throttle 60/phút/IP; cache adapter 60 s | `assertNumQueries` từng view (chặn N+1); ca hiệu năng trên staging đo p95 < 1 s |
| Lộ mã | Chỉ lưu băm; không log header; không có trong repo; xoay 2 băm; thu hồi bằng gỡ biến | Test log không chứa mã khi 401 (`assertLogs`) |
| Dò mã | Throttle trước kiểm mã; mã 256 bit; so hằng thời gian | Ca 61 lời sai trong 1 phút → 429 (bật throttle trong test bằng `override_settings`) |
| Nhầm "không có gì" khi lỗi (S4-AC5) | 503/501 + `complete:false`; trần dòng → `complete:false` | Giả lỗi DB (patch hàm dựng ném `OperationalError`) → 503 `complete:false`; 201 dòng → `complete:false` |
| Nhầm tiền staging thành thật | `env` từ biến tường minh; `health.ok` false khi lệch `SEPAY_ENV` | Ca `OSIN_PORTAL_ENV=production`, `SEPAY_ENV=SANDBOX` → `ok:false` |
| CORS | Không thêm origin; cổng không cần CORS | Ca có header `Origin` lạ → không có `Access-Control-Allow-Origin` |
| Ghi mốc job làm hỏng job | `mark_job_run` nuốt lỗi cache, chỉ log | Patch `cache.set` ném lỗi → `cancel_unpaid_expired` vẫn trả đúng số đơn |
| Migration chỉ mục khoá bảng lúc deploy | Bảng nhỏ (nghìn dòng), `CREATE INDEX` vài trăm ms; chạy job migrate trước khi chuyển traffic như thường | `makemigrations --check` sạch; QA migrate staging |

## 8. Kiểm thử (tóm tắt cho lô)

- `apps/osin_portal/tests/test_auth.py`: thiếu header, sai tiền tố, sai mã, mã đúng; biến rỗng (cổng tắt); hai băm (xoay);
  token ERP từng Group (5 Group) gửi `Token` và `Bearer` → 401; mã cổng gọi 4 API khác → 401; sai mã với mọi tên view và mọi
  phương thức → thân 401 giống hệt; mã đúng + POST/PUT/PATCH/DELETE → 405; view lạ → 404; 3 view chưa làm → 501
  `complete:false`; throttle 429; log không chứa mã.
- `test_views.py`: mỗi view một ca đường thuận + ca ngoài đường thuận:
  - `payment_mismatches`: đủ 5 `kind` (gồm `duplicate` đè `short`), giao dịch không có đơn (`order_code`/`expected_amount`
    null), đơn giữ chờ Lộc (`hold_expires_at` null), giao dịch đã `RESOLVED` không xuất hiện.
  - `holding_orders`: BOOKED còn hạn, BOOKED quá hạn có tiền (null), BOOKED quá hạn không tiền (giữ mốc), AUTO_CANCELLED
    trong 60 phút (`stock_released:true`), AUTO_CANCELLED cũ hơn 60 phút (không có).
  - `call_tasks`: đủ 4 `kind` với 6 nguồn ở §3.4; task `DONE` không có; Refund có `payment_transaction` không đơn → `order_code` null.
  - `ordering_pause`: không có dòng pk=1; đang mở; đang tạm ngưng bởi `owner`, bởi `manager`.
  - `health`: DB ổn; patch `connection.cursor` lỗi → `db:false`, `ok:false`; đơn treo → `ok:false`; env lệch → `ok:false`;
    mốc job có/không; adapter URL rỗng → null, adapter lỗi → false (patch `urlopen`), cache 60 s (gọi 2 lần chỉ 1 lần mạng).
  - `release`: có/không `APP_VERSION`, `SHOP_EXPECTED_VERSION` rỗng → bằng `APP_VERSION`.
  - Trần 200 dòng → `complete:false`; lỗi DB → 503 `complete:false`.
  - `assertNumQueries` cố định cho từng view (không phụ thuộc số dòng).
- `test_forbidden_data.py`: lưới quét khoá và giá trị (§4) trên mọi view với dữ liệu giả đầy đủ.
- Test lệnh: `issue_osin_portal_key` in mã + băm khớp nhau, không ghi file; `check_ttl_job_health` và
  `check_confirmation_job_health` giữ nguyên exit code và thông điệp sau khi tách hàm (test cũ phải xanh nguyên).
- QA (`04-qa-report.md`): gọi thật trên staging bằng `curl` với mã staging, đo thời gian từng view 60 lần (p95 < 1 s),
  đặt một đơn trên Shop staging trong lúc gọi liên tục để kiểm S4-AC6.

## 9. Model và migration

- **Không model mới.** Hai migration chỉ thêm chỉ mục (không đổi nghĩa trường, không xoá):
  - `backend/apps/sales/migrations/0028_osin_portal_indexes.py`: `AddIndex` `SalesOrder(status, booked_expires_at)` và
    `Refund(status)` (khai `Meta.indexes` ở `orders.py` và `refunds.py`).
  - `backend/apps/delivery/migrations/0012_deliverynote_status_index.py`: `AddIndex` `DeliveryNote(status)`.
  Số thứ tự theo file mới nhất hiện tại (`sales/0027_grant_pause_shop_ordering.py`, `delivery/0011_…`); nếu `main` có
  migration mới hơn lúc làm thì dev đánh số kế tiếp, không sửa migration cũ.
- Biến môi trường mới (settings, đọc một chỗ): `OSIN_PORTAL_KEY_SHA256`, `OSIN_PORTAL_ENV`, `OSIN_PORTAL_MAX_ITEMS` (200),
  `OSIN_PORTAL_RECENT_RELEASE_MINUTES` (60), `OSIN_PORTAL_ADAPTER_HEALTHZ_URL` (rỗng), `OSIN_PORTAL_STATEMENT_TIMEOUT_MS`
  (800), `THROTTLE_OSIN_PORTAL_IP` (`60/min`), `APP_VERSION` (rỗng), `SHOP_EXPECTED_VERSION` (rỗng). Biến Shop build:
  `SHOP_RELEASE_VERSION`.

## 10. Câu hỏi mở cho Duy

| Mã | Câu hỏi | Mặc định nếu Duy không nói gì |
|---|---|---|
| 🟡 Q1 | Cấp và thu hồi mã chỉ xem bằng **lệnh + biến môi trường** (Duy chạy `gcloud`), hay cần **màn ERP** cho Chủ tự cấp/thu hồi? | Lệnh + biến môi trường. Màn ERP để sau, khi có nhu cầu Lộc tự khoá |
| 🟡 Q2 | `by_staff_alias` trả mã vai (`owner`/`manager`) có đủ, hay đội trực cần phân biệt từng người (khi đó dùng bí danh cố định kiểu `staff-3f9a`)? | Mã vai |
| 🟡 Q3 | Mở `release` (S10) ngay lát này, kèm lô nhỏ Shop `version.json`? | Có, làm cả lô 1 (BE) và lô 2 (Shop) |
| 🟡 Q4 | Thêm 3 chỉ mục DB (migration chỉ thêm) cho đúng câu "đọc từ bảng có chỉ mục" của hợp đồng? Bảng còn nhỏ nên không thêm cũng chạy < 1 s | Có thêm |
| 🟡 Q5 | Nối `payment_adapter_ok` bằng cách Django gọi `/healthz` của adapter (thêm biến URL), hay để nhà máy tự probe adapter và trả `null`? | Django gọi, cache 60 s |
| 🟡 Q6 | `last_backup_at` để `null` tới S13 (sau mở bán)? | Có |

Không có câu 🔴: thiết kế không đổi rule nghiệp vụ và không lật quyết định nào.

## 11. Đề xuất đổi hợp đồng (gửi nhà máy, **không** tự đổi)

| # | Đề xuất | Lý do |
|---|---|---|
| H1 | Ghi rõ vào hợp đồng: view `health`, `ordering_pause`, `release` trả các trường ở **cấp trên cùng** cạnh khung chung, `items: []` | Hợp đồng chỉ mẫu thân cho view dạng danh sách |
| H2 | Ghi rõ quy ước: chỉ tin `items` khi HTTP 200 và `complete:true`; 501 = Cá Về chưa có view này; 503 = tạm không đọc được | Hợp đồng chưa nói mã cho view chưa làm (S4-AC5) |
| H3 | Cho phép trường `null` nghĩa là "Cá Về chưa có nguồn" (`last_backup_at`, `deploying`, `started_at`) mà không hạ `complete` | Nếu không, `health` và `release` luôn `complete:false` và mất ý nghĩa |
| H4 | `base_url` có hậu tố `/api` (`…run.app/api`) | Routing Cá Về đặt mọi API dưới `/api/` |
| H5 | Bỏ câu "dựng trên lớp đọc đã che dữ liệu ở `backend/apps/ai/`" | Lớp đó là danh sách cấm theo user, không hợp với cổng; Cá Về dùng danh sách cho phép riêng (§4) |
| H6 | (tuỳ chọn, sau) Thêm `held_for_payment: bool` vào `holding_orders` và `payment_mismatches` | Hiện nhà máy phải suy "giữ chờ Lộc" từ `hold_expires_at: null`; một cờ rõ ràng dễ đọc hơn. Lát này **không** thêm |
| H7 | `payment_mismatches.received_amount` với `kind:"over"` là **phần thừa**, không phải tổng khách chuyển | Đúng cách Cá Về tách giao dịch thừa (BR-TT-10) |

## 12. Review code (để trống tới khi lô xong)
