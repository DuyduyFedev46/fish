# Tạm ngưng nhận đơn và giữ đơn chuyển thiếu — Thiết kế kỹ thuật

```mermaid
flowchart TD
  A["Chủ hoặc Quản lý bấm tạm ngưng, chọn lý do"] --> B["Lưu cờ tạm ngưng, ghi nhật ký"]
  B --> C["Khách bấm đặt đơn"]
  C --> D{"Đang tạm ngưng?"}
  D -- "có" --> E["Báo tạm ngưng kèm số gọi, không giữ hàng"]
  D -- "không" --> F["Tạo đơn trọn vẹn như cũ"]
  G["Hết 30 phút giữ hàng"] --> H{"Đơn đã có tiền về?"}
  H -- "chưa đồng nào" --> I["Tự huỷ, nhả hàng như cũ"]
  H -- "có nhưng thiếu" --> J["Giữ đơn, hiện ở Cần chú ý và Hàng chờ thanh toán"]
  J --> K{"Lộc xử lý"}
  K -- "khách bù đủ" --> L["Xác nhận đơn, đi tiếp"]
  K -- "khách không bù" --> M["Huỷ đơn, nhả hàng, lập phiếu hoàn"]
```

> Tech Lead · 2026-12-27 · Trạng thái: **ĐÃ DUYỆT** 27/12/2026 (Duy: ok, mọi câu theo mặc định) · Story: OS-1, OS-2 (`02-stories.md`, ĐÃ DUYỆT 27/12)
> Quyết định: `doc/decisions.md` mục "2026-12-27 — Tạm ngưng nhận đơn trước mở bán, giữ đơn chuyển thiếu chờ Lộc".

Mọi khẳng định về code hiện tại có ghi `file:line` (đọc ở commit `7c3773c`).

---

## 0. Hiện trạng đọc được từ code

| Chỗ | Hiện trạng | Hệ quả cho đợt này |
|---|---|---|
| `backend/apps/sales/orders/consent.py:32` `ensure_shop_open()` | Chỉ chặn khi thiếu chính sách quyền riêng tư, raise `ShopClosed` 503 `SHOP_CLOSED` | Cắm cờ tạm ngưng **riêng**, mã lỗi khác |
| `backend/apps/sales/orders/shop_api.py:178` | View gọi `ensure_shop_open()` trước khi parse body | Nếu chặn tạm ngưng ở đây, khách gửi lại đơn đã tạo (`client_request_id` cũ) sẽ bị báo tạm ngưng thay vì nhận lại đơn → **không chặn ở view** (xem §3.1) |
| `backend/apps/sales/orders/services.py:666` `place_order` | Tra `client_request_id` trước, trả đơn cũ (200) | Đơn cũ vẫn trả về khi tạm ngưng (OS-1-AC2) |
| `backend/apps/sales/orders/services.py:481-657` `create_order` | Mọi ghi DB trong một `transaction.atomic()` (dòng 545) | Chặn bên trong `create_order` thì rollback trọn, không giữ hàng mồ côi (OS-1-AC3) |
| `backend/apps/content/site/api.py:34` | site-info gắn `Cache-Control: public, max-age=300` | Không dùng site-info làm nguồn quyết định cho Shop (OS-1-AC4) |
| `frontend/features/site/api.ts:9-29` | Shop còn cache site-info trong bộ nhớ JS 5 phút | Như trên: Shop đọc trạng thái nhận đơn ở endpoint riêng, không cache |
| `frontend/features/checkout/components/CheckoutScreen.tsx:678` | `code === "SHOP_CLOSED" \|\| err.status === 503` → màn "tạm ngưng" | Gộp mọi 503 (kể cả Cloud Run sập) thành "tạm ngưng" → sai OS-1-AC8 |
| `backend/apps/sales/orders/services.py:686-716` `cancel_unpaid_expired` | Huỷ **mọi** đơn BOOKED quá `booked_expires_at`, không xét tiền | Thêm điều kiện "chưa có tiền về" kiểm **dưới khoá** (OS-2) |
| `backend/apps/sales/payments/services.py:254-332` `_record_payment` | Khoá đơn trước (dòng 266); so `amount < o.total_amount` **từng khoản** (dòng 285) → UNDERPAID, OPEN | Khoản bù lần hai cũng là UNDERPAID; đủ tiền theo tổng thì Chủ bấm "Xác nhận đơn" (Q9, `resolve_payment` dòng 754, `_confirm_order` dòng 845) |
| `backend/apps/sales/payments/services.py:229-251` `_countable_payments`, `order_paid_total` | Khoản MATCHED/UNDERPAID, trừ khoản đã hoàn hoặc đang có phiếu hoàn chưa thất bại | Dùng làm định nghĩa "đã có tiền về" (§4.1) |
| `backend/apps/sales/payments/services.py:279-280` | Đơn CANCELLED/AUTO_CANCELLED → khoản mới là ORPHAN, vào hàng chờ | Tiền về sau khi huỷ giữ nguyên luồng cũ |
| `backend/apps/sales/refunds/services.py:96` `create_refund_for_payment` | Phiếu hoàn PENDING cho khoản lệch OPEN, khoá khoản trước | Dùng lại khi huỷ đơn thiếu tiền (OS-2-AC5) |
| `backend/apps/sales/orders/services.py:752` `cancel_paid_order` | Chỉ nhận PAID/PROCESSING có hoá đơn | Đơn thiếu tiền vẫn BOOKED, không có hoá đơn → cần service huỷ riêng (§4.4) |
| `erp-console/features/orders/orderDetailModel.ts:36,112` | Đơn BOOKED: nút Huỷ bị khoá, lý do "Đơn chưa thanh toán sẽ tự huỷ…" | Mở nút cho đơn đang giữ chờ tiền |
| `erp-console/features/orders/orderDetailModel.ts:141-144` `effectiveOrderStatus` | Đơn BOOKED quá mốc → chip đổi "AUTO_CANCELLED" ngay ở máy | Đơn giữ chờ tiền sẽ hiện **sai** là "Hết giờ giữ chỗ" → sửa (§6.3) |
| `backend/apps/sales/management/commands/check_ttl_job_health.py:31-41` | Còn đơn BOOKED quá hạn > grace → exit 1 "job huỷ TTL có thể đã chết" | Đơn giữ chờ tiền sẽ **báo động giả** → loại ra (§4.3) |
| `backend/apps/reports/dashboard_api.py:75-79` | KPI "Sắp hết giữ chỗ" đếm BOOKED có mốc ≤ now+10' (gồm cả đã quá) | Loại đơn giữ chờ tiền khỏi KPI này |
| `backend/apps/sales/orders/shop_state.py:41-43` | BOOKED quá mốc → `hold_expired`; FE mở hộp thoại hết giờ và hỏi lại nhanh mãi (`frontend/features/checkout/orderState.ts:73-74`) | Thêm state `payment_short` cho đơn giữ chờ tiền (§4.6) |
| `backend/apps/sales/orders/next_steps.py:72-87` | BOOKED luôn có bước "Hệ thống sẽ tự huỷ" | Đơn giữ chờ tiền: bỏ bước này, thêm bước "Huỷ và hoàn" |
| `backend/apps/delivery/attention_api.py:34-41` | 403 khi không có 1 trong 4 quyền gọi/tem/lô | Thêm nhánh quyền tiền (§4.5) |

