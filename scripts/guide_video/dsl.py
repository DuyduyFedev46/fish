"""Hợp đồng kịch bản (DSL) dùng chung cho mọi phần video hướng dẫn Cá Về.

Mỗi phần nằm ở ``scripts/guide_video/sessions/<code_lower>_<slug>.py`` và khai báo:
- ``SESSION = Session(...)``
- ``def steps(s): ...``
"""

from __future__ import annotations

import importlib.util
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Literal

from . import SESSIONS_DIR

AppKind = Literal["shop", "erp"]
DeviceKind = Literal["mobile", "desktop"]

VIEWPORT_BY_DEVICE: dict[DeviceKind, tuple[int, int]] = {
    "mobile": (390, 844),
    "desktop": (1440, 900),
}

SCALE_FACTOR_BY_DEVICE: dict[DeviceKind, int] = {
    "mobile": 2,
    "desktop": 2,
}

OUTPUT_SIZE_BY_DEVICE: dict[DeviceKind, tuple[int, int]] = {
    "mobile": (1080, 1920),
    "desktop": (1920, 1080),
}


@dataclass(frozen=True)
class Session:
    """Thông tin cấu hình của một phần video hướng dẫn."""

    code: str
    title: str
    audience: str
    app: AppKind = "shop"
    device: DeviceKind = "mobile"
    login: str | None = None
    internal: bool = False

    def __post_init__(self) -> None:
        if not self.code or not self.code.strip():
            raise ValueError("Session.code không được rỗng.")
        if not self.title or not self.title.strip():
            raise ValueError("Session.title không được rỗng.")
        if not self.audience or not self.audience.strip():
            raise ValueError("Session.audience không được rỗng.")
        if self.app not in ("shop", "erp"):
            raise ValueError(f"Session.app phải là 'shop' hoặc 'erp', nhận: {self.app!r}")
        if self.device not in ("mobile", "desktop"):
            raise ValueError(f"Session.device phải là 'mobile' hoặc 'desktop', nhận: {self.device!r}")
        if self.app == "erp" and not self.internal:
            raise ValueError("Mọi video ERP bắt buộc đặt internal=True để gắn nhãn Nội bộ.")

    @property
    def viewport(self) -> tuple[int, int]:
        return VIEWPORT_BY_DEVICE[self.device]

    @property
    def scale_factor(self) -> int:
        return SCALE_FACTOR_BY_DEVICE[self.device]

    @property
    def record_size(self) -> tuple[int, int]:
        # Playwright screencast ghi theo đúng kích thước CSS viewport; đặt lớn hơn sẽ sinh viền xám.
        return self.viewport

    @property
    def output_size(self) -> tuple[int, int]:
        return OUTPUT_SIZE_BY_DEVICE[self.device]


@dataclass(frozen=True)
class LoadedSession:
    """Kịch bản đã nạp từ tệp Python trong thư mục ``sessions/``."""

    module_name: str
    file_path: Path
    slug: str
    session: Session
    steps_fn: Callable[[Any], None]

    @property
    def output_stem(self) -> str:
        return f"{self.session.code.upper()}-{self.slug}"

    @property
    def output_filename(self) -> str:
        return f"{self.output_stem}.mp4"


class _DryRunAbort(Exception):
    """Dừng thu lời thoại tĩnh khi kịch bản truy cập đối tượng trình duyệt trực tiếp."""


class StepCollector:
    """Chạy nháp ``steps(s)`` trước khi mở máy quay để sinh và lưu đệm toàn bộ giọng đọc tĩnh.

    Nếu kịch bản truy cập trực tiếp ``s.page`` hoặc gọi API động trong lúc quay, bộ thu sẽ
    dừng nháp an toàn tại điểm đó; các câu còn lại vẫn được sinh tức thì khi vào bước thật.
    """

    def __init__(self) -> None:
        self.narrations: list[str] = []

    def _record_say(self, say: str | None) -> None:
        if say and say.strip():
            self.narrations.append(say.strip())

    @property
    def page(self) -> Any:
        raise _DryRunAbort()

    def say(self, text: str = "", *, say: str | None = None, **_kwargs: Any) -> None:
        self._record_say(text or say)

    def goto(self, _path: str = "/", *, say: str | None = None, **_kwargs: Any) -> None:
        self._record_say(say)

    def click(self, *_args: Any, say: str | None = None, **_kwargs: Any) -> None:
        self._record_say(say)

    def type(self, *_args: Any, say: str | None = None, **_kwargs: Any) -> None:
        self._record_say(say)

    def press(self, *_args: Any, say: str | None = None, **_kwargs: Any) -> None:
        self._record_say(say)

    def select(self, *_args: Any, say: str | None = None, **_kwargs: Any) -> None:
        self._record_say(say)

    def check(self, *_args: Any, say: str | None = None, **_kwargs: Any) -> None:
        self._record_say(say)

    def scroll(self, *_args: Any, say: str | None = None, **_kwargs: Any) -> None:
        self._record_say(say)

    def wait_for(self, *_args: Any, say: str | None = None, **_kwargs: Any) -> None:
        self._record_say(say)

    def highlight(self, *_args: Any, say: str | None = None, **_kwargs: Any) -> None:
        self._record_say(say)

    def pause(self, _seconds: float = 0.5, *, say: str | None = None, **_kwargs: Any) -> None:
        self._record_say(say)

    def simulate_payment(self, *_args: Any, **_kwargs: Any) -> Any:
        raise _DryRunAbort()

    def create_demo_order(self, *_args: Any, **_kwargs: Any) -> Any:
        raise _DryRunAbort()


