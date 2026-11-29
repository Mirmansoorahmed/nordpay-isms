"""``isms`` command-line interface (R-CLI.1, R-CLI.3, R-CLI.7).

Subcommands:
- ``isms validate`` — schema-validate every YAML and run cross-checks. Exits
  non-zero on any error. Writes no artefacts. (A ``--validate-only`` flag on
  ``build`` does the same thing.)
- ``isms build`` — validate first; on any validation error, stop with a
  non-zero exit and write nothing (R-CLI.3). On success: import SoA, compute
  KPIs and the heat map, write ``out/isms.xlsx``, ``out/isms-handbook.pdf`` and
  the generated treatment plan.

Order inside build: load -> validate -> compute -> export.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import export_excel, export_pdf, loader
from . import heatmap as heatmap_mod
from . import kpis as kpis_mod
from . import soa as soa_mod
from . import validate as validate_mod


def _repo_root(arg: str | None) -> Path:
    return Path(arg).resolve() if arg else Path.cwd()


def _print_result(result: validate_mod.ValidationResult) -> None:
    for w in result.warnings:
        print(f"  warning: {w}")
    for e in result.errors:
        print(f"  ERROR:   {e}")
    backend_yaml = "PyYAML" if loader.using_pyyaml() else "stdlib-yaml"
    backend_schema = "jsonschema" if validate_mod.using_jsonschema() else "stdlib-schema"
    print(
        f"validation: {len(result.errors)} error(s), "
        f"{len(result.warnings)} warning(s) "
        f"[yaml={backend_yaml}, schema={backend_schema}]"
    )


def cmd_validate(root: Path) -> int:
    print(f"Validating ISMS source in {root}")
    result = validate_mod.validate_all(root)
    _print_result(result)
    if result.ok:
        print("OK: all schemas valid, cross-checks passed.")
        return 0
    print("FAILED: validation errors above.")
    return 1


def cmd_build(root: Path, out_dir: Path, validate_only: bool) -> int:
    print(f"Validating ISMS source in {root}")
    result = validate_mod.validate_all(root)
    _print_result(result)
    if not result.ok:
        print("FAILED: validation errors; build wrote no artefacts.")
        return 1

    if validate_only:
        print("OK: validate-only requested; no artefacts written.")
        return 0

    # compute
    soa = soa_mod.load_soa(root)
    stats = soa_mod.compute_stats(soa)
    register = loader.load_yaml(root / "risk/register.yaml")
    grid = heatmap_mod.build_grid(register)
    kpi_list = kpis_mod.compute_all(root)
    plan = soa_mod.treatment_plan(register, soa)

    print(
        f"SoA import: {stats.automated} automated / {stats.applicable} applicable; "
        f"{stats.passing} passing; by status {dict(sorted(stats.by_status.items()))}"
    )
    print(f"Heat map: {heatmap_mod.total_risks(grid)} risks placed on 5x5 grid.")
    print("KPIs:")
    for k in kpi_list:
        print(f"  - {k.label}: {k.display()}")

    # export
    out_dir.mkdir(parents=True, exist_ok=True)
    xlsx = export_excel.export(root, out_dir / "isms.xlsx")
    pdf = export_pdf.export(root, out_dir / "isms-handbook.pdf")
    plan_md = out_dir / "risk-treatment-plan.md"
    plan_md.write_text(soa_mod.treatment_plan_markdown(plan), encoding="utf-8")

    backend_xlsx = "openpyxl" if export_excel._HAVE_OPENPYXL else "stdlib-xlsx"
    backend_pdf = "fpdf2" if export_pdf._HAVE_FPDF else "stdlib-pdf"
    print("Wrote:")
    print(f"  - {xlsx}  [{backend_xlsx}]")
    print(f"  - {pdf}  [{backend_pdf}]")
    print(f"  - {plan_md}")
    print("OK: build complete.")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="isms",
        description="ISO/IEC 27001:2022 ISMS-as-code CLI for NordPay GmbH (fictional).",
    )
    parser.add_argument(
        "--root", default=None,
        help="repository root (defaults to the current directory)",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("validate", help="validate YAML against schemas and run cross-checks")

    p_build = sub.add_parser("build", help="validate then generate out/ artefacts")
    p_build.add_argument("--out", default=None, help="output directory (default <root>/out)")
    p_build.add_argument(
        "--validate-only", action="store_true",
        help="run validation only; write no artefacts",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    root = _repo_root(args.root)

    if args.command == "validate":
        return cmd_validate(root)
    if args.command == "build":
        out_dir = Path(args.out).resolve() if args.out else root / "out"
        return cmd_build(root, out_dir, args.validate_only)
    parser.error("unknown command")
    return 2


if __name__ == "__main__":
    sys.exit(main())