---

## 1. Model và migration (OS-1)

### 1.1 Chọn chỗ lưu

Một dòng duy nhất (singleton) trong app `sales`, vì cờ chặn **tạo đơn** — nghiệp vụ của `sales.orders`. Không để ở
`settings`/env (phải đổi được lúc chạy, không deploy), không để ở `apps.content` (CMS là nội dung, không phải vận hành).
Lịch sử bật/tắt nằm ở `AuditLog` (bất biến 5, append-only), nên model chỉ giữ **trạng thái hiện tại**.

File mới `backend/apps/sales/models/shop_ordering.py`, re-export ở `backend/apps/sales/models/__init__.py`:

```python
class ShopOrderingStatus(models.Model):
    """Trạng thái nhận đơn Shop (OS-1, BR-BH-37). Chỉ một dòng pk=1. Lịch sử ở AuditLog."""

    class Reason(models.TextChoices):
        PAYMENT_ISSUE = "PAYMENT_ISSUE", "Thanh toán đang trục trặc"
        SYSTEM_ISSUE = "SYSTEM_ISSUE", "Hệ thống đang trục trặc"
        STOCK_UPDATE = "STOCK_UPDATE", "Đang cập nhật hàng"
        DELIVERY_UNAVAILABLE = "DELIVERY_UNAVAILABLE", "Tạm chưa giao được"
        OTHER = "OTHER", "Lý do khác"

    SINGLETON_PK = 1

    is_paused = models.BooleanField("Đang tạm ngưng", default=False)
    paused_at = models.DateTimeField("Tạm ngưng từ", null=True, blank=True)
    paused_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True,
                                  related_name="+", verbose_name="Người bấm tạm ngưng")
    reason_code = models.CharField("Lý do", max_length=24, choices=Reason.choices, blank=True, default="")
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Trạng thái nhận đơn Shop"
        verbose_name_plural = "Trạng thái nhận đơn Shop"
        permissions = [("pause_shop_ordering", "Tạm ngưng và mở lại nhận đơn Shop")]
```

- Lý do là **danh sách cố định**, không có ô chữ tự do (OS-1-AC6, bất biến 9). `OTHER` cũng không kèm chữ.
- Mở lại: `is_paused=False` và xoá `paused_at/paused_by/reason_code` về rỗng, để API không trả nhầm "từ lúc …". Thông
  tin lần tạm ngưng trước tra ở AuditLog.
- FK `PROTECT` (bất biến 3).

### 1.2 Migration (chỉ thêm)

| File | Nội dung |
|---|---|
| `backend/apps/sales/migrations/0026_shoporderingstatus.py` | `CreateModel` + `RunPython` tạo dòng pk=1 `is_paused=False` (lùi: xoá dòng) |
| `backend/apps/sales/migrations/0027_grant_pause_shop_ordering.py` | Cấp `sales.pause_shop_ordering` cho `owner`, `manager` theo mẫu `backend/apps/sales/migrations/0016_grant_view_order_customer_info.py:11-46` (`create_permissions` rồi `group.permissions.add`; lùi: gỡ) |

Không đổi field cũ nào. `makemigrations --check` phải sạch sau 2 file.

> `TransactionTestCase` xoá sạch bảng nên dòng pk=1 có thể không còn. Service đọc phải coi "không có dòng" = **đang nhận
> đơn**; service ghi dùng `get_or_create(pk=1)` rồi mới `select_for_update` (§2.1).

---

## 2. API ERP và site-info (OS-1)

### 2.1 Service — `backend/apps/sales/shop_ordering/services.py` (module mới)

```python
def current_status() -> ShopOrderingStatus | None      # đọc thẳng DB, không cache
def is_paused() -> bool                                 # không có dòng -> False
def ensure_ordering_open() -> None                      # paused -> raise ShopPaused
@transaction.atomic
def pause(*, actor, reason_code) -> tuple[ShopOrderingStatus, bool]     # (status, changed)
@transaction.atomic
def resume(*, actor) -> tuple[ShopOrderingStatus, bool]
```

- `pause`/`resume`: `get_or_create(pk=1)` rồi `select_for_update().get(pk=1)` (khoá dòng, không `select_related`, theo
  skill django-drf-patterns). Đã tạm ngưng mà bấm tạm ngưng nữa → không đổi, `changed=False`, **không** ghi AuditLog
  (bấm đúp, hai người bấm cùng lúc). Tương tự mở lại khi đang mở.
- `reason_code` ngoài danh sách → `BusinessError(code="SHOP_PAUSE_REASON_INVALID")` 400.
- AuditLog (`backend/apps/common/audit.py:96` `record_audit`):
  - `record_audit("pause_shop_ordering", actor=actor, obj=status, changes={"is_paused": {"from": False, "to": True}, "reason_code": reason_code})`
  - `record_audit("resume_shop_ordering", actor=actor, obj=status, changes={"is_paused": {"from": True, "to": False}, "paused_minutes": <số phút>, "reason_code": <lý do lần đó>})`
  - Không có chữ tự do nên không có dữ liệu khách (OS-1-AC6).
