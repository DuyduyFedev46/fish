"""Đơn hàng + dòng đơn + giữ chỗ theo lô (P-05, BR-PQ-11, BR-BH-02/06/07/08)."""
from decimal import Decimal

from django.core.validators import MinValueValidator
from django.db import models

from .customers import Customer


class SalesOrder(models.Model):
    """Đơn hàng. Do Hệ thống tạo khi khách đặt trên Shop (BR-PQ-11)."""

    class Status(models.TextChoices):
        BOOKED = "BOOKED", "Giữ chỗ"            # giữ kg trong lô, chưa trừ tồn thật
        PAID = "PAID", "Đã thanh toán"          # webhook xác nhận
        PROCESSING = "PROCESSING", "Đang xử lý"  # đã trừ kho + ghi doanh thu
        COMPLETED = "COMPLETED", "Hoàn tất"
        CANCELLED = "CANCELLED", "Đã huỷ"        # cancel_paid_order (P-07)
        AUTO_CANCELLED = "AUTO_CANCELLED", "Hết giờ giữ chỗ"

    code = models.CharField("Mã đơn", max_length=32, unique=True)
    customer = models.ForeignKey(
        Customer, on_delete=models.PROTECT, related_name="orders", verbose_name="Khách hàng"
    )
    status = models.CharField(
        "Trạng thái", max_length=16, choices=Status.choices, default=Status.BOOKED
    )
    delivery_address = models.TextField("Địa chỉ giao")  # bắt buộc (BR-BH-09); dòng đầy đủ, máy chủ ghép khi có phần tách
    # STA-02 (BR-BH-29/34/35): địa chỉ có cấu trúc. address_scheme="" = địa chỉ tự do (đơn cũ, Shop bản cũ, sửa chữ ở CS-12).
    # Chỉ máy chủ ghi (editable=False) để không lệch dòng đầy đủ. street_address là dữ liệu cá nhân (bất biến 9).
    ADDRESS_SCHEME_CHOICES = [
        ("current", "Địa chỉ mới (từ 01/07/2025)"),
        ("legacy", "Địa chỉ cũ (trước 01/07/2025)"),
    ]
    address_scheme = models.CharField(
        "Kiểu địa chỉ", max_length=16, choices=ADDRESS_SCHEME_CHOICES, blank=True, default="", editable=False
    )
    province_code = models.CharField("Mã tỉnh/thành", max_length=8, blank=True, default="", editable=False)
    district_code = models.CharField("Mã quận/huyện", max_length=8, blank=True, default="", editable=False)
    ward_code = models.CharField("Mã phường/xã", max_length=8, blank=True, default="", editable=False)
    street_address = models.CharField("Số nhà, tên đường", max_length=200, blank=True, default="", editable=False)
    phone = models.CharField("SĐT nhận hàng", max_length=20)
    total_amount = models.DecimalField(
        "Tổng tiền", max_digits=14, decimal_places=2, default=Decimal("0")
    )
    booked_expires_at = models.DateTimeField(
        "Hết hạn giữ chỗ", null=True, blank=True,
        help_text="created_at + TTL (mặc định 30') — job nền quét & nhả (BR-BH-03/04).",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    # P1/BR-TT-17 (Q5): đếm số lần lập tham số thanh toán cổng cho đơn này. Lần 1 gửi SePay
    # đúng `code`; từ lần 2 (thanh toán lại, UC-2) thêm hậu tố "-<n>" vào order_invoice_number
    # — GIẢ ĐỊNH một số cổng có thể từ chối dùng lại đúng mã cũ. Adapter (P2) đã cài sẵn
    # `strip_order_retry_suffix` bóc ĐÚNG định dạng này (`^(SO\d{6}-[0-9A-Za-z]{6})(?:-\d+)?$`)
    # khi khớp đơn — hai bên đã đối chiếu (xem 03-dev-notes.md).
    checkout_attempts = models.PositiveIntegerField(
        "Số lần lập tham số thanh toán cổng", default=0,
    )
    # Lô 3b (nợ D3 lô 3+4): lần gần nhất khách được đưa sang cổng thanh toán. Trang đơn Shop đếm "Đã chờ" từ mốc này
    # (`payment_pending_since` trong tra đơn) thay vì sessionStorage. Không phải dữ liệu cá nhân, không đổi trạng thái đơn.
    payment_started_at = models.DateTimeField(
        "Mở cổng thanh toán lần gần nhất", null=True, blank=True, editable=False,
    )
    # Ghi chú khi huỷ đơn đã thanh toán với lý do OTHER (bắt buộc ở API). Chữ nằm ở chứng từ,
    # không chép vào AuditLog (bất biến 9, TL-AN-M1). Lọc SĐT/số tài khoản theo BR-GH-19.
    cancel_note = models.CharField("Ghi chú huỷ đơn", max_length=200, blank=True, default="")
    # KHÔNG có trường phí giao hàng (BR-BH-10 — outscope hoàn toàn).

    # BR-BH-27 (SHOP-3-01): khoá chống tạo trùng do Shop sinh khi mở trang thanh toán; gửi lại cùng mã thì trả đơn cũ.
    client_request_id = models.UUIDField(
        "Mã yêu cầu tạo đơn (chống trùng)", null=True, blank=True, unique=True, editable=False,
    )

    # BR-BH-31: dấu vân IP khách lúc đặt (HMAC với khoá bí mật, KHÔNG lưu IP thô) để đếm số đơn đang giữ chỗ cùng IP.
    client_ip_hash = models.CharField(
        "Dấu vân IP lúc đặt (HMAC)", max_length=64, blank=True, default="", db_index=True, editable=False,
    )

    # Khung go-live pháp lý (GL-03, BR-BH-17, bất biến 9)
    privacy_consent_at = models.DateTimeField(
        "Đồng ý xử lý dữ liệu lúc",
        null=True,
        blank=True,
        editable=False,
    )
    privacy_policy_version = models.ForeignKey(
        "content.EntryVersion",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        editable=False,
        related_name="+",
        verbose_name="Phiên bản chính sách bảo mật đã đồng ý",
    )

    class Meta:
        verbose_name = "Đơn hàng"
        verbose_name_plural = "Đơn hàng"
        ordering = ["-created_at", "-id"]
        # BR-PQ-11: không ai được tạo/xoá tay — chỉ còn view/change.
        default_permissions = ("view", "change")
        permissions = [
            ("cancel_paid_order", "Huỷ đơn đã thanh toán"),
            ("view_privacy_consent", "Xem bằng chứng đồng ý xử lý dữ liệu của đơn"),
            # PV-07 (BR-PQ-38): tên, SĐT, địa chỉ khách trên đơn, hoá đơn, phiếu hoàn tiền. Khác `view_customer_list`.
            ("view_order_customer_info", "Xem thông tin khách trên đơn, hoá đơn, phiếu hoàn tiền"),
        ]
        indexes = [
            models.Index(fields=["status", "booked_expires_at"]),
        ]

    def __str__(self):
        return self.code


class SalesOrderLine(models.Model):
    """Dòng đơn — giá & công thức BUNDLE đóng băng tại thời điểm đặt (BR-BH-08)."""

    order = models.ForeignKey(
        SalesOrder, on_delete=models.CASCADE, related_name="lines", verbose_name="Đơn"
    )
    item = models.ForeignKey(
        "catalog.Item", on_delete=models.PROTECT, related_name="+", verbose_name="Mặt hàng"
    )
    qty = models.DecimalField(
        "Số lượng (kg)", max_digits=12, decimal_places=3,
        validators=[MinValueValidator(Decimal("0.001"))],
    )
    rate = models.DecimalField(  # ảnh chụp ItemPrice tại thời điểm đặt (BR-DM-02)
        "Đơn giá (đ/kg)", max_digits=14, decimal_places=2
    )
    list_rate = models.DecimalField(
        "Giá niêm yết lúc đặt", max_digits=14, decimal_places=2, null=True, blank=True
    )
    bundle_snapshot = models.JSONField(
        "Ảnh chụp công thức combo", default=dict, blank=True,
        help_text="Công thức BundleLine đóng băng lúc đặt (BR-DM-07).",
    )
    pricing_rule = models.ForeignKey(
        "catalog.PricingRule", on_delete=models.PROTECT, null=True, blank=True,
        related_name="+", verbose_name="Ưu đãi áp dụng",
    )
    discount_amount = models.DecimalField(
        "Giảm giá (đ)", max_digits=14, decimal_places=2, default=Decimal("0")
    )
    amount = models.DecimalField(
        "Thành tiền", max_digits=14, decimal_places=2, default=Decimal("0")
    )

    class Meta:
        verbose_name = "Dòng đơn"
        verbose_name_plural = "Dòng đơn"
        default_permissions = ("view",)  # con của SalesOrder (system-written)

    def __str__(self):
        return f"{self.order.code} · {self.item.code} × {self.qty}kg"


class SalesOrderLineBatch(models.Model):
    """
    Giữ chỗ ở MỨC LÔ (BR-BH-02). Một dòng đơn được phép ăn nhiều lô (BR-BH-06).
    Với BUNDLE, các bản ghi này là của từng thành phần (BR-BH-07).
    """

    order_line = models.ForeignKey(
        SalesOrderLine, on_delete=models.CASCADE, related_name="batch_allocations",
        verbose_name="Dòng đơn",
    )
    batch = models.ForeignKey(
        "inventory.Batch", on_delete=models.PROTECT, related_name="reservations",
        verbose_name="Lô",
    )
    component_item = models.ForeignKey(
        "catalog.Item", on_delete=models.PROTECT, related_name="+",
        verbose_name="Mặt hàng thực trừ",
        help_text="Với BUNDLE là thành phần; với SIMPLE trùng item của dòng.",
    )
    qty = models.DecimalField("Số kg giữ", max_digits=12, decimal_places=3)
    unit_cost = models.DecimalField(  # NHẠY CẢM — ảnh chụp landed_unit_cost
        "Giá vốn ảnh chụp", max_digits=14, decimal_places=4, default=Decimal("0")
    )

    class Meta:
        verbose_name = "Giữ chỗ theo lô"
        verbose_name_plural = "Giữ chỗ theo lô"
        default_permissions = ("view",)  # system-written

    def __str__(self):
        return f"{self.order_line} ⇐ {self.batch.batch_id} × {self.qty}kg"
