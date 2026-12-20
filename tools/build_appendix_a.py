"""Private Appendix A: listing_id -> İlan No -> URL, for the supervisor only.

    python tools/build_appendix_a.py

Reads data/raw/private/appendix_listing_references.csv (written by scripts/02_build_dataset.py)
and writes report/private/Appendix_A_listing_references.docx. Both folders are git-ignored:
never publish this file on GitHub or Zenodo.
"""
import sys
from pathlib import Path

import pandas as pd
from docx import Document
from docx.shared import Cm, Pt

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import config as C  # noqa: E402

SRC = C.RAW / "private" / "appendix_listing_references.csv"
OUT = ROOT / "report" / "private" / "Appendix_A_listing_references.docx"


def main():
    df = pd.read_csv(SRC, dtype=str)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    doc = Document()
    for sec in doc.sections:
        sec.left_margin = sec.right_margin = Cm(1.5)
    doc.add_heading("Appendix A (PRIVATE): Listing references", level=1)
    doc.add_paragraph(f"{C.PROJECT_TITLE}. {C.members_line()}. "
                      "Supervisor: Dr. Öğr. Üyesi Sohaib K. M. Abujayyab.")
    doc.add_paragraph(f"{len(df)} listings used in the model. listing_id matches the public files "
                      "(value_points, regression_dataset.csv). This appendix is submitted to the "
                      "supervisor only and is not published on GitHub or Zenodo.")
    t = doc.add_table(rows=len(df) + 1, cols=3)
    t.style = "Light Grid Accent 1"
    for j, h in enumerate(["listing_id", "İlan No", "URL"]):
        t.cell(0, j).text = h
    for i, r in enumerate(df.itertuples(index=False), 1):
        for j, v in enumerate([r.listing_id, r.ilan_no, r.url]):
            t.cell(i, j).text = v
    for row in t.rows:
        for c in row.cells:
            for p in c.paragraphs:
                for run in p.runs:
                    run.font.size = Pt(7.5)
    doc.save(OUT)
    print("saved", OUT, len(df), "rows")


if __name__ == "__main__":
    main()