- `ShopPaused(BusinessError)`: `http_status = 503`, `code = "SHOP_PAUSED"`, message
  `"Cá Về tạm ngưng nhận đơn online."`, `extra = {"paused_since": <ISO UTC>}`. Đặt ở `shop_ordering/services.py`.

### 2.2 Endpoint ERP

Route ở `backend/config/api_urls.py`, view ở `backend/apps/sales/shop_ordering/api.py`.

| Method | Path | Quyền | Mô tả |
|---|---|---|---|
| GET | `/api/sales/shop-ordering/` | Đã đăng nhập (mọi vai, để mọi người thấy dải báo) | Trạng thái hiện tại |
| POST | `/api/sales/shop-ordering/pause/` | `sales.pause_shop_ordering` (Tầng 2) | Body `{"reason_code": "PAYMENT_ISSUE"}` |
| POST | `/api/sales/shop-ordering/resume/` | `sales.pause_shop_ordering` | Body rỗng |

Kiểm quyền bằng `require_perm` như các action Tầng 2 hiện có. Không có quyền → **403**, dữ liệu không đổi (OS-1-AC5).
Chưa đăng nhập → 401. Response `Cache-Control: no-store` (`NoStoreMixin`, `backend/apps/common/api.py:187`).

Response (cả 3 endpoint):

```json
{
  "is_paused": true,
  "paused_at": "2026-12-27T03:15:00Z",
  "reason_code": "PAYMENT_ISSUE",
  "reason_label": "Thanh toán đang trục trặc",
  "paused_by": {"id": 3, "display_name": "Chủ vựa"},
  "can_toggle": true,
  "changed": true,
  "reasons": [{"code": "PAYMENT_ISSUE", "label": "Thanh toán đang trục trặc"}, "…"]
}
```

- `paused_by` chỉ trả khi người gọi có `sales.pause_shop_ordering`; vai khác nhận `null` (thu tối thiểu, nhân viên kho
  không cần biết ai bấm). `display_name` theo cách `PaymentTransactionSerializer.get_resolved_by`
  (`backend/apps/sales/payments/serializers.py:138-143`).
- `changed` chỉ có ở POST. `can_toggle` = có quyền hay không, để FE ẩn nút (FE chỉ ẩn cho gọn, BE mới chặn thật).
- Serializer khai field tường minh, không `__all__`.

### 2.3 Trường công khai (OS-1-AC9)

1. **site-info** `GET /api/public/site-info/`: `site_info()` (`backend/apps/content/site/services.py:79-87`) thêm khoá
   ```json
   "ordering": {"paused": true, "paused_since": "2026-12-27T03:15:00Z"}
   ```
   Không có người bấm, không có lý do (🟡 Q4). Site-info vẫn cache 5 phút như cũ (`api.py:34`) — dùng cho đội trực xem
   và cho trang tĩnh, **không** dùng để quyết định cho đặt hay không.
2. **Endpoint mới cho Shop** `GET /api/shop/ordering-status/` (AllowAny, `PublicContentThrottle`, `NoStoreMixin`,
   chỉ GET/HEAD/OPTIONS): trả đúng khối `ordering` ở trên. Không bộ nhớ đệm ở BE, ở HTTP hay ở JS → mở lại là khách
   đặt được ngay (OS-1-AC4).

`site_info()` gọi `shop_ordering.services.current_status()` — import trong hàm để tránh vòng import `content` ↔ `sales`.

---

## 3. Chặn tạo đơn (OS-1)

### 3.1 Chỗ cắm

Không chặn ở `ShopOrderCreateView` (`shop_api.py:178`): như vậy request gửi lại của một đơn đã tạo trước khi bấm sẽ
nhận "tạm ngưng" dù đơn đã có, khách mất đường thanh toán. Chặn trong `create_order`, tức là **sau** bước tra đơn cũ của
`place_order` (`services.py:672-674`). Thứ tự lỗi mới (cập nhật docstring `test_shop_create_error_order.py:2`):

`SHOP_CLOSED` → `VALIDATION` → đơn cũ (200) → **`SHOP_PAUSED`** → `INVALID_QTY` → `POLICY_CHANGED` → trần BR-BH-31 → voucher → `OUT_OF_STOCK`

Hai lần kiểm trong `create_order`:

1. **Kiểm sớm** ngay đầu hàm, trước `_resolve_lines` (dòng 523): `shop_ordering.ensure_ordering_open()`. Rẻ, một
   `SELECT` theo pk.
2. **Kiểm lại cuối transaction**: ngay trước `order.save(update_fields=["total_amount"])` (dòng 655), vẫn trong
   `with transaction.atomic()`: gọi lại `ensure_ordering_open()`. Raise ở đây → rollback cả đơn, mọi giữ chỗ lô và lượt
   mã giảm giá (đều trong cùng transaction) → không có đơn nửa chừng, không giữ hàng mồ côi (OS-1-AC3).

### 3.2 Đua lúc bấm (OS-1-AC3)

Postgres READ COMMITTED: mỗi câu lệnh thấy dữ liệu đã commit mới nhất. Ba ca:

| Thứ tự | Kết quả |
|---|---|
| Bấm tạm ngưng commit **trước** lần kiểm lại cuối của đơn | Đơn rollback trọn, khách nhận `SHOP_PAUSED` |
| Đơn qua lần kiểm lại, bấm tạm ngưng commit **sau** đó | Đơn ra trọn vẹn. Đơn đã đi tới cuối transaction trước mốc bấm vài mili giây, coi là "đơn đặt trước khi tạm ngưng" (OS-1-AC2) |
| Hai người bấm tạm ngưng cùng lúc | Khoá dòng pk=1, người sau thấy `is_paused=True`, `changed=false`, một dòng AuditLog |

Không khoá dòng pk=1 trong `create_order` (`select_for_update` sẽ bắt mọi đơn xếp hàng nối đuôi nhau). Django ORM
không có `FOR SHARE`, nên chấp nhận khe vài mili giây ở ca 2 — AC chỉ đòi "đơn trọn vẹn hoặc báo tạm ngưng".

