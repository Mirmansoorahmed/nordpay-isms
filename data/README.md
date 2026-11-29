# data/

## soa.json

`soa.json` is the Statement of Applicability exported by the companion technical
evidence repository. It is **imported, not authored here**: this repo treats it as
read-only input and never upgrades a control's status locally (see R-SOA.3).

| Field | Value |
|-------|-------|
| Source repository | [`Mirmansoorahmed/infrastructure-as-code-audit-evidence-pipeline`](https://github.com/Mirmansoorahmed/infrastructure-as-code-audit-evidence-pipeline) |
| Source path | `results/soa.json` |
| Branch | `main` |
| Commit SHA | `1d5982639ebb8b1a11f9ae256dec78301c252711` |
| Records | 93 (one per ISO/IEC 27001:2022 Annex A control) |

### What the companion repo provides

The companion repo scans NordPay's (fictional) Azure infrastructure-as-code and
collects evidence, then writes each Annex A control's status into `soa.json`. At the
imported commit:

- **15 controls are automated** (they carry `rules` and `evidence_ids`); all 15 are
  `partial` — some checks pass, some are still manual.
- **91 controls are applicable**, 2 are `not-applicable`.
- Status values seen: `manual`, `partial`, `not-applicable`. No control is `pass`
  at this commit, so this repo marks nothing as passing.

### Record shape

Each record has: `id`, `title`, `status`, `applicability`, `owner`, `theme`,
`evidence_ids`, `rules`, `passing_rules`, `failing_rules`, `residual`,
`justification`, `due`, `last_observed_at`.

### Refreshing

To re-import a newer export, replace this file with the latest `results/soa.json`
from the source repo and update the commit SHA above.
