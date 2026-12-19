"""Build the Word report (report/CME434_Report.docx) from report/report.md.

    python tools/build_report_docx.py

* Cover page from config.py (title, course, members with student numbers, supervisor, links).
* Markdown subset: #/##/### headings, paragraphs, * / - bullets, 1. lists, tables, > notes,
  **bold**, *italic*, `code`.
* A line "*Figure N: caption (`path/to/image.png`)*" inserts the image with its caption.
* "<!-- SCREENSHOTS -->" inserts every report/figures/*.png (app screenshots), numbered on.
* Appendix A (private listing references) is NOT included; it is a separate private file.
* Appendix B is filled from report/contributions.md.
"""
import re
import sys
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.shared import Cm, Pt, RGBColor

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import config as C  # noqa: E402

MD = ROOT / "report" / "report.md"
SPLIT = ROOT / "report" / "contributions.md"
FIGS = ROOT / "report" / "figures"
OUT = ROOT / "report" / "CME434_Report.docx"

INLINE = re.compile(r"(\*\*[^*]+\*\*|\*[^*\s][^*]*\*|`[^`]+`|\[[^\]]+\]\([^)]+\))")


def add_inline(par, text):
    for part in INLINE.split(text):
        if not part:
            continue
        if part.startswith("**") and part.endswith("**"):
            par.add_run(part[2:-2]).bold = True
        elif part.startswith("`") and part.endswith("`"):
            r = par.add_run(part[1:-1])
            r.font.name = "Consolas"
            r.font.size = Pt(9.5)
        elif part.startswith("[") and "](" in part:
            label, url = re.match(r"\[([^\]]+)\]\(([^)]+)\)", part).groups()
            par.add_run(f"{label} ({url})")
        elif part.startswith("*") and part.endswith("*") and len(part) > 2:
            par.add_run(part[1:-1]).italic = True
        else:
            par.add_run(part)


def add_figure(doc, path, caption):
    if path.exists():
        doc.add_picture(str(path), width=Cm(15.5))
        doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
    else:
        p = doc.add_paragraph()
        p.add_run(f"[missing figure: {path.relative_to(ROOT)}]").font.color.rgb = RGBColor(0xC0, 0, 0)
    cap = doc.add_paragraph()
    cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = cap.add_run(caption)
    r.italic = True
    r.font.size = Pt(9.5)


def add_table(doc, rows):
    cells = [[c.strip() for c in r.strip().strip("|").split("|")] for r in rows]
    cells = [r for r in cells if not all(re.fullmatch(r":?-{2,}:?", c) for c in r)]
    t = doc.add_table(rows=len(cells), cols=len(cells[0]))
    t.style = "Light Grid Accent 1"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, row in enumerate(cells):
        for j, val in enumerate(row[: len(cells[0])]):
            par = t.cell(i, j).paragraphs[0]
            add_inline(par, val)
            for run in par.runs:
                run.font.size = Pt(9.5)
                if i == 0:
                    run.bold = True
    doc.add_paragraph()


def cover(doc):
    for _ in range(3):
        doc.add_paragraph()
    for text, size, bold in [(C.COURSE, 12, False),
                             ("Department of Computer Engineering", 12, False),
                             ("CME434 Geographic Information Systems: Final Project", 13, True)]:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = p.add_run(text)
        r.font.size = Pt(size)
        r.bold = bold
    doc.add_paragraph()
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(C.PROJECT_TITLE)
    r.bold = True
    r.font.size = Pt(22)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.add_run("Case study: Silivri, İstanbul").font.size = Pt(14)
    doc.add_paragraph()
    t = doc.add_table(rows=len(C.MEMBERS) + 1, cols=2)
    t.style = "Light Grid Accent 1"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.cell(0, 0).text, t.cell(0, 1).text = "Name", "Student number"
    for i, (n, s) in enumerate(C.MEMBERS, 1):
        t.cell(i, 0).text, t.cell(i, 1).text = n, s
    doc.add_paragraph()
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("Supervisor: Dr. Öğr. Üyesi Sohaib K. M. Abujayyab")
    r.bold = True
    r.font.size = Pt(13)
    doc.add_paragraph()
    links = next((ln for ln in MD.read_text(encoding="utf-8").splitlines() if ln.startswith("GitHub:")), "")
    for item in links.split(" · "):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.add_run(item.strip()).font.size = Pt(10.5)
    doc.add_paragraph()
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.add_run("December 2026")
    p.runs[-1].add_break(WD_BREAK.PAGE)


