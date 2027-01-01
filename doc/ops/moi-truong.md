# Hai môi trường: staging và production
> Tách ngày 2026-09-27 theo quyết định của Duy. Code xong thì deploy **staging**, QA hoặc Duy test trên đó, **Duy duyệt** rồi mới deploy **production**.

> ⏸ **Chế độ tiết kiệm (2026-09-27, Duy yêu cầu): PRODUCTION ĐANG TẮT, chỉ chạy STAGING.**
> Đang chạy: `cangca-api-staging`, `cangca-adapter-staging` (max 1 instance). Đang tắt: `cangca-api`, `cangca-adapter` (ingress `internal` → gọi từ ngoài trả 404; Shop/ERP production vẫn mở trang nhưng không gọi được API).
> Scheduler `cangca-ttl-trigger` + `cangca-batch-status-trigger` (production) **tạm dừng**.
> Bật lại: `gcloud run services update <svc> --region asia-southeast1 --project keolai-63ec1 --ingress all` và `gcloud scheduler jobs resume <job> --location asia-southeast1 --project keolai-63ec1`. Phải bật adapter + TTL trước khi mở thanh toán.

```mermaid
flowchart TD
  A["Lô đã QA đạt, đã push"] --> B{"Duy bảo deploy?"}
  B -- "chưa" --> W["Chờ"]
  B -- "có" --> C["Đóng gói bản mới một lần"]
  C --> D{"Có đổi cấu trúc dữ liệu?"}
  D -- "có" --> E["Cập nhật dữ liệu trên staging trước"]
  D -- "không" --> F["Đưa bản mới lên staging"]
  E --> F
  F --> G["Build Shop, ERP trỏ staging"]
  G --> H["QA hoặc Duy thử trên staging"]
  H --> I{"Duy duyệt lên thật?"}
  I -- "chưa" --> J["Sửa rồi làm lại"]
  I -- "duyệt" --> K["Cập nhật dữ liệu production"]
  K --> L["Đưa cùng bản đó lên production"]
  L --> M["Build Shop, ERP trỏ production"]
```

| | **Staging (thử)** | **Production (thật)** |
|---|---|---|
| Shop | https://cangca-loc-staging.web.app | https://cangca-loc.web.app |
| ERP | https://cangca-erp-staging.web.app | https://cangca-erp.web.app |
| Backend (Cloud Run) | `cangca-api-staging` → https://cangca-api-staging-675411800433.asia-southeast1.run.app | `cangca-api` → https://cangca-api-675411800433.asia-southeast1.run.app |
| Adapter IPN | `cangca-adapter-staging` → https://cangca-adapter-staging-675411800433.asia-southeast1.run.app/ipn/sepay | `cangca-adapter` → https://cangca-adapter-675411800433.asia-southeast1.run.app/ipn/sepay |
| Database | Supabase `fissh1`, database **`cangca_staging`** (secret `cangca-staging-database-url`) | Supabase `fissh1`, database **`postgres`** (secret `cangca-supabase-database-url`) |
| SePay | **Sandbox** (`cangca-sepay-sandbox-*`), `SEPAY_ENV=SANDBOX` | **Live** (`cangca-sepay-live-*`), `SEPAY_ENV=PRODUCTION`. ⛔ **Cổng đang TẮT trên dashboard SePay** (Duy tắt ngày 2026-09-27) cho tới khi đủ `go-live-phap-ly.md` và đã thông báo Sở Công Thương. Shop vẫn cho đặt đơn nhưng không thanh toán được. Công tắc trong code đang hoãn: `doc/archive/features/2026-09-27-tam-tat-thanh-toan/` (đã lưu trữ). |
| Khoá Django / token nội bộ | `cangca-staging-django-secret-key`, `cangca-staging-internal-token` | env riêng của `cangca-api` |
| Dữ liệu | Dữ liệu thử và dữ liệu mẫu, được phép tạo đơn thử | Chỉ dữ liệu thật (đã làm sạch 2026-09-27) |
| Job nền | chưa có (khi cần thì thêm `cangca-ttl-staging`) | `cangca-ttl` (*/15), `cangca-batch-status` (00:05), `cangca-migrate` |
| Bucket ảnh (A1, `doc/features/2026-09-26-anh-mat-hang`) | `cangca-item-images-keolai-staging` (đọc công khai qua `https://storage.googleapis.com/cangca-item-images-keolai-staging/…`) — **đã tạo 2026-09-27** | `cangca-item-images-keolai` (đọc công khai qua `https://storage.googleapis.com/cangca-item-images-keolai/…`) — **đã tạo 2026-09-27** |
| Tài khoản thử (QA/team, tạo 2026-09-27) | `demo_chu` (nhóm `owner`) · `demo_nv_kho` · `demo_nv_giao` — cùng mật khẩu, **không ghi mật khẩu vào repo công khai**; hỏi Duy/điều phối khi cần | — |

## Danh sách link
| Dùng cho | Staging (thử) | Production (thật) |
|---|---|---|
| Shop (khách đặt hàng) | https://cangca-loc-staging.web.app/shop/ | https://cangca-loc.web.app/shop/ |
| ERP console (Chủ, nhân viên) | https://cangca-erp-staging.web.app | https://cangca-erp.web.app |
| API backend | https://cangca-api-staging-675411800433.asia-southeast1.run.app | https://cangca-api-675411800433.asia-southeast1.run.app |
| Django Admin | https://cangca-api-staging-675411800433.asia-southeast1.run.app/admin/ | https://cangca-api-675411800433.asia-southeast1.run.app/admin/ |
| IPN SePay (khai trên SePay) | https://cangca-adapter-staging-675411800433.asia-southeast1.run.app/ipn/sepay | https://cangca-adapter-675411800433.asia-southeast1.run.app/ipn/sepay |

Trang quản trị bên ngoài:
- SePay: https://my.sepay.vn
- Supabase: https://supabase.com/dashboard/project/nxfesdkckiqlplvxpyny
- Cloud Run: https://console.cloud.google.com/run?project=keolai-63ec1
- Firebase Hosting: https://console.firebase.google.com/project/keolai-63ec1/hosting
- Chi phí GCP: https://console.cloud.google.com/billing?project=keolai-63ec1
- Mã nguồn: https://github.com/DuyduyFedev46/fish

## Cấu hình trên SePay (Cổng thanh toán → Cấu hình → IPN)
- **Sandbox:** IPN URL trỏ adapter **staging**, Auth Type = **Secret Key** (khoá sandbox).
  URL đúng: `https://cangca-adapter-staging-675411800433.asia-southeast1.run.app/ipn/sepay`, khoá = secret `cangca-sepay-sandbox-secret-key`. **Sự cố 11/10:** sandbox trỏ nhầm `cangca-adapter-…` (production, đang tắt ingress → 404) nên đơn staging đứng ở "Đang chờ xác nhận"; adapter staging không nhận yêu cầu nào. Kiểm nhanh: log `cangca-adapter-staging` phải có `POST /ipn/sepay` sau khi trả tiền.
- **Live:** IPN URL trỏ adapter **production**, Auth Type = **Secret Key** (khoá live).

## Biến môi trường Khung go-live pháp lý (GL-01..GL-05)
Khai báo trên Cloud Run (`cangca-api-staging` và `cangca-api`):
- `SELLER_NAME`: Tên hộ kinh doanh hoặc doanh nghiệp.
- `SELLER_BUSINESS_TYPE`: Loại hình kinh doanh (ví dụ: Hộ kinh doanh, Công ty TNHH...).
- `SELLER_REG_NO`: Số giấy chứng nhận đăng ký kinh doanh.
- `SELLER_TAX_CODE`: Mã số thuế.
- `SELLER_ADDRESS`: Địa chỉ trụ sở / địa chỉ kinh doanh.
- `SELLER_PHONE`: Số điện thoại liên hệ chính thức.
- `SELLER_EMAIL`: Email liên hệ chính thức.
- `PRIVACY_CONSENT_REQUIRED`: Cờ yêu cầu đồng ý chính sách bảo mật khi đặt đơn (`1` hoặc `0`). Mặc định trên production/staging là bật (`1`), môi trường test/dev là tắt (`0`).
  > ⚠️ **LƯU Ý QUAN TRỌNG (G1)**: Trước khi bật API production và cờ `PRIVACY_CONSENT_REQUIRED=1`, **phải đăng trang chính sách bảo mật** (`page_role="privacy"`) trên CMS trước. Nếu chưa có trang Đã đăng, Shop sẽ từ chối tạo đơn với lỗi 503 `BR-BH-17` để đảm bảo tuân thủ pháp lý.
- `SHOP_CONFIRM_CALL_NOTICE`: Bật thông báo gọi xác nhận đơn (`1` hoặc `0`).
- `SHOP_CONFIRM_CALL_HOURS`: Khung giờ gọi xác nhận (ví dụ: `8:00 - 18:00`).

*Tuyệt đối không lưu giá trị thật của người bán vào mã nguồn git. Đặt biến trực tiếp qua Google Cloud Run Secrets / Environment Variables.*

## Biến môi trường và job nền của AI (P8 Lô 7, SR-24 F13)
> Tên biến `AI_PRODUCTION_READY` dễ gây nhầm: giá trị `1` nghĩa là "môi trường này được phép mở vùng đỏ, mức B và DW-26", **chỉ đặt ở staging**. Production giữ `0`.

| Biến (Cloud Run) | Staging (`cangca-api-staging`) | Production (`cangca-api`) | Tác dụng |
|---|---|---|---|
| `AI_ENABLED` | `1` khi thử AI | theo quyết định của Duy | Công tắc gốc của AI Native. `0` thì mọi lệnh AI trả 410 (trừ rút lại/hoàn tác việc đã có) |
| `AI_PRODUCTION_READY` | **`1`** | **`0`** | `0` khoá vùng đỏ, khoá mức B, khoá DW-26 (`auto_confirm_exact_payments` trả `PRODUCTION_NOT_READY`) |
| `AI_WRITE_LEVELS_ALLOWED` | **`B`** | **`C`** | Trần mức ghi của AI: `C` = AI chỉ đề xuất, người bấm xác nhận; `B` = AI ghi rồi cho hoàn tác hoặc trì hoãn |
| `AI_UNDO_WINDOW_MINUTES` | mặc định `10` | mặc định `10` | Cửa sổ hoàn tác việc mức B đã ghi |

Ba bước cùng mở mới có hiệu lực: biến môi trường (bảng trên), công tắc theo nhóm/lệnh trong màn Cài đặt AI của Chủ, và công tắc vùng đỏ trong chính sách AI
(`system.auto_confirm_exact_match` cho DW-26). Đặt nhầm `AI_PRODUCTION_READY=1` trên production là lỗi cấu hình nghiêm trọng: kiểm lại sau mỗi lần `gcloud run services update`.

### Lịch chạy các job (management command)
Cơ chế giống `cancel_expired_orders`/`update_batch_status`: Cloud Run Job + Cloud Scheduler (production không có Celery/Redis). **Từ 12/12/2026 (Duy duyệt F1) có một endpoint nội bộ duy nhất** `POST /api/internal/jobs/periodic-tick/` (header `X-Internal-Token` = `INTERNAL_SERVICE_TOKEN`, chỉ huỷ đơn quá TTL, trả `{ok, cancelled}`) để Cloud Scheduler gọi thẳng vào API: vừa dọn đơn, vừa giữ API ấm và Supabase không bị pause. Các job khác vẫn là Cloud Run Job.
Bảng dưới là **khuyến nghị**; tạo job và lịch thật là việc deploy do Duy duyệt, chưa tạo trong lô này.

| Job | Lệnh | Tần suất khuyến nghị | Staging | Production |
|---|---|---|---|---|
| Chạy việc AI mức B tới hạn (trì hoãn 30 phút, hạ mức, đưa việc quá hạn lên Chủ) | `python manage.py run_due_ai_actions` | mỗi 5 phút (`*/5 * * * *`) | Có, khi `AI_ENABLED=1` | Chỉ khi Duy mở mức B. Tắt AI vẫn chạy được để hạ mức việc đang chờ |
| Tự khớp giao dịch chuyển khoản khớp tuyệt đối (DW-26) | `python manage.py auto_confirm_exact_payments` | mỗi 5 phút | Có, khi `AI_PRODUCTION_READY=1` và Chủ mở công tắc `system.auto_confirm_exact_match` | **Không tạo job** (job chạy cũng chỉ trả `PRODUCTION_NOT_READY`) |
| Thời hạn xác nhận đơn (nhắc, chuyển Quản lý, tự huỷ nếu bật) | `python manage.py process_confirmation_deadlines` | mỗi 5 phút (`*/5 * * * *`) | Có | Có, sau khi `legal-vn` duyệt câu thông báo huỷ (xem `doc/ops/go-live-phap-ly.md`) |
| Giám sát job xác nhận đơn | `python manage.py check_confirmation_job_health` | mỗi 15 phút, exit code 1 thì cảnh báo | Có | Có |

