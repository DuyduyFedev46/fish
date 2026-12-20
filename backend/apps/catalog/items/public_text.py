"""
Kiểm chữ công khai của mặt hàng (SHOP-2b-01, BR-DM-25, bất biến 1 và 9).

Chữ trong `short_note`, `spec`, `storage`, `origin`, `description` hiện trên Shop cho khách ẩn danh, nên không được
chứa SĐT, giá, mã lô, tên nhà cung cấp, tên tàu hay ngày nhập lô. Hàm thuần, trả câu lỗi tiếng Việt hoặc None.
"""
import re
import unicodedata

from apps.common.pii import has_long_digit_run

PUBLIC_TEXT_LIMITS = {"short_note": 60, "spec": 500, "storage": 500, "origin": 500, "description": 2000}

PHONE_MESSAGE = "Không ghi số điện thoại trong thông tin món."
PRICE_MESSAGE = "Không ghi giá trong thông tin món. Giá lấy từ bảng giá."
BATCH_CODE_MESSAGE = "Không ghi mã lô trong thông tin món."
SOURCE_MESSAGE = "Không ghi nhà cung cấp, tên tàu hay ngày nhập lô trong thông tin món."

_PRICE = re.compile(r"\d[\d.,\s]*\s*(?:đ|₫|vnđ|vnd|nghìn|ngàn|triệu)(?!\w)|\d+\s*k(?!\w)", re.IGNORECASE)
# Mã lô hệ thống: <MÃ HÀNG>-<yymmdd>-<5 ký tự hex> (vd CA01-261010-A1B2C).
_BATCH_CODE = re.compile(r"[A-Z0-9][A-Z0-9-]*-\d{6}-[0-9A-F]{5}", re.IGNORECASE)
_SOURCE_PHRASE = re.compile(r"nh[àa]\s*cung\s*c[ấa]p|t[êe]n\s*t[àa]u|ng[àa]y\s*nh[ậa]p|nh[ậa]p\s*l[ôo]", re.IGNORECASE)
# Số hiệu tàu cá dạng XX-12345 (2 chữ hoa, 4-6 số), không phân biệt dấu cách hay gạch nối.
_VESSEL_NUMBER = re.compile(r"(?<![A-Za-z])[A-Z]{2}[\s-]?\d{4,6}(?!\d)")
_COST_PHRASE = re.compile(r"gi[áa]\s*v[ốo]n", re.IGNORECASE)


def public_text_error(text):
    """Câu lỗi đầu tiên tìm thấy trong `text`, hoặc None nếu hợp lệ. Thứ tự: SĐT, giá, mã lô, nguồn nhập."""
    text = text or ""
    if has_long_digit_run(text):
        return PHONE_MESSAGE
    if _PRICE.search(text) or _COST_PHRASE.search(text):
        return PRICE_MESSAGE
    if _BATCH_CODE.search(text):
        return BATCH_CODE_MESSAGE
    if _SOURCE_PHRASE.search(text) or _VESSEL_NUMBER.search(text):
        return SOURCE_MESSAGE
    return None


# L9, 02b §8 R7, 05-phap-ly §1.5 & §3.4: cụm chữ cấm trên Shop (so không dấu, không hoa thường, theo nguyên từ).
ALWAYS_BANNED_CLAIMS = (
    "rẻ nhất",
    "giá sốc nhất thị trường",
    "giá gốc",
    "xả kho",
    "cận hạn",
)
COMING_SOON_BANNED_CLAIMS = (
    "an toàn",
    "sạch",
    "đạt chuẩn",
    "đã kiểm nghiệm",
    "tốt cho sức khoẻ",
    "chữa",
    "bổ",
)
_WORD_SEP = re.compile(r"[\W_]+")


def _fold_claim_words(text: str) -> str:
    folded = unicodedata.normalize("NFD", str(text or ""))
    folded = "".join(ch for ch in folded if unicodedata.category(ch) != "Mn")
    folded = folded.replace("đ", "d").replace("Đ", "D").casefold()
    words = _WORD_SEP.sub(" ", folded).strip()
    return f" {words} " if words else ""


_ALWAYS_CLAIM_RULES = tuple((phrase, _fold_claim_words(phrase)) for phrase in ALWAYS_BANNED_CLAIMS)
_COMING_SOON_CLAIM_RULES = tuple((phrase, _fold_claim_words(phrase)) for phrase in COMING_SOON_BANNED_CLAIMS)


def public_claim_error(text, *, coming_soon: bool = False) -> str | None:
    """Chặn chữ quảng cáo sai sự thật (L9) và chữ công dụng/sức khoẻ trên món Sắp có (CR-11-AC8, 02b §8 R7)."""
    haystack = _fold_claim_words(text)
    if not haystack:
        return None
    rules = _ALWAYS_CLAIM_RULES + (_COMING_SOON_CLAIM_RULES if coming_soon else ())
    for phrase, needle in rules:
        if needle in haystack:
            return f'Không dùng chữ "{phrase}" trên Shop.'
    return None
