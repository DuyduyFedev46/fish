#!/usr/bin/env python3
"""CLI dựng tài liệu Hướng dẫn sử dụng Cá Về — Nội bộ (HTML offline + PDF khổ A4).

Ví dụ:
    python3 scripts/guide_doc/render_doc.py --ports 84
    python3 scripts/guide_doc/render_doc.py --ports 84 --chapter 4
    python3 scripts/guide_doc/render_doc.py --ports 84 --ref origin/main
"""

from __future__ import annotations

import argparse
import dataclasses
import datetime as dt
import html
import importlib
import json
import os
import re
import shutil
import ssl
import subprocess
import sys
import time
import urllib.request
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

SCRIPT_PATH = Path(__file__).resolve()
PACKAGE_DIR = SCRIPT_PATH.parent
SCRIPTS_DIR = PACKAGE_DIR.parent
TOOL_VENV_DIR = SCRIPTS_DIR / "guide_video" / ".venv"
TOOL_PYTHON = TOOL_VENV_DIR / "bin" / "python"

VN_TIME_ZONE = ZoneInfo("Asia/Ho_Chi_Minh")

# Ghim chính xác phiên bản Mermaid v11 để dựng SVG tĩnh lúc build; HTML và PDF đầu ra không tham chiếu CDN.
MERMAID_VERSION = "11.17.2"
MERMAID_CDN_URL = f"https://cdn.jsdelivr.net/npm/mermaid@{MERMAID_VERSION}/dist/mermaid.min.js"
MERMAID_CACHE_DIR = Path("/tmp/cave-guide-doc-cache")
MERMAID_CACHE_PATH = MERMAID_CACHE_DIR / f"mermaid-{MERMAID_VERSION}.min.js"

FORBIDDEN_HTML_REGEX = re.compile(
    r"(run\.app|web\.app|cave_erp_token|QaVideoPass|cdn\.jsdelivr|\[QA\]|legal-vn|Lộc xác nhận|TODO)",
    re.IGNORECASE,
)


def _ensure_tool_venv_and_reexec() -> None:
    """Dùng chung ``scripts/guide_video/.venv`` đã có Playwright; tự khởi tạo nếu máy chưa chạy video lần nào."""
    if TOOL_VENV_DIR.exists() and Path(sys.prefix).resolve() == TOOL_VENV_DIR.resolve():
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

    os.execv(str(TOOL_PYTHON), [str(TOOL_PYTHON), str(SCRIPT_PATH), *sys.argv[1:]])


def ensure_cached_mermaid_bundle() -> Path | None:
    """Tải một lần ``mermaid@11.17.2`` vào ``/tmp/cave-guide-doc-cache/``; mất mạng và chưa có cache thì cảnh báo mềm."""
    if MERMAID_CACHE_PATH.exists() and MERMAID_CACHE_PATH.stat().st_size > 100_000:
        return MERMAID_CACHE_PATH

    MERMAID_CACHE_DIR.mkdir(parents=True, exist_ok=True)
    tmp_path = MERMAID_CACHE_DIR / f"mermaid-{MERMAID_VERSION}.min.js.part"

    print(f"[mermaid] Đang tải một lần mermaid@{MERMAID_VERSION} vào {MERMAID_CACHE_PATH}...", flush=True)
    downloaded = False
    try:
        ssl_ctx: ssl.SSLContext | None = None
        try:
            import certifi  # type: ignore

            ssl_ctx = ssl.create_default_context(cafile=certifi.where())
        except Exception:
            ssl_ctx = ssl.create_default_context()
        req = urllib.request.Request(MERMAID_CDN_URL, headers={"User-Agent": "CaVe-GuideDoc/1.0"})
        with urllib.request.urlopen(req, timeout=25, context=ssl_ctx) as resp:
            payload = resp.read()
        if len(payload) > 100_000:
            tmp_path.write_bytes(payload)
            downloaded = True
    except Exception:
        downloaded = False

    if not downloaded and shutil.which("curl"):
        res = subprocess.run(
            ["curl", "-fsSL", "--max-time", "25", "-o", str(tmp_path), MERMAID_CDN_URL],
            capture_output=True,
            text=True,
        )
        if res.returncode == 0 and tmp_path.exists() and tmp_path.stat().st_size > 100_000:
            downloaded = True

    if downloaded:
        tmp_path.replace(MERMAID_CACHE_PATH)
        return MERMAID_CACHE_PATH

    tmp_path.unlink(missing_ok=True)
    print(
        f"[mermaid] Cảnh báo: không tải được mermaid@{MERMAID_VERSION} và chưa có cache tại {MERMAID_CACHE_PATH}; "
        "tài liệu vẫn dựng bình thường với khối chữ sơ đồ.",
        flush=True,
    )
    return None


def render_mermaid_diagrams(browser: Any, diagrams: dict[str, str], mermaid_js_path: Path | None) -> dict[str, str]:
    """Dựng toàn bộ sơ đồ Mermaid sang thẻ ``<svg>`` tĩnh để nhúng trực tiếp vào HTML offline."""
    if mermaid_js_path is None or not diagrams:
        return {}

    ctx = browser.new_context(viewport={"width": 1280, "height": 900}, locale="vi-VN")
    try:
        page = ctx.new_page()
        page.set_content(
            "<!doctype html><html lang='vi'><head><meta charset='utf-8'>"
            "<style>body{font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif;}</style>"
            "</head><body><div id='mount'></div></body></html>",
            wait_until="domcontentloaded",
        )
        page.add_script_tag(path=str(mermaid_js_path))

        rendered: dict[str, str] = {}
        for idx, (diagram_key, source_code) in enumerate(diagrams.items(), start=1):
            svg_id = f"cave_flow_{idx}"
            is_master = diagram_key == "master_flow"
            try:
                svg_markup = page.evaluate(
                    """async ([id, code, isMaster]) => {
                      window.mermaid.initialize({
                        startOnLoad: false,
                        securityLevel: "strict",
                        theme: "base",
                        flowchart: {
                          htmlLabels: true,
                          curve: "basis",
                          nodeSpacing: isMaster ? 18 : 32,
                          rankSpacing: isMaster ? 20 : 36,
                          padding: isMaster ? 9 : 11,
                          wrappingWidth: isMaster ? 290 : 210,
                          useMaxWidth: true
                        },
                        themeVariables: {
                          fontFamily: "-apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif",
                          fontSize: isMaster ? "22px" : "14px",
                          primaryColor: "#EFF6FF",
                          primaryTextColor: "#0F172A",
                          primaryBorderColor: "#1F66D1",
                          secondaryColor: "#FEF3C7",
                          secondaryTextColor: "#78350F",
                          secondaryBorderColor: "#D97706",
                          tertiaryColor: "#F8FAFC",
                          lineColor: "#334155"
                        }
                      });
                      const out = await window.mermaid.render(id, code);
                      return out && out.svg ? out.svg : "";
                    }""",
                    [svg_id, source_code, is_master],
                )
                if isinstance(svg_markup, str) and "<svg" in svg_markup:
                    rendered[diagram_key] = svg_markup
            except Exception as exc:
                print(f"[mermaid] Cảnh báo lỗi dựng sơ đồ {diagram_key}: {exc}", flush=True)
        return rendered
    finally:
        ctx.close()


