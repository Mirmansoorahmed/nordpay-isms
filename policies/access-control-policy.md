# Access Control Policy

| Field | Value |
|-------|-------|
| Owner role | ISB (Information Security Officer) |
| Version | 1.3 |
| Review cadence | Every 12 months |
| Annex A controls | A.5.15, A.5.18, A.8.2, A.8.5 |

> NordPay GmbH is a fictional organisation. This policy is a portfolio artefact.

## Purpose

Defines how access to NordPay systems and data is granted, reviewed and removed,
with tighter rules for privileged access to the payment platform.

## Rules

- Access follows least privilege and need to know, tied to a named role, not a
  person's convenience.
- Strong authentication (phishing-resistant MFA) is required for all access to
  production and the Azure control plane.
- No standing subscription Owner; privileged roles are time-bound and reviewed.
- Joiner / mover / leaver changes are triggered from the HR process; leavers
  lose access promptly.
- Privileged access is reviewed on a defined schedule, and privileged actions
  are logged.
- Segregation of duties prevents one person from both acting and hiding the act.

## Evidence

Some of these controls are partly automated in the technical evidence pipeline
(for example privileged-access restrictions and strong authentication). Their
status is imported, not asserted here.

## Review

Reviewed at least every 12 months.

---

## DE Zusammenfassung

Die Zugriffskontrollrichtlinie legt fest, wie Zugriffe auf Systeme und Daten von
NordPay (fiktiv) vergeben, überprüft und entzogen werden, mit strengeren Regeln
für privilegierte Zugriffe. Kernpunkte: minimale Rechte, phishing-resistente MFA
für Produktion und Azure-Steuerungsebene, keine dauerhaften Subscription-Owner,
HR-gesteuerte Zu- und Abgänge, geplante Überprüfung privilegierter Zugriffe,
Protokollierung und Funktionstrennung. Eigentümer ist der ISB; jährliche Prüfung.
