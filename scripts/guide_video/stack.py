#!/usr/bin/env python3
"""Bộ máy chủ thử nghiệm cổng riêng cho công cụ quay video hướng dẫn Cá Về.

Mã nguồn chạy máy chủ (``backend/``, ``frontend/``, ``erp-console/``) được xuất sạch từ một
ref git (mặc định ``origin/main`` sau khi ``git fetch``) vào ``/tmp/cave-video-src-NN`` bằng
``git archive <sha> | tar -x`` và lưu đệm theo mã SHA commit, để các worker ở nhánh cũ vẫn quay
đúng giao diện mới nhất trên ``origin/main`` mà không chạm vào tệp trong worktree.

Mỗi bộ máy chủ ``--ports NN`` chạy trên 3 cổng tách biệt khỏi e2e (8000/3000/3100):
- ``NN00``: Django backend ``runserver --noreload`` trên SQLite tạm ``/tmp/cave-video-NN/video.sqlite3``
- ``NN01``: Bản build tĩnh của Shop (``NEXT_PUBLIC_PWA_MODE=staging``, ``NEXT_PUBLIC_USE_MOCK=0``)
- ``NN02``: Bản build tĩnh của ERP (``NEXT_PUBLIC_USE_MOCK=0``)
"""

from __future__ import annotations

import argparse
import datetime as dt
import fcntl
import hashlib
import http.server
import json
import os
import shutil
import signal
import socket
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Any

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from guide_video import REPO_ROOT  # noqa: E402

DEFAULT_GIT_REF = "origin/main"
SHARED_CACHE_ROOT = Path("/tmp/cave-video-shared")
SHARED_BACKEND_VENV = SHARED_CACHE_ROOT / "backend-venv"

FORBIDDEN_PORTS = {8000, 3000, 3100}
VIDEO_QA_PASSWORD = "QaVideoPass-12345"
FAKE_CUSTOMER_NAME = "Lê Thị Mẫu"
FAKE_CUSTOMER_PHONE = "0900000001"
FAKE_CUSTOMER_STREET = "1 Đường Thử, Phường Mẫu"

# Script seed bổ sung tài khoản nhân sự giả quen thuộc (chu_vua, kho1, ql1...), mã giảm giá CAVE10 và hạn giữ chỗ 12 phút.
EXTRA_VIDEO_SEED_CODE = """
import datetime as dt
import os
from decimal import Decimal as D
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.utils import timezone
from apps.accounts import roles
from apps.accounts.models import StaffProfile
from apps.catalog.models import Voucher
from apps.sales.models import SalesOrder

pw = os.environ["QA_PASSWORD"]
User = get_user_model()

aliases = [
    ("chu_vua", [roles.OWNER], "Anh Lộc (Chủ vựa - giả)", "0900000801"),  # naming: allow - username dữ liệu demo
    ("loc", [roles.OWNER], "Anh Lộc (Chủ vựa - giả)", "0900000802"),
    ("ql1", [roles.MANAGER], "Chị Minh (Quản lý - giả)", "0900000803"),  # naming: allow - username dữ liệu demo
    ("kho1", [roles.WAREHOUSE_STAFF], "Anh Tâm (Thủ kho - giả)", "0900000804"),  # naming: allow - username dữ liệu demo
    ("giao1", [roles.DELIVERY_STAFF], "Anh Hải (Giao hàng - giả)", "0900000805"),  # naming: allow - username dữ liệu demo
    ("giao2", [roles.DELIVERY_STAFF], "Anh Phúc (Giao hàng - giả)", "0900000806"),  # naming: allow - username dữ liệu demo
    ("cs1", [roles.CUSTOMER_SERVICE], "Chị Mai (Gọi xác nhận - giả)", "0900000807"),
    ("cs2", [roles.CUSTOMER_SERVICE], "Chị Thảo (Gọi xác nhận - giả)", "0900000808"),
]

for username, group_names, display_name, phone in aliases:
    user, _ = User.objects.get_or_create(username=username, defaults={"is_active": True})
    user.is_active = True
    user.is_superuser = False
    user.is_staff = False
    user.set_password(pw)
    user.save()
    user.groups.set(Group.objects.filter(name__in=group_names))
    profile, _ = StaffProfile.objects.get_or_create(
        user=user,
        defaults={"phone": phone, "display_name": display_name},
    )
    profile.display_name = display_name
    profile.must_change_password = False
    profile.status = StaffProfile.Status.ACTIVE
    profile.save()

now = timezone.now()
owner_user = User.objects.get(username="qa_owner")
Voucher.objects.update_or_create(
    code="CAVE10",
    defaults={
        "name": "Ưu đãi mẫu video 10%",
        "kind": Voucher.Kind.PERCENT,
        "value": D("10"),
        "max_discount": D("50000"),
        "min_order_amount": D("100000"),
        "starts_at": now - dt.timedelta(days=1),
        "ends_at": now + dt.timedelta(days=30),
        "total_uses": 200,
        "is_active": True,
        "customer_terms": "Giảm 10% tối đa 50.000đ cho đơn từ 100.000đ",
        "created_by": owner_user,
    },
)

SalesOrder.objects.filter(status=SalesOrder.Status.BOOKED).update(
    booked_expires_at=now + dt.timedelta(minutes=12)
)
"""