Giữ chỗ lô và lượt mã đều ghi trong cùng `transaction.atomic()` (`services.py:545`, `voucher_redemptions.hold`
dòng 600, `batches.reserve` dòng 628), nên rollback là đủ. Test bằng cách patch `ensure_ordering_open` cho lần gọi thứ
hai raise, rồi kiểm `Batch.qty_reserved` và lượt mã về như trước, không có dòng `SalesOrder` mới.

### 3.3 Đơn cũ vẫn chạy (OS-1-AC2)

Không chạm: `ShopOrderCheckoutView` (thanh toán đơn đã có), IPN/webhook, xác nhận tay, gọi xác nhận, giao hàng. Có test
hồi quy: đang tạm ngưng, đơn BOOKED cũ vẫn lập được tham số cổng và nhận IPN khớp đủ.

### 3.4 Shop phân biệt tạm ngưng và lỗi hệ thống (OS-1-AC8)

| Phản hồi tạo đơn | Màn Shop |
|---|---|
| `code === "SHOP_PAUSED"` | Màn tạm ngưng (§6.4, câu A) |
| `code === "SHOP_CLOSED"` | Màn tạm ngưng như cũ (thiếu chính sách, luật cũ) |
| 503 khác, 502/504, 500, lỗi mạng | Banner lỗi hệ thống (§6.4, câu B), giữ form, cho bấm lại |

Sửa `CheckoutScreen.tsx:678`: bỏ vế `|| err.status === 503`; thêm nhánh 5xx/mạng trước dòng `setBanner(err.message …)`
(dòng 697). Không đổi các nhánh 409/429/VALIDATION.

### 3.5 Bộ nhớ đệm (OS-1-AC4)

- Nguồn quyết định duy nhất là `create_order` đọc DB → mở lại là đặt được ngay, kể cả khi trình duyệt còn site-info cũ.
- Màn thanh toán gọi `GET /api/shop/ordering-status/` lúc mở (song song với `getSiteInfo()` và `getPrivacyPolicy()` ở
  `CheckoutScreen.tsx:212`), hàm mới **không** đi qua cache của `features/site/api.ts`. Đang tạm ngưng → hiện màn tạm
  ngưng ngay, khỏi điền form. Lỗi gọi endpoint này → coi như đang mở (POST vẫn chặn đúng).
- Màn tạm ngưng có nút "Thử lại" gọi lại endpoint; mở rồi thì về form, giỏ còn nguyên (OS-1-AC1).

---

## 4. OS-2 — đơn chuyển thiếu không tự huỷ

### 4.1 Định nghĩa "đã có tiền về"

Hàm mới trong `backend/apps/sales/payments/services.py`:

```python
def has_received_payment(order) -> bool:
    """OS-2 (BR-BH-03 sửa): đơn có ít nhất một khoản tiền thật đang tính cho đơn."""
    return _countable_payments(order).exists()
```

Tức là có `PaymentTransaction` với `sales_order = order`, `match_status ∈ {MATCHED, UNDERPAID}`, **không** đã hoàn
(`resolution = REFUNDED`) và **không** có phiếu hoàn PENDING/REFUNDED gắn khoản đó (`services.py:229-246`). Với đơn
BOOKED, khoản MATCHED không thể có (khớp đủ là đơn rời BOOKED, dòng 304-309), nên thực tế = "có khoản UNDERPAID còn
tính". ORPHAN, UNMATCHED, OVERPAID không tính.

Đơn giữ chờ tiền (gọi tắt **đơn thiếu tiền quá giờ**) = `status = BOOKED` và `booked_expires_at < now` và
`has_received_payment`. Không thêm field, không thêm trạng thái đơn: là trạng thái **suy ra**, nên không cần
migration, không đổi nghĩa `BOOKED`.

Truy vấn hàng loạt (Cần chú ý, KPI, health check) dùng một `Exists(...)` subquery tương đương, đặt cạnh
`has_received_payment` (`underpaid_held_orders(now)` trả queryset) để mọi chỗ đọc cùng một định nghĩa.

### 4.2 Sửa `cancel_unpaid_expired` (`services.py:686`)

```python
for pk in expired_ids:
    with transaction.atomic():
        o = SalesOrder.objects.select_for_update().get(pk=pk)
        if o.status != SalesOrder.Status.BOOKED:
            continue
        if payment_services.has_received_payment(o):   # OS-2: kiểm DƯỚI khoá đơn
            continue                                    # giữ hàng, không audit (chạy mỗi phút sẽ ngập nhật ký)
        ... (giữ nguyên phần nhả giữ chỗ, AUTO_CANCELLED, nhả lượt mã, audit)
```

- Kiểm **sau** `select_for_update` của đơn: `_record_payment` cũng khoá đơn trước (`payments/services.py:266`), nên job
  và tiền về xếp hàng trên cùng dòng đơn.
- Vẫn idempotent (BR-BH-04): chạy lại không đổi gì với đơn đang giữ.
- `expired_ids` vẫn lấy mọi BOOKED quá hạn; đơn giữ bị quét lại mỗi lần chạy. Số đơn thiếu tiền nhỏ, chấp nhận. Nếu
  sau này nhiều thì lọc bằng `~Exists(...)` ở truy vấn ngoài, vẫn giữ lần kiểm dưới khoá.
- Import `apps.sales.payments.services` trong hàm (payments đã import orders ở tầng model, tránh vòng).

### 4.3 Ca biên

