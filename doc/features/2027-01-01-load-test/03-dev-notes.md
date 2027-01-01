# Ghi chú phát triển BE — LT-2 sửa sau chịu tải

```mermaid
flowchart TD
  A["Khách đặt đơn trên cửa hàng"] --> B["Tính trước các lô hàng theo hạn dùng"]
  B --> C["Gom cùng lô và khoá theo thứ tự cố định"]
  C --> D{"Khoá dữ liệu bị kẹt chéo?"}
  D -- "không" --> E["Giữ chỗ và tạo dòng đơn theo đúng giỏ"]
  D -- "có, lần đầu" --> F["Hoàn tác sạch và thử lại một lần"]
  F --> D
  D -- "vẫn kẹt lần hai" --> G["Trả lời bận tạm thời để khách bấm lại"]
  H["Cổng thanh toán báo tiền về"] --> I{"Máy chủ chính báo quá tải tạm thời?"}
  I -- "có" --> J["Chờ giãn cách ngắn rồi gửi lại"]
  I -- "không" --> K["Ghi nhận thanh toán cho đơn"]
```

## 1. Phạm vi và file đã sửa

- `backend/apps/sales/orders/services.py`:
  - **LT-2-AC1 (B1 — triệt deadlock tạo đơn, `BR-BH-02`, `BR-BH-05`, `BR-BH-07`, `BR-BH-24`):** trong `create_order`, gom nhu cầu theo từng mặt hàng thành phần (kể cả món lẻ đi chung với combo cùng thành phần), tính trước toàn bộ phân bổ FEFO qua `batches.allocate_fefo`, gom lượng cần giữ trên cùng một lô của nhiều dòng, rồi gọi `batches.reserve` theo **thứ tự cố định `Batch.pk` tăng dần** (mỗi lô chỉ khoá và cập nhật một lần duy nhất trong giao dịch). Sau khi giữ chỗ xong mới chèn `SalesOrderLine` theo đúng thứ tự giỏ hàng và `SalesOrderLineBatch` kèm ảnh chụp `unit_cost = landed_unit_cost` từ bản ghi lô vừa khoá. Khi thiếu tồn dưới khoá, hoàn tác cả đơn và trả `OutOfStockError` chỉ chứa `item_code` và `stock_level` (`out` | `short`), không lộ mã lô hay số kg.
  - **LT-2-AC2 (B1 dự phòng):** bọc giao dịch tạo đơn trong vòng thử lại tối đa 1 lần (`MAX_DEADLOCK_RETRIES = 1`) khi bắt được `django.db.OperationalError` có mã SQLSTATE `40P01` (đọc cả `sqlstate` của `psycopg.errors.DeadlockDetected` lẫn thuộc tính `pgcode`). Trong giao dịch không có tác dụng phụ ngoài DB nên hoàn tác an toàn. Nếu lần thử lại vẫn gặp `40P01`, ném `BusinessError(code="ORDER_BUSY")` để tầng API trả HTTP `400` có mã thay vì lỗi `500` thô; các `OperationalError` khác không phải `40P01` được giữ nguyên không thử lại.
- `backend/apps/inventory/batches/services.py`: cập nhật tài liệu hàm `reserve` ghi rõ quy ước gọi giữ chỗ nhiều lô theo thứ tự `Batch.pk` tăng dần.
- `backend/config/log_redaction.py` (mới) & `backend/config/settings.py`:
  - **LT-2-AC3 (B3 — ghi vết lỗi 500 trên Cloud Run + che dữ liệu khách trong traceback, bất biến 9):** thêm cấu hình `LOGGING` với hai handler `logging.StreamHandler` xuất ra `sys.stderr`: `request_console` ở mức `ERROR` cho `django.request` (ghi traceback lỗi 500, không in 4xx mức `WARNING` ra `stderr`) và `console` ở mức `WARNING` cho logger gốc `root` (kèm bộ lọc `exclude_django_request` để không in đôi khi `django.request` lan truyền `propagate=True` lên `root` cho các bộ test bảo mật quét PII). Cả hai handler đều gắn `config.log_redaction.PiiRedactionFilter` định dạng trước thông điệp và `exc_text`/traceback rồi che mọi dòng `DETAIL:...` của Postgres thành `DETAIL: <đã che>`, chuỗi email thành `<email>` và dãy số kiểu SĐT VN (`0` hoặc `+84` kèm 8–10 chữ số) thành `<sđt>`, giữ nguyên tên lớp ngoại lệ và dòng `file:line` của traceback. Dùng `logging.Formatter` chuẩn, tuyệt đối không dùng `ExceptionReporter`, không ghi `request.data`, header, body hay biến cục bộ. Gắn bộ lọc `CallbackFilter` kiểm `not settings.TESTING` đứng đầu trên cả hai handler để khi chạy `manage.py test` không gây ồn trên `stderr`.
