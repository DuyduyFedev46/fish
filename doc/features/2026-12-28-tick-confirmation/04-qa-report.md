# QA — CV-1 tick quá hạn gọi xác nhận + OS-2 sửa nhỏ N1, N5 · lần 1 · 28/12/2026

```mermaid
flowchart TD
  A["Nhận mã nhánh claude/osin-small"] --> B["CV-1: dựng backend thật, gọi tick bằng curl"]
  B --> C["Thử quyền: không token, sai token"]
  C --> D["Thử cờ tự huỷ tắt rồi bật, gọi lặp lại"]
  D --> E["Soát thân trả về và log"]
  E --> F["N1, N5: chạy kịch bản Shop, chụp ảnh 360 và 1280"]
  F --> G["Hồi quy: general_rules và full_flow"]
  G --> H{"Mọi mục đạt?"}
  H -- "đạt" --> I["APPROVED"]
  H -- "chưa đạt" --> J["REJECTED, giao lại dev"]
```

## Kết luận: APPROVED — CV-1 AC1–AC7, N1, N5 đạt; hồi quy 224 + 192 PASS, không lỗi

Mã kiểm: `7f64916a` (nhánh `claude/osin-small`). Toàn bộ dữ liệu là dữ liệu giả; ảnh và kịch bản nằm ngoài repo (`/tmp/qa_cv1/`).

## 1. CV-1 — bảng AC × bằng chứng × kết quả

Môi trường: backend thật `manage.py runserver 8000` trên SQLite tạm, `INTERNAL_SERVICE_TOKEN=qa-cv1-token`, đã migrate. Dữ liệu dựng bằng shell Django (1 lô cá, 4 đơn giả):

| Tên | Trạng thái dựng sẵn |
|---|---|
| T1 | đơn giữ chỗ `BOOKED` đã quá `booked_expires_at` 15 phút |
| P1 | đơn đã trả, phiếu gọi `PENDING`, gọi không nghe máy cách đây 35 phút (quá cửa sổ 30) |
| P2 | đơn đã trả, phiếu gọi `PENDING`, gọi không nghe máy cách đây 10 phút (còn trong cửa sổ) |
| E1 | đơn đã trả, phiếu `ESCALATED` (`UNREACHABLE`) từ 45 phút trước (quá hạn quyết 30) |

| Mã | Ca đã chạy | Bằng chứng thật | Kết quả |
|---|---|---|---|
| AC7 | `POST` không header token | `401 {"detail":"Sai service token."}`; trạng thái T1, P1, P2, E1 không đổi | ✅ |
| AC7 | `POST` với `X-Internal-Token: sai` | `401`, cùng thân; trạng thái không đổi | ✅ |
| AC7 | `GET` kèm token đúng (ngoài đường thuận) | `405`, không bước nào chạy | ✅ |
| AC1 + hồi quy TTL | Cờ tự huỷ **tắt**, tick đúng token | `200 {"ok":true,"cancelled":1,"escalated":1,"auto_cancelled":0,"blocked":0,"confirmation_ok":true}`; T1 → `AUTO_CANCELLED`; P1 `PENDING` → `ESCALATED`/`UNREACHABLE`; P2 (còn trong cửa sổ) vẫn `PENDING` | ✅ |
| AC2 | Cùng lời gọi trên, E1 quá hạn quyết, cờ tắt | `auto_cancelled`=0, E1 vẫn `PROCESSING`/`ESCALATED`, 0 phiếu hoàn | ✅ |
| AC4 | Tick lần hai ngay (cờ tắt) | `{"cancelled":0,"escalated":0,"auto_cancelled":0,"blocked":0,...}`; trạng thái giữ nguyên | ✅ |
| AC3 | Khởi động lại backend với `CONFIRMATION_AUTO_CANCEL_ENABLED=1`, tick | `{"cancelled":0,"escalated":0,"auto_cancelled":1,"blocked":0,"confirmation_ok":true}`; E1 → đơn `CANCELLED`, task `REFUND_CALL`, 1 phiếu hoàn; P1 (vừa lên Quản lý ở lượt trước, chưa quá hạn quyết) không bị huỷ; P2 vẫn `PENDING` | ✅ |
| AC4 (cờ bật) | Tick lần hai | tất cả bộ đếm 0, vẫn 1 phiếu hoàn (không huỷ hay hoàn lặp) | ✅ |
| AC6 | Đọc thân 5 lời gọi 200 và log máy chủ (`be1.log`, `be2.log`) | Thân chỉ có 6 khoá: `ok`, `cancelled`, `escalated`, `auto_cancelled`, `blocked`, `confirmation_ok` (số đếm và cờ). `grep` log tìm mã đơn `SO…`, `Khách Giả`, `09000099`, `Đường Thử`: không có kết quả. Log chỉ có dòng truy cập HTTP | ✅ |
| AC5 | **Chỉ bằng test, không chạy thật** (không có cách ép hàm ném lỗi trên backend thật mà không sửa code): đọc `test_internal_tick_confirmation.py` ba ca `test_ac5_*` dùng `mock.patch` cho `escalate_expired_windows` và `auto_cancel_overdue`; kiểm `200`, `confirmation_ok:false`, đơn TTL vẫn được huỷ, log chỉ có tên lớp lỗi (`RuntimeError`, `ValueError`) và không có chuỗi nhạy cảm; ca TTL lỗi không bị nuốt | Chạy `manage.py test apps.sales.orders.tests.test_internal_tick_confirmation apps.sales.orders.tests.test_internal_tick --parallel 1` → `Ran 19 tests in 0.411s`, `OK` | ✅ (bằng test) |

