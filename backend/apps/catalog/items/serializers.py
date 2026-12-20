"""
Serializer nhóm hàng, mặt hàng, công thức combo (không có field giá vốn).

`current_price` là giá BÁN đang hiệu lực (R14), chỉ cho người có `catalog.view_itemprice` (T9: Chủ, Quản lý);
`warehouse_staff` không có quyền này nên field bị bỏ hẳn khỏi JSON.
"""
import re

from rest_framework import serializers
from rest_framework.validators import UniqueValidator

from apps.catalog.images.serializers import serialize_item_image
from apps.catalog.models import BundleLine, Item, ItemGroup
from apps.catalog.pricing.services import CURRENT_PRICES_ATTR, current_item_price
from apps.common.slugs import SLUG_MAX_LENGTH, slugify_vi, unique_slug

from .public_text import PUBLIC_TEXT_LIMITS, public_claim_error, public_text_error

VIEW_ITEM_PRICE_PERM = "catalog.view_itemprice"


def user_can_view_item_price(user) -> bool:
    return bool(user and user.has_perm(VIEW_ITEM_PRICE_PERM))


def can_view_item_price(request) -> bool:
    """Không có request (gọi nội bộ) thì mặc định ẩn."""
    return user_can_view_item_price(getattr(request, "user", None))


SLUG_PATTERN = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
_STRICT_INT_PATTERN = re.compile(r"^[+-]?\d+$")

GROUP_DUPLICATE_NAME_MESSAGE = "Tên nhóm đã có."
GROUP_HOT_DEAL_MESSAGE = "Hot deal tự gom món đang giảm giá, không cần tạo nhóm."
GROUP_MAX_DEPTH_MESSAGE = "Danh mục Shop chỉ có hai cấp."
GROUP_CYCLE_MESSAGE = "Không thể chọn nhóm này hoặc nhóm con của nó làm nhóm cha. Hãy chọn nhóm cha khác."
GROUP_DESCRIPTION_MAX_LENGTH = 200
GROUP_DESCRIPTION_MAX_MESSAGE = f"Mô tả tối đa {GROUP_DESCRIPTION_MAX_LENGTH} ký tự."
GROUP_SORT_ORDER_MAX = 9999
GROUP_SORT_ORDER_MIN_MESSAGE = "Thứ tự phải là số nguyên từ 0 trở lên."
GROUP_SORT_ORDER_MAX_MESSAGE = f"Thứ tự tối đa là {GROUP_SORT_ORDER_MAX}."


class GroupSortOrderField(serializers.Field):
    """CR-1-AC11, 02b §3.5: số nguyên 0…9999, mặc định 0; chặn số âm, số lẻ, chữ, bool."""

    default_error_messages = {
        "invalid": GROUP_SORT_ORDER_MIN_MESSAGE,
        "null": GROUP_SORT_ORDER_MIN_MESSAGE,
        "max_value": GROUP_SORT_ORDER_MAX_MESSAGE,
    }

    def to_internal_value(self, data):
        if isinstance(data, bool):
            self.fail("invalid")
        if isinstance(data, int):
            value = data
        elif isinstance(data, str):
            text = data.strip()
            if len(text) > 20 or not _STRICT_INT_PATTERN.match(text):
                self.fail("invalid")
            value = int(text)
        else:
            self.fail("invalid")
        if value < 0:
            self.fail("invalid")
        if value > GROUP_SORT_ORDER_MAX:
            self.fail("max_value")
        return value

    def to_representation(self, value):
        return int(value)