@dataclass(frozen=True)
class StackConfig:
    """Thông tin cổng, ref git nguồn và thư mục làm việc của bộ máy chủ video."""

    ports_prefix: int
    git_ref: str = DEFAULT_GIT_REF

    def __post_init__(self) -> None:
        if self.ports_prefix < 11 or self.ports_prefix > 650:
            raise ValueError(f"--ports phải nằm trong khoảng 11..650, nhận: {self.ports_prefix}")
        used = {self.backend_port, self.shop_port, self.erp_port}
        forbidden_hit = used & FORBIDDEN_PORTS
        if forbidden_hit:
            raise ValueError(
                f"--ports {self.ports_prefix} đụng cổng cấm của e2e ({sorted(forbidden_hit)}). "
                "Hãy chọn đầu cổng khác (ví dụ --ports 82)."
            )

    @property
    def backend_port(self) -> int:
        return self.ports_prefix * 100

    @property
    def shop_port(self) -> int:
        return self.ports_prefix * 100 + 1

    @property
    def erp_port(self) -> int:
        return self.ports_prefix * 100 + 2

    @property
    def backend_url(self) -> str:
        return f"http://localhost:{self.backend_port}"

    @property
    def shop_url(self) -> str:
        return f"http://localhost:{self.shop_port}"

    @property
    def erp_url(self) -> str:
        return f"http://localhost:{self.erp_port}"

    @property
    def source_dir(self) -> Path:
        return Path(f"/tmp/cave-video-src-{self.ports_prefix:02d}")

    @property
    def backend_dir(self) -> Path:
        return self.source_dir / "backend"

    @property
    def frontend_dir(self) -> Path:
        return self.source_dir / "frontend"

    @property
    def erp_dir(self) -> Path:
        return self.source_dir / "erp-console"

    @property
    def shop_seed_path(self) -> Path:
        return self.frontend_dir / "e2e" / "shop_seed.py"

    @property
    def workdir(self) -> Path:
        return Path(f"/tmp/cave-video-{self.ports_prefix:02d}")

    @property
    def shop_out_dir(self) -> Path:
        return self.workdir / "shop-out"

    @property
    def erp_out_dir(self) -> Path:
        return self.workdir / "erp-out"

    @property
    def template_db_path(self) -> Path:
        return self.workdir / "seed-template.sqlite3"

    @property
    def active_db_path(self) -> Path:
        return self.workdir / "video.sqlite3"

    @property
    def build_meta_path(self) -> Path:
        return self.workdir / "build-meta.json"

    @property
    def seed_meta_path(self) -> Path:
        return self.workdir / "seed-meta.json"

    @property
    def stack_state_path(self) -> Path:
        return self.workdir / "stack.json"

    @property
    def internal_token(self) -> str:
        return f"video-internal-token-{self.ports_prefix:02d}"

    def app_base_url(self, app: str) -> str:
        if app == "shop":
            return self.shop_url
        if app == "erp":
            return self.erp_url
        raise ValueError(f"App không hợp lệ: {app!r}")