| Ca | Diễn biến | Kết quả |
|---|---|---|
| Tiền thiếu về **đúng lúc** job chạy, tiền khoá đơn trước | Job chờ khoá, đọc lại thấy khoản UNDERPAID | Không huỷ (OS-2-AC1) |
| Như trên, job khoá trước | Job huỷ, nhả hàng; tiền chờ khoá rồi thấy AUTO_CANCELLED | Khoản thành ORPHAN, vào hàng chờ để hoàn (BR-TT-05, như cũ) |
| Khoản đủ tiền về sau mốc nhưng job chưa chạy | `_record_payment` không xét TTL (dòng 279-288), khớp đủ | Đơn đi tiếp (như cũ) |
| Chưa trả đồng nào | | Tự huỷ như cũ (OS-2-AC2) |
| Chuyển thiếu rồi bù, tổng đủ | Khoản bù cũng là UNDERPAID (so từng khoản, dòng 285) | Đơn vẫn giữ; Chủ bấm "Xác nhận đơn" ở Hàng chờ (`resolve_payment` CONFIRM_ORDER, Q9) → hoá đơn, PROCESSING, đi tiếp (OS-2-AC4). Tự xác nhận khi đủ tổng là đổi BR-TT-04, đưa Duy (🟡 Q2) |
| Chuyển thiếu, bù vẫn thiếu | Hai khoản UNDERPAID | Đơn vẫn giữ, số thiếu giảm |
| Chủ lập phiếu hoàn cho khoản duy nhất (không bấm huỷ) | Khoản hết "tính" (`_countable_payments` loại phiếu PENDING) | Lần chạy job kế tiếp tự huỷ, nhả hàng. Phiếu thất bại (FAILED) thì khoản lại tính, nhưng đơn đã AUTO_CANCELLED — không khôi phục; tiền vẫn ở hàng chờ |
| Tiền về muộn sau khi Chủ đã huỷ đơn thiếu tiền | Đơn CANCELLED → ORPHAN (dòng 279) | Vào hàng chờ, hoàn như cũ |
| Đơn đã tự huỷ trước bản này (OS-2-AC7) | Job chỉ quét BOOKED | Không khôi phục, không đổi |
| Khoản có `duplicate_warning` | `flag_possible_duplicate` (dòng 455-485) chỉ gắn nhãn cho OVERPAID/ORPHAN/UNMATCHED, nhưng khoản UNMATCHED có nhãn được gắn đơn (`_attach_to_order`, dòng 810) sẽ thành UNDERPAID và **giữ nhãn**. `_countable_payments` không loại nhãn | Vẫn tính là tiền về, giữ đơn; huỷ đơn thì 409 `PAYMENT_DUPLICATE_WARNING` buộc Chủ đối chiếu sao kê trước (§4.4 bước 4) |

Chỗ khác phải biết về đơn thiếu tiền quá giờ:

- `check_ttl_job_health.py:31`: loại đơn có tiền (`~Exists`) khỏi đếm, nếu không job giám sát báo "job chết" giả.
- `dashboard_api.py:76-79` KPI "Sắp hết giữ chỗ": loại đơn có tiền.
- `next_steps.py:72-87`: đơn có tiền thì **không** thêm bước `auto_cancel`; thay bằng bước `cancel_underpaid` (§4.4).
- `checkout.py:121`: giữ nguyên — quá mốc không mở lại cổng thanh toán; khách bù bằng cách Lộc hướng dẫn qua điện thoại.

### 4.4 Huỷ đơn thiếu tiền (OS-2-AC5)

`cancel_paid_order` không dùng được (đòi PAID/PROCESSING + hoá đơn, `services.py:782-787`). Service mới trong
`backend/apps/sales/orders/services.py`:

```python
UNDERPAID_CANCEL_REASON_LABELS = {
    "CUSTOMER_NO_TOP_UP": "Khách không chuyển bù",
    "CUSTOMER_CHANGED_MIND": "Khách đổi ý",
    "UNREACHABLE": "Không liên lạc được khách",
    "OTHER": "Lý do khác",
}

def cancel_underpaid_order(*, order, actor, reason_code, cancel_note="", request_id=None) -> dict:
```

Trong một `transaction.atomic()`, khoá theo thứ tự **đơn → giao dịch** (như `resolve_payment`, `payments/services.py:785-789`):

1. `select_for_update` đơn. Phải `BOOKED` và `has_received_payment` (đọc dưới khoá), không thì 400
   `UNDERPAID_CANCEL_NOT_ALLOWED`. **Không** đòi quá mốc: Lộc có thể huỷ ngay khi khách báo không bù.
2. Kiểm `cancel_note` như `cancel_paid_order` (`services.py:771-775`: ≤ 200 ký tự, chặn dãy số dài).
3. Nhả giữ chỗ từng `SalesOrderLineBatch` (`batches.release`, như `cancel_unpaid_expired` dòng 704-706), nhả lượt mã
   (`voucher_redemptions.release`), `status = CANCELLED`, `cancel_note`.
4. Với mỗi khoản trong `_countable_payments(o)` còn OPEN và `payment_refundable_amount > 0`: gọi
   `refunds.services.create_refund_for_payment(payment=…, amount=<còn hoàn được>, reason=<nhãn lý do>, actor=actor,
   request_id=uuid.uuid5(<request_id>, str(payment.pk)), acknowledge_duplicate_warning=False)`
   (`Refund.request_id` là `UUIDField` unique, `backend/apps/sales/models/refunds.py:42`, nên mỗi khoản cần một UUID
   suy ra cố định từ `request_id` của lần bấm) (`refunds/services.py:96`). Khoản có
   nhãn nghi trùng → 409 `PAYMENT_DUPLICATE_WARNING` lọt ra, **rollback cả lần huỷ**; FE báo "đối chiếu sao kê ở
   Hàng chờ trước". Phiếu sinh ra ở trạng thái PENDING, Chủ chuyển khoản trả rồi xác nhận như luồng S13 hiện có
   (`confirm_refund` → `mark_payment_refunded`).
5. `record_audit("cancel_underpaid_order", actor, obj=o, changes={"status": {"from": "BOOKED", "to": "CANCELLED"}, "reason_code": …, "refund_ids": [...], "paid_total": …}, note=_cancel_audit_note(...))` — chỉ nhãn, không chữ gốc (bất biến 9).

Không có hoá đơn nên **không** có chứng từ đảo doanh thu (doanh thu chưa từng ghi). Không đụng kho thật (chỉ nhả giữ chỗ).

API: action mới trên viewset đơn ERP hiện có, `POST /api/sales/orders/{id}/cancel-underpaid/`, body
`{"reason_code": "CUSTOMER_NO_TOP_UP", "cancel_note": "", "request_id": "<uuid>"}`. Quyền: **cả hai**
`sales.cancel_paid_order` và `sales.create_refund` (Chủ, Quản lý — `accounts/migrations/0002_seed_permission_groups.py:64-70`).
`request_id` chống bấm đúp: gửi lại cùng mã → trả kết quả cũ (theo `find_duplicate`, `refunds/services.py:66`).