class ItemGroupSerializer(serializers.ModelSerializer):
    name = serializers.CharField(
        max_length=120,
        validators=[UniqueValidator(queryset=ItemGroup.objects.all(), message=GROUP_DUPLICATE_NAME_MESSAGE)],
    )
    # SHOP-2b-02: bỏ trống khi tạo thì tự sinh từ tên; khi sửa không được để trống.
    slug = serializers.CharField(required=False, allow_blank=True, max_length=SLUG_MAX_LENGTH, trim_whitespace=True)
    parent_name = serializers.CharField(source="parent.name", read_only=True, default=None)
    sort_order = GroupSortOrderField(required=False, default=0)
    description = serializers.CharField(
        required=False,
        allow_blank=True,
        default="",
        max_length=GROUP_DESCRIPTION_MAX_LENGTH,
        error_messages={"max_length": GROUP_DESCRIPTION_MAX_MESSAGE},
    )
    child_count = serializers.SerializerMethodField()
    item_count = serializers.SerializerMethodField()

    class Meta:
        model = ItemGroup
        fields = [
            "id",
            "name",
            "slug",
            "parent",
            "parent_name",
            "sort_order",
            "description",
            "child_count",
            "item_count",
        ]

    def validate_name(self, value):
        """CR-1-AC9, AC10 (02b §3.5): chặn tên trùng mục ảo Hot deal; kiểm chữ công khai và L9 khi tạo/đổi tên."""
        normalized = " ".join((value or "").split())
        if normalized.casefold() == "hot deal":
            raise serializers.ValidationError(GROUP_HOT_DEAL_MESSAGE)
        if self.instance is None or value != self.instance.name:
            error = public_text_error(value) or public_claim_error(value)
            if error:
                raise serializers.ValidationError(error)
        return value

    def validate_description(self, value):
        """CR-1-AC10 (02b §3.5, BR-DM-36, 25): kiểm chữ công khai và cụm chữ cấm L9."""
        error = public_text_error(value) or public_claim_error(value)
        if error:
            raise serializers.ValidationError(error)
        return value

    def validate_slug(self, value):
        value = (value or "").strip()
        if not value:
            if self.instance is not None:
                raise serializers.ValidationError("Không được để trống.")
            return value  # tạo mới: `create` tự sinh
        if not SLUG_PATTERN.match(value):
            raise serializers.ValidationError("Chỉ dùng chữ thường không dấu, số và dấu gạch ngang.")
        taken = ItemGroup.objects.filter(slug=value)
        if self.instance is not None:
            taken = taken.exclude(pk=self.instance.pk)
        if taken.exists():
            raise serializers.ValidationError("Đường dẫn đã dùng cho nhóm khác.")
        return value

    def create(self, validated_data):
        if not validated_data.get("slug"):
            validated_data["slug"] = unique_slug(ItemGroup, slugify_vi(validated_data.get("name")))
        return super().create(validated_data)

    def validate_parent(self, parent):
        """N13-3 (kiểm vòng trước) + CR-1-AC5/AC6 (danh mục Shop tối đa hai cấp, 02b §3.5)."""
        if parent is None:
            return None
        if self.instance is not None:
            seen, node = set(), parent
            while node is not None and node.pk not in seen:
                if node.pk == self.instance.pk:
                    raise serializers.ValidationError(GROUP_CYCLE_MESSAGE)
                seen.add(node.pk)
                node = node.parent
            if self.instance.children.exists():
                raise serializers.ValidationError(GROUP_MAX_DEPTH_MESSAGE)
        if parent.parent_id is not None:
            raise serializers.ValidationError(GROUP_MAX_DEPTH_MESSAGE)
        return parent

    def get_child_count(self, obj) -> int:
        """Số nhóm con trực tiếp. View danh sách đã annotate; bản ghi vừa tạo thì đếm."""
        annotated = getattr(obj, "child_count", None)
        return annotated if annotated is not None else obj.children.count()

    def get_item_count(self, obj) -> int:
        """Số mặt hàng thuộc nhóm (kể cả đang ẩn). View danh sách đã annotate; bản ghi vừa tạo thì đếm."""
        annotated = getattr(obj, "item_count", None)
        return annotated if annotated is not None else obj.items.count()


class BundleLineSerializer(serializers.ModelSerializer):
    component_code = serializers.CharField(source="component.code", read_only=True)
    component_name = serializers.CharField(source="component.name", read_only=True)

    class Meta:
        model = BundleLine
        fields = ["id", "bundle", "component", "component_code", "component_name", "qty_per_bundle"]