- `backend/Dockerfile`:
  - **LT-2-AC4 (giữ gunicorn `sync` sau đo đạc thực tế trên staging):** trả lệnh khởi chạy về worker `sync` mặc định của Gunicorn với `--workers ${GUNICORN_WORKERS:-3}` (bỏ `--worker-class gthread` và `--threads`). Lý do (xem số đo tại `doc/features/2027-01-01-load-test/04-qa-report.md` mục *"Chạy lại với gthread 3x2"*): đo thật trên staging cho thấy `gthread` 3×2 không tăng trần thông lượng (vẫn ~125 đơn/phút), độ trễ p95 ở bậc 160 đơn/phút tệ hơn (`2,76 s` so với `1,37 s` của `sync`) và làm tăng tranh chấp/deadlock trên DB.
- `adapter/app/main.py`:
  - **LT-2-AC5 (adapter thử lại khi gặp HTTP 429):** trong `_forward_to_django`, không dừng sớm khi Django/Cloud Run trả HTTP `429` mà coi như lỗi tạm thời giống `5xx`/lỗi mạng, thử lại tối đa `django_request_retries` lần kèm chờ giãn cách cấp số nhân `asyncio.sleep(0.5 * 2**(attempt - 1))` giữa các lần thử (không chờ thêm sau lần thất bại cuối cùng).
- Kiểm thử:
  - `backend/apps/sales/orders/tests/test_order_deadlock_and_logging.py` (mới): kiểm thứ tự khoá `Batch.pk` tăng dần khi đảo giỏ, gom cùng lô giữa dòng lẻ và combo giữ chuẩn FEFO, test đua 2 luồng thật trên PostgreSQL (`TransactionTestCase` + `skipUnless`), test thử lại deadlock `40P01` 1 lần và trả `400 ORDER_BUSY` khi lỗi 2 lần liên tiếp, test `LOGGING` ghi traceback lỗi 500 không rò PII/header/body/biến cục bộ và im lặng khi `TESTING=True`.
  - `backend/apps/sales/orders/tests/test_shop_create.py`: cập nhật kỳ vọng dòng thua đua trong `test_reservation_race_loser_gets_out_of_stock_and_rolls_back` khớp với thứ tự gọi `reserve` theo `Batch.pk` tăng dần (lô `pk` nhỏ giữ chỗ trước và được hoàn tác sạch khi lô `pk` lớn thua đua).
  - `adapter/tests/test_ipn.py`: thêm 2 ca pytest cho kịch bản Django trả `429` rồi `200` (thử lại có giãn cách, thành công) và `429` hết số lần thử (giãn cách tăng dần, trả `502`).

## 2. Contract và bất biến

- **Không thêm package, không tạo migration, không đổi URL hay schema API hiện hành.**
- Mã lỗi nghiệp vụ dự phòng khi deadlock lặp lại sau 1 lần thử lại (LT-2-AC2) tại `POST /api/shop/orders/` (qua `apps.common.api.exception_handler` + `NoStoreMixin`):
  - HTTP `400 Bad Request` (`Cache-Control: no-store`)
  - JSON mẫu:
    ```json
    {
      "detail": "Hệ thống đang xử lý nhiều đơn cùng lúc. Vui lòng thử lại.",
      "code": "ORDER_BUSY"
    }
    ```
  - Lưu ý: không dùng HTTP `409` vì giao diện thanh toán Shop hiện tại (`CheckoutScreen.tsx`) đang gộp `status === 409` vào nhánh chính sách quyền riêng tư vừa đổi (`POLICY_CHANGED`). Với HTTP `400` + `ORDER_BUSY`, giao diện giữ nguyên form khách đã nhập (cùng `client_request_id`) và hiện thông báo mời bấm đặt lại.
- **Bất biến 1 (không rò giá vốn)** và **Bất biến 9 (không rò dữ liệu cá nhân khách):** mọi thông điệp lỗi và dòng log mới chỉ ghi sự kiện kỹ thuật tĩnh hoặc mã đơn, không chứa giá vốn, mã lô, số kg tồn, tên, SĐT, địa chỉ, header xác thực hay thân request.

