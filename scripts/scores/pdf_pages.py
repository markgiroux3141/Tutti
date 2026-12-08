"""Render a score PDF's pages to PNG for reading and transcription.

Step 1 of digitizing a printed score (docs/orchestration/SCORE_DIGITIZING.md): find the
pages, then render them sharp enough to read every accidental.

    # a contact sheet of every page (to find where a movement starts)
    python scripts/scores/pdf_pages.py SCORE.pdf --sheet OUT/sheet.png
    # pages 12-20 (1-based, inclusive) at 200 dpi, one PNG each
    python scripts/scores/pdf_pages.py SCORE.pdf --pages 12-20 --dpi 200 --out OUT/
    # a region of a page, zoomed (fractions of the page: x0 y0 x1 y1)
    python scripts/scores/pdf_pages.py SCORE.pdf --pages 14 --crop 0 0.4 1 0.7 --dpi 400 --out OUT/

Needs pymupdf (the project's `digitize` extra).
"""

from __future__ import annotations

import argparse
from pathlib import Path

import fitz  # pymupdf


def parse_pages(spec: str, n: int) -> list[int]:
    """'3', '3-7', '1,4,9-11' (1-based, inclusive) -> 0-based page indices."""
    out: list[int] = []
    for part in spec.split(","):
        a, _, b = part.partition("-")
        lo = int(a)
        hi = int(b) if b else lo
        out.extend(range(lo - 1, min(hi, n)))
    return out


def render(page: fitz.Page, dpi: int, crop: tuple[float, float, float, float] | None):
    clip = None
    if crop is not None:
        r = page.rect
        x0, y0, x1, y1 = crop
        clip = fitz.Rect(
            r.x0 + x0 * r.width, r.y0 + y0 * r.height, r.x0 + x1 * r.width, r.y0 + y1 * r.height
        )
    return page.get_pixmap(dpi=dpi, clip=clip, colorspace=fitz.csGRAY)


def contact_sheet(doc: fitz.Document, path: Path, cols: int = 8, width_px: int = 220) -> None:
    """Every page as a numbered thumbnail on one image."""
    n = doc.page_count
    r0 = doc[0].rect
    h_px = int(width_px * r0.height / r0.width)
    rows = (n + cols - 1) // cols
    label = 18
    out = fitz.open()
    pg = out.new_page(width=cols * width_px, height=rows * (h_px + label))
    for i in range(n):
        x = (i % cols) * width_px
        y = (i // cols) * (h_px + label)
        page = doc[i]
        zoom = width_px / page.rect.width
        pix = page.get_pixmap(matrix=fitz.Matrix(zoom, zoom), colorspace=fitz.csGRAY)
        pg.insert_image(fitz.Rect(x, y + label, x + width_px, y + label + h_px), pixmap=pix)
        pg.insert_text((x + 4, y + 14), f"p{i + 1}", fontsize=12)
    out[0].get_pixmap(dpi=72).save(path)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("pdf", type=Path)
    ap.add_argument("--sheet", type=Path, help="write a contact sheet of all pages")
    ap.add_argument("--sheet-cols", type=int, default=8)
    ap.add_argument("--pages", help="1-based pages, e.g. 3-7 or 1,4,9-11")
    ap.add_argument("--dpi", type=int, default=150)
    ap.add_argument("--crop", type=float, nargs=4, metavar=("X0", "Y0", "X1", "Y1"))
    ap.add_argument("--out", type=Path, help="folder for the page PNGs")
    a = ap.parse_args()

    doc = fitz.open(a.pdf)
    print(
        f"{a.pdf.name}: {doc.page_count} pages, {doc[0].rect.width:.0f}x{doc[0].rect.height:.0f} pt"
    )
    if a.sheet:
        a.sheet.parent.mkdir(parents=True, exist_ok=True)
        contact_sheet(doc, a.sheet, cols=a.sheet_cols)
        print(f"sheet -> {a.sheet}")
    if a.pages:
        if not a.out:
            ap.error("--pages needs --out")
        a.out.mkdir(parents=True, exist_ok=True)
        tag = "" if a.crop is None else "_crop" + "-".join(f"{c:g}" for c in a.crop)
        for i in parse_pages(a.pages, doc.page_count):
            p = a.out / f"p{i + 1:03d}{tag}.png"
            render(doc[i], a.dpi, tuple(a.crop) if a.crop else None).save(p)
            print(f"p{i + 1} -> {p}")


if __name__ == "__main__":
    main()
