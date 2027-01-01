"""
Bộ lọc che dữ liệu cá nhân khách hàng trong log máy chủ (LT-2-AC3, bất biến 9).

Traceback hoặc thông điệp lỗi cơ sở dữ liệu (ví dụ `IntegrityError` của PostgreSQL có dòng
`DETAIL: Key (phone)=(09...) already exists.`) có thể mang SĐT, email hoặc địa chỉ khách.
`PiiRedactionFilter` định dạng trước thông điệp và `exc_text`/traceback của `LogRecord`, rồi che:
1. Mọi dòng bắt đầu bằng `DETAIL:` -> `DETAIL: <đã che>`
2. Chuỗi email -> `<email>`
3. Dãy số kiểu SĐT Việt Nam (`0` hoặc `+84` theo sau 8–10 chữ số, kể cả tách nhóm chuẩn) -> `<sđt>`
Giữ nguyên tên lớp ngoại lệ và đường dẫn `file:line` của traceback để điều tra sự cố.
"""
import logging
import re

REDACTED_DETAIL = "DETAIL: <đã che>"
REDACTED_PHONE = "<sđt>"
REDACTED_EMAIL = "<email>"

_DETAIL_LINE_RE = re.compile(r"^[ \t]*DETAIL:[^\r\n]*", re.MULTILINE)
_EMAIL_RE = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")
_VN_PHONE_RE = re.compile(
    r"(?:"
    r"(?:(?<!\d)\+84|(?<![\dA-Za-z])0)\d{8,10}"
    r"|"
    r"(?:(?<!\d)\+84[ .\-]\d{2,3}([ .\-])\d{3}\1\d{3,4}|(?<![\dA-Za-z])0\d{2,3}([ .\-])\d{3}\2\d{3,4})"
    r")(?![\dA-Za-z])"
)

_EXCEPTION_FORMATTER = logging.Formatter()


def redact_log_text(text: str) -> str:
    """Che dòng `DETAIL:`, email và SĐT Việt Nam trong chuỗi log/traceback."""
    if not text:
        return text
    redacted = _DETAIL_LINE_RE.sub(REDACTED_DETAIL, text)
    redacted = _EMAIL_RE.sub(REDACTED_EMAIL, redacted)
    redacted = _VN_PHONE_RE.sub(REDACTED_PHONE, redacted)
    return redacted


class PiiRedactionFilter(logging.Filter):
    """Định dạng sớm thông điệp + traceback của `LogRecord` và che dữ liệu cá nhân (bất biến 9)."""

    def filter(self, record: logging.LogRecord) -> bool:
        try:
            message = record.getMessage()
        except Exception:  # noqa: BLE001 - không làm gãy luồng ghi log nếu args lệch format
            message = str(record.msg)
        record.msg = redact_log_text(message)
        record.args = None

        if record.exc_info:
            if isinstance(record.exc_info, tuple) and record.exc_info[0] is not None:
                formatted_exc = record.exc_text or _EXCEPTION_FORMATTER.formatException(record.exc_info)
                record.exc_text = redact_log_text(formatted_exc)
            record.exc_info = None
        elif record.exc_text:
            record.exc_text = redact_log_text(record.exc_text)

        if record.stack_info:
            record.stack_info = redact_log_text(record.stack_info)

        return True
