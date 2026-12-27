# Yêu cầu S4 — mở cổng chỉ xem cho đội trực osin

```mermaid
flowchart TD
  A["Nhà máy osin cần nhìn tình trạng Cá Về"] --> B["Tech Lead Cá Về thiết kế cổng chỉ xem"]
  B --> C{"Duy duyệt thiết kế?"}
  C -- "duyệt" --> D["Dev làm cổng, QA kiểm"]
  D --> E["Lên staging, cấp mã chỉ xem cho đội trực"]
  E --> F{"Duy duyệt lên thật?"}
```

Nguồn: kho riêng `osin-factory` (nhà máy osin, Cá Về là khách số 1). Story S4, S10 Duy đã duyệt 27/12
(`osin-factory/doc/features/2026-12-26-watch-team/02-stories.md`). Hợp đồng `portal_v1` nằm trong thiết kế nền tảng
Duy đã duyệt 27/12 (`osin-factory/doc/features/2026-12-27-platform-core/02b-tech-design.md` mục 5.5). Bản chép dưới đây
để đội Cá Về làm việc trong kho này; khi lệch, bản bên nhà máy là gốc.

Quyết định liên quan: `doc/decisions.md` mục "2026-12-27 — Tạm ngưng nhận đơn trước mở bán, giữ đơn chuyển thiếu chờ Lộc"
(OS-1, OS-2 đã lên staging 27/12, nên view `ordering_pause` đã có dữ liệu thật).

### S4 · Cá Về mở cửa cho đội trực xem · Must · Kho Cá Về

**Là** Duy, **tôi muốn** đội trực thấy tình trạng đơn và tiền mà không vào được lõi, **để** vừa canh được vừa không lộ gì.
Phủ các dòng Cá Về đã có sẵn ở mục 9 bản phân tích. Dòng nào Cá Về **chưa** có thì làm trong S6, S7, S9, S10. Việc bên kho Cá Về theo quy trình duyệt của kho đó.

| Mã | Khi đang | Và xảy ra | Thì | Luật |
|---|---|---|---|---|
| S4-AC1 | Đội trực được cấp quyền xem | Hỏi tình trạng | Thấy đủ các dòng ghi "Có" ở mục 9 bản phân tích: khoản tiền lệch, đơn đang giữ hàng, đơn chờ gọi, chờ quyết, giao thất bại, chờ trả lại tiền | TR-01 |
| S4-AC2 (dữ liệu cấm) | Như trên | | Không có tên, số điện thoại, địa chỉ người mua, giá vốn, lãi lỗ | TR-09 |
| S4-AC3 (quyền) | Người không được cấp quyền | Hỏi tình trạng | Bị từ chối, không lộ là có dữ liệu gì | TR-01 |
| S4-AC4 (chỉ xem) | Đội trực được cấp quyền xem | Thử sửa đơn, tiền, kho | Không làm được | TR-03 |
| S4-AC5 (đang lỗi) | Cá Về không trả lời được | Hỏi tình trạng | Nhận ra là "không xem được", không nhầm thành "không có gì" | TR-06 |
| S4-AC6 (bán hàng) | Đội trực đang xem liên tục | Khách đặt hàng | Khách không thấy chậm hơn trước | TR-02 |

### S10 · Lên bản mới có người canh · Must · Nhà máy, và Kho Cá Về cho biết đang chạy bản nào

**Là** Duy, **tôi muốn** đội trực kiểm ngay sau mỗi lần lên bản, **để** biết liền nên giữ hay quay lại.
Phủ UC-5. Cả ba lần trục trặc tháng 12 đều rơi vào lúc này.