**Đổi tên (P8b Lô 3, gỡ ở Lô 5):** hai lệnh tên cũ `process_cskh_deadlines` và `check_cskh_job_health` **đã bị xoá** ở P8b Lô 5. Job Cloud Run nào còn
chạy tên cũ sẽ báo `Unknown command` và không chạy việc gì. Kiểm tra args của job staging và production trước khi deploy Lô 5, đổi sang
`process_confirmation_deadlines` / `check_confirmation_job_health` (cùng tham số `--grace-minutes`, cùng exit code). Logger đổi `cangca.delivery.cskh` thành
`cangca.delivery.confirmation`: nếu có bộ lọc log hay cảnh báo theo tên logger cũ thì cập nhật cùng lúc.

### Biến môi trường xác nhận đơn (P8b Lô 3, gỡ tên cũ ở Lô 5)
Từ P8b Lô 5 backend **chỉ đọc tên mới**. Các biến `CSKH_*` và `THROTTLE_CSKH_SEARCH` **không còn được đọc**: nếu Cloud Run còn đặt tên cũ, giá trị bị bỏ qua
và hệ thống chạy bằng mặc định (không báo lỗi). Duy cần đổi tên (không đổi giá trị) trước khi deploy Lô 5 nếu có đặt. Hiện staging chưa đặt biến `CSKH_*` nào;
production kiểm tra lại bằng `gcloud run services describe` trước khi lên.

| Tên (duy nhất được đọc) | Tên cũ (không còn đọc) | Mặc định | Ý nghĩa |
|---|---|---|---|
| `CONFIRMATION_MAX_UNREACHABLE_ATTEMPTS` | `CSKH_MAX_UNREACHABLE_ATTEMPTS` | 3 | Số lần gọi không được trước khi chuyển Quản lý |
| `CONFIRMATION_UNREACHABLE_WINDOW_MINUTES` | `CSKH_UNREACHABLE_WINDOW_MINUTES` | 30 | Cửa sổ (phút) để chuyển Quản lý |
| `CONFIRMATION_MIN_RETRY_MINUTES` | `CSKH_MIN_RETRY_MINUTES` | 10 | Giãn cách tối thiểu giữa hai lần gọi |
| `CONFIRMATION_MANAGER_DECISION_MINUTES` | `CSKH_MANAGER_DECISION_MINUTES` | 30 | Hạn Quản lý quyết định trước khi tự huỷ |
| `CONFIRMATION_PII_RECENT_DAYS` | `CSKH_PII_RECENT_DAYS` | 7 | Số ngày dữ liệu khách còn thấy được với vai CSKH |
| `CONFIRMATION_CLAIM_MINUTES` | `CSKH_CLAIM_MINUTES` | 5 | Thời gian giữ phiếu khi nhận gọi |
| `CONFIRMATION_EXTEND_MAX_HOURS` | `CSKH_EXTEND_MAX_HOURS` | 24 | Giới hạn gia hạn |
| `CONFIRMATION_WORKING_HOURS` | `CSKH_WORKING_HOURS` | `07:00-21:00` | Khung giờ gọi (cũng hiện trên Shop) |
| `CONFIRMATION_QUEUE_ALERT_MINUTES` | `CSKH_QUEUE_ALERT_MINUTES` | 60 | Ngưỡng cảnh báo phiếu chờ gọi lâu |
| `CONFIRMATION_AUTO_CANCEL_ENABLED` | `CSKH_AUTO_CANCEL_ENABLED` | 0 | Cờ tự huỷ (chỉ bật sau khi `legal-vn` duyệt) |
| `CONFIRMATION_NOTICE_ENABLED` | `CSKH_NOTICE_ENABLED` | 1 | Hiện thông báo quy trình gọi trên Shop |
| `THROTTLE_CUSTOMER_SEARCH` | `THROTTLE_CSKH_SEARCH` | `30/min` | Giới hạn tốc độ tìm kiếm khách (route `confirmation/search/`; route `cskh/search/` đã gỡ) |

### Biến môi trường tìm địa chỉ VietMap (SHOP-3-04, 25/11)
- `VIETMAP_API_KEY` (backend, **secret**, rỗng = tắt): key `default` của tài khoản VietMap, chỉ bật Autocomplete + Place trong
  console VietMap. Rỗng thì `site-info.address_search_enabled=false`, Shop ẩn nút "Tìm địa chỉ", hai endpoint trả 503.
  Không có biến FE (key không bao giờ vào bản build Shop). Bật/tắt chỉ cần đặt hoặc gỡ secret, không build lại Shop.
- `VIETMAP_TIMEOUT_SECONDS` (mặc định 4), `THROTTLE_SHOP_ADDRESS_SEARCH` (mặc định `60/min`, theo IP, chung hai endpoint).
- Bật trên staging (sau khi Duy có key):
  ```bash
  read -s K && printf %s "$K" | gcloud secrets create cangca-staging-vietmap-key --project keolai-63ec1 --data-file=-
  gcloud run services update cangca-api-staging --region asia-southeast1 --project keolai-63ec1 \
    --update-secrets VIETMAP_API_KEY=cangca-staging-vietmap-key:latest
  ```
  Service account của `cangca-api-staging` cần quyền `secretAccessor` trên secret mới.

### Biến môi trường phạm vi dữ liệu khách (SR-PII-02)
| Tên | Mặc định | Ý nghĩa |
|---|---|---|
| `DELIVERY_PII_RECENT_DAYS` | 7 | NV giao còn thấy tên, SĐT, địa chỉ, ghi chú của khách ở phiếu giao đã kết thúc (hoàn tất, huỷ) trong N ngày lịch giờ VN, kể từ ngày kết thúc. Quá hạn thì API trả `null` cho các trường đó. Không cần đặt nếu dùng 7 |

Deploy bản này có kèm data migration `accounts/0012` (gỡ `sales.view_customer` khỏi nhóm NV kho), chạy `manage.py migrate` như thường.

Các job đều idempotent (khoá dòng, chạy lại không làm hai lần). Log job chỉ ghi mã việc/mã giao dịch/tên lỗi, không ghi tên, SĐT, địa chỉ hay nội dung chuyển khoản.

## Cổng chỉ xem cho đội trực osin (S4, S10 — `osin.portal/v1`)

Cổng máy-tới-máy `GET <API>/api/osin/v1/<view>` chỉ đọc, không nhận token nhân viên ERP, không chứa dữ liệu khách hay giá vốn (`doc/features/2026-12-28-watch-portal/02b-tech-design.md`). Mặc định khi chưa đặt biến là **cổng tắt** (mọi lời gọi trả `401`).

### Bảng biến môi trường

| Biến | Ở đâu | Mặc định | Ý nghĩa |
|---|---|---|---|
| `OSIN_PORTAL_KEY_SHA256` | Cloud Run (`cangca-api-staging` / `cangca-api`) | rỗng (cổng tắt) | Băm SHA-256 (64 ký tự hex) của mã chỉ xem; cho phép tối đa 2 băm cách nhau dấu phẩy để xoay mã không gián đoạn |
| `OSIN_PORTAL_ENV` | Cloud Run | rỗng (cổng tắt) | Bắt buộc đặt tường minh `staging` hoặc `production` (lệch `SEPAY_ENV` thì `health.ok = false`) |
| `APP_VERSION` | Cloud Run | rỗng | Nhãn phiên bản backend đang chạy (vd `api:v37`), đặt lại mỗi lần deploy backend để `health` và `release` báo đúng |
| `SHOP_EXPECTED_VERSION` | Cloud Run | rỗng (= `APP_VERSION`) | Phiên bản Shop mong đợi để so với `/version.json`; đặt khi deploy riêng Shop mà không deploy backend |
| `OSIN_PORTAL_ADAPTER_HEALTHZ_URL` | Cloud Run | rỗng (`null`) | URL **`/health`** của adapter tương ứng (staging/production; **không dùng `/healthz`**, Cloud Run chặn đường này trên `*.run.app`; cần adapter ≥ v6); backend gọi timeout 0,5 s, cache 60 s |
| `OSIN_PORTAL_MAX_ITEMS` | Cloud Run | `200` | Trần số dòng mỗi view danh sách; vượt trần trả `complete: false` |
| `OSIN_PORTAL_RECENT_RELEASE_MINUTES` | Cloud Run | `60` | Cửa sổ (phút) giữ đơn `AUTO_CANCELLED` vừa nhả hàng trong `holding_orders` (`stock_released: true`) |
| `OSIN_PORTAL_STATEMENT_TIMEOUT_MS` | Cloud Run | `800` | Giới hạn thời gian câu lệnh SQL chỉ đọc trên PostgreSQL (ms) |
| `THROTTLE_OSIN_PORTAL_IP` | Cloud Run | `60/min` | Giới hạn tần suất theo IP (chạy trước kiểm mã) |
| `SHOP_RELEASE_VERSION` | Khi build Shop | — (bắt buộc lúc deploy) | Ghi vào `out/version.json` qua `node scripts/write-version.mjs`, khớp với `SHOP_EXPECTED_VERSION` / `APP_VERSION` |

### Cấp, xoay và thu hồi mã chỉ xem

1. **Sinh mã mới trên máy vận hành** (không cần DB, không ghi file; staging và production dùng **2 mã khác nhau**):
   ```bash
   cd backend && .venv/bin/python manage.py issue_osin_portal_key
   ```
   - `OSIN_PORTAL_KEY`: dán vào kho bí mật phía nhà máy osin (Cá Về không lưu mã gốc).
   - `OSIN_PORTAL_KEY_SHA256`: đặt lên biến môi trường Cloud Run.
2. **Bật trên staging** (đặt kèm `APP_VERSION` mỗi lần deploy backend):
   ```bash
   gcloud run services update cangca-api-staging --region asia-southeast1 --project keolai-63ec1 \
     --update-env-vars OSIN_PORTAL_KEY_SHA256=<băm_staging>,OSIN_PORTAL_ENV=staging,APP_VERSION=api:v37,OSIN_PORTAL_ADAPTER_HEALTHZ_URL=https://cangca-adapter-staging-675411800433.asia-southeast1.run.app/health
   ```
   Production (`cangca-api`) làm tương tự với `OSIN_PORTAL_ENV=production` và mã riêng **chỉ sau khi Duy duyệt lên thật**.
3. **Xoay mã không gián đoạn:**
   - Bước 1: sinh mã mới, cập nhật `OSIN_PORTAL_KEY_SHA256="<băm_mới>,<băm_cũ>"` (dùng dấu `;` hoặc `^;^` của `gcloud` khi truyền giá trị có dấu phẩy: `--update-env-vars "^;^OSIN_PORTAL_KEY_SHA256=<băm_mới>,<băm_cũ>"`).
   - Bước 2: đổi mã mới bên nhà máy osin và kiểm `GET /api/osin/v1/health` trả `200`.
   - Bước 3: gỡ băm cũ, chỉ giữ `OSIN_PORTAL_KEY_SHA256=<băm_mới>`.
4. **Thu hồi khẩn:** đặt `OSIN_PORTAL_KEY_SHA256=""` bằng `gcloud run services update` — revision mới lên (~1 phút) sẽ tắt cổng ngay (`401`).

## Deploy
**Backend / adapter:**
- Build image một lần, deploy lên `*-staging` trước. Staging đạt thì deploy **cùng image** lên production.
- Có migration: chạy migrate trên staging trước (dùng job tạm, hoặc `DATABASE_URL` staging trên máy dev), sau đó mới chạy job `cangca-migrate` cho production.
- Khi đổi biến và secret, làm trong **một lệnh** `gcloud run services update … --update-env-vars … --update-secrets …`. Nếu tách `--remove-env-vars` và `--update-secrets` thành hai lệnh thì sẽ sinh ra một revision trung gian không có DB.

