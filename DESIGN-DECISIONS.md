# Design decisions — nordpay-isms

These are the choices I made while building an ISO/IEC 27001:2022 ISMS as source for a fictional Berlin payment firm, NordPay GmbH. I wrote this so a reviewer can see what I owned, what I rejected, and what I had to fix.

This is a portfolio artefact, not a certification and not a conformity assessment. NordPay and Northwind Advisory are fictional.

## Why a second repository, instead of one big "GRC platform"

The companion evidence pipeline already answers a technical question: which Annex A controls have automated checks, and what do those checks say today? An ISMS is a different question. It is context, risk, policy, audit, management review and the treatment decisions that sit *around* those controls.

I kept the two apart on purpose. This repository imports control status; it does not re-run scanners, and it does not pretend that a passing check is a finished ISMS. The organisational work stays in YAML and Markdown I can review by hand. The technical evidence stays in the companion pipeline. If either side is wrong, the fault is local and visible.

## Import the real Statement of Applicability — and never upgrade it

I imported the real Statement of Applicability from the companion pipeline: 93 Annex A controls, 91 applicable, 15 with automated evidence, all 15 still `partial`, and none `pass`. I documented the source commit in the data notes and treated the file as read-only input.

The rule I refused to break: this repository never upgrades a control's status. A control is automated if it carries rules or evidence, and it is passing only when the imported status already says `pass`. At the imported snapshot that number is zero, so the coverage figures in the handbook are coverage figures, not pass rates.

The tempting shortcut was a tidy mock file with a handful of `pass` rows, so the first dashboard would look greener. I did not do that. A portfolio ISMS that invents passing controls teaches the wrong habit.

## Compute scores, do not store them

Inherent and residual scores are likelihood × impact, calculated at validation and export time. I do not store the product next to the factors. Stored scores drift the moment someone edits a likelihood and forgets the total. The register holds the judgements; the tool does the arithmetic.

The same discipline applies to the six KPIs. If an input is missing, the output says "not measured". It does not invent a zero, and it does not drop the row.

## Validate first, write nothing on failure

`build` always validates first. If a schema or a hard cross-check fails, it exits non-zero and writes no artefacts. Cross-checks cover the things a schema cannot express: every risk's Annex A identifiers must resolve against the imported Statement of Applicability; acceptance bands must cover scores 1 through 25 with no gaps or overlaps; every interested party needs a need and an owner.

Unresolved Annex A references are errors. Residual risk above the baseline band without a recorded acceptance decision is a warning, not a silent pass. I wanted a reviewer to be able to break a file on purpose and see the build stop.

## Leave the 14 unaccepted medium risks visible

Fourteen residual risks sit in the medium band and are explicitly `accepted: false`. Every validation run flags them. I considered recording formal acceptances just to get a clean log and a prettier KPI. That would have been green-washing.

The KPI "open risks above acceptance: 14" is the point. The ISMS should show the work that is still open. Three risks (privileged cloud identity, a critical ICT provider, and denial-of-service against public payment endpoints) *are* formally accepted, by the role the method requires for that band. The other fourteen stay open until a named role decides.

## Offline first, but use the real libraries when they are present

The declared dependencies are PyYAML, jsonschema, openpyxl and fpdf2. I also kept small standard-library fallbacks so validate, build and the tests can run without a network install. Generated artefacts live only under an ignored output directory and are never committed.

That fallback path taught me something I had to fix. With fpdf2 2.9 installed, the handbook export crashed after the first heading: current fpdf2 leaves the write position at the right margin after `multi_cell`, so the next line is told it has no horizontal space. The failure showed up in the end-to-end build test: the workbook had already been written, the PDF and the treatment plan had not. I now force each block back to the left margin (`new_x=LMARGIN`, `new_y=NEXT`, and an explicit reset). After the fix, the suite is 34 passed, 0 failed, and a full build writes all three artefacts.

The lesson I am keeping: an export library's default is part of the contract. I test the path that a normal install actually takes, not only the fallback I wrote for a missing dependency.

## Five short policies, not a binder

I wrote five operational policies — information security, acceptable use, access control, supplier security, and incident management — each in English with a German summary, an owner role, a version, a review cadence and the Annex A identifiers it supports. A machine-readable index drives the policy-currency KPI (4 of 5 in date). I would rather a reviewer finish five short, owned policies than skim a hundred pages of borrowed wording. No standard text is copied; I use clause and control identifiers plus short titles in my own words.

## What I learned

Honesty in an ISMS is a design decision, not a disclaimer at the bottom of a slide. If I import evidence, I must not improve it locally. If a residual risk has not been accepted, the tool should say so every time it runs. If a library upgrade breaks a PDF, the build should fail in the open, and the fix should be tested on the real dependency. The interesting number in this repository is not how green the Statement of Applicability looks. It is how much of the system still needs a human decision, and that that fact is still visible.