def _polish_instruction(raw_text: str) -> str:
    """Chuyển câu mở lời trò chuyện của video thành câu hướng dẫn tài liệu ngắn gọn, giữ nguyên ý thao tác."""
    cleaned = raw_text.strip()
    conversational_match = re.match(
        r"^Chào (?:bạn|anh chị)[!,.]\s*(?:Hôm nay\s+)?mình cùng\s+(.+?)(?:\s+nhé)?[.!]?$",
        cleaned,
        flags=re.IGNORECASE,
    )
    if conversational_match:
        body = conversational_match.group(1).strip()
        if body:
            return f"Mở màn hình khởi đầu để {body[0].lower()}{body[1:]}."
    cleaned = re.sub(r"\s+Hẹn gặp bạn ở phần.+?$", "", cleaned)
    return cleaned


def _diagram_html(diagram_key: str, raw_mermaid: str, svg_map: dict[str, str], caption: str) -> str:
    svg = svg_map.get(diagram_key)
    cap_esc = html.escape(caption)
    if svg:
        return (
            f'<figure class="diagram-box" data-diagram="{html.escape(diagram_key)}">'
            f'<div class="diagram-svg">{svg}</div>'
            f"<figcaption>{cap_esc}</figcaption>"
            f"</figure>"
        )
    return (
        f'<figure class="diagram-box fallback" data-diagram="{html.escape(diagram_key)}">'
        f'<pre class="mermaid-fallback">{html.escape(raw_mermaid.strip())}</pre>'
        f"<figcaption>{cap_esc}</figcaption>"
        f"</figure>"
    )


def _table_toc_parts(chapter_code: str, title: str) -> tuple[str, str, str] | None:
    """Tách số mục (vd ``7.1a``, ``7.2``) của bảng Phụ lục để gắn neo và đưa vào Mục lục."""
    matched = re.match(r"^(\d+\.\d+[a-z]?)\.\s+(.+)$", title.strip())
    if not matched:
        return None
    sec_num, sec_title = matched.group(1), matched.group(2)
    tbl_anchor = f"ref-{chapter_code}-{sec_num.replace('.', '-')}"
    return sec_num, sec_title, tbl_anchor


def _render_tables_html(tables: tuple[Any, ...], *, chapter_code: str = "") -> str:
    if not tables:
        return ""
    blocks: list[str] = []
    for tbl in tables:
        toc_parts = _table_toc_parts(chapter_code, tbl.title) if chapter_code else None
        id_attr = f' id="{html.escape(toc_parts[2])}"' if toc_parts else ""
        ths = "".join(f'<th scope="col">{html.escape(h)}</th>' for h in tbl.headers)
        trs: list[str] = []
        for row in tbl.rows:
            tds = "".join(f"<td>{html.escape(cell)}</td>" for cell in row)
            trs.append(f"<tr>{tds}</tr>")
        note_html = f'<p class="ref-note">{html.escape(tbl.note)}</p>' if tbl.note else ""
        blocks.append(
            f'<section class="ref-table-card"{id_attr}>'
            f"<h3>{html.escape(tbl.title)}</h3>"
            f"{note_html}"
            f'<div class="table-wrap"><table><thead><tr>{ths}</tr></thead><tbody>{"".join(trs)}</tbody></table></div>'
            f"</section>"
        )
    return "".join(blocks)


def _group_faqs(faqs: tuple[Any, ...]) -> list[tuple[str, list[Any]]]:
    """Gom danh sách câu hỏi thường gặp theo nhóm chủ đề, giữ nguyên thứ tự khai báo."""
    group_map: dict[str, list[Any]] = {}
    group_order: list[str] = []
    for faq in faqs:
        group_name = (getattr(faq, "group", "") or "Câu hỏi vận hành chung").strip()
        if group_name not in group_map:
            group_map[group_name] = []
            group_order.append(group_name)
        group_map[group_name].append(faq)
    return [(name, group_map[name]) for name in group_order]


def _render_faqs_html(faqs: tuple[Any, ...], *, output_dir: Path | None = None) -> str:
    if not faqs:
        return ""
    grouped = _group_faqs(faqs)
    nav_chips: list[str] = []
    group_blocks: list[str] = []
    question_index = 0

    for group_index, (group_name, group_items) in enumerate(grouped, start=1):
        group_anchor = f"faq-group-{group_index}"
        nav_chips.append(
            f'<a class="faq-group-chip" href="#{group_anchor}">'
            f"{html.escape(group_name)} <span>({len(group_items)})</span>"
            f"</a>"
        )
        card_items: list[str] = []
        for faq in group_items:
            question_index += 1
            checklist = tuple(getattr(faq, "checklist", ()) or ())
            example = str(getattr(faq, "example", "") or "").strip()
            source = str(getattr(faq, "source", "") or "").strip()
            figures = tuple(getattr(faq, "figures", ()) or ())

            checklist_html = ""
            if checklist:
                li_rows = "".join(f"<li>{html.escape(point)}</li>" for point in checklist)
                checklist_html = f'<ul class="faq-checklist">{li_rows}</ul>'

            example_html = ""
            if example:
                example_html = (
                    f'<div class="faq-example">'
                    f"<strong>Ví dụ thực tế:</strong> {html.escape(example)}"
                    f"</div>"
                )

            figure_cards: list[str] = []
            for fig in figures:
                rel_path = str(fig.rel_image)
                if output_dir is not None and not (output_dir / rel_path).is_file():
                    continue
                figure_cards.append(
                    f'<figure class="faq-figure">'
                    f'<div class="step-shot-wrap">'
                    f'<img src="{html.escape(rel_path)}" alt="{html.escape(str(fig.alt))}" loading="eager" />'
                    f"</div>"
                    f"<figcaption>{html.escape(str(fig.caption))}</figcaption>"
                    f"</figure>"
                )
            figures_html = f'<div class="faq-figures">{"".join(figure_cards)}</div>' if figure_cards else ""

            source_html = ""
            if source:
                source_html = (
                    f'<p class="faq-source">'
                    f"<strong>Nguồn đối chiếu:</strong> {html.escape(source)}"
                    f"</p>"
                )

            has_detail = bool(checklist_html or figures_html)
            item_cls = "faq-item has-detail" if has_detail else "faq-item"
            card_items.append(
                f'<article class="{item_cls}" id="faq-q-{question_index}">'
                f"<h5>{html.escape(faq.question)}</h5>"
                f'<p class="faq-answer">{html.escape(faq.answer)}</p>'
                f"{checklist_html}"
                f"{example_html}"
                f"{figures_html}"
                f"{source_html}"
                f"</article>"
            )

        group_blocks.append(
            f'<div class="faq-group" id="{group_anchor}">'
            f'<h4 class="faq-group-title">'
            f'<span class="faq-group-badge">Nhóm {group_index}</span>'
            f"<span>{html.escape(group_name)}</span>"
            f"</h4>"
            f'<div class="faq-list">{"".join(card_items)}</div>'
            f"</div>"
        )

    group_nav_html = (
        f'<nav class="faq-group-nav" aria-label="Nhóm câu hỏi thường gặp">{"".join(nav_chips)}</nav>'
        if len(grouped) > 1
        else ""
    )
    return (
        '<section class="faq-section" id="faq">\n'
        "<h3>7.3. Câu hỏi thường gặp</h3>\n"
        f'<p class="ref-note">Tổng hợp {len(faqs)} câu hỏi thường gặp chia thành {len(grouped)} nhóm tình huống thực tế; '
        "mỗi câu trả lời đều ghi rõ nguồn quy tắc nghiệp vụ, quyết định hoặc tệp mã nguồn để đối chiếu nhanh.</p>\n"
        f"{group_nav_html}\n"
        f'{"".join(group_blocks)}\n'
        "</section>"
    )


