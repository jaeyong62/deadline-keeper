"""docs/10p.md → docs/10p.pdf (제출용 10쪽 설명서 PDF).

  python docs/build_pdf.py

reportlab + 시스템 Noto Sans CJK KR 로 만든다(외부 패키지 추가 설치 없음).
마크다운 전체를 지원하지 않는다 — 이 문서에 쓰인 형식(제목·문단·목록·표·코드·인용)만 처리한다.
"""
from __future__ import annotations

import pathlib
import re

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    HRFlowable,
    PageBreak,
    Paragraph,
    Preformatted,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

ROOT = pathlib.Path(__file__).resolve().parent
SRC = ROOT / "10p.md"
OUT = ROOT / "10p.pdf"
FONT_DIR = pathlib.Path("/usr/share/fonts/pickle-hwp")

pdfmetrics.registerFont(TTFont("NotoSansKR", str(FONT_DIR / "NotoSansCJKkr-Regular.ttf")))
pdfmetrics.registerFont(TTFont("NotoSerifKR", str(FONT_DIR / "NotoSerifCJKkr-Regular.ttf")))
pdfmetrics.registerFont(TTFont("NotoMonoKR", str(FONT_DIR / "NotoSansMonoCJKkr-Regular.ttf")))

styles = getSampleStyleSheet()
BASE = ParagraphStyle("base", parent=styles["BodyText"], fontName="NotoSerifKR", fontSize=11,
                      leading=18, spaceAfter=6, alignment=TA_LEFT, wordWrap="CJK")
H1 = ParagraphStyle("h1", parent=BASE, fontName="NotoSansKR", fontSize=19, leading=25, spaceAfter=10)
H2 = ParagraphStyle("h2", parent=BASE, fontName="NotoSansKR", fontSize=13.5, leading=19,
                    spaceBefore=12, spaceAfter=6, textColor=colors.HexColor("#1b2a4a"))
H3 = ParagraphStyle("h3", parent=BASE, fontName="NotoSansKR", fontSize=11, leading=16, spaceBefore=6)
BULLET = ParagraphStyle("bullet", parent=BASE, leftIndent=12, bulletIndent=2, spaceAfter=3)
QUOTE = ParagraphStyle("quote", parent=BASE, fontSize=9, leading=14,
                       textColor=colors.HexColor("#4a4a4a"), leftIndent=10)
CODE = ParagraphStyle("code", parent=BASE, fontName="NotoMonoKR", fontSize=8, leading=11.5,
                      backColor=colors.HexColor("#f2f3f5"), borderPadding=6, spaceBefore=4, spaceAfter=8)
CELL = ParagraphStyle("cell", parent=BASE, fontSize=8.5, leading=12)
CELL_H = ParagraphStyle("cellh", parent=CELL, fontName="NotoSansKR")


def inline(text: str) -> str:
    """**굵게**·`코드` 마크다운을 reportlab 인라인 태그로 바꾼다."""
    text = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text)
    text = re.sub(r"`(.+?)`", r"<font name='NotoMonoKR' size='8.5'>\1</font>", text)
    return text


def parse_table(lines: list[str]) -> Table:
    rows = [[c.strip() for c in line.strip().strip("|").split("|")] for line in lines]
    rows = [r for r in rows if not all(re.fullmatch(r":?-{2,}:?", c or "-") for c in r)]
    data = [[Paragraph(inline(c), CELL_H if i == 0 else CELL) for c in row] for i, row in enumerate(rows)]
    cols = max(len(r) for r in rows)
    table = Table(data, colWidths=[mm * (170 / cols)] * cols, repeatRows=1, hAlign="LEFT")
    table.setStyle(TableStyle([
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#c9ccd2")),
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#eef1f6")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
    ]))
    return table