## 3. Quyết định cấu hình Gunicorn `sync`, kết nối DB và rà soát an toàn luồng (LT-2-AC4)

### 3.1. Lý do giữ Gunicorn `sync` và công thức kết nối cơ sở dữ liệu

Theo số đo thực tế trên staging tại `doc/features/2027-01-01-load-test/04-qa-report.md` (mục *"Chạy lại với gthread 3x2"*):
- Chuyển sang `gthread` 3×2 **không làm tăng trần thông lượng** (vẫn dừng quanh ~125 đơn/phút).
- Độ trễ p95 ở bậc 160 đơn/phút **tệ hơn rõ rệt** (`2,76 s` so với `1,37 s` khi chạy `sync` 3 worker), đồng thời nhiều luồng cùng tranh khoá trong một thời điểm làm tăng tỉ lệ va chạm/deadlock trên DB.
- Do đó `backend/Dockerfile` giữ nguyên kiểu worker `sync` mặc định, chỉ đọc biến môi trường `--workers ${GUNICORN_WORKERS:-3}` (mặc định 3 worker).

Với Django `CONN_MAX_AGE = 600` (`backend/config/settings.py:113`) và worker `sync`, mỗi worker process giữ tối đa 1 kết nối PostgreSQL:

```text
Số kết nối DB tối đa = GUNICORN_WORKERS × số instance Cloud Run
```

- Mặc định `GUNICORN_WORKERS = 3` → **3 kết nối / instance**.
- Khi Cloud Run đặt `maxScale = 2` (hoặc `3`): tổng kết nối là `3 × 2 = 6` (hoặc `3 × 3 = 9`), nằm an toàn dưới trần **~15 kết nối / DB** của Supabase session pooler (vẫn còn dư biên cho Cloud Run Job định kỳ `periodic-tick` / `migrate`).

### 3.2. Tư liệu rà soát an toàn luồng (`backend/`)

Kết quả quét AST toàn bộ `backend/config/` và `backend/apps/` (lưu lại làm tư liệu kỹ thuật nếu sau này cân nhắc mô hình đa luồng hoặc bật `AI_ENABLED=1`):

| Hạng mục / File | Hiện trạng trong mã nguồn | Kết luận an toàn luồng (`gthread`) |
|---|---|---|
| Kết nối DB (`django.db.connections`, `django/db/utils.py:138-145`) | `ConnectionHandler` có `thread_critical = True` (thread-local). Mỗi thread giữ connection và transaction riêng. | **An toàn.** Không chia sẻ kết nối/giao dịch giữa các thread. |
| Bộ đếm giới hạn tần suất (`apps/common/throttling.py:18-47`, `config/settings.py:215-223`) | DRF `APIView.get_throttles()` khởi tạo instance throttle mới cho mỗi request; backend lưu trữ là `DatabaseCache` trong Postgres (đi qua kết nối DB thread-local). | **An toàn.** (Đọc-ghi bộ đếm không khoá dòng là thiết kế hiện có, mức Low đã ghi ở báo cáo LT-1). |
| DRF View / ViewSet / Serializer (`apps/sales/orders/api.py:179-184`, v.v.) | Django `View.as_view()` tạo instance mới của View/ViewSet trên mỗi request, nên việc gán `self.queryset_filters`, `self.customer_outside_scope` chỉ nằm trong phạm vi 1 request/1 thread. Không có dict/list mutable dùng chung ở cấp class bị sửa lúc chạy. | **An toàn.** |
| Middleware Admin (`apps/accounts/auth/middleware.py:25-65`) | Middleware chỉ tạo 1 instance cho mỗi worker, `self.get_response` chỉ đọc. Dict cấp module `_admin_urls_cache` chỉ nạp lười 1 khoá `"value"` chứa tuple bất biến `(str, frozenset, str)` hoặc `None` từ URLconf tĩnh (hai luồng đua lần đầu cùng tính ra kết quả y hệt; `.clear()` chỉ chạy qua signal `setting_changed` trong test). | **An toàn.** |
| Đăng ký hướng dẫn chứng từ (`apps/common/guidance/api.py:18-50`) | `_PROVIDERS` nạp lười qua `import_module` (Python có khoá import theo module); mỗi module đăng ký hàm tĩnh bất biến theo `doc_type`, không đổi theo dữ liệu request. | **An toàn.** |
| Danh mục hành chính & nhãn model AI (`apps/common/administrative_units/catalog.py:33-79`, `apps/ai/actions/targets.py:33-39`) | Dùng `@functools.lru_cache` (cài bằng C trong CPython, có `RLock` nội bộ). Dữ liệu tĩnh đọc 1 lần; các hàm công khai `provinces()`, `districts()`, `wards()` đều bọc `sorted(...)` / `list(...)` trả bản sao mới cho caller. | **An toàn.** |
| Khoá trùng tên nhà cung cấp (`apps/purchasing/receipts/supplier_services.py:20-40`) | Trên PostgreSQL dùng `pg_advisory_xact_lock` theo giao dịch DB; trên SQLite dev/test dùng `threading.RLock()` cấp module. | **An toàn.** |
| Lưu ảnh mặt hàng GCS (`apps/catalog/images/storage.py:57-73`) và tra địa chỉ (`apps/common/address_search/`) | Tạo `gcs_storage.Client()` / gọi HTTP cục bộ bên trong từng lời gọi hàm, không chia sẻ client/session toàn cục giữa các luồng. | **An toàn.** |
| Trạng thái nhận đơn Shop (`apps/sales/shop_ordering/services.py:37-57`) | Không dùng cache bộ nhớ trong tiến trình; đọc/khoá trực tiếp dòng singleton `pk=1` trong DB. | **An toàn.** |
| Sổ đăng ký lệnh AI (`apps/ai/registry/discovery.py:100-118`) | `CommandRegistry.get_instance()` gán `cls._instance = cls()` trước khi chạy xong `cls._instance.build()` không có `Lock`. Trên staging/production hiện tại `AI_ENABLED=0` nên nhánh này không chạy. | **An toàn với cấu hình hiện tại (`AI_ENABLED=0`).** Ghi nợ nhỏ: trước khi bật `AI_ENABLED=1` trên môi trường đa luồng, nên dựng xong `inst.build()` rồi mới gán `cls._instance = inst` dưới `threading.Lock`. |

