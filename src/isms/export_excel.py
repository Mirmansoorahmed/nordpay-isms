"""Excel workbook export (R-CLI.5).

Writes ``out/isms.xlsx`` with sheets: Risk register, SoA, KPIs (plus a heat-map
block on the Risk register sheet). Uses ``openpyxl`` when importable; otherwise
a tiny stdlib writer produces a valid minimal ``.xlsx`` (strings only) so the
build still runs offline. Both paths produce the same sheets and values.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from . import heatmap as heatmap_mod
from . import kpis as kpis_mod
from . import loader
from . import soa as soa_mod

try:  # pragma: no cover
    import openpyxl  # noqa: F401

    _HAVE_OPENPYXL = True
except ImportError:  # pragma: no cover
    _HAVE_OPENPYXL = False


def _risk_rows(root: Path) -> tuple[list[str], list[list[Any]]]:
    register = loader.load_yaml(root / "risk/register.yaml")
    header = [
        "id", "title", "owner", "asset", "threat", "treatment",
        "inherent L", "inherent I", "inherent score",
        "residual L", "residual I", "residual score",
        "annex_a", "dora", "accepted", "decided_by",
    ]
    rows: list[list[Any]] = []
    for r in register["risks"]:
        inh, res = r["inherent"], r["residual"]
        acc = r.get("acceptance") or {}
        rows.append([
            r["id"], r["title"], r["owner"], r["asset"], r["threat"],
            r["treatment"]["option"],
            inh["likelihood"], inh["impact"], inh["likelihood"] * inh["impact"],
            res["likelihood"], res["impact"], res["likelihood"] * res["impact"],
            ", ".join(r.get("annex_a", [])), ", ".join(r.get("dora", [])),
            "yes" if acc.get("accepted") else "no", acc.get("decided_by") or "",
        ])
    return header, rows


def _soa_rows(root: Path) -> tuple[list[str], list[list[Any]]]:
    soa = soa_mod.load_soa(root)
    header = ["id", "title", "status", "applicability", "owner", "theme",
              "automated", "evidence count"]
    rows = []
    for rec in soa:
        rows.append([
            rec["id"], rec.get("title", ""), rec.get("status", ""),
            rec.get("applicability", ""), rec.get("owner", ""),
            rec.get("theme", ""),
            "yes" if soa_mod.is_automated(rec) else "no",
            len(rec.get("evidence_ids", [])),
        ])
    return header, rows


def _kpi_rows(root: Path) -> tuple[list[str], list[list[Any]]]:
    header = ["key", "KPI", "value"]
    rows = [[k.key, k.label, k.display()] for k in kpis_mod.compute_all(root)]
    return header, rows


def _heatmap_block(root: Path) -> list[list[Any]]:
    register = loader.load_yaml(root / "risk/register.yaml")
    grid = heatmap_mod.build_grid(register)
    block: list[list[Any]] = [["Residual heat map (count of risks per cell)"]]
    block.append(["impact \\ likelihood", "L1", "L2", "L3", "L4", "L5"])
    for impact in range(5, 0, -1):
        row: list[Any] = [f"I{impact}"]
        for likelihood in range(1, 6):
            row.append(grid[impact - 1][likelihood - 1])
        block.append(row)
    return block


def export(root: Path, out_path: Path) -> Path:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    risk_header, risk_rows = _risk_rows(root)
    heat = _heatmap_block(root)
    soa_header, soa_rows = _soa_rows(root)
    kpi_header, kpi_rows = _kpi_rows(root)

    risk_sheet = [risk_header] + risk_rows + [[]] + heat
    soa_sheet = [soa_header] + soa_rows
    kpi_sheet = [kpi_header] + kpi_rows

    sheets = {
        "Risk register": risk_sheet,
        "SoA": soa_sheet,
        "KPIs": kpi_sheet,
    }

    if _HAVE_OPENPYXL:
        _write_openpyxl(sheets, out_path)
    else:
        _write_minimal_xlsx(sheets, out_path)
    return out_path


def _write_openpyxl(sheets: dict[str, list[list[Any]]], out_path: Path) -> None:
    import openpyxl

    wb = openpyxl.Workbook()
    wb.remove(wb.active)
    for name, rows in sheets.items():
        ws = wb.create_sheet(title=name[:31])
        for row in rows:
            ws.append(row if row else [None])
    wb.save(out_path)


# --- Minimal stdlib XLSX writer (strings only) -----------------------------

def _col_ref(idx: int) -> str:
    """0-based column index to a spreadsheet column letter."""
    ref = ""
    idx += 1
    while idx:
        idx, rem = divmod(idx - 1, 26)
        ref = chr(65 + rem) + ref
    return ref


def _xml_escape(value: str) -> str:
    return (
        value.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def _sheet_xml(rows: list[list[Any]]) -> str:
    parts = [
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
        '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">',
        "<sheetData>",
    ]
    for r_idx, row in enumerate(rows, start=1):
        parts.append(f'<row r="{r_idx}">')
        for c_idx, cell in enumerate(row or []):
            ref = f"{_col_ref(c_idx)}{r_idx}"
            text = "" if cell is None else str(cell)
            parts.append(
                f'<c r="{ref}" t="inlineStr"><is><t xml:space="preserve">'
                f"{_xml_escape(text)}</t></is></c>"
            )
        parts.append("</row>")
    parts.append("</sheetData></worksheet>")
    return "".join(parts)


def _write_minimal_xlsx(sheets: dict[str, list[list[Any]]], out_path: Path) -> None:
    import zipfile

    names = list(sheets.keys())
    content_types = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
        + "".join(
            f'<Override PartName="/xl/worksheets/sheet{i}.xml" '
            'ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
            for i in range(1, len(names) + 1)
        )
        + "</Types>"
    )
    root_rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>'
        "</Relationships>"
    )
    workbook = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets>'
        + "".join(
            f'<sheet name="{_xml_escape(name[:31])}" sheetId="{i}" r:id="rId{i}"/>'
            for i, name in enumerate(names, start=1)
        )
        + "</sheets></workbook>"
    )
    workbook_rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        + "".join(
            f'<Relationship Id="rId{i}" '
            'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" '
            f'Target="worksheets/sheet{i}.xml"/>'
            for i in range(1, len(names) + 1)
        )
        + "</Relationships>"
    )

    with zipfile.ZipFile(out_path, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", content_types)
        zf.writestr("_rels/.rels", root_rels)
        zf.writestr("xl/workbook.xml", workbook)
        zf.writestr("xl/_rels/workbook.xml.rels", workbook_rels)
        for i, name in enumerate(names, start=1):
            zf.writestr(f"xl/worksheets/sheet{i}.xml", _sheet_xml(sheets[name]))
