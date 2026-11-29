"""PDF ISMS handbook export (R-CLI.6, NFR-4, NFR-5).

Writes ``out/isms-handbook.pdf`` summarising scope, risk posture, SoA status
and the six KPIs. Prints ``not measured`` where a KPI has no input. Uses
``fpdf2`` when importable; otherwise a tiny stdlib writer emits a valid
single-font multi-page PDF so the build runs offline. No certification or
"compliant" wording is produced (NFR-4).
"""

from __future__ import annotations

from datetime import date
from pathlib import Path

from . import heatmap as heatmap_mod
from . import kpis as kpis_mod
from . import loader
from . import soa as soa_mod

try:  # pragma: no cover
    from fpdf import FPDF  # noqa: F401

    _HAVE_FPDF = True
except ImportError:  # pragma: no cover
    _HAVE_FPDF = False


def _gather_lines(root: Path) -> list[tuple[str, str]]:
    """Return (style, text) lines. style in {h1, h2, body}."""
    context = loader.load_yaml(root / "context/context.yaml")
    register = loader.load_yaml(root / "risk/register.yaml")
    soa = soa_mod.load_soa(root)
    stats = soa_mod.compute_stats(soa)
    grid = heatmap_mod.build_grid(register)
    kpi_list = kpis_mod.compute_all(root)

    lines: list[tuple[str, str]] = []
    lines.append(("h1", "NordPay GmbH ISMS handbook"))
    lines.append(("body", f"Generated from repository files on {date.today().isoformat()}."))
    lines.append(("body", "NordPay GmbH is a fictional organisation. This document"))
    lines.append(("body", "is a portfolio artefact. It makes no certification or"))
    lines.append(("body", "compliance claim. Values are derived from repo data; a"))
    lines.append(("body", "missing input is shown as 'not measured'."))

    lines.append(("h2", "1. Scope"))
    scope = context.get("scope_statement", "")
    for chunk in _wrap(scope, 90):
        lines.append(("body", chunk))

    lines.append(("h2", "2. Risk posture (residual)"))
    scores = [
        r["residual"]["likelihood"] * r["residual"]["impact"]
        for r in register["risks"]
    ]
    lines.append(("body", f"Risks in register: {len(scores)}"))
    lines.append(("body", f"Highest residual score: {max(scores)}"))
    lines.append(("body", f"Mean residual score: {round(sum(scores)/len(scores), 1)}"))
    lines.append(("body", "Residual heat map (impact rows, likelihood cols):"))
    lines.append(("body", "        L1   L2   L3   L4   L5"))
    for impact in range(5, 0, -1):
        cells = "  ".join(
            f"{grid[impact-1][l-1]:3d}" for l in range(1, 6)
        )
        lines.append(("body", f"   I{impact}  {cells}"))

    lines.append(("h2", "3. SoA status (imported, never upgraded)"))
    lines.append(("body", f"Total controls: {stats.total}"))
    lines.append(("body", f"Applicable: {stats.applicable}  Not applicable: {stats.not_applicable}"))
    lines.append(("body", f"Automated (rules/evidence): {stats.automated}"))
    lines.append(("body", f"With evidence: {stats.with_evidence}"))
    lines.append(("body", f"Passing (status == pass): {stats.passing}"))
    status_line = ", ".join(f"{k}={v}" for k, v in sorted(stats.by_status.items()))
    lines.append(("body", f"By status: {status_line}"))

    lines.append(("h2", "4. KPIs"))
    for k in kpi_list:
        lines.append(("body", f"{k.label}: {k.display()}"))

    return lines


def _wrap(text: str, width: int) -> list[str]:
    words = text.split()
    out: list[str] = []
    cur = ""
    for w in words:
        if len(cur) + len(w) + 1 > width:
            out.append(cur)
            cur = w
        else:
            cur = f"{cur} {w}".strip()
    if cur:
        out.append(cur)
    return out or [""]


def export(root: Path, out_path: Path) -> Path:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    lines = _gather_lines(root)
    if _HAVE_FPDF:
        _write_fpdf(lines, out_path)
    else:
        _write_minimal_pdf(lines, out_path)
    return out_path