**Shop / ERP:**
- `frontend/.env.local` và `erp-console/.env.local` (mock) đè lên `.env.production`. **Luôn build bằng cách truyền biến trực tiếp**:
  ```bash
  # Shop staging (truyền NEXT_PUBLIC_PWA_MODE=staging để bật cài app)
  cd frontend && rm -rf out .next && NEXT_PUBLIC_USE_MOCK=0 NEXT_PUBLIC_PWA_MODE=staging \
    NEXT_PUBLIC_API_BASE=https://cangca-api-staging-675411800433.asia-southeast1.run.app npm run build \
    && node scripts/check-no-mock.mjs && SHOP_RELEASE_VERSION=<phiên_bản> node scripts/write-version.mjs \
    && node scripts/check-pwa-build.mjs --mode staging
  firebase deploy --only hosting --config firebase.staging.json --project keolai-63ec1
  # Shop production (KHÔNG truyền NEXT_PUBLIC_PWA_MODE cho tới khi Duy duyệt; khi duyệt thêm NEXT_PUBLIC_PWA_MODE=production)
  cd frontend && rm -rf out .next && NEXT_PUBLIC_USE_MOCK=0 \
    NEXT_PUBLIC_API_BASE=https://cangca-api-675411800433.asia-southeast1.run.app npm run build \
    && node scripts/check-no-mock.mjs && SHOP_RELEASE_VERSION=<phiên_bản> node scripts/write-version.mjs \
    && node scripts/check-pwa-build.mjs --mode off
  firebase deploy --only hosting --project keolai-63ec1

  # ERP staging: luôn bật cài app bản thử
  cd erp-console && rm -rf out .next && NEXT_PUBLIC_USE_MOCK=0 NEXT_PUBLIC_PWA_MODE=staging \
    NEXT_PUBLIC_API_BASE=https://cangca-api-staging-675411800433.asia-southeast1.run.app npm run build \
    && node scripts/check-no-mock.mjs && node scripts/check-pwa-build.mjs --mode staging
  firebase deploy --only hosting --config firebase.staging.json --project keolai-63ec1
  # ERP production: chỉ truyền NEXT_PUBLIC_PWA_MODE=production sau khi Duy duyệt lên thật EI-1; trước đó để vắng cờ
  # và kiểm --mode off
  cd erp-console && rm -rf out .next && NEXT_PUBLIC_USE_MOCK=0 NEXT_PUBLIC_PWA_MODE=production \
    NEXT_PUBLIC_API_BASE=https://cangca-api-675411800433.asia-southeast1.run.app npm run build \
    && node scripts/check-no-mock.mjs && node scripts/check-pwa-build.mjs --mode production
  firebase deploy --only hosting --project keolai-63ec1
  ```
- **Shop, cờ cài app lên màn hình điện thoại:** `NEXT_PUBLIC_PWA_MODE` = `off` (mặc định khi vắng cờ hoặc giá trị lạ) · `staging` · `production` (đọc ở một chỗ, `frontend/features/pwa/config.ts`). Staging truyền `NEXT_PUBLIC_PWA_MODE=staging` và kiểm `node scripts/check-pwa-build.mjs --mode staging`; production giữ mặc định tắt (`node scripts/check-pwa-build.mjs --mode off`) cho tới khi có tên miền thật và Duy duyệt bật. Khi cần tắt gấp lớp chạy nền trên máy khách đã cài, làm theo runbook `doc/ops/shop-app-go-khan.md`.
- **ERP, cờ cài app (`Cá Về Quản lý`):** `NEXT_PUBLIC_PWA_MODE` = `off` (mặc định khi vắng cờ hoặc giá trị lạ) · `staging` · `production` (đọc ở một chỗ, `erp-console/features/pwa/config.ts`). Staging luôn bật `NEXT_PUBLIC_PWA_MODE=staging` (tên `"Cá Về Quản lý (thử)"`, màu cam `#B45309`, kiểm `--mode staging`); production chỉ truyền `NEXT_PUBLIC_PWA_MODE=production` sau khi Duy duyệt lên thật EI-1 (trước đó để vắng cờ và kiểm `--mode off`). Lớp chạy nền ERP chỉ lưu `/offline/` và `/brand/icon-192.png`, đăng xuất (`endSession`) xoá sạch mọi kho đệm. Khi cần gỡ khẩn lớp chạy nền ERP trên máy nhân viên đã cài: chép `erp-console/scripts/sw-kill.js` đè lên `erp-console/public/sw.js`, build vắng cờ (`NEXT_PUBLIC_USE_MOCK=0 NEXT_PUBLIC_API_BASE=... npm run build && node scripts/check-pwa-build.mjs --mode off --kill-switch`), deploy rồi khôi phục lại `public/sw.js` sau khi các máy đã tự gỡ.
- **ERP, cờ giao diện AI:** `NEXT_PUBLIC_AI_FEATURES` (đọc ở một chỗ, `erp-console/shared/lib/features.ts`). **Mặc định tắt**: vắng cờ hoặc giá trị khác "1" đều ẩn menu, trang `/ai/*`, khối Trợ lý AI và nút AI (SR-HIDE-AI-01). Build với `NEXT_PUBLIC_AI_FEATURES=1` để bật lại. Cờ chỉ ẩn giao diện, backend `AI_ENABLED` là việc riêng.
- **ERP, tài liệu hướng dẫn `/guide/` (HD-2):** tài liệu HDSD (đầu ra `scripts/guide_doc/render_doc.py`, ở máy Duy
  `~/Documents/CaVe-HDSD/`, không commit) được đăng **ngoài** bản build ERP. `firebase deploy` thay toàn bộ site nên **mỗi
  lần deploy ERP xong phải đăng lại**: `TOKEN=$(gcloud auth print-access-token) python3 -u scripts/guide_doc/publish_guide.py --site cangca-erp-staging`
  (production: `--site cangca-erp`). Script chép phiên bản đang chạy rồi chỉ thêm `/guide/**`; kiểm
  `curl -s -o /dev/null -w "%{http_code}" https://cangca-erp.web.app/guide/` ra 200. Ai có link đều mở được (header noindex).
- Sau khi build, grep thư mục `out/_next` để chắc bản build trỏ đúng URL. Thư mục `out/` đang chứa bản build nào thì deploy ra đúng bản đó.
- Staging được gắn header `X-Robots-Tag: noindex, nofollow` qua `firebase.staging.json` để chặn máy tìm kiếm index; sau deploy kiểm bằng `curl -sI https://cangca-loc-staging.web.app/shop/ | grep -i x-robots-tag` và `https://cangca-erp-staging.web.app/`. Kiểm file phiên bản Shop không bị cache bằng `curl -sI https://cangca-loc-staging.web.app/version.json | grep -i cache-control`.

## Bucket ảnh mặt hàng (A1 — đã tạo 2026-09-27; kiểm: đọc object 200, liệt kê 403)
> Còn nợ: cả `cangca-api` và `cangca-api-staging` đang chạy bằng SA mặc định `675411800433-compute@` (roles/editor cả project), nên chưa tách quyền ghi theo môi trường. Chưa đặt budget alert 5 USD.
Hai bucket tách staging/production, `asia-southeast1`, đọc công khai từng object (không
liệt kê), ghi chỉ qua SA Cloud Run (không xoá — BR-DM-14). Xem
`doc/features/2026-09-26-anh-mat-hang/` cho AC chi tiết (A1).

```bash
PROJECT=keolai-63ec1
for BUCKET in cangca-item-images-keolai-staging cangca-item-images-keolai; do
  gcloud storage buckets create "gs://$BUCKET" \
    --project="$PROJECT" --location=asia-southeast1 \
    --uniform-bucket-level-access

  # Đọc công khai TỪNG object, KHÔNG cho liệt kê (roles/storage.objectViewer sẽ cho list -> không dùng).
  gcloud storage buckets add-iam-policy-binding "gs://$BUCKET" \
    --member=allUsers --role=roles/storage.legacyObjectReader
done

# Cache-Control mặc định cho object mới (tuỳ chọn — code đã set Cache-Control lúc upload,
# xem apps/catalog/images/storage.py).

# SA Cloud Run staging: chỉ ghi (objectCreator), KHÔNG xoá, CHỈ bucket staging.
gcloud storage buckets add-iam-policy-binding gs://cangca-item-images-keolai-staging \
  --member="serviceAccount:<SA-cangca-api-staging>" --role=roles/storage.objectCreator

# SA Cloud Run production: chỉ ghi, CHỈ bucket production.
gcloud storage buckets add-iam-policy-binding gs://cangca-item-images-keolai \
  --member="serviceAccount:<SA-cangca-api>" --role=roles/storage.objectCreator
```

Sau khi tạo, gắn env cho từng service (một lệnh, kèm biến khác nếu có thay đổi cùng lúc):
```bash
# staging
gcloud run services update cangca-api-staging --region=asia-southeast1 \
  --update-env-vars ITEM_IMAGE_STORAGE=gcs,ITEM_IMAGE_BUCKET=cangca-item-images-keolai-staging

# production (chỉ sau khi Duy duyệt)
gcloud run services update cangca-api --region=asia-southeast1 \
  --update-env-vars ITEM_IMAGE_STORAGE=gcs,ITEM_IMAGE_BUCKET=cangca-item-images-keolai
```
`ITEM_IMAGE_PUBLIC_BASE_URL` không cần đặt — BE tự suy ra
`https://storage.googleapis.com/<bucket>` từ `ITEM_IMAGE_BUCKET` khi `ITEM_IMAGE_STORAGE=gcs`.
Billing budget cảnh báo (C1, Duy 2026-09-27): 5 USD/tháng cho cả project, cảnh báo ở
50/90/100%, gửi email quản trị billing hiện có — đặt qua Billing → Budgets (thao tác tay,
không có lệnh `gcloud` chuẩn cho budget theo project + label).

## Sao lưu
- Bucket `gs://cangca-db-backups-keolai/export/` chứa các bản xuất lúc chuyển DB, gồm cả bản production trước khi làm sạch.
- Supabase Free không tự sao lưu. Job `pg_dump` hằng đêm: **còn nợ**.
- Cloud SQL `cangca-loc-db` **đã xoá** ngày 2026-09-27 (Duy duyệt). Dữ liệu cũ vẫn giữ ở các file `.sql` trong bucket nói trên.

## Test PostgreSQL trên GitHub Actions

```mermaid
flowchart TD
  P["Đẩy code hoặc mở pull request"] --> G["GitHub dựng Postgres tạm"]
  G --> T["Chạy toàn bộ test backend"]
  T --> K{"Có dòng Ran N tests và OK?"}
  K -- "có" --> X["Xanh: test đua Postgres đã chạy thật"]
  K -- "không" --> D["Đỏ: mở log xem test nào hỏng"]
```

Duy chốt 11/10 (`doc/decisions.md`). Workflow `.github/workflows/backend-tests.yml` chạy mỗi lần push (mọi nhánh) và pull request. Không deploy, không secret thật, chỉ quyền đọc repo; Postgres 16 chỉ sống trong job, tên người dùng và mật khẩu là giá trị giả viết thẳng trong file; SePay để SANDBOX, AI tắt.
- Hai job: **Test backend (PostgreSQL 16)** chạy cả test đua (không bị skip) và `makemigrations --check`; **Test backend (SQLite)** giống máy dev.
- Cách đọc: vào tab Actions của repo, mở lần chạy, xem phần Summary của từng job. Cần thấy dòng `Ran N tests` rồi `OK`. Có `skipped=` ở job Postgres thì chỉ nên là vài test không liên quan Postgres; test đua bị skip nghĩa là `DATABASE_URL` không tới Postgres.
- Không có dòng `Ran N tests` (job sập giữa chừng) thì coi là chưa xanh, kể cả khi job báo hoàn tất.
- Chạy cục bộ không cần Postgres: lệnh SQLite ở `backend/README.md`. Không trỏ `DATABASE_URL` vào staging hay production.

