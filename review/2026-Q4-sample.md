# Management Review — 2026-Q4 (worked sample)

> NordPay GmbH is a fictional organisation. Every number below is taken from the
> artefacts produced by `isms build` on the repo data at the time of writing;
> none is invented. Re-running the build regenerates them.

| Field | Value |
|-------|-------|
| Period | 2026-Q4 |
| Chair | CEO |
| Attendees (roles) | CEO, CTO, ISB, Compliance Officer, Head of Engineering |
| Date | 2026-11-01 |

## 9.3.2 Inputs

### 1. Status of previous actions

First formal review of the cycle; no prior management-review actions. Audit
CAPAs are tracked separately (see item 5).

### 2. Changes in external / internal issues

From `context/context.yaml`: DORA obligations and BaFin supervision remain the
dominant external drivers; the small security team and key-person dependency are
the main internal issues. No material change this quarter.

### 3. Interested parties

No change to the parties or their needs recorded in `context/context.yaml`.

### 4. ISMS performance — KPIs (from the build)

| KPI | Value |
|-----|-------|
| SoA automation coverage | 15/91 (16.5%) |
| Controls with evidence | 15/91 (16.5%) |
| Open risks above acceptance | 14 |
| Open audit findings | 3 |
| CAPA on-time rate | 2/3 (66.7%) |
| Policy review currency | 4/5 (80.0%) |

These come from `out/isms.xlsx` (KPIs sheet) and the handbook. SoA figures are
imported from the companion repo and are **partial**, not passing — no control is
`pass` at the imported commit, so no "passing" claim is made.

### 5. Nonconformities and corrective actions

From `audit/findings.yaml`: six findings (2 major, 2 minor, 2 observation).
Three are still open or in-progress (F-2026-01, F-2026-02, F-2026-06); three are
closed, one of which (F-2026-04) closed late — hence the 2/3 CAPA on-time rate.

### 6. Audit results

From `audit/report-sample.md`: the 2026-Q4 audit of access control and backup
raised two major findings (privileged-access reviews and backup restore tests).
The ISMS is operating but these need corrective action.

### 7. Risk assessment and treatment status

From `risk/register.yaml`: 20 risks. Residual posture is concentrated in the
medium band; the highest residual scores are R-05 (12) and R-01 (10), both
formally accepted by the authorised role. 14 medium-band risks remain open
against the "low" baseline and are being treated — this drives the "open risks
above acceptance" KPI.

### 8. Opportunities for improvement

- Push more controls from manual to automated by extending the technical
  evidence pipeline (currently 15/91).
- Close the two major audit findings before quarter end.
- Refresh the Supplier Security Policy, which is overdue for review (it is the
  one policy pulling currency below 100%).

## 9.3.3 Outputs (decisions)

- **Continual improvement:** prioritise automating backup restore-test evidence
  and privileged-access review evidence next quarter.
- **Changes to the ISMS:** none to scope; confirm the risk method unchanged.
- **Resources:** approve contractor time to clear the two major CAPAs.
- **Risk acceptance:** residual acceptances for R-01, R-05 and R-18 confirmed by
  the authorised roles; no new acceptances.

## Sign-off

Reviewed and agreed by the chair (CEO) on 2026-11-01.