| Mã | Khi đang | Và xảy ra | Thì | Luật |
|---|---|---|---|---|
| S10-AC1 | Người lên bản đã báo trước | Web gián đoạn | Chỉ báo Duy, không réo Lộc | |
| S10-AC2 (đạt) | Vừa lên xong | Đội trực kiểm Shop, hàng và giá, trang quản lý | Trong M13 trả lời "đạt" | |
| S10-AC3 (sai bản) | Vừa lên xong | Khách vẫn nhận bản cũ | Trả lời "chưa đạt: khách chưa dùng bản mới" | vụ 24/12 |
| S10-AC4 (hỏng) | Vừa lên xong | Shop mở được nhưng không có hàng | Trả lời "chưa đạt, nên quay về bản trước" | vụ 20/12 |
| S10-AC5 (quên) | Đã báo đang lên bản | Quá M14 không báo xong | Tự canh lại như thường và nhắc Duy | |

## Mục 9 bản phân tích đội trực (chép)

### Đội trực cần nhìn thấy gì

| Cần biết | Dùng cho | Cá Về đã có chưa |
|---|---|---|
| Shop, trang quản lý có mở được, có hàng và giá | H1, H2 | Có, nhìn từ ngoài vào là thấy |
| Khoản tiền lệch đang chờ: đơn nào, bao nhiêu, thiếu hay thừa | T3 tới T6 | Có |
| Đơn nào đang giữ hàng, còn bao nhiêu phút, đã sang bước trả tiền chưa | T1, T7, D3 | Có |
| Đơn chờ gọi, chờ quyết, giao thất bại, chờ trả lại tiền | D4 tới D7 | Có |
| **Khách nào vừa báo đã trả** | T7 | **Chưa.** Chỉ trang của khách biết |
| **Khách đặt không được vì lỗi hệ thống** | D1 | **Chưa** ghi lại ở đâu |
| **Shop đang tạm ngưng hay không, ai bấm** | D2, UC-4 | **Chưa** có công tắc |
| **Đang lên bản mới, bản nào** | UC-5 | **Chưa** có chỗ báo |
| Tiền thật đã về tài khoản | T2 | Ngoài Cá Về, tuỳ câu Q6 |
| Đêm qua có bản sao lưu không | H4 | Có chạy theo bảng việc, chưa ai được báo khi thiếu |

**Không bao giờ lấy:** tên, số điện thoại, địa chỉ người mua, giá vốn, lãi lỗ, số tài khoản.

## Hợp đồng nền tảng (chép mục 5.5)

### Hợp đồng `portal_v1` cho kho Cá Về mở ở S4

Phần này để đội Cá Về làm theo quy trình của kho Cá Về. Nhà máy không sửa kho Cá Về.

**Chung cho mọi view**

- `GET {base_url}/osin/v1/<view>`, header `Authorization: Bearer <mã chỉ xem>`. Sai mã: 401, không nói view có tồn tại hay không (S4-AC3).
- Chỉ `GET`. Mọi phương thức khác: 405 (S4-AC4).
- Thân trả về:

```json
{
  "schema": "osin.portal/v1",
  "view": "payment_mismatches",
  "env": "production",
  "generated_at": "2026-12-27T08:00:00Z",
  "complete": true,
  "items": []
}
```

- `env` là `production` hoặc `staging`. Nền tảng bỏ qua tiền ở `staging` khi chạy với khách thật (TR-13, S5-AC7).
- Mỗi lời gọi phải trả dưới 1 giây và đọc từ bảng có chỉ mục, để khách mua hàng không thấy chậm (S4-AC6). Nền tảng gọi mỗi view không quá 1 lần mỗi phút.
- `order_code` là mã đơn người bán vẫn đọc cho nhau, không phải mã nội bộ đoán được.
- **Không bao giờ có**: tên, số điện thoại, địa chỉ, email người mua; số tài khoản; giá vốn; lãi lỗ. Bên Cá Về có thể dựng trên lớp đọc đã che dữ liệu sẵn có ở `backend/apps/ai/` (bộ lọc ngữ cảnh theo danh sách cho phép, ghi ở `backend/apps/ai/README.md`), cần đội Cá Về xác nhận.

**Từng dòng mục 9 bản phân tích**