def build_story(md: str) -> list:
    story: list = []
    toc_done = False
    toc = re.findall(r"^## (.+)$", md, re.M)
    lines = md.splitlines()
    i = 0
    while i < len(lines):
        line = lines[i]
        stripped = line.strip()

        if stripped.startswith("```"):
            block = []
            i += 1
            while i < len(lines) and not lines[i].strip().startswith("```"):
                block.append(lines[i])
                i += 1
            story.append(Preformatted("\n".join(block), CODE))
            i += 1
            continue

        if stripped.startswith("|"):
            block = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                block.append(lines[i])
                i += 1
            story.append(parse_table(block))
            story.append(Spacer(1, 6))
            continue

        # 이어지는 줄을 한 문단으로 합친다(마크다운의 줄바꿈은 문단 구분이 아니다)
        if stripped and not re.match(r"^(#{1,3} |[-*] |\d+\. |\||```|>|---)", stripped):
            block = [stripped]
            i += 1
            while i < len(lines) and lines[i].strip() and not re.match(
                r"^(#{1,3} |[-*] |\d+\. |\||```|>|---)", lines[i].strip()
            ):
                block.append(lines[i].strip())
                i += 1
            story.append(Paragraph(inline(" ".join(block)), BASE))
            continue

        if stripped.startswith("# "):
            story.append(Paragraph(inline(stripped[2:]), H1))
            story.append(HRFlowable(width="100%", thickness=1.1, color=colors.HexColor("#1b2a4a")))
            story.append(Spacer(1, 6))
        elif stripped.startswith("## "):
            story.append(Paragraph(inline(stripped[3:]), H2))
        elif stripped.startswith("### "):
            story.append(Paragraph(inline(stripped[4:]), H3))
        elif stripped.startswith(">"):
            story.append(Paragraph(inline(stripped.lstrip("> ").strip()), QUOTE))
        elif re.match(r"^[-*] ", stripped) or re.match(r"^\d+\. ", stripped):
            if re.match(r"^\d+\. ", stripped):
                num, rest = stripped.split(". ", 1)
                bullet = f"{num}."
            else:
                num, rest, bullet = None, stripped[2:], "•"
            parts = [rest]
            i += 1
            while i < len(lines) and lines[i].strip() and not re.match(
                r"^(#{1,3} |[-*] |\d+\. |\||```|>|---)", lines[i].strip()
            ):
                parts.append(lines[i].strip())
                i += 1
            story.append(Paragraph(inline(" ".join(parts)), BULLET, bulletText=bullet))
            continue
        elif stripped == "---":
            if not toc_done:
                story.append(Spacer(1, 6))
                story.append(HRFlowable(width="100%", thickness=0.6, color=colors.HexColor("#c9ccd2")))
                story.append(Spacer(1, 8))
                story.append(Paragraph("목차", H2))
                for entry in toc:
                    story.append(Paragraph(inline(entry), BULLET, bulletText="·"))
                toc_done = True
            story.append(PageBreak())
        elif stripped:
            story.append(Paragraph(inline(stripped), BASE))
        i += 1
    return story


def main() -> int:
    md = SRC.read_text(encoding="utf-8")
    doc = SimpleDocTemplate(
        str(OUT), pagesize=A4,
        leftMargin=20 * mm, rightMargin=20 * mm, topMargin=18 * mm, bottomMargin=18 * mm,
        title="마감이 (Deadline Keeper) — 제출용 설명서", author="재용",
    )

    def footer(canvas, document):
        canvas.saveState()
        canvas.setFont("NotoSansKR", 7.5)
        canvas.setFillColor(colors.HexColor("#777"))
        canvas.drawString(20 * mm, 10 * mm, "마감이 (Deadline Keeper) · 2026 LangChain Personal Agent Hackathon")
        canvas.drawRightString(A4[0] - 20 * mm, 10 * mm, f"{document.page}")
        canvas.restoreState()

    doc.build(build_story(md), onFirstPage=footer, onLaterPages=footer)
    print(f"저장: {OUT.relative_to(ROOT.parent)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