## Nhật ký deploy staging
- **2026-09-30 — P1–P8 lên staging** (commit `6da8dd7`): image `api:v6`, revision `cangca-api-staging-00003-7sv` (rollback: `00002-4nl`, image `api:v5`). Chạy 21 migration trên `cangca_staging` bằng job **`cangca-migrate-staging`** (mới, đọc secret staging; đổi lệnh bằng `--args`, mặc định `manage.py,migrate,--noinput`). Thêm env `ITEM_IMAGE_STORAGE=gcs`, `ITEM_IMAGE_BUCKET=cangca-item-images-keolai-staging`. AI vẫn tắt (`AI_ENABLED` chưa đặt). `backfill_credit_notes` dry-run: 0 đơn cần lập bù. Shop/ERP staging build trỏ API staging, `check-no-mock` xanh, header noindex có. Adapter không đổi. Bucket ảnh cả hai môi trường: liệt kê công khai trả 403 (đã kiểm).
- **2026-10-01 — Duy yêu cầu gỡ chặn BR-BH-17 trên staging:** `PRIVACY_CONSENT_REQUIRED=0` (revision `cangca-api-staging-00004-xqj`). Shop staging nhận đơn khi chưa có trang chính sách; có trang thì ô đồng ý là tuỳ chọn. **Production chưa đổi** (vẫn mặc định `1`) — quyết định riêng khi mở production (xem `go-live-phap-ly.md`).
- **2026-10-01 — P8b Lô 3 lên staging** (commit `849494d`): image `api:v7`, revision `cangca-api-staging-00005-7fp` (rollback: `00004-xqj`). Không migration. Route mới `/api/confirmation/*`, `receive-batches`, khoá `confirmation_*`/`confirmation_policy` chạy song song tên cũ. Shop/ERP staging build lại; ERP route `/confirmation/` (redirect `/cskh/`). Env `CSKH_*` chưa đặt trên staging (dùng mặc định) — không cần đổi. Logger đổi tên `cangca.delivery.confirmation`.
- **2026-10-01 — P8b Lô 4a + phạm vi dữ liệu khách lên staging** (commit `fd3b3bb`): image `api:v8`, revision `cangca-api-staging-00007-leg` (rollback: chạy job `cangca-migrate-staging` image v8 `--args manage.py,migrate,accounts,0011` rồi chuyển traffic về `00005-7fp`/v7). Migration: `accounts 0012` (gỡ `view_customer` của NV kho), `accounts 0013` (đổi tên 5 Group giữ id: owner, manager, warehouse_staff, delivery_staff, customer_service), `ai 0003` (khoá AI tiếng Anh, append phiên bản). `preview_group_rename` trước/sau: 0 xung đột, 0 Group lạ, số quyền/thành viên giữ nguyên (warehouse_staff 37→36). Env mới: `DELIVERY_PII_RECENT_DAYS` (mặc định 7, chưa đặt).
- **2026-10-01 — P8b Lô 4b + lưu cài đặt AI + RA-04 lên staging** (commit `48d5321`): image `api:v9`, revision `cangca-api-staging-00007-gck` (không migration; rollback về revision v8). Job `cangca-migrate-staging` đổi image v9. Shop + ERP staging build lại (ERP dùng tên Group/lệnh AI tiếng Anh — chỉ chạy được với BE đã migrate `accounts 0013` + `ai 0003`). AI vẫn tắt trên staging.

