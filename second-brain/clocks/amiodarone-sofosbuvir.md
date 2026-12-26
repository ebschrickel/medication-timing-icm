---
type: clock
drug: amiodarone
about: sofosbuvir-combination
category: estimated persistence
lower_days: 130
upper_days: 535
known_from: 2015-03-24
known_from_why: the FDA warned of the interaction that day; the 130 to 535 days were already in the 2010 label, saved here as cordarone-2010
search: amiodarone AND sofosbuvir AND (bradycardia OR discontinu*)
advice: Monitor the heart as if both were taken together: in hospital for the first 48 hours, then daily through at least the first 2 weeks. Serious symptomatic slow heart rate has occurred.
---

# Amiodarone: may persist 130 to 535 days, which matters before sofosbuvir

An estimate of how long the drug may last after long treatment. No source sets a waiting period, so this clock can never say one is unmet, and never say one is met.

## Words it rests on

- `amiodarone-label` > clinical_pharmacology: "would therefore be reached between 130 and 535 days, with an average of 265 days"
- `cordarone-2010` > clinical_pharmacology: "would therefore be reached between 130 and 535 days, with an average of 265 days"
- `harvoni-label` > warnings_and_cautions: "Due to amiodarone's long half-life, patients discontinuing amiodarone just prior to starting HARVONI should also undergo similar cardiac monitoring"
- `fda-2015-amiodarone` > warning: "patients discontinuing amiodarone just prior to starting"

## What could make it wrong

- The span is five half-lives of 26 to 107 days, taken from the label's own steady-state sentence. A person outside that range breaks it.
- Short courses leave sooner. The clock does not know how long someone took it.