def _sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def resolve_ref_commit(git_ref: str, *, fetch: bool = True) -> str:
    """Cập nhật nhánh từ remote (nếu dùng ``origin/...``) rồi phân giải thành mã SHA commit đầy đủ."""
    if fetch and git_ref.startswith("origin/"):
        remote_branch = git_ref.split("/", 1)[1]
        subprocess.run(
            ["git", "fetch", "--quiet", "origin", remote_branch],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
        )
    result = subprocess.run(
        ["git", "rev-parse", f"{git_ref}^{{commit}}"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        raise RuntimeError(f"Không phân giải được git ref {git_ref!r}: {result.stderr.strip()}")
    return result.stdout.strip()


def ensure_exported_source(config: StackConfig, *, fetch: bool = True) -> str:
    """Xuất mã nguồn sạch của ``config.git_ref`` ra ``/tmp/cave-video-src-NN``, cache theo SHA commit."""
    commit = resolve_ref_commit(config.git_ref, fetch=fetch)
    src_dir = config.source_dir
    meta_file = src_dir / ".cave-source-meta.json"

    if meta_file.exists() and (config.backend_dir / "manage.py").exists():
        try:
            meta = json.loads(meta_file.read_text(encoding="utf-8"))
            if meta.get("commit") == commit:
                return commit
        except Exception:
            pass

    print(
        f"[stack] Đang xuất mã nguồn {config.git_ref} ({commit[:7]}) -> {src_dir}...",
        flush=True,
    )
    staging_dir = Path(f"{src_dir}.staging")
    if staging_dir.exists():
        shutil.rmtree(staging_dir)
    staging_dir.mkdir(parents=True, exist_ok=True)

    archive_proc = subprocess.Popen(
        ["git", "archive", "--format=tar", commit],
        cwd=REPO_ROOT,
        stdout=subprocess.PIPE,
    )
    tar_proc = subprocess.Popen(
        ["tar", "-xf", "-", "-C", str(staging_dir)],
        stdin=archive_proc.stdout,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    if archive_proc.stdout is not None:
        archive_proc.stdout.close()
    _, tar_err = tar_proc.communicate()
    archive_rc = archive_proc.wait()
    if archive_rc != 0 or tar_proc.returncode != 0:
        shutil.rmtree(staging_dir, ignore_errors=True)
        raise RuntimeError(f"Lỗi git archive {commit}: {tar_err.decode('utf-8', 'replace')}")

    # Tái sử dụng node_modules và .next/cache cũ (giữ cache next/font) nếu package-lock.json không đổi.
    for sub_project in ("frontend", "erp-console"):
        old_nm = src_dir / sub_project / "node_modules"
        old_lock = src_dir / sub_project / "package-lock.json"
        new_lock = staging_dir / sub_project / "package-lock.json"
        if old_nm.exists() and old_lock.exists() and new_lock.exists():
            if _sha256_file(old_lock) == _sha256_file(new_lock):
                shutil.move(str(old_nm), str(staging_dir / sub_project / "node_modules"))
        old_next_cache = src_dir / sub_project / ".next" / "cache"
        if old_next_cache.exists():
            target_cache_parent = staging_dir / sub_project / ".next"
            target_cache_parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(old_next_cache), str(target_cache_parent / "cache"))

    if src_dir.exists():
        shutil.rmtree(src_dir)
    staging_dir.replace(src_dir)
    meta_file.write_text(
        json.dumps({"ref": config.git_ref, "commit": commit}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return commit


def shared_backend_python(requirements_path: Path) -> Path:
    """Dùng chung một venv backend tại ``/tmp/cave-video-shared/backend-venv`` cho mọi worker."""
    SHARED_CACHE_ROOT.mkdir(parents=True, exist_ok=True)
    lock_path = SHARED_CACHE_ROOT / "backend-venv.lock"
    python_bin = SHARED_BACKEND_VENV / "bin" / "python"
    req_hash = _sha256_file(requirements_path)
    stamp_path = SHARED_BACKEND_VENV / ".requirements.sha256"

    with open(lock_path, "w", encoding="utf-8") as lock_file:
        fcntl.flock(lock_file.fileno(), fcntl.LOCK_EX)
        if python_bin.exists() and stamp_path.exists():
            if stamp_path.read_text(encoding="utf-8").strip() == req_hash:
                return python_bin

        if not python_bin.exists():
            print(f"[stack] Khởi tạo venv backend dùng chung tại {SHARED_BACKEND_VENV}...", flush=True)
            py311 = shutil.which("python3.11") or sys.executable
            subprocess.run([py311, "-m", "venv", str(SHARED_BACKEND_VENV)], check=True)

        print("[stack] Cài đặt/cập nhật dependencies vào venv backend dùng chung...", flush=True)
        subprocess.run(
            [str(python_bin), "-m", "pip", "install", "-q", "-r", str(requirements_path)],
            check=True,
        )
        stamp_path.write_text(req_hash, encoding="utf-8")
        return python_bin


def ensure_node_modules(project_dir: Path, label: str) -> None:
    """Chạy ``npm ci`` sạch (không --legacy-peer-deps) nếu bản xuất nguồn chưa có ``node_modules``."""
    lock_file = project_dir / "package-lock.json"
    stamp_file = project_dir / "node_modules" / ".cave-lock.sha256"
    next_bin = project_dir / "node_modules" / ".bin" / "next"
    expected_hash = _sha256_file(lock_file) if lock_file.exists() else ""

    if next_bin.exists() and stamp_file.exists():
        if stamp_file.read_text(encoding="utf-8").strip() == expected_hash:
            return
    if next_bin.exists() and not stamp_file.exists():
        stamp_file.write_text(expected_hash, encoding="utf-8")
        return

    print(f"[stack] {label}: đang chạy npm ci...", flush=True)
    _run_checked(["npm", "ci", "--no-audit", "--no-fund"], cwd=project_dir, label=f"{label}: npm ci")
    if (project_dir / "node_modules").exists() and expected_hash:
        stamp_file.write_text(expected_hash, encoding="utf-8")


def backend_env(config: StackConfig, *, db_path: Path | None = None) -> dict[str, str]:
    """Biến môi trường Django cho bộ máy chủ video (bám sát ``frontend/e2e/run_shop_e2e.py``)."""
    target_db = db_path or config.active_db_path
    origins = ",".join(
        [
            f"http://localhost:{config.shop_port}",
            f"http://localhost:{config.erp_port}",
            f"http://127.0.0.1:{config.shop_port}",
            f"http://127.0.0.1:{config.erp_port}",
        ]
    )
    return {
        "DATABASE_URL": f"sqlite:///{target_db}",
        "DJANGO_DEBUG": "1",
        "DJANGO_ALLOWED_HOSTS": "localhost,127.0.0.1",
        "QA_PASSWORD": VIDEO_QA_PASSWORD,
        "INTERNAL_SERVICE_TOKEN": config.internal_token,
        "CORS_ALLOWED_ORIGINS": origins,
        "CSRF_TRUSTED_ORIGINS": origins,
        "THROTTLE_SHOP_LOOKUP_IP": "5000/min",
        "THROTTLE_SHOP_LOOKUP_ORDER": "5000/hour",
        "THROTTLE_SHOP_ORDER_CREATE": "5000/hour",
        "THROTTLE_SHOP_CHECKOUT": "5000/hour",
        "THROTTLE_SHOP_LOOKUP_TOKEN": "5000/min",
        "THROTTLE_SHOP_VOUCHER_CHECK": "5000/min",
        "THROTTLE_LOGIN_IP": "5000/min",
        "THROTTLE_LOGIN_USER": "5000/hour",
        "THROTTLE_PUBLIC_CONTENT": "50000/min",
        "THROTTLE_CHANGE_PASSWORD": "5000/hour",
        "THROTTLE_CUSTOMER_SEARCH": "5000/min",
        "SHOP_MAX_OPEN_ORDERS_PER_PHONE": "1000",
        "SHOP_MAX_OPEN_ORDERS_PER_IP": "1000",
        "SECURE_SSL_REDIRECT": "0",
        "PRIVACY_CONSENT_REQUIRED": "1",
        "SHOP_HOTLINE": "0900000000",
        "SELLER_NAME": "Cá Về",
        "SELLER_BUSINESS_TYPE": "Hộ kinh doanh",
        "SELLER_REG_NO": "00A-000000",
        "SELLER_TAX_CODE": "0000000000",
        "SELLER_ADDRESS": "1 Đường Thử, Phan Thiết",
        "SELLER_PHONE": "0900000000",
        "SELLER_ZALO": "0900000000",
        "SELLER_WORKING_HOURS": "07:00 – 20:00 mỗi ngày",
        "SELLER_EMAIL": "gia@example.test",
    }


def _run_checked(
    cmd: list[str],
    *,
    env: dict[str, str] | None = None,
    cwd: Path | None = None,
    stdin_path: Path | None = None,
    label: str = "",
) -> str:
    merged_env = {**os.environ, **(env or {})}
    stdin_handle = open(stdin_path, "rb") if stdin_path else None
    try:
        result = subprocess.run(
            cmd,
            cwd=cwd,
            env=merged_env,
            stdin=stdin_handle,
            capture_output=True,
            text=True,
        )
    finally:
        if stdin_handle:
            stdin_handle.close()

    if result.returncode != 0:
        tail_out = result.stdout[-2000:]
        tail_err = result.stderr[-3000:]
        raise RuntimeError(f"Lỗi khi chạy {label or ' '.join(cmd)}:\n{tail_out}\n{tail_err}")
    return result.stdout


class StaticHandler(http.server.SimpleHTTPRequestHandler):
    """Phục vụ bản build tĩnh Next.js; đường không khớp trả ``404.html`` như Firebase Hosting."""

    root = "."
    extensions_map = {
        **http.server.SimpleHTTPRequestHandler.extensions_map,
        ".webmanifest": "application/manifest+json; charset=utf-8",
    }

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, directory=self.root, **kwargs)

    def log_message(self, *_args: Any) -> None:
        pass

    def do_GET(self) -> None:  # noqa: N802
        parsed_path = urllib.parse.urlparse(self.path).path
        target = os.path.join(self.root, parsed_path.lstrip("/"))
        if (
            os.path.isfile(target)
            or os.path.isfile(os.path.join(target, "index.html"))
            or os.path.isfile(target + ".html")
        ):
            super().do_GET()
            return
        not_found_file = Path(self.root, "404.html")
        body = not_found_file.read_bytes() if not_found_file.exists() else b"404"
        self.send_response(404)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


class StaticServer(http.server.ThreadingHTTPServer):
    """Hàng đợi kết nối lớn để Chromium tải hàng loạt chunk JS không bị reset kết nối."""

    request_queue_size = 512
    daemon_threads = True


def serve_static_threaded(root_dir: Path, port: int) -> StaticServer:
    """Bật máy chủ HTTP tĩnh trong luồng nền của tiến trình hiện tại."""
    handler_cls = type("BoundStaticHandler", (StaticHandler,), {"root": str(root_dir)})
    server = StaticServer(("127.0.0.1", port), handler_cls)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


def port_in_use(port: int) -> bool:
    """Kiểm tra cổng đã có tiến trình lắng nghe hay chưa (không bind thử để tránh SO_REUSEADDR)."""
    for host, family in (("127.0.0.1", socket.AF_INET), ("::1", socket.AF_INET6)):
        try:
            with socket.socket(family, socket.SOCK_STREAM) as sock:
                sock.settimeout(0.4)
                if sock.connect_ex((host, port)) == 0:
                    return True
        except OSError:
            pass
    return False


def wait_http(url: str, *, tries: int = 60, interval: float = 0.5) -> None:
    """Đợi tới khi URL phản hồi HTTP (kể cả mã 4xx như 404)."""
    for _ in range(tries):
        try:
            urllib.request.urlopen(url, timeout=3)
            return
        except urllib.error.HTTPError:
            return
        except Exception:
            time.sleep(interval)
    raise RuntimeError(f"Quá thời gian chờ máy chủ phản hồi tại {url}")


def ensure_static_builds(config: StackConfig, *, commit: str, force: bool = False) -> None:
    """Build Shop và ERP từ ``/tmp/cave-video-src-NN`` ra ``/tmp/cave-video-NN/``, cache theo SHA."""
    config.workdir.mkdir(parents=True, exist_ok=True)
    expected_meta = {
        "commit": commit,
        "backend_port": config.backend_port,
        "pwa_mode": "staging",
        "erp_pwa_mode": "staging",
    }

    if (
        not force
        and config.build_meta_path.exists()
        and (config.shop_out_dir / "index.html").exists()
        and (config.erp_out_dir / "login" / "index.html").exists()
    ):
        try:
            cached = json.loads(config.build_meta_path.read_text(encoding="utf-8"))
            if cached == expected_meta:
                return
        except Exception:
            pass

    ensure_node_modules(config.frontend_dir, "Shop")
    ensure_node_modules(config.erp_dir, "ERP")

    shop_env = {
        "NEXT_PUBLIC_API_BASE": config.backend_url,
        "NEXT_PUBLIC_USE_MOCK": "0",
        "NEXT_PUBLIC_PWA_MODE": "staging",
    }
    erp_env = {
        "NEXT_PUBLIC_API_BASE": config.backend_url,
        "NEXT_PUBLIC_USE_MOCK": "0",
        "NEXT_PUBLIC_PWA_MODE": "staging",
    }

    def _build_with_retry(project_dir: Path, env: dict[str, str], label: str) -> None:
        last_err: Exception | None = None
        for attempt in range(3):
            try:
                _run_checked(["npm", "run", "build"], env=env, cwd=project_dir, label=label)
                return
            except RuntimeError as err:
                last_err = err
                if "next/font" in str(err) and attempt < 2:
                    print(f"[stack] {label}: next/font lỗi mạng tạm thời, thử lại lần {attempt + 2}...", flush=True)
                    time.sleep(2.0)
                    continue
                raise
        if last_err:
            raise last_err

    print(
        f"[stack] Đang build Shop ({commit[:7]}, API {config.backend_url}, PWA staging)...",
        flush=True,
    )
    _build_with_retry(config.frontend_dir, shop_env, "Shop npm run build")
    _run_checked(["node", "scripts/check-no-mock.mjs"], cwd=config.frontend_dir, label="Shop check-no-mock")
    if config.shop_out_dir.exists():
        shutil.rmtree(config.shop_out_dir)
    shutil.copytree(config.frontend_dir / "out", config.shop_out_dir)

    print(f"[stack] Đang build ERP ({commit[:7]}, API {config.backend_url})...", flush=True)
    _build_with_retry(config.erp_dir, erp_env, "ERP npm run build")
    if config.erp_out_dir.exists():
        shutil.rmtree(config.erp_out_dir)
    shutil.copytree(config.erp_dir / "out", config.erp_out_dir)

    config.build_meta_path.write_text(
        json.dumps(expected_meta, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def ensure_seeded_database(
    config: StackConfig,
    *,
    commit: str | None = None,
    reset: bool = True,
    force_reseed: bool = False,
) -> Path:
    """Dựng DB mẫu từ mã nguồn đã xuất và chép ra DB chạy; trả đường dẫn Python của venv backend."""
    config.workdir.mkdir(parents=True, exist_ok=True)
    resolved_commit = commit or ensure_exported_source(config, fetch=False)
    py_bin = shared_backend_python(config.backend_dir / "requirements.txt")
    manage_cmd = [str(py_bin), "manage.py"]

    need_template = force_reseed or not config.template_db_path.exists() or not config.seed_meta_path.exists()
    if not need_template:
        try:
            meta = json.loads(config.seed_meta_path.read_text(encoding="utf-8"))
            need_template = meta.get("commit") != resolved_commit
        except Exception:
            need_template = True

    if need_template:
        print(
            f"[stack] Đang khởi tạo DB mẫu ({resolved_commit[:7]}: migrate + seed_demo + seed_qa + shop_seed + CMS)...",
            flush=True,
        )
        tmp_template = config.workdir / "seed-template.building.sqlite3"
        if tmp_template.exists():
            tmp_template.unlink()
        tpl_env = backend_env(config, db_path=tmp_template)
        _run_checked(manage_cmd + ["migrate", "-v0"], env=tpl_env, cwd=config.backend_dir, label="migrate")
        _run_checked(
            manage_cmd + ["bootstrap_masterdata"],
            env=tpl_env,
            cwd=config.backend_dir,
            label="bootstrap_masterdata",
        )
        _run_checked(manage_cmd + ["seed_demo"], env=tpl_env, cwd=config.backend_dir, label="seed_demo")
        _run_checked(
            manage_cmd + ["seed_qa", "--manifest", str(config.workdir / "qa_ids.json")],
            env=tpl_env,
            cwd=config.backend_dir,
            label="seed_qa",
        )
        _run_checked(
            manage_cmd + ["shell", "--no-imports"],
            env=tpl_env,
            cwd=config.backend_dir,
            stdin_path=config.shop_seed_path,
            label="shop_seed.py",
        )
        _run_checked(
            manage_cmd + ["load_shop_content", "--author", "qa_owner", "--publish"],
            env=tpl_env,
            cwd=config.backend_dir,
            label="load_shop_content",
        )
        _run_checked(
            manage_cmd + ["shell", "--no-imports", "-c", EXTRA_VIDEO_SEED_CODE],
            env=tpl_env,
            cwd=config.backend_dir,
            label="extra_video_seed",
        )
        tmp_template.replace(config.template_db_path)
        config.seed_meta_path.write_text(
            json.dumps({"commit": resolved_commit}, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    if reset or not config.active_db_path.exists():
        for suffix in ("", "-wal", "-shm", "-journal"):
            stale = Path(str(config.active_db_path) + suffix)
            if stale.exists():
                stale.unlink()
        shutil.copy2(config.template_db_path, config.active_db_path)
        run_env = backend_env(config)
        bump_code = (
            "import datetime as dt\n"
            "from django.utils import timezone\n"
            "from apps.sales.models import SalesOrder\n"
            "SalesOrder.objects.filter(status=SalesOrder.Status.BOOKED).update("
            "booked_expires_at=timezone.now() + dt.timedelta(minutes=12))\n"
        )
        _run_checked(
            manage_cmd + ["shell", "--no-imports", "-c", bump_code],
            env=run_env,
            cwd=config.backend_dir,
            label="refresh_hold_expiry",
        )

    return py_bin


def _pid_command(pid: int) -> str:
    result = subprocess.run(
        ["ps", "-p", str(pid), "-o", "command="],
        capture_output=True,
        text=True,
    )
    return result.stdout.strip() if result.returncode == 0 else ""


def _is_our_stack_alive(config: StackConfig) -> bool:
    if not config.stack_state_path.exists():
        return False
    try:
        state = json.loads(config.stack_state_path.read_text(encoding="utf-8"))
        be_pid = int(state["backend_pid"])
        static_pid = int(state["static_pid"])
    except Exception:
        return False
    be_cmd = _pid_command(be_pid)
    static_cmd = _pid_command(static_pid)
    return (
        str(config.backend_port) in be_cmd
        and "runserver" in be_cmd
        and "_serve-static" in static_cmd
        and str(config.ports_prefix) in static_cmd
    )


def _assert_ports_free(config: StackConfig) -> None:
    busy = [
        f"{name} ({port})"
        for name, port in (
            ("backend", config.backend_port),
            ("Shop", config.shop_port),
            ("ERP", config.erp_port),
        )
        if port_in_use(port)
    ]
    if busy:
        raise RuntimeError(
            "Cổng đã bận, dừng ngay (không tự kill tiến trình ngoài): "
            + ", ".join(busy)
            + f". Hãy chọn --ports khác hoặc chạy `python3 scripts/guide_video/stack.py stop --ports {config.ports_prefix}` "
            "nếu đó là bộ máy chủ video bạn đã bật."
        )


def start_daemon_stack(config: StackConfig, *, reset_db: bool = True) -> dict[str, Any]:
    """Bật bộ máy chủ video chạy nền từ ref git chỉ định."""
    if _is_our_stack_alive(config):
        print(
            f"[stack] Bộ máy chủ --ports {config.ports_prefix} đang chạy sẵn "
            f"({config.backend_url}, {config.shop_url}, {config.erp_url}).",
            flush=True,
        )
        return json.loads(config.stack_state_path.read_text(encoding="utf-8"))

    _assert_ports_free(config)
    commit = ensure_exported_source(config, fetch=True)
    ensure_static_builds(config, commit=commit)
    py_bin = ensure_seeded_database(config, commit=commit, reset=reset_db)

    env = {**os.environ, **backend_env(config)}
    be_log = open(config.workdir / "backend.log", "w", encoding="utf-8")
    static_log = open(config.workdir / "static.log", "w", encoding="utf-8")

    be_proc = subprocess.Popen(
        [str(py_bin), "manage.py", "runserver", f"127.0.0.1:{config.backend_port}", "--noreload"],
        cwd=config.backend_dir,
        env=env,
        stdout=be_log,
        stderr=subprocess.STDOUT,
        start_new_session=True,
    )
    static_proc = subprocess.Popen(
        [sys.executable, str(Path(__file__).resolve()), "_serve-static", "--ports", str(config.ports_prefix)],
        cwd=REPO_ROOT,
        stdout=static_log,
        stderr=subprocess.STDOUT,
        start_new_session=True,
    )

    state = {
        "ports_prefix": config.ports_prefix,
        "git_ref": config.git_ref,
        "commit": commit,
        "source_dir": str(config.source_dir),
        "backend_port": config.backend_port,
        "shop_port": config.shop_port,
        "erp_port": config.erp_port,
        "backend_pid": be_proc.pid,
        "static_pid": static_proc.pid,
        "internal_token": config.internal_token,
        "started_at": dt.datetime.now(dt.timezone.utc).isoformat(),
    }
    config.stack_state_path.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")

    try:
        wait_http(f"{config.backend_url}/api/shop/catalog/")
        wait_http(f"{config.shop_url}/shop/")
        wait_http(f"{config.erp_url}/login/")
    except Exception:
        stop_daemon_stack(config)
        raise

    print(
        f"[stack] Đã bật bộ máy chủ video --ports {config.ports_prefix} ({config.git_ref} @ {commit[:7]}): "
        f"BE={config.backend_url} · Shop={config.shop_url} · ERP={config.erp_url}",
        flush=True,
    )
    return state


def stop_daemon_stack(config: StackConfig) -> bool:
    """Dừng ĐÚNG các tiến trình do ``stack.py start`` đã bật trên ``--ports NN``."""
    if not config.stack_state_path.exists():
        print(f"[stack] Không có stack.json cho --ports {config.ports_prefix}.", flush=True)
        return False

    state = json.loads(config.stack_state_path.read_text(encoding="utf-8"))
    stopped_any = False
    for key, marker in (("backend_pid", "runserver"), ("static_pid", "_serve-static")):
        pid = int(state.get(key) or 0)
        if pid <= 0:
            continue
        cmd = _pid_command(pid)
        if marker in cmd and (str(config.backend_port) in cmd or str(config.ports_prefix) in cmd):
            try:
                os.kill(pid, signal.SIGTERM)
                stopped_any = True
            except ProcessLookupError:
                pass

    deadline = time.monotonic() + 5.0
    while time.monotonic() < deadline:
        if not any(port_in_use(p) for p in (config.backend_port, config.shop_port, config.erp_port)):
            break
        time.sleep(0.15)

    config.stack_state_path.unlink(missing_ok=True)
    print(f"[stack] Đã dừng bộ máy chủ --ports {config.ports_prefix}.", flush=True)
    return stopped_any


class ManagedVideoStack:
    """Ngữ cảnh chạy bộ máy chủ cho ``render.py``: tái sử dụng nếu đã bật, hoặc bật tạm rồi tự tắt."""

    def __init__(self, config: StackConfig, *, reset_db: bool = True) -> None:
        self.config = config
        self.reset_db = reset_db
        self.commit: str = ""
        self._reused_daemon = False
        self._be_proc: subprocess.Popen[Any] | None = None
        self._be_log: Any = None
        self._servers: list[StaticServer] = []

    def __enter__(self) -> StackConfig:
        if _is_our_stack_alive(self.config):
            self._reused_daemon = True
            wait_http(f"{self.config.backend_url}/api/shop/catalog/")
            wait_http(f"{self.config.shop_url}/shop/")
            wait_http(f"{self.config.erp_url}/login/")
            return self.config

        _assert_ports_free(self.config)
        self.commit = ensure_exported_source(self.config, fetch=True)
        ensure_static_builds(self.config, commit=self.commit)
        py_bin = ensure_seeded_database(self.config, commit=self.commit, reset=self.reset_db)

        env = {**os.environ, **backend_env(self.config)}
        self._be_log = open(self.config.workdir / "backend.log", "w", encoding="utf-8")
        self._be_proc = subprocess.Popen(
            [str(py_bin), "manage.py", "runserver", f"127.0.0.1:{self.config.backend_port}", "--noreload"],
            cwd=self.config.backend_dir,
            env=env,
            stdout=self._be_log,
            stderr=subprocess.STDOUT,
        )
        self._servers.append(serve_static_threaded(self.config.shop_out_dir, self.config.shop_port))
        self._servers.append(serve_static_threaded(self.config.erp_out_dir, self.config.erp_port))

        wait_http(f"{self.config.backend_url}/api/shop/catalog/")
        wait_http(f"{self.config.shop_url}/shop/")
        wait_http(f"{self.config.erp_url}/login/")
        return self.config

    def __exit__(self, *_exc: Any) -> None:
        if self._reused_daemon:
            return
        for srv in self._servers:
            try:
                srv.shutdown()
                srv.server_close()
            except Exception:
                pass
        if self._be_proc is not None:
            try:
                self._be_proc.send_signal(signal.SIGTERM)
                self._be_proc.wait(timeout=5)
            except Exception:
                pass
        if self._be_log is not None:
            try:
                self._be_log.close()
            except Exception:
                pass


# --------------------------------------------------------------------------- API tiện ích cho kịch bản ERP / Shop


def api_request(
    config: StackConfig,
    method: str,
    path: str,
    *,
    body: dict[str, Any] | None = None,
    token: str | None = None,
    headers: dict[str, str] | None = None,
) -> tuple[int, Any]:
    """Gọi HTTP tới backend của bộ máy chủ video, trả ``(status_code, parsed_json)``."""
    payload = None if body is None else json.dumps(body).encode("utf-8")
    req_headers = {"Content-Type": "application/json", **(headers or {})}
    if token:
        req_headers["Authorization"] = f"Token {token}"
    request = urllib.request.Request(
        config.backend_url + path,
        data=payload,
        method=method,
        headers=req_headers,
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            raw = response.read()
            return response.status, (json.loads(raw) if raw else None)
    except urllib.error.HTTPError as exc:
        raw = exc.read()
        try:
            return exc.code, json.loads(raw)
        except Exception:
            return exc.code, raw.decode("utf-8", "replace")


def login_api_token(
    config: StackConfig,
    username: str = "qa_owner",
    password: str = VIDEO_QA_PASSWORD,
) -> str:
    """Đăng nhập API lấy DRF Token cho tài khoản nhân sự giả."""
    status, data = api_request(
        config,
        "POST",
        "/api/auth/token/",
        body={"username": username, "password": password},
    )
    if status != 200 or not isinstance(data, dict) or "token" not in data:
        raise RuntimeError(f"Không lấy được token cho {username!r}: ({status}, {data})")
    return str(data["token"])


def simulate_customer_payment(
    config: StackConfig,
    order_code: str,
    amount: str | int | None = None,
    *,
    txn_id: str | None = None,
) -> dict[str, Any]:
    """Giả lập khách đã thanh toán đơn qua cổng IPN nội bộ ``/api/internal/payments/sepay-ipn/``."""
    resolved_amount = amount
    if resolved_amount is None:
        owner_token = login_api_token(config, "qa_owner")
        query = urllib.parse.urlencode({"q": order_code})
        status, listing = api_request(config, "GET", f"/api/sales/orders/?{query}", token=owner_token)
        if status != 200 or not isinstance(listing, dict):
            raise RuntimeError(f"Không tra được đơn {order_code!r} để lấy số tiền: ({status}, {listing})")
        rows = listing.get("results") or []
        matched = next((row for row in rows if row.get("code") == order_code), None)
        if matched is None:
            raise RuntimeError(f"Không tìm thấy đơn {order_code!r} trong danh sách đơn.")
        resolved_amount = matched["total_amount"]

    payload = {
        "bank_txn_id": txn_id or f"VIDEO-{uuid.uuid4().hex[:12].upper()}",
        "order_code": order_code,
        "amount": str(resolved_amount),
        "received_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "raw": {"video_simulation": True},
    }
    status, result = api_request(
        config,
        "POST",
        "/api/internal/payments/sepay-ipn/",
        body=payload,
        headers={"X-Internal-Token": config.internal_token},
    )
    if status != 200 or not isinstance(result, dict) or not result.get("matched"):
        raise RuntimeError(f"Giả lập thanh toán đơn {order_code!r} thất bại: ({status}, {result})")
    return result


def create_demo_order(
    config: StackConfig,
    items: list[tuple[str, str]],
    *,
    paid: bool = False,
    voucher_code: str | None = None,
    customer_name: str = FAKE_CUSTOMER_NAME,
    customer_phone: str = FAKE_CUSTOMER_PHONE,
    street: str = FAKE_CUSTOMER_STREET,
) -> dict[str, Any]:
    """Tạo nhanh một đơn hàng dữ liệu giả qua API Shop (tùy chọn thanh toán luôn) để quay luồng ERP/tra đơn."""
    consent_status, policy = api_request(config, "GET", "/api/public/content/pages/by-role/privacy/")
    payload: dict[str, Any] = {
        "client_request_id": str(uuid.uuid4()),
        "customer": {"name": customer_name, "phone": customer_phone},
        "delivery_address_parts": {
            "scheme": "current",
            "province_code": "68",
            "district_code": None,
            "ward_code": "22945",
            "street": street,
        },
        "items": [{"item_code": code, "qty": str(qty)} for code, qty in items],
    }
    if consent_status == 200 and isinstance(policy, dict) and "version_id" in policy:
        payload["privacy_consent"] = {"accepted": True, "policy_version_id": policy["version_id"]}
    if voucher_code:
        payload["voucher_code"] = voucher_code

    status, order_data = api_request(config, "POST", "/api/shop/orders/", body=payload)
    if status != 201 or not isinstance(order_data, dict):
        raise RuntimeError(f"Tạo đơn giả thất bại: ({status}, {order_data})")

    if paid:
        simulate_customer_payment(
            config,
            order_data["order_code"],
            order_data["total_amount"],
        )
    return order_data


def _run_static_daemon(config: StackConfig) -> None:
    shop_srv = serve_static_threaded(config.shop_out_dir, config.shop_port)
    erp_srv = serve_static_threaded(config.erp_out_dir, config.erp_port)
    stop_event = threading.Event()

    def _handle_sig(*_args: Any) -> None:
        stop_event.set()

    signal.signal(signal.SIGTERM, _handle_sig)
    signal.signal(signal.SIGINT, _handle_sig)
    stop_event.wait()
    shop_srv.shutdown()
    erp_srv.shutdown()


def main() -> None:
    parser = argparse.ArgumentParser(description="Quản lý bộ máy chủ thử nghiệm cho công cụ quay video Cá Về.")
    sub = parser.add_subparsers(dest="command", required=True)

    for cmd_name, help_text in (
        ("start", "Xuất mã nguồn từ --ref, build (có cache), seed DB tạm và bật bộ máy chủ nền"),
        ("stop", "Dừng bộ máy chủ nền do stack.py đã bật"),
        ("status", "Kiểm tra trạng thái bộ máy chủ"),
        ("reset-db", "Khôi phục DB chạy về trạng thái seed sạch"),
        ("_serve-static", argparse.SUPPRESS),
    ):
        sub_p = sub.add_parser(cmd_name, help=help_text)
        sub_p.add_argument("--ports", type=int, default=82, help="Đầu cổng NN -> NN00/NN01/NN02 (mặc định: 82)")
        sub_p.add_argument(
            "--ref",
            default=DEFAULT_GIT_REF,
            help=f"Git ref nguồn để xuất mã chạy máy chủ video (mặc định: {DEFAULT_GIT_REF})",
        )
        if cmd_name == "start":
            sub_p.add_argument("--keep-db", action="store_true", help="Giữ nguyên DB tạm hiện có, không reset")

    pay_p = sub.add_parser("pay", help="Giả lập khách đã thanh toán cho một mã đơn")
    pay_p.add_argument("--ports", type=int, default=82)
    pay_p.add_argument("--ref", default=DEFAULT_GIT_REF)
    pay_p.add_argument("--order-code", required=True, help="Mã đơn (ví dụ SO261220-XXXXXX)")
    pay_p.add_argument("--amount", help="Số tiền thanh toán (bỏ trống sẽ tự tra theo mã đơn)")

    args = parser.parse_args()
    config = StackConfig(args.ports, git_ref=args.ref)

    if args.command == "_serve-static":
        _run_static_daemon(config)
        return
    if args.command == "start":
        start_daemon_stack(config, reset_db=not args.keep_db)
        return
    if args.command == "stop":
        stop_daemon_stack(config)
        return
    if args.command == "reset-db":
        commit = ensure_exported_source(config, fetch=True)
        ensure_seeded_database(config, commit=commit, reset=True)
        print(f"[stack] Đã khôi phục DB sạch tại {config.active_db_path}", flush=True)
        return
    if args.command == "status":
        alive = _is_our_stack_alive(config)
        ports_busy = {
            "backend": port_in_use(config.backend_port),
            "shop": port_in_use(config.shop_port),
            "erp": port_in_use(config.erp_port),
        }
        state_info = {}
        if config.stack_state_path.exists():
            try:
                state_info = json.loads(config.stack_state_path.read_text(encoding="utf-8"))
            except Exception:
                state_info = {}
        print(
            json.dumps(
                {
                    "ports_prefix": config.ports_prefix,
                    "managed_alive": alive,
                    "git_ref": state_info.get("git_ref", config.git_ref),
                    "commit": state_info.get("commit"),
                    "source_dir": str(config.source_dir),
                    "ports_in_use": ports_busy,
                    "urls": {
                        "backend": config.backend_url,
                        "shop": config.shop_url,
                        "erp": config.erp_url,
                    },
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return
    if args.command == "pay":
        res = simulate_customer_payment(config, args.order_code, args.amount)
        print(json.dumps(res, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
