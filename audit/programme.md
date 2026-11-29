# Internal Audit Programme (ISO/IEC 27001:2022 cl. 9.2)

> NordPay GmbH is a fictional organisation. This programme is a portfolio
> artefact and describes intended practice, not a completed certification audit.

## Purpose

A rolling internal audit programme so that, over a 12-month cycle, every clause
of the ISMS (4-10) and every Annex A theme is examined at least once. Audits are
risk-weighted: areas with higher residual risk or more automated evidence are
looked at earlier and more often.

## Roles

- **Audit sponsor:** ISB (plans the programme, reports results to management).
- **Auditor:** an internal reviewer independent of the area being audited
  (A.5.35 — an independent look at the ISMS).
- **Auditee:** the role that owns the area under review.

## Rolling schedule (2026-2027)

| Quarter | Audit area | ISO 27001 clauses | Annex A theme(s) |
|---------|------------|-------------------|------------------|
| 2026-Q4 | Access control and privileged access | 6.1, 8.1 | Organisational, Technological (A.5.15-A.5.18, A.8.2-A.8.5) |
| 2026-Q4 | Backup and continuity | 8.1, 10.1 | Technological (A.8.13-A.8.14, A.5.29-A.5.30) |
| 2027-Q1 | Supplier and third-party risk | 4, 6.1, 8.1 | Organisational (A.5.19-A.5.23) |
| 2027-Q1 | Incident management and evidence | 9.1, 10 | Organisational (A.5.24-A.5.28) |
| 2027-Q2 | Logging, monitoring and vulnerability management | 8.1, 9.1 | Technological (A.8.8, A.8.15-A.8.16) |
| 2027-Q2 | People security and awareness | 7, 8.1 | People (A.6.1-A.6.8) |
| 2027-Q3 | Context, scope and risk method | 4, 6.1 | Organisational (A.5.1-A.5.9) |
| 2027-Q3 | Change, development and release | 8.1 | Technological (A.8.25-A.8.34) |
| 2027-Q4 | Physical and environmental (inherited vs owned) | 7.1 | Physical (A.7.1-A.7.14) |
| 2027-Q4 | Management review effectiveness | 9.3, 10 | Organisational (A.5.35-A.5.36) |

## Method

Each audit checks: is the control defined, is it operating, and is there
evidence? Where evidence is imported from the technical pipeline, the auditor
reads the imported status rather than re-running scans. Findings are classified
major / minor / observation and each gets a CAPA (see the sample report and
`findings.yaml`).

## Reporting

Audit results and open findings feed the management review (cl. 9.3) and the KPI
set (open findings, CAPA on-time rate).