def _render_rules_box(chapter_index: int, rules: tuple[Any, ...]) -> str:
    if not rules:
        return ""
    rows: list[str] = []
    for rule in rules:
        rows.append(
            f"<li>"
            f'<code class="br-badge">{html.escape(rule.code)}</code>'
            f"<span>{html.escape(rule.summary)}</span>"
            f"</li>"
        )
    return (
        f'<aside class="rules-box" aria-label="Quy tắc cần nhớ chương {chapter_index}">'
        f'<div class="rules-head">'
        f'<span class="rules-tag">Quy tắc cần nhớ</span>'
        f"<strong>Các quy định nghiệp vụ bắt buộc của Chương {chapter_index}</strong>"
        f"</div>"
        f'<ul class="rules-list">{"".join(rows)}</ul>'
        f"</aside>"
    )


def build_document_html(
    *,
    chapters: list[Any],
    section_manifests: dict[str, dict[str, Any]],
    svg_map: dict[str, str],
    master_mermaid: str,
    generated_at_vn: dt.datetime,
    git_ref: str,
    git_commit: str,
    output_dir: Path | None = None,
) -> str:
    """Ghép toàn bộ trang bìa, mục lục, sơ đồ SVG, các bước kèm ảnh và hộp quy tắc thành một tệp HTML offline."""
    short_sha = git_commit[:8] if git_commit else "local"
    date_display = generated_at_vn.strftime("%d/%m/%Y %H:%M (giờ Việt Nam)")
    total_images = sum(len(m.get("steps") or []) for m in section_manifests.values())
    total_rules = sum(len(ch.rules) for ch in chapters)
    unique_rule_codes = len({rule.code for ch in chapters for rule in ch.rules})
    total_faqs = sum(len(ch.faqs) for ch in chapters)

    toc_items: list[str] = []
    chapter_blocks: list[str] = []

    for ch in chapters:
        ch_anchor = f"chapter-{ch.code}"
        sub_toc: list[str] = []
        section_blocks: list[str] = []

        for sec in ch.sections:
            sec_anchor = f"sec-{ch.code}-{sec.number.replace('.', '-')}"
            manifest = section_manifests.get(f"{ch.code}:{sec.number}", {})
            steps = manifest.get("steps") or []
            device = manifest.get("device") or "desktop"
            app_kind = manifest.get("app") or "erp"
            surface_badge = (
                '<span class="surface-pill shop">Shop điện thoại · 390 px</span>'
                if app_kind == "shop"
                else (
                    '<span class="surface-pill erp-mobile">ERP điện thoại · 390 px · Nội bộ</span>'
                    if device == "mobile"
                    else '<span class="surface-pill erp">ERP máy tính · 1440 px · Nội bộ</span>'
                )
            )
            step_count_note = f"{len(steps)} bước" if steps else "Tham chiếu"
            sub_toc.append(
                f'<li><a href="#{sec_anchor}"><span class="toc-num">{html.escape(sec.number)}</span> '
                f"{html.escape(sec.title)}</a>"
                f'<span class="toc-meta">{html.escape(step_count_note)}</span></li>'
            )

            step_cards: list[str] = []
            for st in steps:
                st_idx = int(st["index"])
                st_text = html.escape(_polish_instruction(str(st["instruction"])))
                rel_img = html.escape(str(st["rel_image"]))
                alt_text = html.escape(f" Chương {ch.index} mục {sec.number} bước {st_idx}: {_polish_instruction(str(st['instruction']))}")
                layout_cls = "mobile-card" if device == "mobile" else "desktop-card"
                has_box_note = (
                    '<span class="step-hint">Vùng khoanh đỏ là vị trí thao tác</span>'
                    if st.get("has_bbox")
                    else '<span class="step-hint muted">Toàn màn hình sau khi mở trang</span>'
                )
                step_cards.append(
                    f'<article class="step-card {layout_cls}">'
                    f'<div class="step-copy">'
                    f'<div class="step-title-row">'
                    f'<span class="step-badge" aria-hidden="true">{st_idx}</span>'
                    f'<strong class="step-label">Bước {st_idx}</strong>'
                    f"{has_box_note}"
                    f"</div>"
                    f'<p class="step-instruction">{st_text}</p>'
                    f"</div>"
                    f'<div class="step-shot-wrap">'
                    f'<img src="{rel_img}" alt="{alt_text}" loading="eager" />'
                    f"</div>"
                    f"</article>"
                )

            sec_notes = tuple(getattr(sec, "notes", ()) or ())
            notes_html = ""
            if sec_notes:
                note_items = "".join(f"<li>{html.escape(str(item))}</li>" for item in sec_notes)
                notes_html = f'<ul class="section-notes">{note_items}</ul>'

            section_blocks.append(
                f'<section class="guide-section" id="{sec_anchor}">'
                f'<div class="section-header">'
                f'<div class="section-heading-row">'
                f'<h3><span class="sec-num">{html.escape(sec.number)}</span> {html.escape(sec.title)}</h3>'
                f"{surface_badge}"
                f"</div>"
                f'<p class="section-desc">{html.escape(sec.description)}</p>'
                f'<div class="who-when-inline">'
                f"<span><strong>Ai làm:</strong> {html.escape(sec.who)}</span>"
                f"<span><strong>Khi nào:</strong> {html.escape(sec.when)}</span>"
                f"</div>"
                f"{notes_html}"
                f"</div>"
                f'<div class="steps-grid">{"".join(step_cards)}</div>'
                f"</section>"
            )

        for tbl in ch.tables:
            toc_parts = _table_toc_parts(ch.code, tbl.title)
            if toc_parts is not None:
                sec_num, sec_title, tbl_anchor = toc_parts
                sub_toc.append(
                    f'<li><a href="#{html.escape(tbl_anchor)}"><span class="toc-num">{html.escape(sec_num)}</span> '
                    f"{html.escape(sec_title)}</a>"
                    f'<span class="toc-meta">Bảng tra cứu</span></li>'
                )

        if ch.faqs:
            faq_group_count = len(_group_faqs(ch.faqs))
            faq_meta = f"{len(ch.faqs)} câu · {faq_group_count} nhóm" if faq_group_count > 1 else f"{len(ch.faqs)} câu"
            sub_toc.append(
                f'<li><a href="#faq"><span class="toc-num">7.3</span> Câu hỏi thường gặp</a>'
                f'<span class="toc-meta">{html.escape(faq_meta)}</span></li>'
            )

        sub_toc_html = f'<ul class="toc-sub">{"".join(sub_toc)}</ul>' if sub_toc else ""
        toc_items.append(
            f'<li class="toc-chapter">'
            f'<div class="toc-ch-row">'
            f'<a href="#{ch_anchor}"><strong>Chương {ch.index}.</strong> {html.escape(ch.title)}</a>'
            f'<span class="toc-meta">{len(ch.rules)} quy tắc</span>'
            f"</div>"
            f"{sub_toc_html}"
            f"</li>"
        )

        chapter_diagram = _diagram_html(
            f"chapter_{ch.code}",
            ch.mermaid,
            svg_map,
            f"Sơ đồ luồng vận hành Chương {ch.index}: {ch.title}",
        )
        tables_html = _render_tables_html(ch.tables, chapter_code=ch.code)
        faqs_html = _render_faqs_html(ch.faqs, output_dir=output_dir)
        rules_html = _render_rules_box(ch.index, ch.rules)

        chapter_blocks.append(
            f'<section class="chapter-block" id="{ch_anchor}">'
            f'<header class="chapter-header">'
            f'<div class="chapter-eyebrow">Chương {ch.index}</div>'
            f"<h2>{html.escape(ch.title)}</h2>"
            f'<p class="chapter-overview">{html.escape(ch.overview)}</p>'
            f'<div class="who-when-card">'
            f'<div><span class="ww-label">Ai thực hiện</span><p>{html.escape(ch.who)}</p></div>'
            f'<div><span class="ww-label">Khi nào thực hiện</span><p>{html.escape(ch.when)}</p></div>'
            f"</div>"
            f"</header>"
            f"{chapter_diagram}"
            f"{tables_html}"
            f'{"".join(section_blocks)}'
            f"{faqs_html}"
            f"{rules_html}"
            f"</section>"
        )

    master_diagram_html = _diagram_html(
        "master_flow",
        master_mermaid,
        svg_map,
        "Sơ đồ tổng thể vòng vận hành Cá Về từ cài đặt, mua lô tại cảng tới bán hàng trên Shop và sau bán",
    )

    return f"""<!doctype html>
<html lang="vi">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Hướng dẫn sử dụng Cá Về — Nội bộ</title>
  <style>
    :root {{
      --brand: #1F66D1;
      --brand-deep: #0F3D82;
      --brand-soft: #EFF6FF;
      --ink: #0F172A;
      --ink-2: #334155;
      --muted: #64748B;
      --surface: #FFFFFF;
      --bg: #F8FAFC;
      --border: #CBD5E1;
      --border-soft: #E2E8F0;
      --danger: #DC2626;
      --amber-bg: #FFFBEB;
      --amber-border: #F59E0B;
      --amber-ink: #78350F;
    }}
    * {{ box-sizing: border-box; }}
    html {{ scroll-behavior: auto; }}
    a:focus-visible {{
      outline: 2px solid var(--brand);
      outline-offset: 2px;
      border-radius: 4px;
    }}
    body {{
      margin: 0;
      background: var(--bg);
      color: var(--ink);
      font-family: "Be Vietnam Pro", "Inter", -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      font-size: 14.5px;
      line-height: 1.58;
      -webkit-print-color-adjust: exact;
      print-color-adjust: exact;
    }}
    .doc-shell {{
      max-width: 1060px;
      margin: 0 auto;
      padding: 28px 24px 64px;
    }}
    /* ---- Trang bìa ---- */
    .cover-page {{
      background: var(--surface);
      border: 2px solid var(--brand-deep);
      border-radius: 18px;
      padding: 40px 42px;
      margin-bottom: 32px;
      box-shadow: 0 10px 28px rgba(15, 23, 42, 0.06);
    }}
    .cover-top {{
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 16px;
      flex-wrap: wrap;
      margin-bottom: 24px;
      padding-bottom: 18px;
      border-bottom: 1px solid var(--border-soft);
    }}
    .brand-lockup {{
      display: flex;
      align-items: center;
      gap: 12px;
    }}
    .brand-mark {{
      width: 44px;
      height: 44px;
      border-radius: 12px;
      background: var(--brand);
      color: #FFFFFF;
      font-weight: 800;
      font-size: 18px;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      letter-spacing: 0.02em;
    }}
    .brand-name strong {{
      display: block;
      font-size: 18px;
      color: var(--ink);
    }}
    .brand-name span {{
      font-size: 13px;
      color: var(--muted);
    }}
    .internal-stamp {{
      display: inline-flex;
      align-items: center;
      gap: 6px;
      padding: 6px 14px;
      border-radius: 999px;
      background: #FEF2F2;
      color: #B91C1C;
      border: 1.5px solid #FCA5A5;
      font-weight: 700;
      font-size: 12.5px;
      text-transform: uppercase;
      letter-spacing: 0.04em;
    }}
    .cover-page h1 {{
      margin: 0 0 12px;
      font-size: 32px;
      line-height: 1.22;
      color: var(--brand-deep);
    }}
    .cover-lead {{
      margin: 0 0 26px;
      font-size: 16px;
      color: var(--ink-2);
      max-width: 820px;
    }}
    .cover-stats {{
      display: flex;
      gap: 12px;
      flex-wrap: wrap;
      margin-bottom: 24px;
    }}
    .stat-pill {{
      background: var(--brand-soft);
      color: var(--brand-deep);
      border: 1px solid #BFDBFE;
      border-radius: 10px;
      padding: 8px 14px;
      font-size: 13.5px;
      font-variant-numeric: tabular-nums;
    }}
    .cover-meta-grid {{
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 14px;
      margin-bottom: 22px;
    }}
    .meta-cell {{
      background: var(--bg);
      border: 1px solid var(--border-soft);
      border-radius: 12px;
      padding: 12px 16px;
    }}
    .meta-cell .label {{
      display: block;
      font-size: 11.5px;
      font-weight: 700;
      text-transform: uppercase;
      letter-spacing: 0.04em;
      color: var(--muted);
      margin-bottom: 4px;
    }}
    .meta-cell .val {{
      font-weight: 600;
      color: var(--ink);
      font-variant-numeric: tabular-nums;
    }}
    .fake-data-notice {{
      background: var(--amber-bg);
      border: 1px solid var(--amber-border);
      border-left: 5px solid var(--amber-border);
      border-radius: 10px;
      padding: 14px 18px;
      color: var(--amber-ink);
      font-size: 13.5px;
    }}
    /* ---- Sơ đồ tổng & Mục lục ---- */
    .master-overview-card,
    .toc-card {{
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 16px;
      padding: 26px 30px;
      margin-bottom: 28px;
    }}
    .master-overview-card h2,
    .toc-card h2 {{
      margin: 0 0 14px;
      font-size: 21px;
      color: var(--brand-deep);
    }}
    .toc-list {{
      list-style: none;
      margin: 0;
      padding: 0;
      display: grid;
      gap: 12px;
    }}
    .toc-chapter {{
      border: 1px solid var(--border-soft);
      border-radius: 12px;
      padding: 12px 16px;
      background: var(--bg);
    }}
    .toc-ch-row {{
      display: flex;
      justify-content: space-between;
      align-items: baseline;
      gap: 12px;
    }}
    .toc-ch-row a {{
      color: var(--brand-deep);
      text-decoration: none;
      font-size: 15.5px;
      font-weight: 600;
    }}
    .toc-ch-row a:hover {{ text-decoration: underline; }}
    .toc-sub {{
      list-style: none;
      margin: 8px 0 0;
      padding: 8px 0 0 14px;
      border-top: 1px dashed var(--border);
      display: grid;
      gap: 5px;
    }}
    .toc-sub li {{
      display: flex;
      justify-content: space-between;
      align-items: baseline;
      gap: 12px;
      font-size: 13.5px;
    }}
    .toc-sub a {{
      color: var(--ink-2);
      text-decoration: none;
    }}
    .toc-sub a:hover {{
      color: var(--brand);
      text-decoration: underline;
    }}
    .toc-num {{
      font-weight: 700;
      color: var(--brand);
      font-variant-numeric: tabular-nums;
      margin-right: 4px;
    }}
    .toc-meta {{
      font-size: 12px;
      color: var(--muted);
      white-space: nowrap;
      font-variant-numeric: tabular-nums;
    }}
    /* ---- Khối chương ---- */
    .chapter-block {{
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 16px;
      padding: 30px 32px;
      margin-bottom: 32px;
    }}
    .chapter-header {{
      border-bottom: 2px solid var(--brand-soft);
      padding-bottom: 18px;
      margin-bottom: 20px;
    }}
    .chapter-eyebrow {{
      display: inline-block;
      background: var(--brand);
      color: #FFFFFF;
      font-weight: 700;
      font-size: 12px;
      text-transform: uppercase;
      letter-spacing: 0.05em;
      padding: 4px 12px;
      border-radius: 999px;
      margin-bottom: 8px;
    }}
    .chapter-header h2 {{
      margin: 0 0 10px;
      font-size: 26px;
      color: var(--ink);
      line-height: 1.25;
    }}
    .chapter-overview {{
      margin: 0 0 16px;
      color: var(--ink-2);
      font-size: 15px;
    }}
    .who-when-card {{
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 14px;
      background: var(--brand-soft);
      border: 1px solid #BFDBFE;
      border-radius: 12px;
      padding: 14px 18px;
    }}
    .who-when-card .ww-label {{
      display: block;
      font-size: 11.5px;
      font-weight: 700;
      text-transform: uppercase;
      letter-spacing: 0.04em;
      color: var(--brand-deep);
      margin-bottom: 3px;
    }}
    .who-when-card p {{
      margin: 0;
      font-size: 13.5px;
      color: var(--ink);
    }}
    /* ---- Sơ đồ Mermaid SVG ---- */
    .diagram-box {{
      margin: 18px 0 24px;
      padding: 16px 18px 12px;
      background: #F8FAFC;
      border: 1px solid var(--border);
      border-radius: 12px;
      text-align: center;
      break-inside: avoid;
      page-break-inside: avoid;
    }}
    .diagram-svg svg {{
      max-width: 100%;
      height: auto !important;
      max-height: 520px;
      display: inline-block;
    }}
    .master-overview-card .diagram-svg svg {{
      width: 100%;
      max-width: 780px;
      max-height: none;
    }}
    .mermaid-fallback {{
      text-align: left;
      background: #FFFFFF;
      border: 1px dashed var(--border);
      border-radius: 8px;
      padding: 12px;
      font-size: 12.5px;
      overflow-x: auto;
      white-space: pre-wrap;
    }}
    .diagram-box figcaption {{
      margin-top: 8px;
      font-size: 12.5px;
      color: var(--muted);
      font-style: italic;
    }}
    /* ---- Tiểu mục & Thẻ từng bước ---- */
    .guide-section {{
      margin-top: 28px;
      padding-top: 22px;
      border-top: 1px solid var(--border-soft);
    }}
    .section-heading-row {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 12px;
      flex-wrap: wrap;
      margin-bottom: 6px;
    }}
    .section-header h3 {{
      margin: 0;
      font-size: 19px;
      color: var(--brand-deep);
    }}
    .sec-num {{
      color: var(--brand);
      font-variant-numeric: tabular-nums;
      margin-right: 4px;
    }}
    .surface-pill {{
      font-size: 12px;
      font-weight: 700;
      padding: 4px 10px;
      border-radius: 999px;
      white-space: nowrap;
    }}
    .surface-pill.erp,
    .surface-pill.erp-mobile {{
      background: #FEF3C7;
      color: #92400E;
      border: 1px solid #FCD34D;
    }}
    .surface-pill.shop {{
      background: #DCFCE7;
      color: #166534;
      border: 1px solid #86EFAC;
    }}
    .section-desc {{
      margin: 4px 0 10px;
      color: var(--ink-2);
    }}
    .who-when-inline {{
      display: flex;
      gap: 20px;
      flex-wrap: wrap;
      font-size: 13px;
      color: var(--muted);
      background: var(--bg);
      padding: 8px 12px;
      border-radius: 8px;
      margin-bottom: 16px;
      border: 1px solid var(--border-soft);
    }}
    .section-notes {{
      margin: 0 0 16px;
      padding: 12px 16px 12px 32px;
      background: var(--brand-soft);
      border: 1px solid #BFDBFE;
      border-radius: 10px;
      display: grid;
      gap: 7px;
      font-size: 13.8px;
      color: var(--ink);
      min-width: 0;
      overflow-wrap: anywhere;
    }}
    .section-notes li {{
      break-inside: avoid;
      page-break-inside: avoid;
    }}
    .steps-grid {{
      display: grid;
      gap: 18px;
    }}
    .step-card {{
      background: var(--bg);
      border: 1px solid var(--border);
      border-radius: 12px;
      padding: 14px 16px;
      break-inside: avoid;
      page-break-inside: avoid;
    }}
    .step-card.mobile-card {{
      display: grid;
      grid-template-columns: minmax(0, 1fr) 290px;
      gap: 20px;
      align-items: start;
    }}
    .step-title-row {{
      display: flex;
      align-items: center;
      gap: 8px;
      flex-wrap: wrap;
      margin-bottom: 6px;
    }}
    .step-badge {{
      display: inline-flex;
      align-items: center;
      justify-content: center;
      min-width: 26px;
      height: 26px;
      padding: 0 7px;
      border-radius: 999px;
      background: var(--danger);
      color: #FFFFFF;
      font-weight: 700;
      font-size: 13px;
      font-variant-numeric: tabular-nums;
    }}
    .step-label {{
      font-size: 15px;
      color: var(--ink);
    }}
    .step-hint {{
      margin-left: auto;
      font-size: 12px;
      color: #B91C1C;
      font-weight: 600;
    }}
    .step-hint.muted {{
      color: var(--muted);
      font-weight: 400;
    }}
    .step-instruction {{
      margin: 0 0 10px;
      font-size: 14.5px;
      color: var(--ink);
    }}
    .step-card.mobile-card .step-instruction {{
      margin-bottom: 0;
    }}
    .step-shot-wrap {{
      background: #FFFFFF;
      border: 1px solid var(--border);
      border-radius: 8px;
      overflow: hidden;
      box-shadow: 0 2px 8px rgba(15, 23, 42, 0.05);
    }}
    .step-shot-wrap img {{
      display: block;
      width: 100%;
      height: auto;
    }}
    /* ---- Bảng tham chiếu & FAQ ---- */
    .ref-table-card {{
      margin: 20px 0;
      break-inside: avoid;
    }}
    .ref-table-card h3,
    .faq-section h3 {{
      margin: 0 0 6px;
      font-size: 18px;
      color: var(--brand-deep);
    }}
    .ref-note {{
      margin: 0 0 10px;
      font-size: 13px;
      color: var(--muted);
    }}
    .table-wrap {{
      overflow-x: auto;
      border: 1px solid var(--border);
      border-radius: 10px;
    }}
    table {{
      width: 100%;
      border-collapse: collapse;
      font-size: 13.5px;
      background: #FFFFFF;
      font-variant-numeric: tabular-nums;
    }}
    th, td {{
      padding: 9px 12px;
      text-align: left;
      vertical-align: top;
      border-bottom: 1px solid var(--border-soft);
    }}
    th {{
      background: var(--brand-soft);
      color: var(--brand-deep);
      font-weight: 700;
      font-size: 12.5px;
    }}
    tr:last-child td {{ border-bottom: 0; }}
    .faq-section {{
      margin-top: 26px;
      padding-top: 20px;
      border-top: 1px solid var(--border-soft);
      scroll-margin-top: 16px;
    }}
    .faq-group-nav {{
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      margin: 12px 0 18px;
    }}
    .faq-group-chip {{
      display: inline-flex;
      align-items: center;
      gap: 5px;
      padding: 5px 11px;
      border-radius: 10px;
      background: var(--brand-soft);
      color: var(--brand-deep);
      border: 1px solid #BFDBFE;
      font-size: 12.8px;
      font-weight: 600;
      text-decoration: none;
    }}
    .faq-group-chip:hover {{
      background: #DBEAFE;
      text-decoration: underline;
    }}
    .faq-group-chip span {{
      color: var(--muted);
      font-weight: 500;
      font-variant-numeric: tabular-nums;
    }}
    .faq-group {{
      margin-top: 20px;
      scroll-margin-top: 16px;
    }}
    .faq-group-title {{
      margin: 0 0 10px;
      font-size: 16px;
      color: var(--ink);
      display: flex;
      align-items: center;
      gap: 8px;
      flex-wrap: wrap;
      break-after: avoid;
      page-break-after: avoid;
    }}
    .faq-group-badge {{
      display: inline-block;
      background: var(--brand);
      color: #FFFFFF;
      font-size: 11.5px;
      font-weight: 700;
      padding: 2px 9px;
      border-radius: 999px;
      letter-spacing: 0.02em;
      font-variant-numeric: tabular-nums;
    }}
    .faq-list {{
      display: grid;
      gap: 12px;
      min-width: 0;
    }}
    .faq-item {{
      background: var(--bg);
      border: 1px solid var(--border-soft);
      border-radius: 10px;
      padding: 13px 16px;
      min-width: 0;
      overflow-wrap: anywhere;
      break-inside: avoid;
      page-break-inside: avoid;
    }}
    .faq-item h4,
    .faq-item h5 {{
      margin: 0 0 6px;
      font-size: 14.5px;
      color: var(--brand-deep);
      break-after: avoid;
      page-break-after: avoid;
    }}
    .faq-item p {{
      margin: 0;
      font-size: 13.8px;
      color: var(--ink-2);
    }}
    .faq-checklist {{
      margin: 9px 0 0;
      padding-left: 20px;
      display: grid;
      gap: 7px;
      font-size: 13.7px;
      color: var(--ink);
    }}
    .faq-checklist li {{
      break-inside: avoid;
      page-break-inside: avoid;
    }}
    .faq-example {{
      margin-top: 10px;
      padding: 10px 13px;
      border-radius: 8px;
      background: var(--brand-soft);
      border: 1px solid #BFDBFE;
      font-size: 13.5px;
      color: var(--ink);
      break-inside: avoid;
      page-break-inside: avoid;
    }}
    .faq-figures {{
      margin-top: 12px;
      display: grid;
      gap: 12px;
    }}
    .faq-figure {{
      margin: 0;
      background: #FFFFFF;
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 10px 12px;
      break-inside: avoid;
      page-break-inside: avoid;
    }}
    .faq-figure figcaption {{
      margin-top: 7px;
      font-size: 12.6px;
      color: var(--muted);
    }}
    .faq-source {{
      margin-top: 8px !important;
      padding-top: 7px;
      border-top: 1px dashed var(--border);
      font-size: 12.4px !important;
      color: var(--muted) !important;
    }}
    /* ---- Hộp Quy tắc cần nhớ ---- */
    .rules-box {{
      margin-top: 28px;
      background: #F8FAFC;
      border: 1.5px solid var(--brand);
      border-left: 6px solid var(--brand);
      border-radius: 12px;
      padding: 18px 20px;
      break-inside: avoid;
    }}
    .rules-head {{
      display: flex;
      align-items: center;
      gap: 10px;
      flex-wrap: wrap;
      margin-bottom: 12px;
    }}
    .rules-tag {{
      background: var(--brand);
      color: #FFFFFF;
      font-size: 11.5px;
      font-weight: 700;
      text-transform: uppercase;
      letter-spacing: 0.04em;
      padding: 3px 10px;
      border-radius: 999px;
    }}
    .rules-list {{
      list-style: none;
      margin: 0;
      padding: 0;
      display: grid;
      gap: 9px;
    }}
    .rules-list li {{
      display: grid;
      grid-template-columns: 126px minmax(0, 1fr);
      gap: 10px;
      align-items: baseline;
      font-size: 13.6px;
      line-height: 1.5;
    }}
    .br-badge {{
      display: inline-block;
      background: #DBEAFE;
      color: #1E40AF;
      border: 1px solid #93C5FD;
      border-radius: 6px;
      padding: 2px 7px;
      font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
      font-size: 12px;
      font-weight: 700;
      text-align: center;
      white-space: nowrap;
    }}
    @media (max-width: 760px) {{
      .cover-meta-grid,
      .who-when-card {{ grid-template-columns: 1fr; }}
      .step-card.mobile-card {{ grid-template-columns: 1fr; }}
      .step-card.mobile-card .step-shot-wrap {{ max-width: 310px; margin: 0 auto; }}
      .rules-list li {{ grid-template-columns: 1fr; gap: 4px; }}
    }}
    /* ---- Định dạng in PDF khổ A4 ---- */
    @media print {{
      body {{
        background: #FFFFFF;
        font-size: 11.5pt;
        line-height: 1.48;
      }}
      .doc-shell {{
        max-width: none;
        padding: 0;
      }}
      .cover-page {{
        box-shadow: none;
        margin-bottom: 0;
        padding: 28px 30px;
        break-after: page;
        page-break-after: always;
      }}
      .master-overview-card {{
        margin-bottom: 0;
        padding: 4px 6px;
        border: 0;
        break-after: page;
        page-break-after: always;
      }}
      .master-overview-card h2 {{
        margin: 0 0 8px;
        font-size: 16pt;
      }}
      .master-overview-card .diagram-box {{
        margin: 4px 0 0;
        padding: 10px 8px 6px;
      }}
      .master-overview-card .diagram-svg svg {{
        width: 100%;
        max-width: 100%;
        max-height: 930px;
      }}
      .toc-card {{
        padding: 18px 20px;
        margin-bottom: 0;
        break-after: page;
        page-break-after: always;
      }}
      .chapter-block {{
        border: 0;
        border-radius: 0;
        padding: 0;
        margin-bottom: 0;
        break-before: page;
        page-break-before: always;
      }}
      .rules-box,
      .faq-item.has-detail {{
        break-inside: auto;
        page-break-inside: auto;
      }}
      .faq-group-nav {{
        display: none;
      }}
      .faq-figure .step-shot-wrap img {{
        max-height: 330px;
        width: auto;
        max-width: 100%;
        margin: 0 auto;
      }}
      .rules-list li {{
        break-inside: avoid;
        page-break-inside: avoid;
      }}
      .step-card {{
        padding: 10px 12px;
        background: #FFFFFF;
      }}
      .step-card.desktop-card .step-shot-wrap img {{
        max-height: 360px;
        width: auto;
        max-width: 100%;
        margin: 0 auto;
      }}
      .step-card.mobile-card {{
        grid-template-columns: minmax(0, 1fr) 215px;
        gap: 14px;
      }}
      .diagram-svg svg {{
        max-height: 480px;
      }}
    }}
  </style>
</head>
<body>
  <div class="doc-shell">
    <header class="cover-page" id="cover">
      <div class="cover-top">
        <div class="brand-lockup">
          <span class="brand-mark" aria-hidden="true">CV</span>
          <div class="brand-name">
            <strong>Cá Về</strong>
            <span>Từ cảng về bếp nhà bạn · Hệ thống Shop &amp; ERP</span>
          </div>
        </div>
        <span class="internal-stamp">Tài liệu Nội bộ</span>
      </div>
      <h1>Hướng dẫn sử dụng Cá Về — Nội bộ</h1>
      <p class="cover-lead">
        Tài liệu hướng dẫn vận hành đầy đủ từ bước thiết lập nhân sự, cây danh mục hai cấp, giá bán và nội dung CMS,
        tới mua lô tại cảng, quản lý kho FEFO, đặt khuyến mãi Hot deal, hành trình khách đặt hàng trên Shop, xử lý giao nhận
        và đối chiếu hoàn tiền, báo cáo lãi lỗ.
      </p>
      <div class="cover-stats">
        <span class="stat-pill"><strong>{len(chapters)}</strong> chương vận hành</span>
        <span class="stat-pill"><strong>{total_images}</strong> ảnh chụp màn hình thật có khoanh đỏ</span>
        <span class="stat-pill"><strong>{total_rules}</strong> mục quy tắc (<strong>{unique_rule_codes}</strong> mã)</span>
        {f'<span class="stat-pill"><strong>{total_faqs}</strong> câu hỏi thường gặp</span>' if total_faqs else ''}
      </div>
      <div class="cover-meta-grid">
        <div class="meta-cell">
          <span class="label">Phân loại tài liệu</span>
          <span class="val">Nội bộ (có màn hình giá vốn và quản trị dành cho Chủ vựa)</span>
        </div>
        <div class="meta-cell">
          <span class="label">Ngày sinh tài liệu</span>
          <span class="val">{html.escape(date_display)}</span>
        </div>
        <div class="meta-cell">
          <span class="label">Commit nguồn</span>
          <span class="val">{html.escape(short_sha)} ({html.escape(git_ref)})</span>
        </div>
        <div class="meta-cell">
          <span class="label">Khung hình chuẩn</span>
          <span class="val">Shop điện thoại 390 px · ERP máy tính 1440 px</span>
        </div>
      </div>
      <div class="fake-data-notice">
        <strong>Ghi chú an toàn dữ liệu:</strong> Toàn bộ ảnh chụp trong tài liệu này được sinh tự động trên máy chủ thử nghiệm local
        với <strong>dữ liệu giả</strong> (họ tên mẫu, dải số điện thoại giả <code>0900000xxx</code>, địa chỉ thử nghiệm và đơn hàng mẫu).
        Tài liệu hoàn toàn không chứa thông tin cá nhân khách hàng thật, mật khẩu hay khoá truy cập hệ thống.
      </div>
    </header>

    <section class="master-overview-card" id="master-flow">
      <h2>Bản đồ quy trình vận hành tổng thể</h2>
      {master_diagram_html}
    </section>

    <nav class="toc-card" id="toc" aria-label="Mục lục tài liệu">
      <h2>Mục lục</h2>
      <ul class="toc-list">
        {"".join(toc_items)}
      </ul>
    </nav>

    <main id="chapters">
      {"".join(chapter_blocks)}
    </main>
  </div>
</body>
</html>
"""


