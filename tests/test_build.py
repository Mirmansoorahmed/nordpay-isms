"""End-to-end build test: validate -> import -> compute -> export (R-CLI.5/6),
plus the build-guard behaviour (R-CLI.3) on a deliberately broken register."""

import zipfile
from pathlib import Path

from isms import cli

ROOT = Path(__file__).resolve().parent.parent


def test_validate_command_passes():
    assert cli.cmd_validate(ROOT) == 0


def test_build_writes_three_artefacts(tmp_path):
    out_dir = tmp_path / "out"
    rc = cli.cmd_build(ROOT, out_dir, validate_only=False)
    assert rc == 0
    xlsx = out_dir / "isms.xlsx"
    pdf = out_dir / "isms-handbook.pdf"
    plan = out_dir / "risk-treatment-plan.md"
    assert xlsx.exists() and pdf.exists() and plan.exists()

    # XLSX is a valid zip with three worksheets.
    with zipfile.ZipFile(xlsx) as zf:
        assert zf.testzip() is None
        sheets = [n for n in zf.namelist() if n.startswith("xl/worksheets/")]
        assert len(sheets) == 3

    # PDF has the right header/trailer.
    data = pdf.read_bytes()
    assert data[:4] == b"%PDF"
    assert b"%%EOF" in data[-16:]

    # Treatment plan lists imported statuses; no control is upgraded to 'pass'
    # here because the imported SoA has none passing.
    text = plan.read_text(encoding="utf-8")
    assert "Risk treatment plan" in text
    assert "| pass |" not in text


def test_validate_only_writes_nothing(tmp_path):
    out_dir = tmp_path / "out"
    rc = cli.cmd_build(ROOT, out_dir, validate_only=True)
    assert rc == 0
    assert not out_dir.exists() or not any(out_dir.iterdir())


def test_build_guard_stops_on_invalid(tmp_path, monkeypatch):
    """A broken source must make build exit non-zero and write no artefacts."""
    from isms import validate as v

    def fake_validate_all(root):
        res = v.ValidationResult()
        res.errors.append("register: deliberately broken for the guard test")
        return res

    monkeypatch.setattr(cli.validate_mod, "validate_all", fake_validate_all)
    out_dir = tmp_path / "out"
    rc = cli.cmd_build(ROOT, out_dir, validate_only=False)
    assert rc == 1
    assert not out_dir.exists() or not any(out_dir.iterdir())
