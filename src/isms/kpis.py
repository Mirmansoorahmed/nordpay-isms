"""Six ISMS KPIs, all computed from repo data (R-KPI.1, R-KPI.2, NFR-5).

Every KPI is derived from a file in this repo. When an input is missing a KPI
reports ``"not measured"`` rather than an invented number. KPI functions are
pure so tests can assert exact values on fixed inputs.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any

from . import loader
from . import soa as soa_mod

NOT_MEASURED = "not measured"


@dataclass
class KPI:
    key: str
    label: str
    value: Any  # a dict with computed numbers, or the string NOT_MEASURED
    measured: bool

    def as_dict(self) -> dict[str, Any]:
        return {
            "key": self.key,
            "label": self.label,
            "value": self.value,
            "measured": self.measured,
        }

    def display(self) -> str:
        if not self.measured:
            return NOT_MEASURED
        v = self.value
        if isinstance(v, dict) and "numerator" in v and "denominator" in v:
            pct = v.get("percent")
            pct_str = f" ({pct}%)" if pct is not None else ""
            return f"{v['numerator']}/{v['denominator']}{pct_str}"
        if isinstance(v, dict) and "count" in v:
            return str(v["count"])
        return str(v)


def _ratio(numerator: int, denominator: int) -> dict[str, Any]:
    percent = round(100 * numerator / denominator, 1) if denominator else None
    return {"numerator": numerator, "denominator": denominator, "percent": percent}


def _parse_date(value: str | None) -> date | None:
    if not value:
        return None
    try:
        return date.fromisoformat(value)
    except (ValueError, TypeError):
        return None


def _add_months(d: date, months: int) -> date:
    month_index = d.month - 1 + months
    year = d.year + month_index // 12
    month = month_index % 12 + 1
    # Clamp day to end of month where needed (28 is always safe for cadence use).
    day = min(d.day, 28)
    return date(year, month, day)


def kpi_soa_automation(soa: list[dict] | None) -> KPI:
    """Automated controls / applicable controls."""
    label = "SoA automation coverage"
    if not soa:
        return KPI("soa_automation", label, NOT_MEASURED, False)
    stats = soa_mod.compute_stats(soa)
    return KPI(
        "soa_automation",
        label,
        _ratio(stats.automated, stats.applicable),
        True,
    )


def kpi_controls_with_evidence(soa: list[dict] | None) -> KPI:
    """Controls with >= 1 evidence id / applicable controls."""
    label = "Controls with evidence"
    if not soa:
        return KPI("controls_with_evidence", label, NOT_MEASURED, False)
    stats = soa_mod.compute_stats(soa)
    return KPI(
        "controls_with_evidence",
        label,
        _ratio(stats.with_evidence, stats.applicable),
        True,
    )


def kpi_risks_above_acceptance(register: dict | None, method: dict | None) -> KPI:
    """Open risks whose residual sits above the 'low' baseline band without a
    recorded acceptance decision."""
    label = "Open risks above acceptance"
    if not register or not method:
        return KPI("risks_above_acceptance", label, NOT_MEASURED, False)

    def band_for(score: int) -> dict | None:
        for b in method.get("acceptance", []):
            if b["min_score"] <= score <= b["max_score"]:
                return b
        return None

    open_count = 0
    for risk in register.get("risks", []):
        res = risk["residual"]
        score = res["likelihood"] * res["impact"]
        band = band_for(score)
        if band is None or band["name"] == "low":
            continue
        if not (risk.get("acceptance") or {}).get("accepted"):
            open_count += 1
    return KPI("risks_above_acceptance", label, {"count": open_count}, True)


def kpi_open_audit_findings(findings: dict | None) -> KPI:
    """Count of findings with status != closed."""
    label = "Open audit findings"
    if not findings or not findings.get("findings"):
        return KPI("open_audit_findings", label, NOT_MEASURED, False)
    count = sum(
        1 for f in findings["findings"] if f.get("status") != "closed"
    )
    return KPI("open_audit_findings", label, {"count": count}, True)


def kpi_capa_on_time(findings: dict | None) -> KPI:
    """CAPAs closed on or before due / closed CAPAs."""
    label = "CAPA on-time rate"
    if not findings or not findings.get("findings"):
        return KPI("capa_on_time", label, NOT_MEASURED, False)
    closed = [
        f for f in findings["findings"] if f.get("status") == "closed"
    ]
    if not closed:
        return KPI("capa_on_time", label, NOT_MEASURED, False)
    on_time = sum(1 for f in closed if (f.get("capa") or {}).get("on_time") is True)
    return KPI("capa_on_time", label, _ratio(on_time, len(closed)), True)


def kpi_policy_currency(policy_index: dict | None) -> KPI:
    """Policies within their review cadence / total policies."""
    label = "Policy review currency"
    if not policy_index or not policy_index.get("policies"):
        return KPI("policy_currency", label, NOT_MEASURED, False)
    as_of = _parse_date(policy_index.get("as_of")) or date.today()
    policies = policy_index["policies"]
    current = 0
    for pol in policies:
        last = _parse_date(pol.get("last_reviewed"))
        cadence = pol.get("review_cadence_months")
        if last is None or not cadence:
            continue
        due = _add_months(last, cadence)
        if as_of <= due:
            current += 1
    return KPI("policy_currency", label, _ratio(current, len(policies)), True)


def compute_all(root: Path) -> list[KPI]:
    """Compute all six KPIs from repo files, tolerating missing inputs."""
    soa_data = None
    if (root / "data/soa.json").exists():
        soa_data = loader.load_json(root / "data/soa.json")

    register = None
    if (root / "risk/register.yaml").exists():
        register = loader.load_yaml(root / "risk/register.yaml")

    method = None
    if (root / "risk/method.yaml").exists():
        method = loader.load_yaml(root / "risk/method.yaml")

    findings = None
    if (root / "audit/findings.yaml").exists():
        findings = loader.load_yaml(root / "audit/findings.yaml")

    policy_index = None
    if (root / "policies/index.yaml").exists():
        policy_index = loader.load_yaml(root / "policies/index.yaml")

    return [
        kpi_soa_automation(soa_data),
        kpi_controls_with_evidence(soa_data),
        kpi_risks_above_acceptance(register, method),
        kpi_open_audit_findings(findings),
        kpi_capa_on_time(findings),
        kpi_policy_currency(policy_index),
    ]
