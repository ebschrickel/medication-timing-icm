---
type: conclusion
id: C1
description: Most withdrawn-drug entries in FAERS carry no stop date, and only about a third give the exact day.
valid_as_of: 2026-12-26
recheck_after: 2027-03-26
sources: faers
---

# Among drug entries that FAERS marks as withdrawn, most give no stop date

Counted here, not quoted: 40 random days from 2016 to 2025, up to 100 reports a day, 3,914 reports,
7,602 withdrawn drug entries. **36% give the exact day it stopped (95% interval 32 to 40). 53% give
no stop date at all.** Exact start dates are missing nearly as often.

**Counted a second time by someone else.** A different company's AI model was given only the rules, not our
code or our numbers, wrote its own script and drew its own 40 days: 6,942 entries, 33% exact (30 to 37),
55% none (52 to 58). Same finding.

## What it rests on

- `faers`: the withdrawal flag on each drug entry, and the start and end date fields, sampled as
  above by `_tools/counts/stop_dates.py`. The reports we counted are in `counts/faers-sample.csv`, so the
  count can be redone without the internet.
- The second count: `_tools/counts/independent/`, its rules in `RULES.md`, its output in
  `counts/faers-independent.txt`.

## Assumptions that join the evidence to the claim

- [ ] Reports that carry a stop date are representative of reports that do not. If the people who
  fill in dates are the people who know them, the missing half is not like the recorded half.
- [ ] A withdrawal flag means the drug actually stopped, rather than that a reporter chose that
  code.
- [ ] What a spontaneous report records tells us something about what a clinician could find out.
  A blank field and an unknowable date are different things.

## Rival explanations still alive

- [ ] The missingness is clerical, and clinicians usually do know the date from the chart —
  separated by: the same measurement in a record where the chart is visible. A first look at one, `mimic4`,
  points this way inside a hospital: 99.9% of its prescriptions carry a stop time. But a third of those
  fall within a day of discharge, so many mark the end of the stay and not of the drug.
- [ ] The reporting form itself drives it: a field that is optional is left blank regardless of
  knowledge — separated by: comparing fields with the same clinical importance and different
  required status.

## What would flip this

- A measurement in a clinical record, rather than a reporting system, showing stop dates present in
  most cases. That would move the problem from "the date is unknown" to "the date is unrecorded
  here", which is a different research question and most of the entry would follow it.
