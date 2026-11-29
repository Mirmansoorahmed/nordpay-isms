# nordpay-isms

ISO/IEC 27001:2022 ISMS-as-code for a **fictional** Berlin payment fintech
(NordPay GmbH), mapped to DORA.

---

## What this is

**The problem.** A hiring manager for an ISB / ISMS / GRC role needs to see that
you can actually *run* an ISO 27001 ISMS — context, risk, policies, audit,
management review, KPIs — not just talk about it. Slide decks don't prove that.

**What it does.** This repo holds a working ISMS as source you can read (YAML +
Markdown) and a small Python CLI, `isms`, that validates the data and generates
an Excel workbook and a PDF handbook. It is the organisational companion to a
technical evidence pipeline: it imports that repo's control status and reports
the ISMS running *around* those controls.

**Run it in three steps (offline, free):**

```bash
pip install -e ".[dev]"   # pyyaml, jsonschema, openpyxl, fpdf2, pytest
isms validate             # schema + cross-checks, no files written
isms build                # writes out/isms.xlsx, out/isms-handbook.pdf, out/risk-treatment-plan.md
```

**Real output** (every number is computed from repo files by `isms build`):

| KPI | Value | Source |
|-----|-------|--------|
| SoA automation coverage | 15/91 (16.5%) | `data/soa.json` |
| Controls with evidence | 15/91 (16.5%) | `data/soa.json` |
| Open risks above acceptance | 14 | `risk/register.yaml` + `risk/method.yaml` |
| Open audit findings | 3 | `audit/findings.yaml` |
| CAPA on-time rate | 2/3 (66.7%) | `audit/findings.yaml` |
| Policy review currency | 4/5 (80.0%) | `policies/index.yaml` |

> Re-run `isms build` and these regenerate. If an input is missing, the output
> says **"not measured"** rather than inventing a number.

---

## 15-minute tour

Read in this order:

1. **`context/context.yaml`** (2 min) — ISO 27001 clause 4: scope statement,
   internal/external issues, interested parties with needs + owner, and
   interfaces (including the companion repo and Azure).
2. **`risk/method.yaml`** (2 min) — clause 6.1.2: a 5x5 likelihood x impact
   matrix and acceptance bands covering scores 1..25, each with the role allowed
   to accept that band.
3. **`risk/register.yaml`** (3 min) — 20 realistic payment-fintech risks, each
   with inherent/residual likelihood+impact, treatment, Annex A control IDs and
   DORA articles where relevant. Scores are computed by the CLI, never stored, so
   they can't drift.
4. **`policies/`** (2 min) — five short policies (information security,
   acceptable use, access control, supplier security, incident management), each
   EN with a German summary, owner role, version, review cadence and Annex A IDs.
5. **`audit/`** (2 min) — clause 9.2: a rolling audit programme and a sample
   report with classified findings and CAPAs (`findings.yaml` drives the KPIs).
6. **`review/2026-Q4-sample.md`** (2 min) — clause 9.3: a worked management
   review using only values that come from repo data.
7. **Run `isms build`** (2 min) — open `out/isms.xlsx` (Risk register, SoA, KPIs
   sheets + a heat-map block) and `out/isms-handbook.pdf`.

### How it fits together

```
context / risk / policies / audit / review  (source you review by hand)
                 +
data/soa.json    (imported from the companion repo, read-only)
                 |
            isms validate   -> schemas + cross-checks
                 |
            isms build       -> KPIs + 5x5 heat map
                 |
            out/isms.xlsx, out/isms-handbook.pdf, out/risk-treatment-plan.md
```

Validation is two layers: JSON Schema for structure, plus cross-checks schemas
can't express — every risk's Annex A IDs must resolve against the SoA (hard
error), acceptance bands must cover 1..25 with no gaps, every interested party
must have a need and an owner, and a residual risk above the baseline band
without a recorded acceptance decision is flagged.

---

## Companion repository

The control status in `data/soa.json` is imported from the technical evidence
pipeline, which scans NordPay's (fictional) Azure infrastructure-as-code:

**https://github.com/Mirmansoorahmed/infrastructure-as-code-audit-evidence-pipeline**

That repo answers "do the controls work in the cloud?". This repo answers "is
there an ISMS running around them?". The imported file, its source commit and
record shape are documented in [`data/README.md`](data/README.md).

---

## Honesty notes

- **NordPay GmbH is fictional.** So are Northwind Advisory and every role named.
  There is no real company data, no real person, and no contact details.
- **No certification claim.** Nothing here says "certified", "compliant" or
  "audit-ready". This is a portfolio artefact showing how an ISMS is operated.
- **Nothing is "passing" without evidence.** Control status is imported and never
  upgraded locally. At the imported commit **no control is `pass`** — 15 of 91
  applicable controls are automated and `partial`, the rest are manual. So the
  SoA KPIs are coverage figures, not pass rates.
- **"Not measured", not guessed.** Any metric with a missing input prints
  "not measured".
- **No standard text is copied.** Clause and Annex A control IDs and short titles
  are referenced in my own words; no text from ISO, BSI, DORA or NIS2 is reproduced.

---

## Development

```bash
pip install -e ".[dev]"
pytest -q          # 34 tests: validator, KPI maths, heat map, end-to-end build
isms validate
isms build
```

Source is Python 3.11+, pure-Python dependencies, no network at build time.
Generated artefacts live only under `out/`, which is gitignored and never
committed. CI (`.github/workflows/ci.yml`) runs validate + pytest + build on
every pull request and uploads `out/` as an artefact.

### Layout

```
context/     cl.4 scope, interested parties, interfaces (YAML)
risk/        method.yaml (5x5 + acceptance) and register.yaml (~20 risks)
policies/    5 policies (EN + DE summary) and index.yaml
audit/       cl.9.2 programme + sample report + findings.yaml
review/      cl.9.3 template + worked quarter
data/        soa.json imported from the companion repo
schemas/     JSON Schema per YAML type
src/isms/    the CLI (loader, validate, soa, kpis, heatmap, export_*, cli)
tests/       pytest suite
docs/spec/   requirements / design / tasks
```