def _write_fpdf(lines: list[tuple[str, str]], out_path: Path) -> None:
    from fpdf import FPDF

    pdf = FPDF(format="A4", unit="mm")
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()
    # fpdf2 2.8+ defaults new_x to RIGHT, so a subsequent multi_cell(w=0)
    # has no remaining width and raises FPDFException. Always return to the
    # left margin after each block.
    try:
        from fpdf.enums import XPos, YPos

        mc_kw = {"new_x": XPos.LMARGIN, "new_y": YPos.NEXT}
    except ImportError:  # pragma: no cover
        mc_kw = {}

    for style, text in lines:
        safe = text.encode("latin-1", "replace").decode("latin-1")
        if style == "h1":
            pdf.set_font("Helvetica", "B", 18)
            pdf.ln(2)
            pdf.multi_cell(0, 9, safe, **mc_kw)
        elif style == "h2":
            pdf.set_font("Helvetica", "B", 13)
            pdf.ln(3)
            pdf.multi_cell(0, 7, safe, **mc_kw)
        else:
            pdf.set_font("Helvetica", "", 10)
            pdf.multi_cell(0, 5, safe, **mc_kw)
        pdf.set_x(pdf.l_margin)
    pdf.output(str(out_path))


# --- Minimal stdlib PDF writer --------------------------------------------

def _pdf_escape(text: str) -> str:
    return text.replace("\\", r"\\").replace("(", r"\(").replace(")", r"\)")


def _write_minimal_pdf(lines: list[tuple[str, str]], out_path: Path) -> None:
    """Emit a valid multi-page PDF with a single built-in font (Helvetica).

    Page geometry in PDF points: A4 = 595x842. Lines flow top-to-bottom; a new
    page starts when the cursor reaches the bottom margin.
    """
    page_width, page_height = 595, 842
    top, bottom, left = 800, 40, 50

    pages: list[list[str]] = []
    current: list[str] = []
    y = top
    for style, text in lines:
        size = {"h1": 18, "h2": 13}.get(style, 10)
        leading = {"h1": 24, "h2": 18}.get(style, 14)
        safe = text.encode("latin-1", "replace").decode("latin-1")
        if y - leading < bottom:
            pages.append(current)
            current = []
            y = top
        current.append(
            f"BT /F1 {size} Tf {left} {y} Td ({_pdf_escape(safe)}) Tj ET"
        )
        y -= leading
    if current:
        pages.append(current)
    if not pages:
        pages = [[]]

    objects: list[str] = []
    # 1: catalog, 2: pages, then per page: content + page object, last: font.
    n_pages = len(pages)
    font_obj_num = 3 + 2 * n_pages
    kids = []
    page_obj_nums = []
    for i in range(n_pages):
        content_num = 3 + 2 * i
        page_num = content_num + 1
        page_obj_nums.append(page_num)
        kids.append(f"{page_num} 0 R")

    objects.append("<< /Type /Catalog /Pages 2 0 R >>")  # obj 1
    objects.append(
        f"<< /Type /Pages /Kids [{' '.join(kids)}] /Count {n_pages} >>"
    )  # obj 2

    # Interleave content + page objects in the numbering order used above.
    page_objects: dict[int, str] = {}
    for i, page_lines in enumerate(pages):
        content_num = 3 + 2 * i
        page_num = content_num + 1
        stream = "\n".join(page_lines)
        page_objects[content_num] = (
            f"<< /Length {len(stream.encode('latin-1'))} >>\nstream\n{stream}\nendstream"
        )
        page_objects[page_num] = (
            f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {page_width} {page_height}] "
            f"/Resources << /Font << /F1 {font_obj_num} 0 R >> >> "
            f"/Contents {content_num} 0 R >>"
        )
    for num in sorted(page_objects):
        objects.append(page_objects[num])
    objects.append("<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>")  # font

    # Serialise with a cross-reference table.
    out = bytearray()
    out += b"%PDF-1.4\n"
    offsets = [0]
    for i, body in enumerate(objects, start=1):
        offsets.append(len(out))
        out += f"{i} 0 obj\n{body}\nendobj\n".encode("latin-1")
    xref_pos = len(out)
    n_obj = len(objects)
    out += f"xref\n0 {n_obj + 1}\n".encode("latin-1")
    out += b"0000000000 65535 f \n"
    for off in offsets[1:]:
        out += f"{off:010d} 00000 n \n".encode("latin-1")
    out += (
        f"trailer\n<< /Size {n_obj + 1} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF"
    ).encode("latin-1")
    out_path.write_bytes(bytes(out))
