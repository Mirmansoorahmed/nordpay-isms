# Internal Audit Report — Sample (2026-Q4)

> NordPay GmbH is a fictional organisation. This is a sample report illustrating
> format and reasoning. It is not evidence of a real audit or certification.

| Field | Value |
|-------|-------|
| Audit areas | Access control / privileged access; Backup and continuity |
| Clauses | 6.1, 8.1, 10.1 |
| Auditor role | Internal reviewer (independent of area) |
| Date | 2026-10-18 |
| Overall conclusion | ISMS operating; two major findings require corrective action |

## Scope and approach

Reviewed access-control and backup controls against the policies, the risk
register and the imported SoA. Where controls are automated in the technical
pipeline, the auditor read the imported status from `data/soa.json` rather than
re-running scans.

## Findings

Classifications: **major** (control missing or not operating, real exposure),
**minor** (control operating with a gap), **observation** (improvement, no
material exposure). The machine-readable version lives in `findings.yaml` and
feeds the KPIs.

### F-2026-01 — Privileged-access reviews not performed on schedule (major)

- Clause / control: A.8.2 (restricting privileged access).
- Observation: privileged Azure roles are restricted, but the periodic review of
  who holds them had not been run for the last cycle.
- CAPA: introduce a quarterly privileged-access review with sign-off.
  Owner: ISB. Due: 2026-12-31. Status: in-progress.

### F-2026-02 — Backup restore tests not evidenced (major)

- Clause / control: A.8.13 (backups of information).
- Observation: backups are configured for the payment database, but there was no
  recorded successful restore test.
- CAPA: run and record a full restore test; schedule recurring tests.
  Owner: Cloud platform. Due: 2027-01-31. Status: open.

### F-2026-03 — Leavers retained group membership (minor)

- Clause / control: A.5.18 (granting, changing and removing access).
- Observation: two leavers kept a group membership past their end date.
- CAPA: automate deprovisioning from HR offboarding.
  Owner: ISB. Due: 2026-10-31. Status: closed (2026-10-20, on time).

### F-2026-04 — Supplier security clauses missing from one contract (minor)

- Clause / control: A.5.20 (security clauses in supplier contracts).
- Observation: one processor contract lacked the standard security addendum.
- CAPA: add the addendum; review remaining contracts.
  Owner: Compliance Officer. Due: 2026-09-30. Status: closed (2026-10-12, late).

### F-2026-05 — Log retention shorter than evidence policy (observation)

- Clause / control: A.8.15 (producing security logs).
- Observation: log retention window was shorter than the incident-evidence
  procedure assumes.
- CAPA: extend retention to match. Owner: ISB. Due: 2026-11-15. Status: closed
  (2026-11-10, on time).

### F-2026-06 — Awareness training completion below target (observation)

- Clause / control: A.6.3 (security awareness and training).
- Observation: new-joiner training completion was below target.
- CAPA: add training to onboarding with manager sign-off.
  Owner: Head of People. Due: 2027-01-15. Status: open.

## CAPA summary

Open or in-progress: F-2026-01, F-2026-02, F-2026-06. Closed: F-2026-03,
F-2026-04, F-2026-05. The CAPA on-time rate and open-findings count are computed
by the CLI from `findings.yaml`, not stated by hand here.