class ItemSerializer(serializers.ModelSerializer):
    _DISPLAY_UNIT_ERROR = "Đơn vị hiển thị 1 tới 10 chữ, chỉ cho combo."
    _ON_SALE_PRICE_ERROR = "Đặt giá niêm yết trước khi mở bán."
    _PUBLIC_CLAIM_FIELDS = ("name", "short_note", "spec", "storage", "origin", "description")

    group_name = serializers.CharField(source="item_group.name", read_only=True)
    display_unit = serializers.CharField(
        required=False,
        allow_blank=True,
        trim_whitespace=False,
        error_messages={
            "invalid": _DISPLAY_UNIT_ERROR,
            "null": _DISPLAY_UNIT_ERROR,
            "max_length": _DISPLAY_UNIT_ERROR,
        },
    )
    bundle_lines = BundleLineSerializer(many=True, read_only=True)
    # A2 contract mục 2: object ảnh như response upload nhưng bỏ `uploaded_by`, hoặc null.
    image = serializers.SerializerMethodField()
    current_price = serializers.SerializerMethodField()

    class Meta:
        model = Item
        fields = [
            "id", "code", "name", "item_group", "group_name", "item_type",
            "stock_uom", "shelf_life_in_days", "has_batch_no", "has_expiry_date",
            "is_active", "description", "short_note", "spec", "storage", "origin",
            "sale_status", "display_unit", "self_declaration_no", "self_declaration_date",
            "bundle_lines", "image", "current_price",
        ]
        # Thông điệp tiếng Việt thay câu mặc định của max_length (SHOP-2b-01 AC4).
        extra_kwargs = {
            name: {"error_messages": {"max_length": "Tối đa {max_length} ký tự."}}
            for name in ("short_note", "spec", "storage", "origin")
        }

    def _validate_public_text(self, field, value):
        """SHOP-2b-01, BR-DM-25, L9: độ dài và chữ công khai (không SĐT, giá, mã lô, nhà cung cấp/tàu/ngày nhập, chữ cấm L9)."""
        limit = PUBLIC_TEXT_LIMITS[field]
        if len(value or "") > limit:
            raise serializers.ValidationError(f"Tối đa {limit} ký tự.")
        error = public_text_error(value) or public_claim_error(value)
        if error:
            raise serializers.ValidationError(error)
        return value

    def validate_name(self, value):
        """FISH-66 Q-TL-2 = A, BR-DM-25, L9: khi tạo mới hoặc đổi tên, không chứa SĐT, giá, mã lô, đầu mối/tàu, chữ cấm L9."""
        if self.instance is None or value != self.instance.name:
            error = public_text_error(value) or public_claim_error(value)
            if error:
                raise serializers.ValidationError(error)
        return value

    def validate_display_unit(self, value):
        """CR-10-AC6, BR-DM-43 (02b §7.2): rỗng -> lưu ''; có giá trị -> 1..10 chữ cái/khoảng trắng (chỉ combo kiểm ở validate)."""
        import unicodedata

        normalized = unicodedata.normalize("NFC", value or "").strip()
        if not normalized:
            return ""
        if len(normalized) > 10 or not all(ch.isalpha() or ch == " " for ch in normalized):
            raise serializers.ValidationError(self._DISPLAY_UNIT_ERROR)
        cleaned = " ".join(normalized.split())
        claim_err = public_claim_error(cleaned)
        if claim_err:
            raise serializers.ValidationError(claim_err)
        return cleaned

    def validate_short_note(self, value):
        return self._validate_public_text("short_note", value)

    def validate_spec(self, value):
        return self._validate_public_text("spec", value)

    def validate_storage(self, value):
        return self._validate_public_text("storage", value)

    def validate_origin(self, value):
        return self._validate_public_text("origin", value)

    def validate_description(self, value):
        return self._validate_public_text("description", value)

    def validate(self, attrs):
        attrs = super().validate(attrs)
        errors = {}

        effective_type = attrs.get(
            "item_type",
            self.instance.item_type if self.instance is not None else Item.ItemType.SIMPLE,
        )
        effective_unit = attrs.get(
            "display_unit",
            self.instance.display_unit if self.instance is not None else "",
        )
        if effective_unit and effective_type != Item.ItemType.BUNDLE:
            errors["display_unit"] = [self._DISPLAY_UNIT_ERROR]

        previous_status = self.instance.sale_status if self.instance is not None else None
        target_status = attrs.get(
            "sale_status",
            previous_status if previous_status is not None else Item.SaleStatus.ON_SALE,
        )

        # CR-11-AC7 (02b §7.1): đổi từ Sắp có sang Đang bán bắt buộc món đã có giá niêm yết hiệu lực.
        if (
            self.instance is not None
            and previous_status != Item.SaleStatus.ON_SALE
            and target_status == Item.SaleStatus.ON_SALE
            and current_item_price(self.instance) is None
        ):
            errors["sale_status"] = [self._ON_SALE_PRICE_ERROR]

        # CR-11-AC8 (02b §7.1, §8 R7): món "Sắp có" (giá trị cuối) chặn chữ công dụng/sức khoẻ ở 6 ô chữ công khai.
        if target_status == Item.SaleStatus.COMING_SOON:
            switching_to_coming_soon = previous_status != Item.SaleStatus.COMING_SOON
            for field_name in self._PUBLIC_CLAIM_FIELDS:
                if not switching_to_coming_soon and field_name not in attrs:
                    continue
                if (
                    not switching_to_coming_soon
                    and field_name == "name"
                    and self.instance is not None
                    and attrs["name"] == self.instance.name
                ):
                    continue
                field_value = attrs.get(
                    field_name,
                    getattr(self.instance, field_name, "") if self.instance is not None else "",
                )
                claim_err = public_claim_error(field_value, coming_soon=True)
                if claim_err:
                    errors[field_name] = [claim_err]

        if errors:
            raise serializers.ValidationError(errors)
        return attrs

    def get_fields(self):
        fields = super().get_fields()
        if not can_view_item_price(self.context.get("request")):
            fields.pop("current_price", None)  # T9: người không có quyền xem giá không thấy field này
        return fields

    def get_current_price(self, obj):
        """{"rate","valid_from","valid_upto"} của giá đang hiệu lực, hoặc null (BR-DM-02). Không có giá vốn."""
        prefetched = getattr(obj, CURRENT_PRICES_ATTR, None)
        if prefetched is not None:
            price = prefetched[0] if prefetched else None
        else:  # bản ghi vừa tạo/sửa, không qua queryset danh sách
            price = current_item_price(obj)
        if price is None:
            return None
        # Chuỗi ISO, không phải đối tượng date: đường lệnh AI dùng `serializer.data` rồi json.dumps thẳng.
        return {
            "rate": f"{price.rate:.2f}",
            "valid_from": price.valid_from.isoformat(),
            "valid_upto": price.valid_upto.isoformat() if price.valid_upto else None,
        }

    def get_image(self, obj):
        return serialize_item_image(getattr(obj, "image", None), include_uploaded_by=False)
