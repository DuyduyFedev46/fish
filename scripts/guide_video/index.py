#!/usr/bin/env python3
"""Sinh trang mục lục ``~/Movies/CaVe-HDSD/index.html`` để duyệt và xem trực tiếp cả bộ video."""

from __future__ import annotations

import argparse
import html
import json
import subprocess
import sys
from pathlib import Path
from typing import Any

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from guide_video import DEFAULT_OUTPUT_DIR, FFPROBE_BIN  # noqa: E402


def _probe_video(mp4_path: Path) -> dict[str, Any]:
    out = subprocess.check_output(
        [
            FFPROBE_BIN,
            "-v",
            "error",
            "-show_entries",
            "format=duration:stream=codec_name,width,height",
            "-of",
            "json",
            str(mp4_path),
        ],
        text=True,
    )
    parsed = json.loads(out)
    duration = float((parsed.get("format") or {}).get("duration") or 0.0)
    width, height = 0, 0
    for stream in parsed.get("streams") or []:
        if stream.get("width") and stream.get("height"):
            width = int(stream["width"])
            height = int(stream["height"])
            break
    return {"duration_sec": round(duration, 1), "width": width, "height": height}


def _format_duration(seconds: float) -> str:
    total = max(0, int(round(seconds)))
    minutes, secs = divmod(total, 60)
    return f"{minutes}:{secs:02d}"


def _sort_key(entry: dict[str, Any]) -> tuple[int, int, str]:
    code = str(entry.get("code") or "").upper()
    grp = 0 if code.startswith("S") else 1 if code.startswith("E") else 2
    digits = "".join(ch for ch in code if ch.isdigit())
    num = int(digits) if digits else 999
    return (grp, num, str(entry.get("filename") or ""))


def collect_video_entries(output_dir: Path) -> list[dict[str, Any]]:
    """Thu thập danh sách MP4 trong thư mục đầu ra cùng metadata ``.meta/*.json``."""
    meta_dir = output_dir / ".meta"
    entries: list[dict[str, Any]] = []

    for mp4_path in sorted(output_dir.glob("*.mp4")):
        stem = mp4_path.stem
        meta_file = meta_dir / f"{stem}.json"
        meta: dict[str, Any] = {}
        if meta_file.exists():
            try:
                meta = json.loads(meta_file.read_text(encoding="utf-8"))
            except Exception:
                meta = {}

        code_guess = stem.split("-", 1)[0].upper()
        slug_guess = stem.split("-", 1)[1] if "-" in stem else stem
        probed = _probe_video(mp4_path)

        app = meta.get("app") or ("erp" if code_guess.startswith("E") else "shop")
        internal = bool(meta.get("internal", app == "erp"))
        entries.append(
            {
                "code": meta.get("code") or code_guess,
                "title": meta.get("title") or slug_guess.replace("_", " ").title(),
                "audience": meta.get("audience") or ("Nội bộ" if internal else "Khách mua online"),
                "app": app,
                "internal": internal,
                "filename": mp4_path.name,
                "duration_sec": meta.get("duration_sec") or probed["duration_sec"],
                "width": meta.get("width") or probed["width"],
                "height": meta.get("height") or probed["height"],
            }
        )

    return sorted(entries, key=_sort_key)


