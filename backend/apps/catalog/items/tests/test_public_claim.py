"""
Kiểm hàm `public_claim_error` chặn chữ cấm công khai trên Shop (02b §8 R7, L9, CR-1-AC10, CR-11-AC8, 05-phap-ly §1.5 & §3.4).
"""
from django.test import SimpleTestCase

from apps.catalog.items.public_text import public_claim_error

ALWAYS_BANNED = (
    ("rẻ nhất", "Hải sản rẻ nhất Phan Thiết"),
    ("giá sốc nhất thị trường", "Cam kết giá sốc nhất thị trường hôm nay"),
    ("giá gốc", "Bán sát giá gốc tại cảng"),
    ("xả kho", "Đợt xả kho cuối tuần"),
    ("cận hạn", "Hàng cận hạn giảm sâu"),
)

COMING_SOON_BANNED = (
    ("an toàn", "Chế biến an toàn tại bếp vựa"),
    ("sạch", "Nguyên liệu sạch chọn lọc"),
    ("đạt chuẩn", "Quy trình đạt chuẩn vệ sinh"),
    ("đã kiểm nghiệm", "Sản phẩm đã kiểm nghiệm vi sinh"),
    ("tốt cho sức khoẻ", "Món ăn tốt cho sức khoẻ cả nhà"),
    ("chữa", "Hỗ trợ chữa mệt mỏi"),
    ("bổ", "Món ăn rất bổ dưỡng"),
)


class PublicClaimErrorTests(SimpleTestCase):
    def test_empty_and_normal_descriptions_pass(self):
        for text in (
            None,
            "",
            "   ",
            "Hải sản tươi giữ lạnh từ lúc về vựa tới khi giao.",
            "Combo lẩu hải sản 4 người, cắt khúc đóng khay.",
            "Hũ cá hồi 500 g, mở bán sớm.",
            "Tôm bóc vỏ, đóng bọc hút chân không, phục vụ khách đặt lẻ.",
        ):
            self.assertIsNone(public_claim_error(text), text)
            self.assertIsNone(public_claim_error(text, coming_soon=True), text)

    def test_cr1_ac10_always_banned_phrases_rejected_with_exact_message(self):
        for phrase, sample in ALWAYS_BANNED:
            expected = f'Không dùng chữ "{phrase}" trên Shop.'
            self.assertEqual(public_claim_error(sample), expected, sample)
            self.assertEqual(public_claim_error(sample, coming_soon=True), expected, sample)

    def test_cr1_ac10_always_banned_phrases_ignore_diacritics_case_and_spacing(self):
        cases = (
            ("RE NHAT khu vuc", "rẻ nhất"),
            ("GIA   SOC  NHAT   THI TRUONG!", "giá sốc nhất thị trường"),
            ("Ban theo GIA-GOC", "giá gốc"),
            ("hang (XA KHO)", "xả kho"),
            ("lo CAN HAN", "cận hạn"),
        )
        for sample, canonical in cases:
            expected = f'Không dùng chữ "{canonical}" trên Shop.'
            self.assertEqual(public_claim_error(sample), expected, sample)

    def test_cr11_ac8_health_claims_allowed_when_not_coming_soon(self):
        for _, sample in COMING_SOON_BANNED:
            self.assertIsNone(public_claim_error(sample, coming_soon=False), sample)

    def test_cr11_ac8_health_claims_rejected_when_coming_soon(self):
        for phrase, sample in COMING_SOON_BANNED:
            expected = f'Không dùng chữ "{phrase}" trên Shop.'
            self.assertEqual(public_claim_error(sample, coming_soon=True), expected, sample)

    def test_cr11_ac8_coming_soon_claims_ignore_diacritics_case_and_tone_placement(self):
        cases = (
            ("Đảm bảo AN TOAN", "an toàn"),
            ("Hàng SACH mỗi ngày", "sạch"),
            ("DAT-CHUAN xuất xưởng", "đạt chuẩn"),
            ("DA KIEM NGHIEM đầy đủ", "đã kiểm nghiệm"),
            ("Rất tốt cho sức khỏe người lớn", "tốt cho sức khoẻ"),
            ("TOT CHO SUC KHOE", "tốt cho sức khoẻ"),
            ("Giúp CHUA suy nhược", "chữa"),
            ("Ăn rất BO máu", "bổ"),
        )
        for sample, canonical in cases:
            expected = f'Không dùng chữ "{canonical}" trên Shop.'
            self.assertEqual(public_claim_error(sample, coming_soon=True), expected, sample)

    def test_partial_words_of_multi_word_phrases_are_not_blocked(self):
        for text in (
            "Giữ trong kho lạnh riêng theo mẻ.",
            "Số lượng có hạn mỗi ngày.",
            "Chuẩn bị sẵn khay đá giữ nhiệt.",
            "Hương vị hoàn toàn tự nhiên.",
            "Bán lẻ từng khay nhỏ.",
        ):
            self.assertIsNone(public_claim_error(text, coming_soon=True), text)

    def test_multiple_banned_claims_report_first_rule_in_order(self):
        self.assertEqual(
            public_claim_error("Đợt xả kho bán sát giá gốc"),
            'Không dùng chữ "giá gốc" trên Shop.',
        )