def export_pdf_from_html(browser: Any, html_path: Path, pdf_path: Path) -> None:
    """Mở tệp HTML offline bằng Playwright, kiểm mọi ảnh đã nạp đủ và xuất PDF khổ A4."""
    ctx = browser.new_context(viewport={"width": 1280, "height": 900}, locale="vi-VN")
    try:
        page = ctx.new_page()
        page.goto(html_path.resolve().as_uri(), wait_until="load")
        page.wait_for_timeout(400)
        broken_images = page.evaluate(
            """() => Array.from(document.images)
              .filter(img => !img.complete || img.naturalWidth === 0)
              .map(img => img.getAttribute('src') || '')"""
        )
        if broken_images:
            raise RuntimeError(f"Phát hiện ảnh chưa nạp được khi xuất PDF: {broken_images[:5]}")

        page.emulate_media(media="print")
        header_tpl = (
            '<div style="width:100%;font-size:8.5pt;color:#64748B;padding:0 14mm;'
            'font-family:-apple-system,BlinkMacSystemFont,sans-serif;display:flex;justify-content:space-between;">'
            "<span>Cá Về — Hướng dẫn sử dụng Nội bộ</span>"
            "<span>Dữ liệu minh hoạ là dữ liệu giả</span>"
            "</div>"
        )
        footer_tpl = (
            '<div style="width:100%;font-size:8.5pt;color:#64748B;padding:0 14mm;'
            'font-family:-apple-system,BlinkMacSystemFont,sans-serif;display:flex;justify-content:space-between;">'
            "<span>Tài liệu lưu hành nội bộ</span>"
            '<span>Trang <span class="pageNumber"></span> / <span class="totalPages"></span></span>'
            "</div>"
        )
        page.pdf(
            path=str(pdf_path),
            format="A4",
            print_background=True,
            display_header_footer=True,
            header_template=header_tpl,
            footer_template=footer_tpl,
            margin={"top": "15mm", "bottom": "15mm", "left": "13mm", "right": "13mm"},
        )
    finally:
        ctx.close()