Response:
```json
{"order": {"id": 12, "code": "SO261227-ABC123", "status": "CANCELLED"},
 "refunds": [{"id": 40, "amount": "150000", "status": "PENDING"}]}
```

`next_steps.py`: thêm bước `cancel_underpaid` ("Huỷ và hoàn phần đã trả", who Quản lý/Chủ) khi BOOKED và
`has_received_payment`; `available_actions` tự có theo (`services.py:846`).

### 4.5 Hiển thị ở Cần chú ý (OS-2-AC3)

`backend/apps/delivery/attention_api.py`: thêm nhánh 5 cho người có `sales.confirm_payment_manual` (người xử lý Hàng
chờ; hiện chỉ Chủ). Điều kiện 403 ở dòng 40 thêm `has_payment`.

```json
"underpaid_held": {
  "count": 2,
  "items": [
    {"order_id": 12, "order_code": "SO261227-ABC123", "total_amount": "450000", "paid_total": "300000",
     "missing": "150000", "hold_expired_at": "2026-12-27T03:40:00Z"}
  ]
}
```

- Tối đa 10 dòng, cũ nhất trước (`booked_expires_at` tăng dần). Tiền dạng chuỗi như `money_str`.
- Chỉ mã đơn và tiền khách trả/tổng đơn: **không** tên, SĐT, địa chỉ, giá vốn (OS-2-AC6).
- "Quá giờ bao lâu" do FE tính từ `hold_expired_at` và giờ máy chủ (`as_of` của summary), hiện "quá 2 giờ 15 phút".

Hàng chờ thanh toán: `PaymentTransactionSerializer.get_order` (`payments/serializers.py:126-136`) thêm
`"missing"`, `"reserved_until"` (`booked_expires_at`), `"held_for_payment"` (đơn thiếu tiền quá giờ). Endpoint vẫn chỉ
Chủ. Không thêm field cá nhân.

Danh sách đơn và chi tiết đơn ERP (`orders/serializers.py:53,116` đã có `reserved_until`): thêm `held_for_payment`
(bool) để FE không đổi chip sang "Hết giờ giữ chỗ". `dashboard_api.py` `recent_orders` thêm cùng khoá.

### 4.6 Khách thấy gì trên trang đơn Shop

`shop_state.order_state` (`shop_state.py:39-43`): BOOKED, quá mốc, `has_payment` (đã truyền vào hàm) → state mới
**`payment_short`**. Nhãn ở `shop_labels.SHOP_STATE_LABELS`: "Đã nhận một phần tiền". Tra đơn trả thêm
`paid_total` và `missing` **chỉ** ở state này (số tiền của chính đơn khách đang tra, đã qua xác thực mã đơn + SĐT/token).
`has_payment` phải tính bằng `has_received_payment` cho đơn BOOKED (hiện `has_payment_transaction` dùng
`late_payment_total`, dòng 34-36, gồm cả ORPHAN — đơn BOOKED không có ORPHAN nên kết quả giống, nhưng dùng một định nghĩa).

FE Shop `orderState.ts`: `case "payment_short"` → màn `payment_short`, không đồng hồ, không mã QR, hỏi lại chậm
(`POLL_SLOW_MS`) để thấy khi Lộc xác nhận. `effectiveState` (dòng 114-116) giữ nguyên (chỉ đổi `awaiting_payment`).

---

## 5. Câu chữ đề xuất cho `doc/business-process-spec.md` (điều phối áp sau khi Duy duyệt)

**BR-BH-03 (thay dòng 379):**

> | BR-BH-03 | TTL giữ chỗ **30 phút** (D). Job nền quét và nhả đơn **chưa có khoản tiền nào về**. **(D) 2026-12-27** — Đơn đã có ít nhất một khoản tiền về khớp đơn mà còn thiếu (chuyển thiếu, BR-TT-04) thì **không tự huỷ** khi hết giờ: hàng vẫn giữ cho đơn, đơn hiện ở Cần chú ý và Hàng chờ thanh toán kèm số thiếu và thời gian quá giờ. Lộc xử lý bằng một trong hai cách: khách bù đủ thì xác nhận đơn (BR-TT-09); khách không bù thì huỷ đơn, nhả hàng và lập phiếu hoàn phần đã trả (BR-HT). Khoản đã hoàn hoặc đang có phiếu hoàn không tính là "tiền về". Đơn tự huỷ trước ngày áp luật không khôi phục. *(sửa 2026-12-27, xem decisions.md)* |

**BR-BH-28 (thêm vế cuối):** "… tự huỷ khi hết thời gian giữ chỗ (BR-BH-03)**, hoặc Chủ/Quản lý huỷ đơn đã chuyển thiếu
(BR-BH-03 sửa 27/12)**."

**BR-BH-37 (mới):**

> | BR-BH-37 | **(D) 2026-12-27** — **Tạm ngưng nhận đơn Shop.** Chủ và Quản lý bật/tắt trong ERP, chọn lý do từ danh sách cố định (không chữ tự do). Khi tạm ngưng: khách vẫn xem hàng, giỏ giữ nguyên, không tạo được đơn mới; Shop hiện câu tạm ngưng kèm hotline lấy từ cấu hình cửa hàng. Đơn đã có trước đó vẫn thanh toán, gọi xác nhận, giao như thường. Bật/tắt ghi AuditLog (ai, lúc nào, lý do). Mở lại có hiệu lực ngay, không chờ bộ nhớ đệm. API công khai trả cờ tạm ngưng và mốc bắt đầu, không trả người bấm. Shop phân biệt "tạm ngưng" với "hệ thống lỗi". *(mới, (D) 2026-12-27, xem decisions.md)* |

**Bảng §1.5 quyền Tầng 2:** thêm `pause_shop_ordering` — Chủ ✓, Quản lý ✓, các vai khác ✗.

---

## 6. Màn hình và câu chữ

### 6.1 ERP — nút tạm ngưng / mở lại