def collect_static_narrations(steps_fn: Callable[[Any], None]) -> list[str]:
    """Thu trước danh sách câu thoại tĩnh từ hàm ``steps(s)``."""
    collector = StepCollector()
    try:
        steps_fn(collector)
    except Exception:
        # Nếu kịch bản phụ thuộc trạng thái trang thật, chỉ giữ phần câu đã thu được trước đó.
        pass
    return collector.narrations


def _extract_slug(stem: str, code: str) -> str:
    prefix = f"{code.lower()}_"
    if stem.lower().startswith(prefix) and len(stem) > len(prefix):
        return stem[len(prefix):]
    if "_" in stem:
        return stem.split("_", 1)[1]
    return stem


def load_session(target: str | Path) -> LoadedSession:
    """Nạp một tệp kịch bản theo tên mô-đun (vd ``s1_browse``), mã (``S1``) hoặc đường dẫn."""
    if isinstance(target, Path):
        candidate = target
    else:
        cleaned = target.strip()
        if cleaned.endswith(".py"):
            cleaned_path = Path(cleaned)
            candidate = cleaned_path if cleaned_path.exists() else SESSIONS_DIR / cleaned_path.name
        else:
            direct = SESSIONS_DIR / f"{cleaned}.py"
            if direct.exists():
                candidate = direct
            else:
                matches = sorted(SESSIONS_DIR.glob(f"{cleaned.lower()}_*.py"))
                if len(matches) == 1:
                    candidate = matches[0]
                elif len(matches) > 1:
                    names = ", ".join(m.stem for m in matches)
                    raise ValueError(f"Mã {target!r} khớp nhiều kịch bản: {names}. Hãy chỉ rõ tên tệp.")
                else:
                    raise FileNotFoundError(f"Không tìm thấy kịch bản {target!r} trong {SESSIONS_DIR}")

    candidate = candidate.resolve()
    if not candidate.exists():
        raise FileNotFoundError(f"Không tìm thấy tệp kịch bản: {candidate}")

    module_name = f"guide_video.sessions.{candidate.stem}"
    spec = importlib.util.spec_from_file_location(module_name, candidate)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Không nạp được mô-đun kịch bản: {candidate}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    session = getattr(module, "SESSION", None)
    if not isinstance(session, Session):
        raise ValueError(f"{candidate.name} thiếu biến SESSION kiểu guide_video.dsl.Session.")
    steps_fn = getattr(module, "steps", None)
    if not callable(steps_fn):
        raise ValueError(f"{candidate.name} thiếu hàm steps(s).")

    slug = _extract_slug(candidate.stem, session.code)
    return LoadedSession(
        module_name=candidate.stem,
        file_path=candidate,
        slug=slug,
        session=session,
        steps_fn=steps_fn,
    )


def discover_sessions() -> list[LoadedSession]:
    """Tìm tất cả kịch bản trong ``sessions/``, sắp xếp Shop (S1..Sn) trước rồi ERP (E1..En)."""

    def sort_key(item: LoadedSession) -> tuple[int, int, str]:
        code = item.session.code.upper()
        group_order = 0 if code.startswith("S") else 1 if code.startswith("E") else 2
        digits = "".join(ch for ch in code if ch.isdigit())
        number = int(digits) if digits else 999
        return (group_order, number, item.module_name)

    loaded: list[LoadedSession] = []
    for path in sorted(SESSIONS_DIR.glob("*.py")):
        if path.name.startswith("_"):
            continue
        loaded.append(load_session(path))
    return sorted(loaded, key=sort_key)
