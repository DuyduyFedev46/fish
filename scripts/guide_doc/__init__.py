"""Công cụ sinh tài liệu hướng dẫn sử dụng nội bộ đầy đủ (HTML offline + PDF) cho Cá Về."""

from pathlib import Path

PACKAGE_DIR = Path(__file__).resolve().parent
SCRIPTS_DIR = PACKAGE_DIR.parent
REPO_ROOT = SCRIPTS_DIR.parent
DEFAULT_DOC_OUTPUT_DIR = Path.home() / "Documents" / "CaVe-HDSD"