| Dòng mục 9 | Dùng cho | Lấy ở đâu | View và trường | Cá Về đã có số liệu? |
|---|---|---|---|---|
| Shop, trang quản lý mở được, có hàng và giá | H1, H2, S1 | Nhìn từ ngoài, `http_probe` | Không cần cổng | Có |
| Cổng còn sống | H3 | `portal_v1` | `health`: `ok`, `app_version`, `generated_at`, `checks: {db, ttl_job_last_run_at, confirmation_job_last_run_at, payment_adapter_ok}` | Có một phần: adapter có `/healthz` (`adapter/app/main.py:63`); hai lệnh tự khám `check_ttl_job_health`, `check_confirmation_job_health` chưa nối ra ngoài |
| Khoản tiền lệch đang chờ | T3–T6, S5 | `portal_v1` | `payment_mismatches`: `order_code`, `kind` (`short`/`over`/`duplicate`/`after_cancel`/`unmatched`), `expected_amount`, `received_amount`, `received_at`, `order_state`, `hold_expires_at` (null nếu đơn được giữ chờ Lộc theo Q2) | Có, ở Hàng chờ thanh toán (`backend/apps/sales/models/payments.py:10` `PaymentTransaction`) |
| Đơn đang giữ hàng | T1, T7, D3, S8-AC3 | `portal_v1` | `holding_orders`: `order_code`, `created_at`, `hold_expires_at`, `payment_started_at`, `amount`, `stock_released` (cho đơn đã hết giờ) | Có: giữ 30 phút (`backend/config/settings.py:279`), `payment_started_at` (`backend/apps/sales/payments/services.py:345`), huỷ hết giờ (`backend/apps/sales/orders/services.py:686`) |
| Đơn chờ gọi, chờ quyết, giao thất bại, chờ trả lại tiền | D4–D7, S8 | `portal_v1` | `call_tasks`: `order_code`, `kind` (`confirm`/`decision`/`delivery_failed`/`refund`), `since`, `due_at`, `assigned_role` | Có (màn Gọi xác nhận, khối Cần chú ý `backend/apps/delivery/attention_api.py:32`) |
| Khách vừa báo đã trả | T7, S6 | `portal_v1` | `reported_paid`: `order_code`, `reported_at`, `amount` | **Chưa**, cần thêm bên Cá Về (S6) |
| Khách đặt không được vì lỗi hệ thống | D1, T1, S7 | `portal_v1` | `checkout_errors`: theo khung 5 phút: `window_start`, `stage` (`place_order`/`start_payment`), `error_class`, `count`. Không có mã đơn, không có người | **Chưa** ghi lại (S7) |
| Shop đang tạm ngưng, ai bấm | D2, S7-AC5, S9 | `portal_v1` | `ordering_pause`: `paused`, `since`, `reason`, `by_staff_alias` (bí danh nhân viên, không phải người mua) | **Chưa** có công tắc (S9, Q1 đã duyệt). Hiện `ensure_shop_open` (`backend/apps/sales/orders/consent.py:32`) chỉ đóng khi thiếu chính sách |
| Đang lên bản mới, bản nào | UC-5, S10 | `portal_v1` + `http_probe` | `release`: `backend_version`, `frontend_version_expected`, `deploying`, `started_at`; Shop công khai phải có một file phiên bản đọc từ ngoài để so (S10-AC3) | **Chưa** (S10) |
| Tiền thật đã về tài khoản | T2, S6-AC2 | `portal_v1` (tuỳ Q6) | `bank_feed`: `txn_ref`, `amount`, `received_at`, `matched_order_code` (null nếu chưa khớp). Không số tài khoản, không tên người chuyển | Tuỳ Q6. Q6 theo mặc định: Lộc đồng ý thì mở; nếu Lộc không đồng ý thì view này không có và dùng S6-AC6 |
| Đêm qua có bản sao lưu | H4, S13 | `portal_v1` | trong `health.checks`: `last_backup_at` | Có chạy, chưa báo (sau mở bán) |