## 4. API thư viện ngoài đã đối chiếu mã nguồn

- `django/db/transaction.py:182-314`, `:316-324`: `transaction.atomic()` hoàn tác giao dịch/savepoint và đặt lại trạng thái kết nối khi khối `with` thoát do `OperationalError`.
- `django/db/utils.py:33-34`, `:70-92`: `OperationalError` và `DatabaseErrorWrapper.__exit__` bọc ngoại lệ của driver DB qua `raise dj_exc_value ... from exc_value` (`__cause__`).
- `psycopg/errors.py:267`, `:333-339`, `:1296-1298`: `psycopg.errors.DeadlockDetected` kế thừa `psycopg.errors.OperationalError`, gắn `sqlstate = '40P01'`.
- `django/utils/log.py:67-77`, `:152-166`, `:217-262` và `django/core/handlers/exception.py:139-151`: `configure_logging`, `CallbackFilter`, và cách `response_for_exception` gọi `log_response` trên logger `django.request` ở mức `error` kèm `exc_info=exc` cho lỗi 500.
- `logging/__init__.py:633-705`, `:1098-1138` và `logging/config.py:544-658`: `Formatter.formatException` (chỉ gọi `traceback.print_exception`, không in biến cục bộ), `StreamHandler` (`setStream`, `sys.stderr`), và `dictConfig`.
- `gunicorn/config.py:717-768`: cờ CLI `--workers` và worker mặc định `sync`.
- `asyncio/tasks.py:627-642`: `asyncio.sleep(delay)` phục vụ chờ giãn cách bất đồng bộ trong FastAPI adapter.

## 5. Điều còn lại / lưu ý triển khai

- Test đua 2 luồng thật `OrderReverseCartPostgresRaceTests` được đánh dấu `@skipUnless(connection.vendor == "postgresql", ...)` giống các test đua hiện có (vì SQLite không có khoá mức dòng `SELECT ... FOR UPDATE`), sẽ tự chạy trên job PostgreSQL của GitHub Actions khi nhánh được đẩy lên CI.
- Hạ tầng Cloud Run (`maxScale=2`, `min-instances`, scheduler job TTL cho staging nêu ở báo cáo LT-1 B2 và mục Ghi nhận thêm) nằm ngoài phạm vi sửa code của worker BE; với worker `sync` mặc định 3 process, điều phối viên kiểm tra tổng kết nối `GUNICORN_WORKERS × maxScale ≤ 12` (vd `3 × 2 = 6` kết nối) dưới trần ~15 kết nối của Supabase session pooler.