def main() -> None:
    _ensure_tool_venv_and_reexec()

    if str(SCRIPTS_DIR) not in sys.path:
        sys.path.insert(0, str(SCRIPTS_DIR))

    from playwright.sync_api import sync_playwright

    from guide_doc import DEFAULT_DOC_OUTPUT_DIR
    from guide_doc.chapters import CHAPTERS, MASTER_FLOWCHART, ChapterSpec, resolve_chapters
    from guide_video.dsl import load_session
    from guide_video.recorder import capture_session
    from guide_video.stack import (
        DEFAULT_GIT_REF,
        ManagedVideoStack,
        StackConfig,
        ensure_seeded_database,
        resolve_ref_commit,
    )

    parser = argparse.ArgumentParser(
        description="Dựng tài liệu Hướng dẫn sử dụng Cá Về — Nội bộ (HTML offline + PDF khổ A4)."
    )
    parser.add_argument(
        "--ports",
        type=int,
        default=84,
        help="Đầu cổng NN -> NN00/NN01/NN02 cho máy chủ thử (mặc định: 84, tránh cổng 80/30/31 của e2e).",
    )
    parser.add_argument(
        "--chapter",
        action="append",
        dest="chapters",
        help="Chỉ chụp lại một hoặc vài chương theo mã (vd: 1, 4, ch4). Bỏ trống để dựng lại toàn bộ.",
    )
    parser.add_argument(
        "--ref",
        default=DEFAULT_GIT_REF,
        help=f"Git ref nguồn để dựng bộ máy chủ chụp ảnh (mặc định: {DEFAULT_GIT_REF}).",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=DEFAULT_DOC_OUTPUT_DIR,
        help="Thư mục xuất HDSD-Ca-Ve.html, img/ và HDSD-Ca-Ve.pdf (mặc định: ~/Documents/CaVe-HDSD).",
    )
    args = parser.parse_args()

    started_wall = time.monotonic()
    selected_chapters: list[ChapterSpec] = []
    if args.chapters:
        seen_codes: set[str] = set()
        try:
            for raw_ch in args.chapters:
                for ch in resolve_chapters(raw_ch):
                    if ch.code not in seen_codes:
                        seen_codes.add(ch.code)
                        selected_chapters.append(ch)
        except ValueError as exc:
            print(f"[error] {exc}", file=sys.stderr)
            raise SystemExit(1) from None
        selected_chapters.sort(key=lambda c: c.index)
    else:
        selected_chapters = list(CHAPTERS)

    full_rebuild = len(selected_chapters) == len(CHAPTERS)
    output_dir = args.output_dir.expanduser().resolve()
    img_root = output_dir / "img"
    output_dir.mkdir(parents=True, exist_ok=True)
    if full_rebuild and img_root.exists():
        shutil.rmtree(img_root)
    img_root.mkdir(parents=True, exist_ok=True)

    stack_cfg = StackConfig(args.ports, git_ref=args.ref)
    has_capture_sessions = any(
        sec.session_name for ch in selected_chapters for sec in ch.sections
    )

    commit_sha = ""
    section_manifests: dict[str, dict[str, Any]] = {}

    # Tải lại manifest các chương đã chụp trước đó nếu chỉ chạy riêng --chapter.
    if not full_rebuild:
        for ch in CHAPTERS:
            manifest_file = img_root / ch.code / "manifest.json"
            if manifest_file.exists():
                try:
                    cached = json.loads(manifest_file.read_text(encoding="utf-8"))
                    if isinstance(cached, dict):
                        section_manifests.update(cached)
                except Exception:
                    pass

    mermaid_js_path = ensure_cached_mermaid_bundle()

    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True)
        try:
            if has_capture_sessions:
                managed_stack = ManagedVideoStack(stack_cfg, reset_db=True)
                with managed_stack:
                    commit_sha = managed_stack.commit or resolve_ref_commit(args.ref, fetch=False)
                    session_run_count = 0
                    for ch in selected_chapters:
                        ch_img_dir = img_root / ch.code
                        if ch_img_dir.exists():
                            shutil.rmtree(ch_img_dir)
                        ch_img_dir.mkdir(parents=True, exist_ok=True)
                        ch_saved: dict[str, dict[str, Any]] = {}

                        for sec in ch.sections:
                            if not sec.session_name:
                                continue
                            if session_run_count > 0:
                                ensure_seeded_database(
                                    stack_cfg,
                                    commit=commit_sha or None,
                                    reset=True,
                                )
                            session_run_count += 1
                            loaded = load_session(sec.session_name)
                            steps_attr = str(getattr(sec, "steps_attr", "steps") or "steps").strip()
                            if steps_attr != "steps":
                                session_mod = importlib.import_module(f"guide_video.sessions.{loaded.module_name}")
                                custom_steps = getattr(session_mod, steps_attr, None)
                                if not callable(custom_steps):
                                    raise RuntimeError(
                                        f"Kịch bản {loaded.module_name!r} không có hàm bước chụp {steps_attr!r}."
                                    )
                                loaded = dataclasses.replace(loaded, steps_fn=custom_steps)
                            prefix = f"{sec.number.replace('.', '_')}-step"
                            cap = capture_session(
                                loaded,
                                stack_cfg,
                                ch_img_dir,
                                step_start_index=1,
                                filename_prefix=prefix,
                                browser=browser,
                            )
                            sec_key = f"{ch.code}:{sec.number}"
                            sec_entry = {
                                "session_code": cap.session.code,
                                "session_name": sec.session_name,
                                "app": cap.session.app,
                                "device": cap.session.device,
                                "internal": cap.session.internal,
                                "steps": [
                                    {
                                        "index": st.index,
                                        "action": st.action,
                                        "instruction": st.instruction,
                                        "rel_image": f"img/{ch.code}/{st.image_path.name}",
                                        "has_bbox": st.bbox is not None,
                                    }
                                    for st in cap.steps
                                ],
                            }
                            section_manifests[sec_key] = sec_entry
                            ch_saved[sec_key] = sec_entry

                        (ch_img_dir / "manifest.json").write_text(
                            json.dumps(ch_saved, ensure_ascii=False, indent=2),
                            encoding="utf-8",
                        )
            else:
                commit_sha = resolve_ref_commit(args.ref, fetch=False)

            # Quyết định danh sách chương xuất ra tệp HTML/PDF:
            # Nếu các chương khác đã có sẵn ảnh cache thì vẫn ghép trọn bộ 8 chương; ngược lại chỉ ghép chương vừa dựng.
            chapters_to_render = (
                list(CHAPTERS)
                if full_rebuild
                or all(
                    (not sec.session_name) or (f"{ch.code}:{sec.number}" in section_manifests)
                    for ch in CHAPTERS
                    for sec in ch.sections
                )
                else selected_chapters
            )

            diagrams_to_render: dict[str, str] = {"master_flow": MASTER_FLOWCHART}
            for ch in chapters_to_render:
                diagrams_to_render[f"chapter_{ch.code}"] = ch.mermaid

            print(f"[mermaid] Đang dựng {len(diagrams_to_render)} sơ đồ luồng sang inline SVG...", flush=True)
            svg_map = render_mermaid_diagrams(browser, diagrams_to_render, mermaid_js_path)

            now_vn = dt.datetime.now(VN_TIME_ZONE)
            html_content = build_document_html(
                chapters=chapters_to_render,
                section_manifests=section_manifests,
                svg_map=svg_map,
                master_mermaid=MASTER_FLOWCHART,
                generated_at_vn=now_vn,
                git_ref=args.ref,
                git_commit=commit_sha,
                output_dir=output_dir,
            )

            leak_match = FORBIDDEN_HTML_REGEX.search(html_content)
            if leak_match:
                raise RuntimeError(
                    f"Chặn xuất tài liệu: phát hiện chuỗi nhạy cảm/môi trường thật {leak_match.group(0)!r} trong HTML!"
                )

            html_path = output_dir / "HDSD-Ca-Ve.html"
            pdf_path = output_dir / "HDSD-Ca-Ve.pdf"
            html_path.write_text(html_content, encoding="utf-8")
            print(f"[doc] Đã ghi HTML offline: {html_path}", flush=True)

            print(f"[doc] Đang xuất PDF khổ A4: {pdf_path}...", flush=True)
            export_pdf_from_html(browser, html_path, pdf_path)
        finally:
            browser.close()

    elapsed_sec = round(time.monotonic() - started_wall, 1)
    rendered_image_count = sum(
        len((section_manifests.get(f"{ch.code}:{sec.number}") or {}).get("steps") or [])
        for ch in chapters_to_render
        for sec in ch.sections
    )
    pdf_size_mb = round(pdf_path.stat().st_size / (1024 * 1024), 2)
    print(
        f"[done] Hoàn tất trong {elapsed_sec}s · Số chương: {len(chapters_to_render)} · "
        f"Số ảnh: {rendered_image_count} · HTML: {html_path} · PDF: {pdf_path} ({pdf_size_mb} MB)",
        flush=True,
    )


if __name__ == "__main__":
    main()