def body(doc, lines, fig_counter):
    i = 0
    para = []

    def flush():
        if para:
            add_inline(doc.add_paragraph(), " ".join(para))
            para.clear()

    while i < len(lines):
        ln = lines[i].rstrip()
        s = ln.strip()
        fig = re.match(r"^\*(Figure \d+[:–] .*?)\s*\(`([^`]+)`\)\.?\*$", s)
        if not s or s == "---":
            flush()
        elif s == "<!-- SCREENSHOTS -->":
            flush()
            for png in sorted(FIGS.glob("*.png")):
                fig_counter[0] += 1
                name = re.sub(r"^(fig_app_)?\d+[_-]", "", png.stem).replace("_", " ").capitalize()
                add_figure(doc, png, f"Figure {fig_counter[0]}: {name} tab of the web GIS")
        elif s.startswith("<!--"):
            flush()
        elif fig:
            flush()
            n = int(re.match(r"Figure (\d+)", fig.group(1)).group(1))
            fig_counter[0] = max(fig_counter[0], n)
            add_figure(doc, ROOT / fig.group(2), fig.group(1))
        elif s.startswith("#"):
            flush()
            level = len(s) - len(s.lstrip("#"))
            doc.add_heading(s.lstrip("#").strip(), level=min(level - 1, 3) or 1)
        elif s.startswith("|"):
            flush()
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                rows.append(lines[i])
                i += 1
            add_table(doc, rows)
            continue
        elif re.match(r"^[*-] ", s) or re.match(r"^\d+\. ", s):
            flush()
            numbered = bool(re.match(r"^\d+\. ", s))
            text = re.sub(r"^([*-]|\d+\.) ", "", s)
            indent = len(ln) - len(ln.lstrip())
            while i + 1 < len(lines) and lines[i + 1].startswith("   ") and lines[i + 1].strip() \
                    and not re.match(r"^\s*([*-]|\d+\.) ", lines[i + 1]):
                i += 1
                text += " " + lines[i].strip()
            style = "List Number" if numbered else ("List Bullet 2" if indent >= 2 else "List Bullet")
            add_inline(doc.add_paragraph(style=style), text)
        elif s.startswith(">"):
            flush()
            p = doc.add_paragraph()
            add_inline(p, s.lstrip("> ").strip())
            p.paragraph_format.left_indent = Cm(1)
            for r in p.runs:
                r.italic = True
        else:
            para.append(s)
        i += 1
    flush()


def main():
    text = MD.read_text(encoding="utf-8").splitlines()
    start = next(i for i, ln in enumerate(text) if ln.startswith("## Abstract"))
    lines = text[start:]
    # Appendix A is private; Appendix B is filled from contributions.md
    a = next((i for i, ln in enumerate(lines) if ln.startswith("## Appendix A")), len(lines))
    b = next((i for i, ln in enumerate(lines) if ln.startswith("## Appendix B")), len(lines))
    lines = lines[:a] + [
        "## Appendix A: Listing references (private)", "",
        "The İlan No and URL of every listing are submitted to the supervisor in a separate private "
        "file (Appendix_A_listing_references.docx). As the brief requires, they are not published on "
        "GitHub or Zenodo.", ""] + lines[b:b + 1]
    split = SPLIT.read_text(encoding="utf-8").splitlines()
    split = [ln for ln in split if not ln.startswith("# ")]
    split = [("### " + ln[3:]) if ln.startswith("## ") else ln for ln in split]
    lines += split

    doc = Document()
    st = doc.styles["Normal"]
    st.font.name = "Calibri"
    st.font.size = Pt(11)
    for sec in doc.sections:
        sec.left_margin = sec.right_margin = Cm(2.3)
    cover(doc)
    body(doc, lines, [0])
    doc.save(OUT)
    print("saved", OUT)


if __name__ == "__main__":
    main()