def generate_index(output_dir: Path = DEFAULT_OUTPUT_DIR) -> Path:
    """Sinh tệp ``index.html`` tự chứa, bấm vào từng phần để phát video ngay trên trình duyệt."""
    output_dir.mkdir(parents=True, exist_ok=True)
    entries = collect_video_entries(output_dir)

    total_sec = sum(float(e["duration_sec"]) for e in entries)
    shop_count = sum(1 for e in entries if e["app"] == "shop")
    erp_count = sum(1 for e in entries if e["app"] == "erp")

    rows_html: list[str] = []
    for idx, item in enumerate(entries):
        code_esc = html.escape(str(item["code"]))
        title_esc = html.escape(str(item["title"]))
        aud_esc = html.escape(str(item["audience"]))
        file_esc = html.escape(str(item["filename"]))
        dur_str = _format_duration(float(item["duration_sec"]))
        res_str = f"{item['width']}×{item['height']}"
        app_kind = html.escape(str(item["app"]))
        scope_badge = (
            '<span class="badge internal">Nội bộ</span>'
            if item["internal"]
            else '<span class="badge public">Công khai</span>'
        )
        active_cls = " active" if idx == 0 else ""
        rows_html.append(
            f'<tr class="video-row{active_cls}" data-app="{app_kind}" '
            f'data-src="{file_esc}" data-code="{code_esc}" data-title="{title_esc}" '
            f'data-audience="{aud_esc}" data-internal="{1 if item["internal"] else 0}">'
            f'<td class="code">{code_esc}</td>'
            f'<td class="title"><strong>{title_esc}</strong><div class="sub">{file_esc}</div></td>'
            f"<td>{aud_esc}</td>"
            f"<td>{scope_badge}</td>"
            f'<td class="num">{res_str}</td>'
            f'<td class="num">{dur_str}</td>'
            f'<td class="act"><button type="button" class="play-btn">Xem ngay</button></td>'
            f"</tr>"
        )

    first = entries[0] if entries else None
    first_src = html.escape(first["filename"]) if first else ""
    first_heading = (
        html.escape(f"{first['code']} — {first['title']}")
        if first
        else "Chưa có video nào được xuất"
    )
    first_meta = (
        html.escape(f"Dành cho: {first['audience']} · {_format_duration(float(first['duration_sec']))}")
        if first
        else ""
    )

    page_html = f"""<!doctype html>
<html lang="vi">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Cá Về — Mục lục video hướng dẫn sử dụng</title>
  <style>
    :root {{
      --bg: #0B192C;
      --panel: #112239;
      --border: #1E3A5F;
      --text: #F8FAFC;
      --muted: #94A3B8;
      --accent: #38BDF8;
      --amber: #F59E0B;
      --emerald: #10B981;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      background: var(--bg);
      color: var(--text);
      line-height: 1.5;
    }}
    header {{
      padding: 28px 32px 20px;
      border-bottom: 1px solid var(--border);
      background: linear-gradient(180deg, #081322 0%, #0B192C 100%);
    }}
    header h1 {{ margin: 0 0 6px; font-size: 24px; }}
    header p {{ margin: 0; color: var(--muted); font-size: 14px; }}
    .stats {{
      display: flex;
      gap: 12px;
      flex-wrap: wrap;
      margin-top: 14px;
    }}
    .stat {{
      background: var(--panel);
      border: 1px solid var(--border);
      padding: 6px 14px;
      border-radius: 999px;
      font-size: 13px;
      color: #E2E8F0;
    }}
    main {{
      display: grid;
      grid-template-columns: minmax(0, 1.35fr) minmax(340px, 0.9fr);
      gap: 24px;
      padding: 24px 32px 48px;
      align-items: start;
    }}
    @media (max-width: 1024px) {{
      main {{ grid-template-columns: 1fr; padding: 16px; }}
    }}
    .card {{
      background: var(--panel);
      border: 1px solid var(--border);
      border-radius: 16px;
      overflow: hidden;
    }}
    .toolbar {{
      display: flex;
      gap: 8px;
      padding: 14px 18px;
      border-bottom: 1px solid var(--border);
      flex-wrap: wrap;
    }}
    .filter-btn {{
      background: transparent;
      color: var(--muted);
      border: 1px solid var(--border);
      border-radius: 999px;
      padding: 6px 14px;
      font-size: 13px;
      font-weight: 600;
      cursor: pointer;
    }}
    .filter-btn.active {{
      background: var(--accent);
      color: #081322;
      border-color: var(--accent);
    }}
    table {{
      width: 100%;
      border-collapse: collapse;
      font-size: 14px;
    }}
    th, td {{
      padding: 12px 14px;
      text-align: left;
      border-bottom: 1px solid rgba(30, 58, 95, 0.65);
    }}
    th {{
      font-size: 12px;
      text-transform: uppercase;
      letter-spacing: 0.04em;
      color: var(--muted);
      background: rgba(8, 19, 34, 0.45);
    }}
    tr.video-row {{ cursor: pointer; transition: background 120ms ease; }}
    tr.video-row:hover {{ background: rgba(56, 189, 248, 0.08); }}
    tr.video-row.active {{ background: rgba(56, 189, 248, 0.16); }}
    td.code {{ font-weight: 800; color: var(--accent); white-space: nowrap; }}
    td.title .sub {{ font-size: 12px; color: var(--muted); margin-top: 2px; }}
    td.num {{ font-variant-numeric: tabular-nums; white-space: nowrap; color: #CBD5E1; }}
    .badge {{
      display: inline-block;
      padding: 3px 10px;
      border-radius: 999px;
      font-size: 12px;
      font-weight: 700;
      white-space: nowrap;
    }}
    .badge.public {{ background: rgba(16, 185, 129, 0.18); color: #6EE7B7; }}
    .badge.internal {{ background: rgba(245, 158, 11, 0.20); color: #FCD34D; }}
    .play-btn {{
      background: rgba(56, 189, 248, 0.16);
      color: var(--accent);
      border: 1px solid rgba(56, 189, 248, 0.4);
      border-radius: 8px;
      padding: 6px 12px;
      font-weight: 600;
      font-size: 13px;
      cursor: pointer;
      white-space: nowrap;
    }}
    .player-pane {{
      position: sticky;
      top: 20px;
      padding: 18px;
    }}
    .player-pane h2 {{ margin: 0 0 4px; font-size: 18px; }}
    .player-pane .meta {{ color: var(--muted); font-size: 13px; margin-bottom: 14px; }}
    video {{
      width: 100%;
      max-height: 76vh;
      background: #050B14;
      border-radius: 12px;
      display: block;
    }}
  </style>
</head>
<body>
  <header>
    <h1>Cá Về — Bộ video hướng dẫn sử dụng Shop &amp; ERP</h1>
    <p>Dữ liệu trong mọi video đều là dữ liệu giả của môi trường thử nghiệm. Các video ERP gắn nhãn Nội bộ không đăng công khai.</p>
    <div class="stats">
      <span class="stat">Tổng cộng: <strong>{len(entries)}</strong> video ({_format_duration(total_sec)})</span>
      <span class="stat">Shop khách mua: <strong>{shop_count}</strong></span>
      <span class="stat">ERP vận hành (Nội bộ): <strong>{erp_count}</strong></span>
    </div>
  </header>
  <main>
    <section class="card">
      <div class="toolbar" role="tablist" aria-label="Lọc nhóm video">
        <button type="button" class="filter-btn active" data-filter="all">Tất cả ({len(entries)})</button>
        <button type="button" class="filter-btn" data-filter="shop">Shop khách mua ({shop_count})</button>
        <button type="button" class="filter-btn" data-filter="erp">ERP nội bộ ({erp_count})</button>
      </div>
      <table>
        <thead>
          <tr>
            <th>Mã</th>
            <th>Tên phần</th>
            <th>Người xem</th>
            <th>Phạm vi</th>
            <th>Khung hình</th>
            <th>Độ dài</th>
            <th></th>
          </tr>
        </thead>
        <tbody>
          {''.join(rows_html) if rows_html else '<tr><td colspan="7">Chưa có tệp MP4 nào trong thư mục này.</td></tr>'}
        </tbody>
      </table>
    </section>
    <aside class="card player-pane">
      <h2 id="now-title">{first_heading}</h2>
      <div class="meta" id="now-meta">{first_meta}</div>
      <video id="player" controls preload="metadata" src="{first_src}"></video>
    </aside>
  </main>
  <script>
    const player = document.getElementById("player");
    const nowTitle = document.getElementById("now-title");
    const nowMeta = document.getElementById("now-meta");
    const rows = Array.from(document.querySelectorAll("tr.video-row"));

    function selectRow(row, autoplay) {{
      rows.forEach((r) => r.classList.toggle("active", r === row));
      const src = row.dataset.src;
      const scope = row.dataset.internal === "1" ? " · Nội bộ" : " · Công khai";
      nowTitle.textContent = `${{row.dataset.code}} — ${{row.dataset.title}}`;
      nowMeta.textContent = `Dành cho: ${{row.dataset.audience}}${{scope}}`;
      if (player.getAttribute("src") !== src) {{
        player.setAttribute("src", src);
      }}
      if (autoplay) {{
        player.play().catch(() => {{}});
      }}
    }}

    rows.forEach((row) => {{
      row.addEventListener("click", () => selectRow(row, true));
    }});

    document.querySelectorAll(".filter-btn").forEach((btn) => {{
      btn.addEventListener("click", () => {{
        document.querySelectorAll(".filter-btn").forEach((b) => b.classList.toggle("active", b === btn));
        const filter = btn.dataset.filter;
        rows.forEach((row) => {{
          row.style.display = (filter === "all" || row.dataset.app === filter) ? "" : "none";
        }});
      }});
    }});
  </script>
</body>
</html>
"""
    index_path = output_dir / "index.html"
    index_path.write_text(page_html, encoding="utf-8")
    return index_path


def main() -> None:
    parser = argparse.ArgumentParser(description="Sinh trang mục lục index.html cho thư mục video Cá Về.")
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
    args = parser.parse_args()
    path = generate_index(args.output_dir.expanduser().resolve())
    print(f"[index] Đã cập nhật mục lục: {path}")


if __name__ == "__main__":
    main()