Đặt ở **Tổng quan**, ngay trên dải 5 số liệu (`erp-console/features/overview/components/OverviewScreen.tsx:166`),
thành phần mới `ShopOrderingBanner` trong `features/overview/components/`, dữ liệu từ `GET /api/sales/shop-ordering/`
(gọi riêng như khối Cần chú ý, lỗi thì ẩn dải, không làm hỏng màn).

| Trạng thái | Người có quyền (`can_toggle`) | Người không có quyền |
|---|---|---|
| Đang nhận đơn | Dòng nhỏ "Shop đang nhận đơn" + nút phụ "Tạm ngưng nhận đơn" | Không hiện gì |
| Đang tạm ngưng | Dải cảnh báo + nút chính "Mở lại nhận đơn" | Dải cảnh báo, không nút |

- Bấm "Tạm ngưng nhận đơn" → hộp thoại: tiêu đề "Tạm ngưng nhận đơn Shop?", chọn một lý do (radio từ `reasons`),
  câu "Khách vẫn xem được hàng nhưng chưa đặt được đơn mới. Đơn đã đặt vẫn chạy như thường.", nút "Tạm ngưng" (nguy
  hiểm) / "Thôi". Bắt chọn lý do mới bật nút.
- Bấm "Mở lại nhận đơn" → hộp thoại xác nhận ngắn "Mở lại nhận đơn? Khách đặt được ngay." / "Mở lại".
- `changed=false` → toast "Shop đã ở trạng thái này rồi." và tải lại dải.
- 403 → toast "Bạn không có quyền tạm ngưng nhận đơn." (không xảy ra nếu FE ẩn đúng).

### 6.2 ERP — dải báo (OS-1-AC7)

"Shop đang tạm ngưng nhận đơn từ 10:15 27/12, lý do: Thanh toán đang trục trặc." Giờ hiển thị Asia/Ho_Chi_Minh
(`shared/lib/format`). Có thêm "· người bấm: Chủ vựa" khi `paused_by` khác null. `role="status"`.

Tổng quan chỉ mở được cho Chủ, Quản lý, NV kho (`features/overview/README.md`, `shared/lib/nav.ts`). NV giao, NV gọi
xác nhận không vào Tổng quan nên không thấy dải → 🟡 Q5 (mặc định: chỉ Tổng quan, đúng chữ AC7).

### 6.3 ERP — đơn thiếu tiền quá giờ

- `features/overview/view.ts` `attentionRows`: dòng mới khoá `underpaid_held`, nhãn "đơn chuyển thiếu đang chờ xử lý",
  `crit: true`, href `/orders/payments/?state=open`. Dưới dòng đếm liệt kê tối đa 10 đơn: "SO… · thiếu 150.000 đ · quá giờ
  2 giờ 15 phút", bấm mở `/orders/detail/?id=`.
- `features/orders/orderDetailModel.ts` `effectiveOrderStatus`/`holdInfo`: nhận thêm `heldForPayment`; true thì không đổi
  chip, ô "Còn giữ chỗ" hiện "Quá giờ, đang chờ xử lý tiền thiếu". Sửa mọi chỗ gọi (`OrdersScreen.tsx:73,78`,
  `OrderDetailScreen.tsx:126`, `features/overview/view.ts:4`).
- Menu chi tiết đơn (`orderDetailModel.ts:110-113`): khi `available_actions` có `cancel_underpaid` → mục "Huỷ và hoàn phần
  đã trả" (không còn khoá `BLOCKED_CANCEL_BOOKED`). Hộp thoại mới dựa trên `CancelOrderModal.tsx`: chọn lý do (4 nhãn §4.4),
  ghi chú tuỳ chọn, câu "Hàng giữ cho đơn sẽ được nhả. Hệ thống lập phiếu hoàn {paid_total} chờ anh/chị chuyển trả."
- `PaymentQueueScreen.tsx`: dòng có `order.held_for_payment` thêm chip "Đơn quá giờ, đang giữ" và cột/ghi chú "Thiếu
  {missing}".

### 6.4 Shop — câu chữ

**A. Đang tạm ngưng** (thay `EmptyState` ở `CheckoutScreen.tsx:800-818` khi lý do là tạm ngưng; khi `SHOP_CLOSED` giữ câu cũ):
- Tiêu đề: "Cá Về tạm ngưng nhận đơn online"
- Mô tả: "Bạn vẫn xem hàng được, giỏ hàng vẫn được giữ. Gọi {hotline} để đặt hàng, hoặc quay lại sau ít phút."
  (hotline lấy `pickHotline(seller.phone, confirmation_policy.hotline)`, dòng 205-208; trống thì "Liên hệ Cá Về để đặt hàng.")
- Nút: "Gọi {hotline}" · "Thử lại" · "Xem giỏ".

**B. Lỗi hệ thống** (banner trên form, form giữ nguyên):
- "Hệ thống đang bận nên chưa đặt được hàng. Bạn bấm Đặt hàng lại sau ít phút, hoặc gọi {hotline} để đặt."

**C. Trang đơn state `payment_short`:**
- Tiêu đề: "Cá Về đã nhận một phần tiền"
- Mô tả: "Đơn còn thiếu {missing}. Hàng vẫn được giữ cho bạn. Cá Về sẽ gọi để hướng dẫn chuyển bù hoặc hoàn lại phần
  đã chuyển. Cần gấp, gọi {hotline}."

Không ghi tên cổng thanh toán, không nói về hoàn tiền chi tiết trên Shop ngoài câu C (luật Shop: không hiện luồng hoàn
tiền; câu C chỉ báo khả năng, cần Duy duyệt → 🟡 Q6).

---

## 7. Bảng rủi ro

