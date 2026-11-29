"""R-TEST.2: KPI maths on fixed inputs, with exact expected values, including
the 'not measured' path (R-KPI.2)."""

from pathlib import Path

from isms import kpis

ROOT = Path(__file__).resolve().parent.parent


# --- fixed-input unit tests ------------------------------------------------

def test_soa_automation_exact():
    soa = [
        {"id": "A.1", "applicability": "applicable", "rules": ["r"], "evidence_ids": ["e"]},
        {"id": "A.2", "applicability": "applicable", "rules": [], "evidence_ids": []},
        {"id": "A.3", "applicability": "not-applicable", "rules": [], "evidence_ids": []},
    ]
    kpi = kpis.kpi_soa_automation(soa)
    assert kpi.measured
    assert kpi.value["numerator"] == 1
    assert kpi.value["denominator"] == 2  # applicable only
    assert kpi.value["percent"] == 50.0


def test_controls_with_evidence_exact():
    soa = [
        {"id": "A.1", "applicability": "applicable", "rules": [], "evidence_ids": ["e"]},
        {"id": "A.2", "applicability": "applicable", "rules": ["r"], "evidence_ids": []},
    ]
    kpi = kpis.kpi_controls_with_evidence(soa)
    assert kpi.value == {"numerator": 1, "denominator": 2, "percent": 50.0}


def test_soa_automation_not_measured_when_absent():
    kpi = kpis.kpi_soa_automation(None)
    assert not kpi.measured
    assert kpi.display() == kpis.NOT_MEASURED


def test_risks_above_acceptance_exact():
    method = {
        "acceptance": [
            {"name": "low", "min_score": 1, "max_score": 4, "accept_role": "ISB"},
            {"name": "medium", "min_score": 5, "max_score": 9, "accept_role": "HoE"},
            {"name": "high", "min_score": 10, "max_score": 15, "accept_role": "CTO"},
            {"name": "critical", "min_score": 16, "max_score": 25, "accept_role": "CEO"},
        ]
    }
    register = {
        "risks": [
            {"id": "a", "residual": {"likelihood": 2, "impact": 2}},  # 4 low -> not counted
            {"id": "b", "residual": {"likelihood": 3, "impact": 3}},  # 9 medium, no decision -> counted
            {"id": "c", "residual": {"likelihood": 3, "impact": 3},
             "acceptance": {"accepted": True}},  # 9 medium, accepted -> not counted
        ]
    }
    kpi = kpis.kpi_risks_above_acceptance(register, method)
    assert kpi.value == {"count": 1}


def test_open_audit_findings_exact():
    findings = {
        "findings": [
            {"id": "1", "status": "open"},
            {"id": "2", "status": "in-progress"},
            {"id": "3", "status": "closed"},
        ]
    }
    kpi = kpis.kpi_open_audit_findings(findings)
    assert kpi.value == {"count": 2}


def test_capa_on_time_exact():
    findings = {
        "findings": [
            {"id": "1", "status": "closed", "capa": {"on_time": True}},
            {"id": "2", "status": "closed", "capa": {"on_time": False}},
            {"id": "3", "status": "open", "capa": {"on_time": None}},
        ]
    }
    kpi = kpis.kpi_capa_on_time(findings)
    assert kpi.value == {"numerator": 1, "denominator": 2, "percent": 50.0}


def test_capa_on_time_not_measured_when_no_closed():
    findings = {"findings": [{"id": "1", "status": "open", "capa": {}}]}
    kpi = kpis.kpi_capa_on_time(findings)
    assert not kpi.measured
    assert kpi.display() == kpis.NOT_MEASURED


def test_policy_currency_exact():
    index = {
        "as_of": "2026-11-01",
        "policies": [
            {"id": "p1", "last_reviewed": "2026-05-01", "review_cadence_months": 12},  # due 2027-05 -> current
            {"id": "p2", "last_reviewed": "2025-08-01", "review_cadence_months": 12},  # due 2026-08 -> overdue
        ],
    }
    kpi = kpis.kpi_policy_currency(index)
    assert kpi.value == {"numerator": 1, "denominator": 2, "percent": 50.0}


def test_policy_currency_not_measured_when_empty():
    assert not kpis.kpi_policy_currency(None).measured
    assert not kpis.kpi_policy_currency({"policies": []}).measured


# --- integration against the real repo data --------------------------------

def test_compute_all_matches_repo_values():
    result = {k.key: k for k in kpis.compute_all(ROOT)}
    assert result["soa_automation"].value == {"numerator": 15, "denominator": 91, "percent": 16.5}
    assert result["controls_with_evidence"].value == {"numerator": 15, "denominator": 91, "percent": 16.5}
    assert result["risks_above_acceptance"].value == {"count": 14}
    assert result["open_audit_findings"].value == {"count": 3}
    assert result["capa_on_time"].value == {"numerator": 2, "denominator": 3, "percent": 66.7}
    assert result["policy_currency"].value == {"numerator": 4, "denominator": 5, "percent": 80.0}


def test_all_six_kpis_present():
    assert len(kpis.compute_all(ROOT)) == 6