> ⚠️ **Trước khi đưa P8b Lô 5 lên production (techlead 01/10):** từ Lô 5 backend **không còn đọc** env `CSKH_*` / `THROTTLE_CSKH_SEARCH` và đã xoá lệnh `process_cskh_deadlines`, `check_cskh_job_health`.
> 1. Đổi tên mọi env `CSKH_*` → `CONFIRMATION_*` (giữ nguyên giá trị) trên `cangca-api` **trước** khi deploy. Không đổi thì mặc định chạy thay: ví dụ `CSKH_NOTICE_ENABLED=0` sẽ thành **bật**, `CSKH_AUTO_CANCEL_ENABLED=1` sẽ thành **tắt**.
> 2. Đổi args Cloud Run Job / Scheduler sang `process_confirmation_deadlines`, `check_confirmation_job_health`.
> 3. Chạy `preview_group_rename` (image mới) → 0 xung đột, 0 Group lạ → `migrate` (gồm `accounts 0012/0013`, `ai 0003` và mọi migration P1–P8 còn thiếu) → chạy lại preview (id/quyền/thành viên giữ, `warehouse_staff` −1 quyền) → **mới** chuyển traffic BE → smoke → deploy FE. BE Lô 5 không được chạy trên DB còn tên Group cũ.
- **2026-10-01 — P8b Lô 5 lên staging** (commit `6e37d08`): image `api:v10`, revision `cangca-api-staging-00008-ssf` (không migration; rollback về revision v9 `00007-gck` + FE bản trước). Staging không có env `CSKH_*` và không job nào gọi lệnh cũ. Smoke: `/api/cskh/queue/` 404, `/api/confirmation/queue/` 401, site-info chỉ còn `confirmation_policy`. Shop + ERP staging build lại; ERP `/cskh/` 404 tĩnh.
- **2026-10-03 — ERP theo design Lô 1–13 + Lô bổ sung A lên staging** (commit `e8bd360`): image `api:v11`, revision `cangca-api-staging-00009-5s9` (rollback: chuyển traffic về `00008-ssf`/v10 — các migration mới chỉ thêm nên v10 vẫn chạy được trên DB đã migrate). Job `cangca-migrate-staging` đổi image v11, chạy 9 migration: `delivery 0005–0007`, `inventory 0005–0008`, `sales 0012–0013`. Smoke: `/api/ai/status/`, `/api/sales/customer-directory/search/`, `/api/inventory/reconciliations/` trả 401 (route có), `/api/public/site-info/` và `/api/shop/catalog/` 200. ERP + Shop staging build lại trỏ API staging (`check-no-mock` xanh, không còn `localhost:8000`), header noindex có. Quyền deploy staging cho Claude: `.claude/settings.local.json` (không commit).
- **2026-10-05 — Ẩn tính năng AI (SR-HIDE-AI-01/02) lên staging** (commit `416e90a`): chỉ build lại ERP staging, không có `NEXT_PUBLIC_AI_FEATURES` nên AI bị ẩn. Backend, Shop và adapter không đổi. `check-no-mock` xanh, header noindex có. Rollback: build lại commit `d5b37d1` và deploy ERP staging.
- **2026-10-08 — Đợt 06–08/10 lên staging** (commit `c0e5522`): image `api:v13`, revision `cangca-api-staging-00011-4xg` (rollback: chuyển traffic về `00010-zl5`/v12 — 9 migration mới chỉ thêm bảng/cột/quyền nên v12 vẫn chạy được). Job `cangca-migrate-staging` đổi image v13, chạy: `accounts 0014–0015` (phạm vi dữ liệu theo nhóm, gieo theo hiện trạng), `delivery 0008–0010` (kịch bản gọi, quyền, `decision_note`), `inventory 0009` (xoá mềm phiếu hàng hoàn), `sales 0014–0016` (`cancel_note`, quyền V2 "Xem thông tin khách trên đơn" cấp cho 5 nhóm). Gồm: #3/#8, CSKH Lô 5, rà soát C/D/E, Lô 15, Phạm vi Lô 1–3, AuditLog không chép chữ tự do, nút Liên hệ, lô dọn chữ AI (`ai_features_enabled`), W37 L1/L2/L4 (đơn tự Hoàn tất; lệnh `backfill_completed_orders` **chưa chạy**), #15 BE+FE, #8 FE. AI vẫn tắt. Smoke: catalog/site-info 200; `/me`, `record-late`, `staff/groups`, `delivery/notes/lookup`, `confirmation/scripts` 401. ERP + Shop staging build lại trỏ API staging, `check-no-mock` + `check-ai-chunks` xanh, header noindex có. **Không** gồm Phạm vi Lô 4–5 và F1 (chờ Duy D-3).
- **2026-10-08 — W37 L3 + sửa mock lọt bản build lên staging** (commit `00da7e8`): image `api:v14`, revision `cangca-api-staging-00012-w4t` (rollback: `00011-4xg`/v13; không migration mới). ERP + Shop build lại; `check-no-mock` (đã quét `*.mock.ts`) xanh, grep seed mock trên `out/` rỗng, không còn `localhost:8000`. **Chạy `backfill_completed_orders` trên staging** (job `cangca-migrate-staging` với `--args`): `--dry-run` → 1 đơn; chạy thật → "Đã chuyển 1 đơn"; chạy lại `--dry-run` → 0 đơn. Mã đơn không ghi vào doc (repo công khai). Production chưa chạy — chờ Duy duyệt.
- **2026-10-08 — Lô áp tên chuẩn + Lô 17a lên staging** (commit `42d5b8b`): image `api:v15`, revision `cangca-api-staging-00013-5q6` (rollback: `00012-w4t`/v14 — 11 migration chỉ đổi metadata `choices`/`verbose_name` + data migration `accounts 0017/0018` đổi `auth_permission.name`, có chiều ngược). Migration: `accounts 0016–0018`, `catalog 0004`, `content 0003`, `delivery 0011`, `inventory 0010`, `purchasing 0004`, `reports 0003`, `sales 0017–0018`. Smoke: catalog/site-info 200, các route có quyền 401. ERP + Shop build lại, `check-no-mock` xanh, không còn `localhost:8000`.
- **2026-10-08 — Lô 17b (BE + FE cùng đợt, điều kiện C1) lên staging** (commit `a94472d`): image `api:v16`, revision `cangca-api-staging-00014-5mx` (rollback: `00013-5q6`/v15 **kèm** build lại ERP bản `2c00222`, vì FE mới tìm đơn bằng `POST /api/sales/orders/search/`). Không migration mới. Tìm đơn theo SĐT/tên qua POST (không vào URL/log); `GET orders/?q=` chỉ nhận mã; ⌘K theo mã; banner 409 trong khung. ERP + Shop build lại, `check-no-mock` + `check-ai-chunks` xanh.
- **2026-10-10 — Lô QĐ-08/10, sửa Postgres, Phạm vi dữ liệu Lô 4–7 + F1 lên staging** (commit `fa789a2`): image `api:v17`, revision `cangca-api-staging-00015-gj7` (rollback: `00014-5mx`/v16 **kèm** build lại ERP bản `a94472d`, vì ERP mới đọc `data_scopes` và không còn đọc khoá `scopes` cũ). Migration: `sales 0019` (chỉ đổi nhãn quyền V2). Trước deploy đã đếm trên `cangca_staging` (job `cangca-migrate-staging`, `manage.py shell -c`, chỉ in số): người đang hoạt động không thuộc nhóm, không phải superuser = **0**, có quyền gán trực tiếp = 0. Vậy cổng D-3 `AUTH_NO_ROLE` không chặn ai. Production phải đếm lại trước khi lên. Smoke: catalog/site-info 200; `/me`, `staff/groups`, `sales/orders` 401. ERP + Shop build lại trỏ API staging: `check-no-mock` + `check-ai-chunks` xanh, không còn `localhost`/`127.0.0.1`, header noindex có. AI vẫn tắt.
- **2026-10-10 — TEM-01 (tem in chỉ 4 số cuối SĐT) + L2 lên staging** (commit `2481368`): image `api:v18`, revision `cangca-api-staging-00016-psp` (rollback: `00015-gj7`/v17; không migration). Job `cangca-migrate-staging` đổi image v18. Tem trả `recipient_phone_masked` dạng `xxxxxx4567`; các chỗ che SĐT khác giữ `09xx xxx 123`. ERP build lại trỏ API staging, `check-no-mock` + `check-ai-chunks` xanh, header noindex có. Shop không đổi.
- **2026-10-11 — Shop làm lại lô 0 + lô 1 (khung chung, catalog mới, CMS) lên staging** (commit `a5a5da2`): image `api:v20`, revision `cangca-api-staging-00017-xxg` (rollback: chuyển traffic về `00016-psp`/v18 — migration mới chỉ thêm cột `slug` nhóm hàng nên v18 vẫn chạy được, **nhưng** Shop mới đọc `{groups, items}`: rollback API thì phải build lại Shop bản `2481368`). Job `cangca-migrate-staging` đổi image v20, chạy `catalog 0005–0007` (slug nhóm, data migration). Nạp CMS: `manage.py load_shop_content --author admin --publish` → tạo + đăng 15 (10 trang, 5 bài Góc bếp, ảnh bìa tạm "Ảnh minh hoạ"), 3 chuyên mục. Smoke: catalog trả `{groups, items}`, không `sellable_qty`/giá vốn; site-info 200; `/api/auth/me/` 401; Shop `/`, `/gioi-thieu/`, `/trang/` 200, trang lạ 404, noindex có; trình duyệt 360/1280 không cuộn ngang, 0 lỗi console, footer đủ 6 chính sách. Shop + ERP build từ bản sạch trỏ API staging, `check-no-mock` + `check-ai-chunks` xanh, không còn `localhost:<cổng>`. **Image `api:v19` KHÔNG dùng** (build nhầm từ thư mục đang có code lô 2 dở). AI vẫn tắt.
- **2026-10-11 — Shop lô 2 (danh mục, chi tiết, giỏ, URL tiếng Anh, thông tin món ở ERP, site-info + 3 vai trò trang) lên staging** (commit `530163c`): image `api:v21`, revision `cangca-api-staging-00018-949` (rollback: chuyển traffic về `00017-xxg`/v20 — `catalog 0008` và `content 0004` chỉ thêm cột/choices nên v20 vẫn chạy; Shop bản v20 dùng URL cũ `/gioi-thieu/`, `/trang/` nên rollback API thì build lại Shop + ERP bản `a5a5da2` và nạp lại CMS). Migration: `catalog 0008` (short_note/spec/storage/origin), `content 0004` (page_role shipping/payment/complaints). Nạp CMS lại `--author admin --publish`: cập nhật 7, không đổi 8, lỗi 0 (link `/pages/?slug=`, gắn vai trò). Smoke: `/`, `/about/`, `/pages/?slug=cach-mua-hang`, `/blog/`, `/shop/`, `/shop/cart/` 200; `/gioi-thieu/`, `/trang/` 404; catalog không `sellable_qty`, có `short_note`; site-info có `policies`; trình duyệt 360/1280 không cuộn ngang, 0 lỗi console, không chữ "Phí giao". Shop + ERP build từ bản sạch trỏ API staging, `check-no-mock` + `check-ai-chunks` xanh, không `localhost:<cổng>`. Ghi chú: Firebase lên trước API khoảng 2–3 phút (lỗi lệnh của điều phối); contract catalog không đổi so với lô 1 nên không vỡ.
- **2026-10-11 — Shop lô 3+4 + 5b (đặt hàng, thanh toán, trang đơn = tra cứu, trang chính sách, Góc bếp) lên staging** (commit `f437dc6`): image `api:v22`, revision `cangca-api-staging-00019-wwz` (rollback: chuyển traffic về `00018-949`/v21 **kèm** build lại Shop bản `530163c`, vì Shop mới tra đơn bằng POST và API v21 không còn khớp trang đơn mới; `sales 0020` chỉ thêm cột `client_request_id` nên v21 vẫn chạy). Migration: `sales 0020`. Thứ tự: build sẵn Shop + ERP → migrate → đổi API → deploy Shop ngay (khoảng hở ~11 giây). Nạp CMS `--publish`: không đổi 15. Smoke: tra đơn sai → 404 `ORDER_NOT_FOUND` câu chung; GET `phone_last4` cũ → 404; `/shop/checkout/`, `/shop/orders/`, `/pages/?slug=doi-tra`, `/pages/?slug=lien-he`, `/blog/` 200. **Kho staging hiện 0 lô nên cả 6 món "Hết hàng"** — chưa đặt thử được trên staging (luồng đặt hàng đã QA với BE thật ở local). Google Maps chưa có key (nút Bản đồ mở hộp nhập tay). Shop + ERP build từ bản sạch, `check-no-mock` + `check-ai-chunks` xanh, không `localhost:<cổng>`.
- **2026-10-11 — Shop lô 3b (mã giảm giá Shop + ERP) lên staging** (commit `b4ff2a0`): image `api:v23`, revision `cangca-api-staging-00020-tmj` (rollback: chuyển traffic về `00019-wwz`/v22 — migration chỉ thêm bảng/cột/quyền nên v22 vẫn chạy; Shop/ERP mới gọi `/api/shop/vouchers/check/` và `/api/catalog/vouchers/` nên rollback API thì build lại Shop + ERP bản `f437dc6`). Migration: `catalog 0009_voucher`, `catalog 0010_grant_manage_voucher` (cấp cho `owner`), `sales 0021_voucherredemption`, `sales 0022_salesorder_payment_started_at`. Thứ tự: build sẵn → migrate → đổi API → deploy Shop + ERP (~30 giây). Smoke: kiểm mã giỏ rỗng → 400 `VALIDATION`; `/api/catalog/vouchers/` chưa đăng nhập 401; Shop `/`, `/shop/`, `/shop/cart/`, `/shop/checkout/`, `/shop/orders/` 200; ERP `/vouchers/` 200. Test PostgreSQL thật lần đầu trên GitHub Actions (CI `backend-tests`): Ran 3926 OK, 0 skip (gồm 6 ca đua lượt mã + client_request_id). Shop + ERP build từ bản sạch, `check-no-mock` + `check-ai-chunks` xanh. Chưa tạo mã giảm giá nào trên staging (Chủ tạo ở ERP → Mã giảm giá).
- **2026-10-11 — Shop lô 5c (trang chủ lấy nội dung từ CMS) + lãi lỗ theo lô trừ giảm giá mã lên staging** (commit `db0bf4d`): image `api:v24`, revision `cangca-api-staging-00021-brb` (rollback: chuyển traffic về `00020-tmj`/v23, không migration; Shop bản v23 đọc banner từ file tĩnh nên rollback API không vỡ Shop). Không migration. CI `backend-tests` trên main: PostgreSQL 3957 OK (0 skip), SQLite 3957 OK. Nạp CMS `--publish`: tạo 2 (`home-banner`, `home-commitments`), cập nhật 1, không đổi 14, lỗi 0. Smoke trình duyệt 360/1280: `/`, `/shop/`, `/about/`, `/blog/`, `/pages/?slug=khieu-nai`, `/shop/cart/`, `/shop/orders/` không cuộn ngang, 0 lỗi console, không chữ "Phí giao"/"tươi sống"/"Cân đúng"/"miễn phí giao". Lãi lỗ theo lô: chỉ đơn đã dùng mã trừ phần giảm; dữ liệu staging cũ không đổi số.
- **2026-10-11 — Shop lô 7 (kiểm toàn luồng, bộ e2e mới, sửa lệch thiết kế) lên staging — Shop làm lại hoàn tất trên staging** (commit `6e34b99`): image `api:v25`, revision `cangca-api-staging-00022-vqg` (rollback: chuyển traffic về `00021-brb`/v24, không migration; Shop/ERP bản v24 tương thích). CI main: PostgreSQL 3959 OK (0 skip), SQLite 3959 OK. Thay đổi BE: bỏ khoá `gateway` khỏi JSON checkout, throttle `public_content` 600/phút (env `THROTTLE_PUBLIC_CONTENT`). Smoke trình duyệt 360/1280 7 trang: không cuộn ngang, 0 lỗi console, không chữ cấm. QA lô 7: e2e `frontend/e2e/run_shop_e2e.py` 525 đạt; 86 màn: 80 đạt, 6 chưa kiểm (Google Maps key, D5 không code V1, E6 đặc tả).
- **2026-10-11 — SHOP-FIX-01 (chọn phương thức thanh toán ở form đặt hàng, vào thẳng cổng) lên staging** (commit `e4db21a`): chỉ build lại Shop staging, API giữ `api:v25`, ERP không đổi (rollback: build lại Shop bản `6e34b99`). `check-no-mock` xanh, không `localhost:<cổng>`. Cùng ngày sửa IPN URL SePay sandbox về adapter staging; kiểm thật: đơn staging trả tiền → adapter `POST /ipn/sepay` 200 → API `/api/internal/payments/sepay-ipn/` 200 → đơn `PROCESSING`.
- **2026-11-14 — FISH-66 lô 1+1b (mua tối thiểu 0,5 kg, sửa chữ "1 kg" trong nội dung) và lô 2 (tải danh sách mặt hàng, file mẫu Excel ở ERP) lên staging** (commit `6549b8a`): image `api:v26`, revision `cangca-api-staging-00023-v6t` (rollback: chuyển traffic về `00022-vqg`/v25; không migration; thêm gói `openpyxl`, `defusedxml`). Job `cangca-migrate-staging` đổi sang v26. Chạy `load_shop_content --author admin --publish`: cập nhật 4, đăng 4, lỗi 0. Build lại ERP staging (`check-no-mock` xanh, `check-ai-chunks` xanh, không `localhost:<cổng>`, header `noindex`). Shop staging không build lại (chữ 0,5 kg ở Shop thuộc GUI-08 nhánh Gemini). Test main tuần tự 4020 OK; CI Postgres lô 1 xanh (3979). Smoke: catalog `min_qty` 0.5, export chưa đăng nhập 401. Lần deploy production kế tiếp sẽ bật 0,5 kg; phải sửa 8 câu "1 kg" trong CMS production (03-dev-notes mục Lô 1b).
- **2026-11-14 (tối) — FISH-66 lô 3 (nhập mặt hàng từ Excel ở ERP) + Shop UI Gemini GUI-06..11 + GUI-12 (giữ 0,5 kg trong giỏ) + GUI-13 (nhãn thời gian giao ở giỏ) lên staging** (commit `fd1fe2d`): image `api:v27`, revision `cangca-api-staging-00024-kwk` (rollback: chuyển traffic về `00023-v6t`/v26 kèm build lại ERP + Shop bản `76c2a47`; không migration). Job `cangca-migrate-staging` đổi sang v27, chạy migrate thành công (không có migration mới). Test `main` sau gộp: 4062 OK tuần tự; CI nhánh lô 3: SQLite + PostgreSQL 16 đều xanh (ca đua commit chạy thật). ERP + Shop build lại trỏ API staging: `check-no-mock` xanh cả hai, `check-ai-chunks` xanh, không `localhost:<cổng>`, header `noindex`. Smoke: `/api/catalog/items/import/limits/` 401, catalog/site-info 200; trình duyệt 360: thêm 0,5 kg vào giỏ, tải lại vẫn 0,5 kg, có nhãn giao, không còn ô QR trang chủ, không cuộn ngang, 0 lỗi console. Ảnh minh hoạ GUI-09/10 **chưa tải lên** (8/9 ảnh CC BY/BY-SA cần ghi công, `CA-THU` sai loài — chờ Duy).
- **2026-11-15 — GUI-14 ảnh minh hoạ AI lên staging** (không build, không đổi image): 6 ảnh món `is_illustration=true` (thay ảnh thử cũ của `BACH-TUOC`) + ảnh banner slide 1 của `home-banner` (đăng lại bài, chữ giữ nguyên), qua hàm service backend trên DB `cangca_staging`, ghi bucket staging. Shop 360/1280: ảnh tải được, 0 lỗi console. Production chưa đụng.
- **2026-11-15 — GUI-15 ảnh bìa AI cho 5 bài Góc bếp lên staging** (không build): thay ảnh bìa hỏng (file 404) bằng ảnh mới, đăng lại 5 bài, chữ giữ nguyên. Cùng ngày đặt env `SELLER_ZALO` (số tạm của Duy, không ghi vào repo) cho `cangca-api-staging` → revision `00025-72n` (rollback `00024-kwk`), nút Zalo đã hiện. Production chưa có `SELLER_ZALO`.
- **2026-11-15 — Thông tin người bán + dữ liệu thử trên staging** (Duy giao): env `cangca-api-staging` thêm `SELLER_NAME=Cá Về`, `SELLER_PHONE`/`SHOP_HOTLINE` = số tạm của Duy, các trường chưa có để dạng `[...]` (loại hình, số ĐKKD, MST, địa chỉ, email, giờ làm việc, nơi cấp, ngày cấp) → revision `00026-pvt`. CMS: điền `[hotline]`, `[số Zalo]`, `[Tên doanh nghiệp]` và thời gian giao (2 giờ dưới 15 km, 4 giờ từ 15 km) ở 6 trang chính sách rồi đăng lại; chỗ còn `[...]` chờ Lộc/legal. 13 lô thử đặt hạn dùng 15/05/2027, trạng thái Đang bán, 6 món hạn mặc định 180 ngày (có AuditLog `batch_test_data_extend`). Production chưa đụng.
- **2026-11-15 — FB-01 (chân trang hiện số Zalo + Facebook) lên staging** (commit `dce271f`): image `api:v28`, revision `cangca-api-staging-00027-8rd` (rollback: `00026-pvt`/v27 kèm build lại Shop bản `00f2899`; không migration). Job `cangca-migrate-staging` đổi sang v28, chạy thành công. Env thêm `SELLER_FACEBOOK=[Link fanpage Facebook]` (giữ chỗ, chờ Lộc). Test main tuần tự 4065 OK. Shop build lại trỏ API staging, `check-no-mock` xanh, header noindex có; ERP không đổi nên không build. Smoke 360/1280: "Zalo: <số>", "Facebook: [Link fanpage Facebook]" không thành link, không cuộn ngang.
- **2026-11-15 — NX-01 (Next.js 15.5.29) lên staging** (commit `bbb26f0`): Shop + ERP staging build lại bằng Next 15 trỏ API staging; `check-no-mock` cả hai xanh, `check-ai-chunks` xanh, header noindex có; smoke 360/1280 trang chủ, danh mục, Góc bếp, Liên hệ, giỏ, đăng nhập ERP: 200, 0 lỗi console.
- **2026-11-15 — PRODUCTION (Duy duyệt "xong rồi build prod luôn")** (commit `bbb26f0`): `cangca-api` v25 → **`api:v28`**, revision `cangca-api-00012-cp6` (rollback: chuyển traffic về `00011-gbd`/v25 kèm build lại Shop + ERP bản `6e34b99`; không có migration mới từ v25). Job `cangca-migrate` đổi sang v28, chạy thành công. Env thêm `SELLER_NAME=Cá Về`, `SELLER_PHONE`/`SHOP_HOTLINE`/`SELLER_ZALO` = số tạm của Duy; các trường người bán chưa có **để trống** (production không hiện chữ giữ chỗ `[...]`), chưa đặt `SELLER_FACEBOOK`. CMS production (mọi trang đang **nháp**, chưa đăng): sửa 8 câu "1 kg" thành "0,5 kg", điền hotline/Zalo/tên shop/thời gian giao — chỉ lưu nháp, không tự đăng. Ảnh: 6 món `is_illustration=true` đã hiện; ảnh banner slide 1 và 5 ảnh bìa Góc bếp gắn vào bản nháp. Shop + ERP build Next 15 trỏ API production (`check-no-mock` xanh, `check-ai-chunks` xanh, không chuỗi staging/localhost), deploy `cangca-loc` / `cangca-erp`. Smoke 360/1280: các trang 200, ảnh món + nhãn minh hoạ, "Nhắn Zalo", mua từ 0,5 kg; 404 chỉ ở 3 bài CMS chưa đăng (home-banner, home-commitments, lien-he) — Shop dùng nội dung dự phòng như trước.
- **2026-11-15 — PRODUCTION: đăng 17 bài CMS** (Duy: "đăng nguyên như UAT"): 5 bài Góc bếp, home-banner, home-commitments, giới thiệu, cách mua, giao hàng, thanh toán, quyền riêng tư, điều khoản, đổi trả, khiếu nại, liên hệ, thông tin người bán. Chính sách còn ô `[...]` chờ Lộc. API công khai trả 200, `/blog/` và `/pages/` trên Shop mở được.
- **2026-11-15 — FISH-68 trả nợ kỹ thuật lên staging** (commit `e27788a`): image `api:v29`, revision `cangca-api-staging-00028-r65` (rollback `00027-8rd`/v28; không migration). Dòng đơn Shop có thêm `rate` (đơn giá bán niêm yết), nên **khi lên production phải deploy API trước Shop**. Test main tuần tự 4071 OK; CI Postgres xanh. Shop + ERP (Tiptap 3) build lại trỏ API staging, `check-no-mock` xanh; smoke trang chủ, giỏ, đăng nhập ERP 200.
- **2026-11-15 — Sửa bảo mật đợt 1 lên staging** (commit `93b24ad`): image `api:v30`, revision `cangca-api-staging-00030-c5f` (rollback: `00029-whs`/v29; 2 migration chỉ thêm `accounts 0019_cache_table`, `sales 0023_salesorder_client_ip_hash` nên v29 vẫn chạy). Adapter `adapter:v5`, rollback `cangca-adapter-staging-00003-x5g`/v4. **Migrate chạy trước** (job `cangca-migrate-staging` v30), rồi mới chuyển traffic. Gồm: Django 5.2 LTS + DRF 3.18 + Pillow 13 + Starlette 1.x (pip-audit sạch); tắt `/api-auth/`, Browsable API, SessionAuthentication khi DEBUG=0; throttle đăng nhập theo cặp tài khoản + IP, đổi mật khẩu, Admin (đếm chung qua `DatabaseCache`); token 12 giờ (`AUTH_TOKEN_TTL_HOURS`); HSTS + chuyển HTTPS; trần đơn Shop BR-BH-31 (`SHOP_MAX_LINE_KG`=20, `SHOP_MAX_LINE_COMBO`=10, `SHOP_MAX_ORDER_VND`=10.000.000, đơn chưa trả tối đa 2/SĐT, 5/IP); header CSP/XFO/nosniff/Referrer/Permissions cho Shop + ERP; adapter tắt `/docs`. Test main tuần tự 4133 OK, adapter 70 passed, e2e 8 bộ xanh, CI Postgres xanh, QA kiểm lại APPROVED (`doc/features/2026-11-15-ra-soat-bao-mat/04-qa-kiem-lai.md`). Smoke staging: catalog 200, `/api-auth/` 404, http→https 302, HSTS + nosniff có, đăng nhập sai kiểu 400, adapter `/docs` 404, IPN không khoá 401; Shop/ERP 360 + 1280 dưới CSP thật: 0 lỗi CSP.
  > ⚠️ **Khi lên production:** (1) chạy job `cangca-migrate` image v30 **trước**; (2) deploy API rồi mới Shop; (3) `cangca-api` đang dùng SA mặc định: chuyển sang `cangca-runtime-prod@`, gắn secret `cangca-prod-django-secret-key` + `cangca-prod-internal-token` trong **một lệnh** `--update-secrets` (xoay `INTERNAL_SERVICE_TOKEN` ở API và adapter cùng lúc); (4) job `cangca-ttl`, `cangca-batch-status` còn image v25, đổi image + SA; (5) quyết `DJANGO_ADMIN_ENABLED` (B3) và chặn đường IPN nội bộ từ internet (B11). Chưa kiểm luồng thanh toán sandbox và Google Maps dưới CSP (Maps chờ key).
