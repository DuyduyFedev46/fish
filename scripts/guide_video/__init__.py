"""Công cụ quay và dựng video hướng dẫn sử dụng Shop và ERP Cá Về."""

from pathlib import Path

PACKAGE_DIR = Path(__file__).resolve().parent
SCRIPTS_DIR = PACKAGE_DIR.parent
REPO_ROOT = SCRIPTS_DIR.parent
SESSIONS_DIR = PACKAGE_DIR / "sessions"
DEFAULT_OUTPUT_DIR = Path.home() / "Movies" / "CaVe-HDSD"
FFMPEG_BIN = "/opt/homebrew/bin/ffmpeg"
FFPROBE_BIN = "/opt/homebrew/bin/ffprobe"
