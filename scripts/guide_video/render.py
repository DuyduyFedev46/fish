#!/usr/bin/env python3
"""CLI quay và xuất video hướng dẫn sử dụng Cá Về.

Ví dụ:
    python3 scripts/guide_video/render.py --session s1_browse --ports 82
    python3 scripts/guide_video/render.py --session s1_browse --ports 82 --draft
    python3 scripts/guide_video/render.py --all --ports 82
"""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

PACKAGE_DIR = Path(__file__).resolve().parent
SCRIPTS_DIR = PACKAGE_DIR.parent
TOOL_VENV_DIR = PACKAGE_DIR / ".venv"
TOOL_PYTHON = TOOL_VENV_DIR / "bin" / "python"


def _ensure_tool_venv_and_reexec() -> None:
    """Tự khởi tạo ``scripts/guide_video/.venv`` (nếu chưa có) và chạy lại bằng Python của venv đó."""
    if TOOL_VENV_DIR.exists() and Path(sys.prefix).resolve() == TOOL_VENV_DIR.resolve():
        try:
            import gtts  # noqa: F401
        except ImportError:
            print("[setup] Đang cài bổ sung gTTS vào scripts/guide_video/.venv...", flush=True)
            subprocess.run([str(TOOL_PYTHON), "-m", "pip", "install", "-q", "gTTS"], check=True)
        return

    if not TOOL_PYTHON.exists():
        print("[setup] Đang khởi tạo scripts/guide_video/.venv (gTTS + edge-tts + playwright)...", flush=True)
        py311 = shutil.which("python3.11") or sys.executable
        subprocess.run(
            [py311, "-m", "venv", "--system-site-packages", str(TOOL_VENV_DIR)],
            check=True,
        )
        subprocess.run(
            [str(TOOL_PYTHON), "-m", "pip", "install", "-q", "gTTS", "edge-tts", "playwright"],
            check=True,
        )

    os.execv(str(TOOL_PYTHON), [str(TOOL_PYTHON), str(Path(__file__).resolve()), *sys.argv[1:]])


def main() -> None:
    _ensure_tool_venv_and_reexec()

    if str(SCRIPTS_DIR) not in sys.path:
        sys.path.insert(0, str(SCRIPTS_DIR))

    from guide_video import DEFAULT_OUTPUT_DIR
    from guide_video.compose import compose_video
    from guide_video.dsl import LoadedSession, discover_sessions, load_session
    from guide_video.index import generate_index
    from guide_video.recorder import record_session
    from guide_video.stack import DEFAULT_GIT_REF, ManagedVideoStack, StackConfig, ensure_seeded_database
    from guide_video.tts import DEFAULT_VOICE_ENGINE, DEFAULT_VOICE_SPEED, VOICE_ENGINES, configure_voice

    parser = argparse.ArgumentParser(description="Quay và xuất video hướng dẫn sử dụng Shop & ERP Cá Về.")
    parser.add_argument(
        "--session",
        action="append",
        dest="sessions",
        help="Tên kịch bản cần quay (vd: s1_browse hoặc S1). Lặp lại để quay nhiều phần.",
    )
    parser.add_argument("--all", action="store_true", help="Quay toàn bộ kịch bản trong scripts/guide_video/sessions/")
    parser.add_argument("--ports", type=int, default=82, help="Đầu cổng NN -> NN00/NN01/NN02 (mặc định: 82)")
    parser.add_argument(
        "--ref",
        default=DEFAULT_GIT_REF,
        help=f"Git ref nguồn để dựng bộ máy chủ video (mặc định: {DEFAULT_GIT_REF})",
    )
    parser.add_argument("--draft", action="store_true", help="Xuất nhanh không gọi giọng đọc thật để thử bố cục")
    parser.add_argument(
        "--voice-engine",
        choices=VOICE_ENGINES,
        default=DEFAULT_VOICE_ENGINE,
        help=f"Bộ đọc thuyết minh: google (gTTS), edge (HoaiMyNeural) hoặc say (macOS Linh). Mặc định: {DEFAULT_VOICE_ENGINE}",
    )
    parser.add_argument(
        "--voice-speed",
        type=float,
        default=DEFAULT_VOICE_SPEED,
        help=f"Hệ số tốc độ đọc qua FFmpeg atempo (0.5–3.0, mặc định: {DEFAULT_VOICE_SPEED})",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=DEFAULT_OUTPUT_DIR,
        help="Thư mục xuất MP4 và index.html (mặc định: ~/Movies/CaVe-HDSD)",
    )
    parser.add_argument("--keep-scratch", action="store_true", help="Giữ thư mục tạm quay/dựng để gỡ lỗi")
    args = parser.parse_args()

    if not args.all and not args.sessions:
        parser.error("Cần truyền --session <tên> hoặc --all.")

    try:
        configure_voice(engine=args.voice_engine, speed=args.voice_speed)
    except ValueError as exc:
        parser.error(str(exc))

    targets: list[LoadedSession] = []
    if args.all:
        targets = discover_sessions()
        if not targets:
            raise SystemExit("Không tìm thấy kịch bản nào trong scripts/guide_video/sessions/.")
    else:
        for raw_name in args.sessions:
            targets.append(load_session(raw_name))

    output_dir = args.output_dir.expanduser().resolve()
    stack_cfg = StackConfig(args.ports, git_ref=args.ref)

    rendered_files: list[Path] = []
    managed_stack = ManagedVideoStack(stack_cfg, reset_db=True)
    with managed_stack:
        for idx, loaded in enumerate(targets):
            if idx > 0:
                # Khôi phục DB sạch giữa các phần để kịch bản trước không làm bẩn dữ liệu kịch bản sau.
                ensure_seeded_database(stack_cfg, commit=managed_stack.commit or None, reset=True)

            scratch_root = Path(tempfile.mkdtemp(prefix=f"cave_render_{loaded.module_name}_"))
            try:
                rec = record_session(loaded, stack_cfg, scratch_root, draft=args.draft)
                out_mp4 = compose_video(loaded, rec, output_dir, scratch_root)
                rendered_files.append(out_mp4)
                print(f"[done] Đã xuất: {out_mp4}", flush=True)
            finally:
                if args.keep_scratch:
                    print(f"[scratch] Giữ thư mục tạm: {scratch_root}", flush=True)
                else:
                    shutil.rmtree(scratch_root, ignore_errors=True)

    index_path = generate_index(output_dir)
    print(f"[index] Mục lục ({len(rendered_files)} vừa xuất): {index_path}", flush=True)


if __name__ == "__main__":
    main()