- **2026-11-25 — SHOP-3-04 tìm địa chỉ VietMap (thay Google Maps) + địa chỉ có cấu trúc STA-01/02 lên staging** (commit `4222c5b`):
  image `api:v31` (Cloud Build), revision `cangca-api-staging-00031-5mq` (rollback: chuyển traffic về `00030-c5f`/v30; migration
  `sales.0024_salesorder_structured_address` chỉ thêm cột nên v30 vẫn chạy, nhưng Shop mới gửi `delivery_address_parts` → rollback API
  thì build lại Shop bản trước). Job `cangca-migrate-staging` đổi sang v31, `Applying sales.0024… OK`. Shop staging build lại trỏ API
  staging, `check-no-mock` xanh, CSP không còn domain Google Maps (còn `storage.googleapis.com`), header noindex. Smoke: site-info
  `address_search_enabled=false` (chưa có key), `POST /api/shop/address-search/` → 503, GET → 405, danh mục hành chính 200.
  Test lô tuần tự 4184 OK; QA lô (Sonnet) APPROVED `04-qa-report-vietmap.md`. **Chưa làm:** `load_shop_content --publish` bỏ qua
  `quyen-rieng-tu` vì trang đã sửa tay trên staging (cùng 12 trang khác) → trang chính sách staging còn đoạn Google; khi bật key thì
  sửa đoạn đó ở màn Nội dung ERP (câu ở `05-phap-ly.md` §1.2c-A) hoặc Duy cho chạy `--overwrite` (ghi đè cả 13 trang). Chưa đặt
  `VIETMAP_API_KEY` (chờ Duy đăng ký). QA tổng (Opus) chạy sau khi có key.
- **2026-12-12 — Tối ưu chi phí lô 1 (TICK-01) lên staging** (commit gộp `main`): image `api:v32`, revision `cangca-api-staging-00032-qmx` (rollback: `00031-5mq`/v31; không migration). Thêm `POST /api/internal/jobs/periodic-tick/`. Smoke staging: không token 401, token sai 401, GET 405, token đúng 200 `{ok:true,cancelled:3}` (dọn 3 đơn thử quá TTL), catalog 200. Test `main` tuần tự 4192 OK. **Production chưa đổi**: chờ Duy duyệt, rồi deploy v32 và đổi đích `cangca-ttl-trigger` sang gọi HTTP kèm header token (giữ Cloud Run Job `cangca-ttl` để quay lại). Cũng 12/12: bật lại 6 lô hàng production + dời hạn staging/production tới 12/06/2027 (AuditLog `reopen_batch_extend_expiry`); đặt ngân sách GCP 300.000 VND/tháng (trước đó 25 VND).
- **2026-12-13 — Production v32 → v33 (Duy duyệt gói (a) + khoá `/admin/`), giữ API ấm**:
  - Migrate production chạy trước bằng job `cangca-migrate` (image v32, SA `cangca-runtime-prod`, secret `cangca-prod-*`), chỉ thêm, v28 vẫn chạy được.
  - **Sự cố ~1–2 phút**: revision `cangca-api-00013-m6p` (v32 + `DJANGO_ADMIN_ENABLED=0`) trả 500 mọi request do middleware
    BR-PQ-19 `reverse("admin:logout")` khi admin không gắn URL. Quay ngay về `00012-cp6`/v28 + adapter `00006-jms`.
  - Tạm chạy v32 không khoá admin (`00014-pw7`) + adapter v5 `00007-2vb`. Sửa lỗi ở `doc/features/2026-12-13-admin-off-500/`
    (QA APPROVED), image `api:v33`: staging `cangca-api-staging-00033-f8l` (cũng khoá admin), production `cangca-api-00015-g6x`
    với `DJANGO_ADMIN_ENABLED=0` (rollback: `00014-pw7`/v32 mở admin). Smoke: site-info/catalog 200, `/admin/` 404, `/api/auth/me/` 401, đăng nhập sai 400, 0 lỗi 5xx.
  - Jobs `cangca-ttl`, `cangca-batch-status` lên v32 + SA `cangca-runtime-prod` + secret. `cangca-ttl-trigger` đổi sang
    **HTTP POST `/api/internal/jobs/periodic-tick/` mỗi 10 phút** (header `X-Internal-Token`, giờ VN) — vừa huỷ đơn quá TTL vừa giữ API ấm; chạy thử 200.
    Quay lại cách cũ: đổi trigger về gọi job `cangca-ttl:run` (job vẫn giữ).
- **2026-12-13 — Logo thật Cá Về**: staging Shop + ERP build từ `main` `8edc771` (logo + màu web xanh logo `#00709E`, `NEXT_PUBLIC_SITE_URL=https://cangca-loc-staging.web.app`).
  Production Shop + ERP build từ nhánh `claude/logo-prod` (`bbb26f0` + 5 commit logo, **không** có màu mới — chờ Duy duyệt màu),
  `NEXT_PUBLIC_SITE_URL=https://cangca-loc.web.app`. Kiểm: e2e general_rules 168/0, full_flow 135/0, ERP 1394 test; Chromium thật 360 + 1280: 0 ảnh vỡ, 0 lỗi console, `og:image` đúng.
- **2026-12-13 — Shop cài được từ link (shop-install-app S1–S7) lên staging** (main `3ee7481`): Shop staging build với
  `NEXT_PUBLIC_PWA_MODE=staging` + `NEXT_PUBLIC_SITE_URL=https://cangca-loc-staging.web.app` (tên app "Cá Về (thử)", màu `#00709E`, biểu tượng logo thật).
  Kiểm: `check-pwa-build --mode staging` XANH; header `/sw.js`, `/offline/`, `/manifest.staging.webmanifest` = `no-cache, max-age=0`, `/brand/*` = `max-age=86400`.
  TL review CẦN SỬA R1 (High, mở cổng lần 2) + R2 → sửa, TL soát lại APPROVED; QA APPROVED (`04-qa-report.md`). Còn: Duy thử máy thật (mục 5 báo cáo QA).
  **Production chưa bật** (build production mặc định `PWA_MODE=off`); gỡ khẩn theo `doc/ops/shop-app-go-khan.md`.