Ghi chú: cờ tự huỷ là biến môi trường nên phải khởi động lại tiến trình để đổi; việc này em tự bật tự tắt, không đụng tiến trình khác. Cổng 8000, 3000, 3100 đều trống trước khi chạy và đã trả lại sau khi chạy.

## 2. N1, N5 (OS-2 sửa nhỏ)

Lệnh: `python3 frontend/e2e/shop_pause_underpaid_hold.py --shots-dir /tmp/qa_cv1/shots` (dùng bản build Shop `USE_MOCK=0` do bộ e2e dựng) → `== shop_pause_underpaid_hold: 32 PASS, 0 FAIL`, exit 0.

| Mã | Ca | Bằng chứng | Kết quả |
|---|---|---|---|
| N1 | `503 SHOP_CLOSED` giữ màn `EmptyState` cũ (hotline, giữ giỏ, không `shop-paused-screen`, không nút "Thử lại") | Dòng PASS `02b §3.4/§6.4A 503 SHOP_CLOSED` ở cả `route/360` và `route/1280` | ✅ |
| N5 | Trang đơn `payment_short` có đúng một chữ "Tổng tiền đơn", khối tóm tắt giữ 720.000đ / 500.000đ / 220.000đ | Dòng PASS `OS-2 N5 payment_short` ở 360 và 1280; ảnh `order-payment-short-360.png` và `-1280.png` em xem trực tiếp: chỉ một dòng "Tổng tiền đơn 720.000đ" ở khối đầu, phần "Món trong đơn" chỉ có từng món | ✅ |
| N5 (ngoài đường thuận) | Đơn `payment_short` có mã giảm giá: dòng mã giảm giá còn, vẫn một "Tổng tiền đơn" | Dòng PASS `payment_short có mã giảm giá` ở 360 và 1280: `Mã giảm giá (CA50)` −50.000đ, tóm tắt 670.000đ / 400.000đ / 270.000đ | ✅ (bằng Playwright; chưa có ảnh riêng ca này) |

Ghi nhận thấp (không chặn): ảnh 360 chụp **toàn trang** nên thanh điều hướng đáy cố định hiện chồng lên giữa trang; đây là đặc tính của ảnh full-page, không phải lỗi bố cục.

## 3. Hồi quy

`python3 frontend/e2e/run_shop_e2e.py --suite general_rules --suite full_flow` (build lại Shop và ERP `USE_MOCK=0`, exit 0):

```text
== general_rules: 224 PASS, 0 FAIL, 1 SKIP   (SKIP: axe-core không có sẵn trên máy, theo thiết kế)
== full_flow: 192 PASS, 0 FAIL, 0 SKIP
```

Đơn quá TTL vẫn bị huỷ như cũ trong cùng lời gọi tick (T1 ở mục 1).

`npm ci` ở `frontend/` và `erp-console/` đều sạch (`found 0 vulnerabilities`, không `--legacy-peer-deps`).

## 4. Lỗi tìm thấy

Không có lỗi Critical, High hay Medium.

## 5. Điều chưa kiểm

- AC5 chỉ kiểm bằng test (mục 1), chưa ép lỗi trên backend thật.
- Chưa kiểm trên Postgres hay Cloud Scheduler thật (không đụng staging, production). Đường gọi từ Cloud Scheduler thật nên xác nhận lại sau khi lên staging bằng một dòng log truy cập và thân `200`.
- Venv: worktree này không có `.venv`; em nối tạm tới venv Django 5.2.18 của worktree `osin-tick-be` (đúng `requirements.txt`) và đã gỡ nối sau khi chạy.