| Rủi ro | Chỗ | Cơ chế chặn | Test bắt lỗi |
|---|---|---|---|
| Rò giá vốn | `attention_api` nhánh mới, `PaymentTransactionSerializer.order`, `shop-ordering` API | Chỉ trả tiền khách trả/tổng đơn; serializer liệt kê field; không đọc `*LineBatch.unit_cost` | Gọi bằng `warehouse_staff`/`manager`: assert không có `unit_cost`, `landed_unit_cost`, `cogs` trong JSON |
| Rò dữ liệu khách | Cần chú ý, Hàng chờ, AuditLog, tra đơn `payment_short` | Chỉ mã đơn + tiền; lý do là mã cố định; `cancel_note` chặn dãy số dài, nhật ký chỉ ghi nhãn | Assert không có khoá `name`, `phone`, `delivery_address`, `customer` trong `underpaid_held`; AuditLog `pause_shop_ordering` không có chữ tự do |
| Lộ người bấm ra công khai | site-info, `/api/shop/ordering-status/` | Dict dựng tường minh 2 khoá | Test JSON khoá `ordering` đúng `{"paused","paused_since"}` |
| Leo quyền tạm ngưng | POST pause/resume | `require_perm("sales.pause_shop_ordering")`; FE ẩn nút chỉ là phụ | Token từng Group: `warehouse_staff`, `delivery_staff`, `customer_service` → 403 và `is_paused` không đổi; `owner`, `manager` → 200; chưa đăng nhập → 401 |
| Leo quyền huỷ đơn thiếu tiền | `cancel-underpaid` | Đòi cả `cancel_paid_order` và `create_refund` | 3 vai nhân viên → 403, đơn vẫn BOOKED, không phiếu hoàn |
| Đơn nửa chừng / giữ hàng mồ côi | `create_order` | Hai lần kiểm, lần hai trong `atomic` | Patch lần kiểm hai raise → không có đơn, `qty_reserved` và lượt mã như trước |
| Huỷ nhầm đơn đã có tiền | `cancel_unpaid_expired` | Kiểm `has_received_payment` dưới khoá đơn | Đơn có UNDERPAID quá hạn → vẫn BOOKED, giữ chỗ còn; chạy job 2 lần không đổi; đơn không tiền → AUTO_CANCELLED |
| Đua tiền về với job | job ↔ `_record_payment` | Cả hai khoá dòng đơn trước | `TransactionTestCase` + `skipUnless(postgresql)`: luồng chính giữ khoá đơn, ghi UNDERPAID, luồng job chờ khoá rồi bỏ qua (chạy trên cloud, decisions 10/10) |
| Hàng bị khoá vô hạn | đơn thiếu tiền không ai xử lý | Hiện ở Cần chú ý; mốc nhắc lại do Duy chốt (🔴 Q1) | Test Cần chú ý đếm đúng; health check không báo giả |
| Báo động giả "job chết" | `check_ttl_job_health` | Loại đơn có tiền | Test: chỉ có đơn thiếu tiền quá hạn → exit 0; có đơn không tiền quá hạn → exit 1 |
| Migration | 0026, 0027 | Chỉ thêm bảng + quyền; RunPython có hàm lùi | `makemigrations --check --dry-run` sạch; test quyền sau migrate: owner/manager có, 3 vai khác không |
| Thanh toán: hoàn trùng | `cancel_underpaid_order` | Khoá đơn → giao dịch; `create_refund_for_payment` khoá giao dịch và kiểm còn hoàn được; `request_id` | Bấm huỷ 2 lần cùng `request_id` → 1 bộ phiếu; khoản nghi trùng → 409, đơn vẫn BOOKED |
| Thanh toán: khách bù sau khi huỷ | `_record_payment` | Đơn CANCELLED → ORPHAN (sẵn có) | Test: huỷ rồi webhook về → ORPHAN, OPEN |
| Hiệu năng tạo đơn | thêm 2 `SELECT` pk | Không khoá, không cache | Không cần test riêng |
| Shop gộp lỗi | `CheckoutScreen` | Chỉ `SHOP_PAUSED`/`SHOP_CLOSED` ra màn tạm ngưng | Playwright: mock 503 không mã → banner lỗi hệ thống; 503 `SHOP_PAUSED` → màn tạm ngưng có hotline |

---

## 8. Lô giao việc

Chi tiết ở `02c-giao-viec.md`. Tóm tắt: **Lô 1 BE** (OS-1 + OS-2 backend) ∥ **Lô 2 FE Shop** ∥ **Lô 3 FE ERP**, FE mock
theo contract §2–§4. Sau đó QA lô (Sonnet), rồi Tech Lead review diff.

---

## 9. Câu hỏi mở cho Duy

| # | Mức | Câu hỏi | Mặc định nếu Duy chưa trả lời |
|---|---|---|---|
| Q1 | 🔴 | Đơn chuyển thiếu được giữ hàng **tối đa bao lâu** thì nhắc lại? Hàng đang giữ là hàng không bán được cho khách khác. | Không tự huỷ bao giờ (đúng quyết định 27/12). Quá **24 giờ** thì dòng ở Cần chú ý đổi chữ "quá 24 giờ, cần xử lý ngay" (tham số `UNDERPAID_HOLD_ALERT_HOURS=24`). Không gửi tin ra ngoài. |
| Q2 | 🟡 | Khách bù đủ thì đơn **tự đi tiếp** hay vẫn để Lộc bấm "Xác nhận đơn" như hôm nay (Q9 cũ)? Tự đi tiếp là đổi BR-TT-04. | Giữ như hôm nay: Lộc bấm xác nhận ở Hàng chờ. |
| Q3 | 🟡 | Huỷ đơn thiếu tiền: Quản lý có được làm không, hay chỉ Chủ? (Huỷ sinh phiếu hoàn, là việc tiền rời túi.) | Như huỷ đơn đã thanh toán hiện nay: Chủ và Quản lý (đều có `cancel_paid_order` + `create_refund`). Chuyển tiền trả vẫn là Chủ xác nhận. |
| Q4 | 🟡 | API công khai có trả **lý do** tạm ngưng cho đội trực không? | Không. Chỉ cờ và mốc bắt đầu. |
| Q5 | 🟡 | NV giao hàng và NV gọi xác nhận không vào Tổng quan. Có cần dải báo tạm ngưng ở khung chung của ERP (mọi màn) không? | Chỉ ở Tổng quan, đúng chữ OS-1-AC7. |
| Q6 | 🟡 | Trang đơn Shop với đơn thiếu tiền có được nói "bù hoặc hoàn lại phần đã chuyển" không (Shop hiện không nói về hoàn tiền)? | Có, câu C §6.4. |
| Q7 | 🟡 | Danh sách lý do tạm ngưng (5 mục §1.1) đã đủ chưa? | Dùng 5 mục đó. |