- **2026-12-13 — Shop production lên từ `main` `dcad767` (Duy duyệt): app cài từ link + màu web xanh logo + gói (a) phía Shop**
  (địa chỉ chọn theo danh mục hành chính, VietMap tắt khi chưa có key, header bảo mật Firebase, TD-01..10). Build
  `NEXT_PUBLIC_PWA_MODE=production`, `NEXT_PUBLIC_SITE_URL=https://cangca-loc.web.app`; `check-pwa-build --mode production` XANH.
  Duy chốt bật app trên `cangca-loc.web.app` dù chưa có tên miền thật (đổi miền thì khách cài lại). ERP production giữ bản `claude/logo-prod`.
  Smoke Chromium 360 + 1280: service worker đăng ký, cache chỉ `shop-offline-v1` 2 mục, mất mạng → trang "Bạn đang không có mạng",
  theme `#00709E`, 0 lỗi console/CSP. Quay lại: Firebase console → Hosting `cangca-loc` → Rollback bản trước, rồi chạy gỡ khẩn
  `doc/ops/shop-app-go-khan.md` nếu cần gỡ service worker trên máy khách. Sheet FIX WEB dòng 13 → Xong.
- **2026-12-20 — Menu ERP gọn (EM-1) lên staging** (main `5f2e3c9`): chỉ build lại ERP trỏ API staging, `check-no-mock` xanh, header noindex có, `/reports/` vẫn 200 (trang ẩn khỏi menu, không xoá). Test sau gộp 1403/1403, QA APPROVED (`doc/features/2026-12-20-erp-simple-menu/04-qa-report.md`). Production chưa đổi, chờ Duy. Cùng ngày: dữ liệu staging tạo 4 nhóm Cá, Tôm, Mực bạch tuộc, Cua ghẹ và chuyển 6 món theo production (job `cangca-migrate-staging`, `manage.py shell -c`, AuditLog hệ thống `create_itemgroup`/`update_item`); nhóm demo "Hải sản" còn, 0 món.
- **2026-12-20 — Thanh cài app trên cùng + `/install-app/` (IT-1, IT-2) lên Shop staging** (main `0276e16`): build `NEXT_PUBLIC_PWA_MODE=staging`, `NEXT_PUBLIC_SITE_URL=https://cangca-loc-staging.web.app`; `check-pwa-build --mode staging`, `check-no-mock` xanh, không còn `localhost`; Chromium 390 px UA iPhone: 6 món, 4 nhóm, thanh cài hiện, `/install-app/` 200 + noindex, 0 lỗi console. QA APPROVED (`doc/features/2026-12-20-shop-install-topbar/04-qa-report.md`). **Sự cố cùng lúc (~19:00):** lần build đầu lỗi `next/font` nhưng chuỗi lệnh vẫn chạy `firebase deploy`, đẩy thư mục `out/` cũ (build `API_BASE=http://localhost:8000`) lên staging vài phút; đã build lại và deploy đè. Bài học: deploy Shop/ERP chỉ chạy sau `set -e`, xoá `out/ .next/` trước khi build, và chặn khi `out/` còn `localhost`.
- **2026-12-20 — Nhớ người nhận (RC-1) lên Shop staging** (main `7444888`, cùng bản với IT-1/IT-2): build sạch (`set -e`, xoá `out/ .next/`), `check-pwa-build --mode staging`, `check-no-mock` xanh, không `localhost`, có API staging. Test sau gộp: saved-recipients 72/72, install-prompt 96/96, e2e saved_recipients 49/0. Production Shop **không** được build từ `main` khi AC11 (đoạn chính sách mục 5) chưa nạp CMS; nếu cần lên trước thì build từ `ccaa424` (chưa có RC-1).
- **2026-12-20 — Production: menu ERP gọn (EM-1) + thanh cài app (IT-1, IT-2)** (Duy 20/12: "tổng đạt thì deploy"; QA tổng Opus APPROVED `doc/features/2026-12-20-shop-install-topbar/04-qa-report-tong.md`, 35/36 AC, chỉ RC-1-AC11 chặn). ERP build từ main `8da9edb` trỏ API production. **Shop build từ `ccaa424`** (worktree tạm, chưa có RC-1, kiểm `out/` không có `shop_saved_recipients_v1`), `NEXT_PUBLIC_PWA_MODE=production`, `NEXT_PUBLIC_SITE_URL=https://cangca-loc.web.app`; `check-pwa-build --mode production`, `check-no-mock` xanh, không `localhost`/API staging. Backend không đổi. Smoke Chromium 390 px UA iPhone: 6 món, thanh cài hiện, `/install-app/` 200, 0 lỗi console; ERP 200; catalog 200. **Lần build Shop production kế tiếp từ `main` sẽ kéo theo RC-1**: phải nạp đoạn chính sách AC11 trước (hoặc build lại từ bản chưa có RC-1). Rollback Shop: build lại từ `482ee7d`.
- **2026-12-20 — Production: nhớ người nhận (RC-1) + trang Quyền riêng tư mục 5 (RC-1-AC11)** (Duy duyệt câu chữ 20/12, main `b71f0da`):
  trang `quyen-rieng-tu` đã sửa tay trên CMS nên **không** chạy `load_shop_content` (sẽ bỏ qua hoặc `--overwrite` đè 13 trang). Thay bằng
  script `manage.py shell -c` chỉ thay các khối giữa tiêu đề mục 5 và mục 6 bằng đoạn memo `05-phap-ly.md` §4 (`lines_to_blocks`), dừng
  nếu trang có bản nháp chưa đăng, chạy lại không đổi gì; `save_draft` + `publish_entry` (EntryVersion + AuditLog). Thử khô rồi chạy thật
  qua job `cangca-migrate-staging` (trang lên bản 4) và `cangca-migrate` (bản 2). Cảnh báo đăng duy nhất: `phone_like` ở hotline mục 7 có sẵn.
  Job trả về args mặc định `manage.py,migrate,--noinput`. Backend không đổi (`api:v33`; job production vẫn image v32 như trước).
  Shop production build từ `b71f0da` (`set -e`, xoá `out/ .next/`, `check-pwa-build --mode production` + `check-no-mock` xanh, không
  localhost/staging, test nhớ người nhận 72/72), deploy `cangca-loc`. Smoke: ô "Nhớ thông tin người nhận…" ở `/shop/checkout/`, trang
  chính sách có đoạn mới, thanh cài app trên iPhone, 0 lỗi console, không cuộn ngang 360. Rollback Shop: build lại `ccaa424`; trang
  chính sách: khôi phục bản trước ở màn Nội dung ERP (lịch sử phiên bản).
- **2026-12-20 — Trả nợ Low LD-1…LD-5 lên staging rồi production** (Duy 20/12 "nợ gì làm hết"; QA lô APPROVED vòng 2, QA tổng Opus
  APPROVED `doc/features/2026-12-20-low-debt-cleanup/04-qa-report-tong.md`): chỉ Shop + ERP, backend không đổi (`api:v33`).
  Staging build từ `0357f88`, production từ `11dda40` (`set -e`, xoá `out/ .next/`, `check-pwa-build` + `check-no-mock` xanh, không
  localhost/staging). Smoke production: iPhone giả lập `/shop/` có chừa chỗ thanh (`data-install-prompt=reserve`), bấm X `scrollY` 0,
  form đặt hàng có ô nhớ + `aria-describedby`, 0 lỗi console, ERP và catalog 200. Rollback: build lại Shop `b71f0da`, ERP `8da9edb`.
  QA tổng để 4 đơn thử staging cho TTL tự huỷ. Venv `backend/.venv` ở checkout chính là Django 5.1 (requirements 5.2.18): e2e cần venv dựng lại.
- **2026-12-21 — Production: nút "Cài đặt" (LD-6) + `/install-app/` 2 thẻ iPhone (Safari) / Android (Chrome) (LD-7)** (Duy 20/12 tối duyệt hết;
  QA tổng Opus APPROVED 173/173 `doc/features/2026-12-20-low-debt-cleanup/04-qa-report-tong-ld67.md`). Chỉ Shop, build từ `159573e` (frontend như
  `020e2f8`), `check-pwa-build --mode production` + `check-no-mock` xanh, không localhost/staging. Smoke: iPhone 13 nút "Cài đặt", thẻ mở sẵn
  iPhone; Pixel 7 mở sẵn Android; 0 lỗi console. Rollback: build lại Shop `11dda40`. Ghi nhận Low: Safari iOS 26 phải bấm ⋯ trước Chia sẻ;
  nút Zalo nổi đè chữ bước 3 ở 320 px (có từ trước).
- **2026-12-24 — Đợt danh mục CR-1…CR-13 + App ERP EI-1 lên staging rồi production** (Duy 24/12 "làm nốt rồi lên thật"; QA tổng Opus
  APPROVED `doc/features/2026-12-12-shop-category-rename/04-qa-report-tong.md`). Image `api:v34` (main `9a7a65a`). Migrate catalog 0011–0014,
  sales 0025 trên `cangca_staging` rồi `postgres` (job `cangca-migrate-staging`, `cangca-migrate` nay dùng v34). Staging `cangca-api-staging-00034-8g7`;
  production `cangca-api-00016-rsh`. **Lưu ý:** traffic production trước đó ghim cứng revision `00015-g6x` nên deploy mới không nhận traffic; đã chạy
  `update-traffic --to-latest` (rollback: `update-traffic --to-revisions cangca-api-00015-g6x=100`, image v33). Shop production `--mode production`,
  ERP staging `--mode staging` (app "Cá Về Quản lý (thử)"), ERP production **cờ cài app tắt** (`--mode off`) chờ Duy thử máy thật. Staging có tài khoản
  Chủ thử `qa_owner_staging` (mật khẩu ở secret `cangca-staging-qa-owner-password`, SA `cangca-runtime-staging` được đọc) và dữ liệu giả lô F (nhóm
  mới, 4 hũ "(mẫu)", lô `NT-MUC-TP-261224-27455`, 2 kỳ khuyến mãi tới 31/12). Production: cây danh mục mới chưa dựng (Lộc dựng bằng tài khoản Chủ,
  CR-13-AC9/AC10); CMS câu chữ E2 chưa nạp (trang đã sửa tay, chờ Lộc xác nhận `06-marketing.md`; nên thêm mục Hot deal ở Chính sách thanh toán
  trước khi chạy khuyến mãi thật).
- **2026-12-24 tối — Bật cài app ERP production (EI-1)** (Duy: "golive hết đi"). ERP build `NEXT_PUBLIC_PWA_MODE=production` từ main `f01944d`,
  `check-pwa-build --mode production` + `check-no-mock` xanh, không còn URL staging/localhost. Manifest "Cá Về Quản lý" / "CV Quản lý", `/sw.js` no-cache.
  Rollback: build lại vắng cờ (`--mode off`); gỡ khẩn lớp chạy nền trên máy đã cài theo mục cờ ERP ở trên (`scripts/sw-kill.js`).
- **2026-12-25 — Đăng tài liệu HDSD lên ERP `/guide/` (HD-1, HD-2)** (Duy: "đẩy cái html này lên 1 đường dẫn của prod cave").
  `scripts/guide_doc/publish_guide.py`: production chép phiên bản `1085c887e2905949` → phát hành `ea70a2d262ef1df9`
  (391 file thêm), staging chép `15705546a15803a6` → `c4c2b9b1bb3aba53`. Kiểm: `/guide/`, ảnh, PDF 200; `/`, `/login/`,
  `/offline/`, `/sw.js`, manifest vẫn 200; CSP + `X-Robots-Tag: noindex` giữ. Rollback: Firebase Hosting → Rollback về
  phiên bản cũ ở trên.
