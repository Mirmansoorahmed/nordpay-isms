"""SoA import and treatment-plan generation.

The Statement of Applicability (``data/soa.json``) is imported from the
companion repo. This module only reads it: it never upgrades a control's status
(R-SOA.3). A control is counted as **automated** when it carries rules or
evidence ids, and as **passing** only when ``status == 'pass'``.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from . import loader


@dataclass
class SoAStats:
    total: int
    applicable: int
    not_applicable: int
    automated: int
    with_evidence: int
    passing: int
    by_status: dict[str, int]

    def as_dict(self) -> dict[str, Any]:
        return {
            "total": self.total,
            "applicable": self.applicable,
            "not_applicable": self.not_applicable,
            "automated": self.automated,
            "with_evidence": self.with_evidence,
            "passing": self.passing,
            "by_status": dict(self.by_status),
        }


def load_soa(root: Path) -> list[dict]:
    """Load the imported SoA records."""
    return loader.load_json(root / "data/soa.json")


def index_by_id(soa: list[dict]) -> dict[str, dict]:
    return {rec["id"]: rec for rec in soa}


def is_automated(record: dict) -> bool:
    """A control is automated when it has rules or imported evidence ids."""
    return bool(record.get("rules")) or bool(record.get("evidence_ids"))


def is_passing(record: dict) -> bool:
    """Passing only when the imported status says so — never upgraded locally."""
    return record.get("status") == "pass"


def compute_stats(soa: list[dict]) -> SoAStats:
    """Report automated-vs-manual and status counts, all derived from the file."""
    by_status: dict[str, int] = {}
    applicable = not_applicable = automated = with_evidence = passing = 0
    for rec in soa:
        status = rec.get("status", "unknown")
        by_status[status] = by_status.get(status, 0) + 1
        if rec.get("applicability") == "not-applicable":
            not_applicable += 1
        else:
            applicable += 1
        if is_automated(rec):
            automated += 1
        if rec.get("evidence_ids"):
            with_evidence += 1
        if is_passing(rec):
            passing += 1
    return SoAStats(
        total=len(soa),
        applicable=applicable,
        not_applicable=not_applicable,
        automated=automated,
        with_evidence=with_evidence,
        passing=passing,
        by_status=by_status,
    )


def treatment_plan(register: dict, soa: list[dict]) -> list[dict]:
    """R-SOA.2: for each treated risk, list its Annex A controls and their
    current imported status. Status is taken verbatim from the SoA."""
    by_id = index_by_id(soa)
    plan: list[dict] = []
    for risk in register.get("risks", []):
        controls = []
        for ctrl_id in risk.get("annex_a", []):
            rec = by_id.get(ctrl_id)
            controls.append(
                {
                    "id": ctrl_id,
                    "title": rec.get("title") if rec else None,
                    "status": rec.get("status") if rec else "not-in-soa",
                    "automated": is_automated(rec) if rec else False,
                }
            )
        res = risk["residual"]
        plan.append(
            {
                "id": risk["id"],
                "title": risk["title"],
                "owner": risk["owner"],
                "treatment": risk["treatment"]["option"],
                "treatment_summary": risk["treatment"]["summary"],
                "residual_score": res["likelihood"] * res["impact"],
                "dora": risk.get("dora", []),
                "controls": controls,
            }
        )
    return plan


def treatment_plan_markdown(plan: list[dict]) -> str:
    """Render the treatment plan as Markdown for review."""
    lines = [
        "# Risk treatment plan (generated)",
        "",
        (
            "For each risk, the chosen Annex A controls and their **imported** "
            "status from `data/soa.json`. Status is never upgraded here."
        ),
        "",
    ]
    for item in plan:
        lines.append(f"## {item['id']} — {item['title']}")
        lines.append("")
        lines.append(f"- Owner: {item['owner']}")
        lines.append(f"- Treatment: {item['treatment']} — {item['treatment_summary']}")
        lines.append(f"- Residual score: {item['residual_score']}")
        if item["dora"]:
            lines.append(f"- DORA: {', '.join(item['dora'])}")
        lines.append("")
        lines.append("| Annex A | Title | Imported status | Automated |")
        lines.append("|---------|-------|-----------------|-----------|")
        for c in item["controls"]:
            lines.append(
                f"| {c['id']} | {c['title'] or '-'} | {c['status']} | "
                f"{'yes' if c['automated'] else 'no'} |"
            )
        lines.append("")
    return "\n".join(lines)
