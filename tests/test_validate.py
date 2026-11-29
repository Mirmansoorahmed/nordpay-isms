"""R-TEST.1: schema validator — a valid and an invalid fixture per schema,
plus the key cross-checks. Runs against whichever backend is installed
(jsonschema or the stdlib fallback)."""

from pathlib import Path

from isms import loader
from isms import validate as v

ROOT = Path(__file__).resolve().parent.parent


def _schema(name: str) -> dict:
    return loader.load_json(ROOT / "schemas" / name)


def _errors(instance, schema_name: str) -> list[str]:
    # Access the module-level schema-validate helper regardless of backend.
    return v._schema_validate(instance, _schema(schema_name))


# --- context schema --------------------------------------------------------

def test_context_valid_fixture():
    data = loader.load_yaml(ROOT / "context/context.yaml")
    assert _errors(data, "context.schema.json") == []


def test_context_invalid_fixture():
    bad = {"scope_statement": "short"}  # too short + missing required arrays
    errs = _errors(bad, "context.schema.json")
    assert errs, "expected schema errors for malformed context"


# --- method schema ---------------------------------------------------------

def test_method_valid_fixture():
    data = loader.load_yaml(ROOT / "risk/method.yaml")
    assert _errors(data, "method.schema.json") == []


def test_method_invalid_fixture():
    bad = {
        "likelihood": [],  # must have exactly 5
        "impact": [],
        "acceptance": [{"name": "x", "min_score": 1, "max_score": 2}],  # missing accept_role
    }
    errs = _errors(bad, "method.schema.json")
    assert errs


# --- register schema -------------------------------------------------------

def test_register_valid_fixture():
    data = loader.load_yaml(ROOT / "risk/register.yaml")
    assert _errors(data, "register.schema.json") == []


def test_register_invalid_fixture():
    bad = {
        "risks": [
            {
                "id": "BAD",  # wrong pattern
                "title": "x",
                "description": "x",
                "asset": "x",
                "threat": "x",
                "owner": "x",
                "inherent": {"likelihood": 9, "impact": 1},  # out of range
                "treatment": {"option": "modify", "summary": "x"},
                "residual": {"likelihood": 1, "impact": 1},
                "annex_a": ["A.1.1"],
            }
        ]
    }
    errs = _errors(bad, "register.schema.json")
    assert errs


# --- cross-checks ----------------------------------------------------------

def test_full_validation_has_no_errors():
    result = v.validate_all(ROOT)
    assert result.ok, f"unexpected errors: {result.errors}"


def test_interested_party_without_need_is_error():
    ctx = {"interested_parties": [{"party": "P", "needs": [], "owner": "O"}]}
    res = v.check_interested_parties(ctx)
    assert any("no stated need" in e for e in res.errors)


def test_interested_party_without_owner_is_error():
    ctx = {"interested_parties": [{"party": "P", "needs": ["n"], "owner": ""}]}
    res = v.check_interested_parties(ctx)
    assert any("no owner" in e for e in res.errors)


def test_acceptance_band_gap_is_error():
    method = {
        "acceptance": [
            {"name": "low", "min_score": 1, "max_score": 4, "accept_role": "ISB"},
            # gap at 5..9
            {"name": "high", "min_score": 10, "max_score": 25, "accept_role": "CEO"},
        ]
    }
    res = v.check_acceptance_bands(method)
    assert any("uncovered" in e for e in res.errors)


def test_acceptance_band_overlap_is_error():
    method = {
        "acceptance": [
            {"name": "low", "min_score": 1, "max_score": 10, "accept_role": "ISB"},
            {"name": "high", "min_score": 5, "max_score": 25, "accept_role": "CEO"},
        ]
    }
    res = v.check_acceptance_bands(method)
    assert any("overlap" in e for e in res.errors)


def test_acceptance_bands_cover_full_range():
    method = loader.load_yaml(ROOT / "risk/method.yaml")
    res = v.check_acceptance_bands(method)
    assert res.ok


def test_unknown_annex_a_control_is_error():
    register = {
        "risks": [
            {
                "id": "R-99",
                "residual": {"likelihood": 1, "impact": 1},
                "annex_a": ["A.99.99"],
            }
        ]
    }
    res = v.check_annex_a_resolves(register, soa_ids={"A.5.1"})
    assert any("A.99.99" in e and "not present" in e for e in res.errors)


def test_residual_above_band_without_decision_is_warning():
    method = loader.load_yaml(ROOT / "risk/method.yaml")
    register = {
        "risks": [
            {
                "id": "R-77",
                "residual": {"likelihood": 3, "impact": 3},  # score 9 -> medium
                "annex_a": ["A.5.1"],
                "acceptance": {"accepted": False},
            }
        ]
    }
    res = v.check_residual_acceptance(register, method)
    assert res.ok  # a flag, not an error
    assert any("without a recorded acceptance decision" in w for w in res.warnings)


def test_residual_in_low_band_needs_no_decision():
    method = loader.load_yaml(ROOT / "risk/method.yaml")
    register = {
        "risks": [
            {
                "id": "R-78",
                "residual": {"likelihood": 2, "impact": 2},  # score 4 -> low
                "annex_a": ["A.5.1"],
            }
        ]
    }
    res = v.check_residual_acceptance(register, method)
    assert res.warnings == []