- **2026-12-25 — HD-2 mục "Hướng dẫn sử dụng" lên ERP staging** (main `6d337d2`): build `NEXT_PUBLIC_PWA_MODE=staging`, `check-no-mock` + `check-pwa-build --mode staging` xanh, không `localhost`. Đăng lại `/guide/` bằng `publish_guide.py --site cangca-erp-staging` (phiên bản `29927a978a585c4b`); `/guide/`, ảnh, `/`, `/login/`, `/sw.js` 200. Production chưa đổi, chờ Duy.
- **2026-12-25 — PRODUCTION: HD-2 mục "Hướng dẫn sử dụng" trong ERP** (Duy: "lên prod"; main `2b36f0a`, ERP chỉ đổi HD-2 so với bản 24/12). Build `NEXT_PUBLIC_PWA_MODE=production` trỏ API production, `check-no-mock` + `check-pwa-build --mode production` xanh, không `localhost`/API staging; deploy `cangca-erp` (phiên bản `19a376eedfa79e8f`), rồi đăng lại `/guide/` (`1651d0c460fa64a7`). Kiểm: `/guide/`, ảnh, PDF, `/`, `/login/`, `/offline/`, `/sw.js`, manifest 200; header CSP + noindex còn; chunk build có liên kết `/guide/`. Rollback: Firebase Hosting `cangca-erp` → phiên bản `ea70a2d262ef1df9` (ERP cũ + `/guide/`).
- **2026-12-27 — HD-3 Câu hỏi thường gặp lên `/guide/`** (main `2b841400`, QA APPROVED vòng 2): dựng `render_doc.py --ports 84` (24 câu, 7 nhóm, neo `#faq`, PDF 240 trang), chép vào `~/Documents/CaVe-HDSD/` (bản cũ giữ ở `~/Documents/CaVe-HDSD.bak-20261227`), đăng `publish_guide.py` staging (rollback `29927a978a585c4b`) rồi production (rollback `1651d0c460fa64a7`). `/guide/` 200, có `id="faq"`; ERP `/` 200. Không deploy lại ERP.
- **2026-12-27 — OS-1 tạm ngưng nhận đơn + OS-2 giữ đơn chuyển thiếu lên staging** (main `82472b7a`, QA APPROVED `doc/features/2026-12-27-shop-pause-underpaid-hold/04-qa-report.md`): image `api:v35` (Cloud Build), revision `cangca-api-staging-00035-pm7` (rollback: chuyển traffic về `00034-8g7`/v34 kèm build lại Shop + ERP bản trước; 2 migration chỉ thêm bảng `ShopOrderingStatus` và cấp quyền `pause_shop_ordering` nên v34 vẫn chạy). Job `cangca-migrate-staging` đổi sang v35: `Applying sales.0026… OK`, `sales.0027… OK`. Test bản gộp 4372 OK, CI Postgres xanh. Shop + ERP staging build lại (`NEXT_PUBLIC_PWA_MODE=staging`, lần build ERP đầu lỗi tải font Google, build lại đạt), `check-no-mock` + `check-pwa-build --mode staging` xanh, không `localhost`. Đăng lại `/guide/` ERP staging. Smoke: `/api/shop/ordering-status/` 200 `{paused:false}` + `Cache-Control: no-store`; pause không token 401; site-info, catalog 200; Shop `/`, checkout, ERP `/`, `/guide/` 200; noindex có. **Production chưa đổi** (chờ Duy, QA tổng Opus trước).
- **2026-12-28 — CV-1 tick chạy quá hạn gọi xác nhận + OS-2 sửa nhỏ N1, N5 lên staging** (main `63bf21c7`, QA APPROVED `doc/features/2026-12-28-tick-confirmation/04-qa-report.md`): image `api:v36`, revision `cangca-api-staging-00036-dx7` (rollback: traffic về `00035-pm7`/v35; không migration mới). Test bản gộp 4383 OK, CI Postgres xanh. Shop staging build lại, `check-no-mock` + `check-pwa-build --mode staging` xanh, chữ `localhost` chỉ có trong polyfill phân tích URL. Smoke: gọi tay `periodic-tick` staging bằng token nội bộ: `{cancelled:15, escalated:0, auto_cancelled:0, blocked:0, confirmation_ok:true}` (15 là đơn thử cũ vì staging chưa có lịch TTL); không token 401; ordering-status, catalog 200; Shop `/shop/` 200. ERP không đổi nên không build lại. **Production chưa đổi** (chờ Duy). Ghi chú: staging vẫn chưa có Cloud Scheduler gọi tick (G1 QA tổng 27/12).
- **2026-12-28 — S4, S10 cổng chỉ xem cho đội trực osin lên staging** (main `1fb66043`, QA APPROVED `doc/features/2026-12-28-watch-portal/04-qa-report.md`): image `api:v37` (2 migration chỉ thêm chỉ mục `sales.0028`, `delivery.0012`, job `cangca-migrate-staging` v37 OK), revision `cangca-api-staging-00039-csm` (rollback: traffic về `00036-dx7`/v36; chỉ mục thừa không ảnh hưởng v36). Biến mới trên API staging: `OSIN_PORTAL_ENV=staging`, `OSIN_PORTAL_KEY_SHA256` (băm mã staging; mã gốc điều phối giữ ngoài repo, chưa giao nhà máy), `APP_VERSION=v37`, `SHOP_EXPECTED_VERSION=v37`, `OSIN_PORTAL_ADAPTER_HEALTHZ_URL=<adapter staging>/health`. Adapter `adapter:v6` thêm `GET /health` (Cloud Run chặn `/healthz` trên `*.run.app`), revision `cangca-adapter-staging-00005-cx7` (rollback `00004`/v5); IPN không khoá vẫn 401. Shop staging build lại kèm `SHOP_RELEASE_VERSION=v37 node scripts/write-version.mjs`: `/version.json` 200 `{"version":"v37"}`, `Cache-Control: no-cache, max-age=0` (URL trơn có thể còn trang 404 CDN cache tới 1 giờ sau lần gọi trước khi có file; nhà máy nên gọi kèm `?t=`). QA: p95 mọi view ≤ 150 ms, sai mã 401, POST 405, view lạ 404, 3 view chưa làm 501. **Production chưa đổi** (chờ Duy).
- **2026-12-28 — HD-4 tài liệu tạm ngưng nhận đơn + đơn chuyển thiếu, chỉ đăng `/guide/` ERP staging** (main `c2ef4b47`, QA APPROVED `doc/features/2026-12-28-hdsd-os/04-qa-report.md`): `publish_guide.py --site cangca-erp-staging --src /tmp/cave-hdsd-hd4-qa`, 241 file, rollback version `e32b92c0b9b892c6`. Bản dựng giữ ở `~/Documents/CaVe-HDSD-HD4-cho-production` (**không** chép vào `~/Documents/CaVe-HDSD` tới khi OS-1, OS-2 lên production; lúc đó chép đè rồi đăng `--site cangca-erp`). `/guide/` production chưa đổi.
- **2027-01-01 — PRODUCTION: Shop chạy trên tên miền `cavehaisan.vn`** (Duy: "production nhé làm hết", DNS "giống keolaigiamhom").
  DNS: 3 bản ghi (A `@` `199.36.158.100`, TXT `@` `hosting-site=cangca-loc`, CNAME `www` → `cangca-loc.web.app.`) có ở cả PA và zone
  Cloudflare (gói Free, **DNS only / mây xám**, không proxy để Firebase tự cấp SSL); nameserver ở PA đổi sang `hazel.ns.cloudflare.com`,
  `sterling.ns.cloudflare.com` (VNNIC cập nhật chậm, hai bên trả cùng bản ghi nên không gián đoạn). Firebase custom domain apex + `www`
  (redirect 301 về apex) HOST/OWNERSHIP/CERT ACTIVE, chứng chỉ Google Trust Services hạn 27/03/2027 (Firebase tự gia hạn).
  API production `api:v34` không đổi image: revision `cangca-api-00017-gx6` thêm `https://cavehaisan.vn`, `https://www.cavehaisan.vn`
  vào `CORS_ALLOWED_ORIGINS`/`CSRF_TRUSTED_ORIGINS` (giữ miền cũ), revision `cangca-api-00019-s4b` đổi `SHOP_BASE_URL=https://cavehaisan.vn`
  (link quay về SePay). Shop build từ **`9a7a65a`** (đúng bản prod 24/12, KHÔNG từ main vì main có OS-1/OS-2 cần API v35+) với
  `NEXT_PUBLIC_SITE_URL=https://cavehaisan.vn`, `NEXT_PUBLIC_PWA_MODE=production`; `check-no-mock`, `check-pwa-build --mode production` xanh,
  không API staging (chữ `localhost` duy nhất nằm trong polyfill URL của Next). Kiểm: `/`, `/shop/`, `/install-app/`, `/about/`, manifest 200;
  catalog tải được trên `cavehaisan.vn` (Chrome), `cangca-loc.web.app` vẫn 200; CORS từ miền lạ bị chặn. SePay: IPN vẫn trỏ adapter production,
  cổng không có ô khai báo tên miền nên không đổi. Khách đã cài app từ `cangca-loc.web.app` giữ app cũ (đổi miền = cài lại).
  Rollback: Shop → phiên bản Hosting `1d8942937cd45651`; `SHOP_BASE_URL=https://cangca-loc.web.app` (CORS thêm miền không cần gỡ).
- **2027-01-01 — LT-1 chịu tải trên staging**: tạm nới 6 giới hạn theo IP (`THROTTLE_SHOP_*`, `SHOP_MAX_OPEN_ORDERS_PER_IP`) ở revision
  `cangca-api-staging-00040-jh6` cho 1 máy bắn 200+ đơn, đã gỡ trả mặc định ở `cangca-api-staging-00041-wtd`. Báo cáo:
  `doc/features/2027-01-01-load-test/04-qa-report.md`.
- **2027-01-01 tối — PRODUCTION: đợt 28/12 (OS-1, OS-2, CV-1, S4, S10, HD-4) + LT-2** (Duy: "28/12 ổn hết thì build prod luôn"; QA tổng Opus
  APPROVED `doc/features/2027-01-01-load-test/04-qa-report-tong.md`, main `92fef2cd`). Image `api:v38` + `adapter:v7` (Cloud Build). Migrate
  `cangca-migrate` (đổi image v34 → v38, execution `cangca-migrate-tglr4`): `sales.0026`, `0027`, `0028`, `delivery.0012` OK (chỉ thêm bảng/quyền/chỉ mục).
  API revision `cangca-api-00020-n2z` (env thêm `APP_VERSION=v38`, `SHOP_EXPECTED_VERSION=v38`; **không** đặt `OSIN_PORTAL_*` nên cổng osin tắt
  trên production cho tới khi giao mã), rollback `update-traffic --to-revisions cangca-api-00019-s4b=100` (v34; migration chỉ thêm nên v34 vẫn chạy).
  Adapter `cangca-adapter-00008-qq2` (traffic đang ghim bản cũ, đã `update-traffic --to-latest`), rollback `cangca-adapter-00007-2vb` (v5);
  `/health` 200, IPN không khoá 401. Gunicorn giữ sync 3 (gthread đo không lợi, `04-qa-report.md`). Shop build từ `92fef2cd`
  `NEXT_PUBLIC_SITE_URL=https://cavehaisan.vn`, `SHOP_RELEASE_VERSION=v38` (`/version.json` = v38), rollback Hosting `cangca-loc` → `44cc450007ab1d7d`.
  ERP build `--mode production`, rollback Hosting `cangca-erp` → `e301f0f5b367c59b` (bản có `/guide/` cũ); `/guide/` đăng lại bản HD-4
  (`~/Documents/CaVe-HDSD` thay bằng `CaVe-HDSD-HD4-cho-production`, bản cũ giữ ở `CaVe-HDSD.bak-20270101-2329`) bằng
  `TOKEN=… SSL_CERT_FILE=<certifi> backend/.venv/bin/python -u scripts/guide_doc/publish_guide.py --site cangca-erp` (python hệ thống lỗi SSL),
  phát hành có rollback `f2f17854f1e86774`. Cả 2 build `check-no-mock` + `check-pwa-build --mode production` xanh, không API staging
  (`localhost` chỉ trong polyfill/linkify). Smoke: Shop `cavehaisan.vn` `/`, `/shop/`, giỏ, `/shop/checkout/`, tra đơn, `/install-app/` 200, thêm
  món vào giỏ và mở màn đặt hàng trên Chrome 0 lỗi console (không đặt đơn thật); catalog 7 món, không khoá giá vốn; `ordering-status`
  `{paused:false}`; tick không token 401; ERP `/`, `/login/`, `/guide/` 200 (có mục "Tạm ngưng nhận đơn"); 0 lỗi 5xx sau deploy.
  Chưa đổi: job `cangca-batch-status` vẫn image cũ (chỉ cập nhật trạng thái lô, schema chỉ thêm nên không vỡ).
