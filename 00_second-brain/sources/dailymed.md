---
type: source
id: dailymed
description: Current FDA-approved drug labelling, as posted by DailyMed and served by openFDA.
reachable: yes
last_checked: 2026-12-25
refresh_days: 90
---

# DailyMed and openFDA drug labelling

**Where:** `https://api.fda.gov/drug/label.json` for queries, DailyMed for the posted document.
**How to cite inside it:** the `effective_time` of the version read, plus the section name, for
example "Drug Interactions". A label is a dated document; citing it without its date is citing
nothing.
**What it can and cannot say:** it states what the manufacturer and FDA agreed to print. It is the
authority for an established washout. It is not evidence about what happens in a population.

A trap found the hard way: the date DailyMed posted a label is not the date the label took effect.
One clock in the entry carried a 2025-07-24 posting date for a label effective 2023-08-08.

## Access
Open. No registration.
