---
type: source
id: mimic4
description: MIMIC-IV demo, hospital medication records with discontinuation status.
reachable: yes
last_checked: 2026-12-25
refresh_days: 365
---

# MIMIC-IV demo

**Where:** the 2.2 demo, `hosp` tables, in particular `pharmacy`, `prescriptions` and `emar`.
**How to cite inside it:** the table, the version and the count. Never a subject, stay or admission number.
**What it can and cannot say:** `pharmacy.status` distinguishes a true discontinuation from one
caused by discharge, and `emar` gives the last administration. Together they support a usable
discontinuation signal. It is inpatient only: our own headline examples are outpatient stories that
will not appear in it, so any rate is a floor.

**Checked before any credentialing decision.** On the open demo: 275 admissions, 100 patients, 48
with two or more admissions, and 175 between-stay gaps. Prescriptions carry a stop time in 99.9% of
18,087 rows, but 34.4% of those stop times fall within 24 hours of discharge, so the stop time
alone is often discharge rather than a decision. `pharmacy.status` separates them: 6,764
discontinued against 4,940 discontinued by discharge. With the last `emar` administration and the
readmission gap, that is enough to compute a washout violation. The persistence-relevant drugs are
present in the demo, in small numbers.

## Access
The demo is open. The full dataset needs CITI training and a data use agreement in a
named person's name. Whoever runs this workspace makes that decision; nothing here assumes it
has been made, and every conclusion resting on the full dataset stays ungraded until it is.
