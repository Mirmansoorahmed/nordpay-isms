"""Validation of the ISMS source data.

Two layers:

1. **Schema validation** — each YAML file is checked against its JSON Schema.
   Uses the ``jsonschema`` dependency when importable, otherwise a vendored
   stdlib validator.
2. **Cross-checks** — relationships schemas cannot express:
   - every interested party has >= 1 need and an owner (R-4.3);
   - acceptance bands cover scores 1..25 with no gaps or overlaps (R-6.1/6.2);
   - every risk's Annex A control IDs resolve against the imported SoA (R-RR.5);
   - a residual score above the accepted baseline band has a recorded
     acceptance decision, and the decider matches the band's accept role
     (R-RR.6).

Results are split into **errors** (fail the build, R-CLI.3) and **warnings**
(flagged but non-fatal). R-RR.5 (unresolved Annex A) is an error; R-RR.6
(missing acceptance decision) is a flag/warning, matching the requirement's
"flag" wording.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from . import loader

try:  # pragma: no cover
    from jsonschema import Draft7Validator

    def _schema_validate(instance: Any, schema: dict) -> list[str]:
        v = Draft7Validator(schema)
        out = []
        for err in sorted(v.iter_errors(instance), key=lambda e: list(e.path)):
            loc = ".".join(str(p) for p in err.path) or "<root>"
            out.append(f"{loc}: {err.message}")
        return out

    _HAVE_JSONSCHEMA = True
except ImportError:  # pragma: no cover
    from ._schemamini import SchemaValidationError
    from ._schemamini import validate as _mini_validate

    def _schema_validate(instance: Any, schema: dict) -> list[str]:
        try:
            _mini_validate(instance, schema)
        except SchemaValidationError as exc:
            return [str(exc)]
        return []

    _HAVE_JSONSCHEMA = False


# Each source file paired with its schema.
SCHEMA_MAP = {
    "context/context.yaml": "schemas/context.schema.json",
    "risk/method.yaml": "schemas/method.schema.json",
    "risk/register.yaml": "schemas/register.schema.json",
}


@dataclass
class ValidationResult:
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.errors

    def extend(self, other: ValidationResult) -> None:
        self.errors.extend(other.errors)
        self.warnings.extend(other.warnings)


def using_jsonschema() -> bool:
    return _HAVE_JSONSCHEMA


def validate_schemas(root: Path) -> ValidationResult:
    """Validate every mapped YAML file against its JSON Schema."""
    result = ValidationResult()
    for src, schema_path in SCHEMA_MAP.items():
        src_file = root / src
        schema_file = root / schema_path
        if not src_file.exists():
            result.errors.append(f"{src}: source file missing")
            continue
        if not schema_file.exists():
            result.errors.append(f"{schema_path}: schema file missing")
            continue
        data = loader.load_yaml(src_file)
        schema = loader.load_json(schema_file)
        for msg in _schema_validate(data, schema):
            result.errors.append(f"{src}: {msg}")
    return result


def check_interested_parties(context: dict) -> ValidationResult:
    """R-4.3: every interested party has >= 1 need and an owner."""
    result = ValidationResult()
    for i, party in enumerate(context.get("interested_parties", [])):
        name = party.get("party", f"#{i}")
        needs = party.get("needs") or []
        if not needs:
            result.errors.append(
                f"context: interested party '{name}' has no stated need"
            )
        if not party.get("owner"):
            result.errors.append(
                f"context: interested party '{name}' has no owner"
            )
    return result


def check_acceptance_bands(method: dict) -> ValidationResult:
    """R-6.1/6.2: acceptance bands cover 1..25 with no gaps or overlaps."""
    result = ValidationResult()
    bands = sorted(method.get("acceptance", []), key=lambda b: b["min_score"])
    covered: dict[int, int] = {}
    for band in bands:
        lo, hi = band["min_score"], band["max_score"]
        if lo > hi:
            result.errors.append(
                f"method: band '{band['name']}' has min_score > max_score"
            )
            continue
        for score in range(lo, hi + 1):
            covered[score] = covered.get(score, 0) + 1
    gaps = [s for s in range(1, 26) if covered.get(s, 0) == 0]
    overlaps = [s for s in range(1, 26) if covered.get(s, 0) > 1]
    if gaps:
        result.errors.append(
            f"method: acceptance bands leave scores uncovered: {gaps}"
        )
    if overlaps:
        result.errors.append(
            f"method: acceptance bands overlap on scores: {overlaps}"
        )
    return result


def band_for_score(method: dict, score: int) -> dict | None:
    for band in method.get("acceptance", []):
        if band["min_score"] <= score <= band["max_score"]:
            return band
    return None


def check_annex_a_resolves(register: dict, soa_ids: set[str]) -> ValidationResult:
    """R-RR.5: every risk's Annex A IDs must exist in the SoA."""
    result = ValidationResult()
    for risk in register.get("risks", []):
        for ctrl in risk.get("annex_a", []):
            if ctrl not in soa_ids:
                result.errors.append(
                    f"register: risk {risk['id']} references Annex A control "
                    f"'{ctrl}' which is not present in the SoA"
                )
    return result


def check_residual_acceptance(register: dict, method: dict) -> ValidationResult:
    """R-RR.6: residual above the accepted baseline band ('low') needs a
    recorded acceptance decision; flag (warning) if missing. Also warn when the
    decider's role does not match the band's accept_role."""
    result = ValidationResult()
    baseline = "low"
    for risk in register.get("risks", []):
        res = risk["residual"]
        score = res["likelihood"] * res["impact"]
        band = band_for_score(method, score)
        if band is None:
            result.errors.append(
                f"register: risk {risk['id']} residual score {score} "
                f"falls outside all acceptance bands"
            )
            continue
        if band["name"] == baseline:
            continue
        acceptance = risk.get("acceptance") or {}
        if not acceptance.get("accepted"):
            result.warnings.append(
                f"register: risk {risk['id']} has residual score {score} in band "
                f"'{band['name']}' (above '{baseline}') without a recorded "
                f"acceptance decision"
            )
            continue
        decided_by = acceptance.get("decided_by")
        if decided_by and decided_by != band["accept_role"]:
            result.warnings.append(
                f"register: risk {risk['id']} accepted by '{decided_by}' but band "
                f"'{band['name']}' must be accepted by '{band['accept_role']}'"
            )
    return result


def validate_all(root: Path) -> ValidationResult:
    """Run schema validation and all cross-checks. Returns a combined result."""
    result = validate_schemas(root)
    if result.errors:
        # Structure is broken; cross-checks would be noisy. Stop here.
        return result

    context = loader.load_yaml(root / "context/context.yaml")
    method = loader.load_yaml(root / "risk/method.yaml")
    register = loader.load_yaml(root / "risk/register.yaml")

    result.extend(check_interested_parties(context))
    result.extend(check_acceptance_bands(method))

    soa_path = root / "data/soa.json"
    if soa_path.exists():
        soa = loader.load_json(soa_path)
        soa_ids = {rec["id"] for rec in soa}
        result.extend(check_annex_a_resolves(register, soa_ids))
    else:
        result.warnings.append(
            "data/soa.json missing: skipping Annex-A-resolves cross-check"
        )

    result.extend(check_residual_acceptance(register, method))
    return result
