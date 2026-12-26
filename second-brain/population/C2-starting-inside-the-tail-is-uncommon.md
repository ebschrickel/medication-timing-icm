---
type: conclusion
id: C2
description: Starting a drug inside a stopped drug's labelled tail appears uncommon in the populations we could measure, and the measurement cannot see days.
valid_as_of: 2026-12-26
recheck_after: 2027-06-24
sources: meps, eicu
---

# In the populations we could measure, starting inside the tail looks uncommon

About **1 of every 1,000** new starts came after an interacting drug was stopped but still inside
that drug's labelled tail. About **33 of every 1,000** came while the first drug was, by our
estimate, still being taken. We set the bar in advance at fewer than 5 per 1,000 and more than
tenfold rarer than plain overlap, and the estimate is under it.
The worst case is not: exact days are hidden, and if every doubtful start fell inside, it would be 13 to 18
per 1,000. So the best estimate says rare, and the data cannot rule out more. In intensive care the amiodarone
pairs ran at 16 per 1,000 stays with usable orders.

So on our own pre-set test, **this looks like a rare edge case for the drugs we could measure**, and
we say so rather than burying it.

**Counted a second time by someone else.** A different company's AI model was given only the rules, not our
code or our numbers. It found 1,284 new starts where we found 1,164, 1.8 per 1,000 inside the tail (0.6 to
3.1; ours 1.2, 0.3 to 2.2) and 26 per 1,000 still being taken (ours 33). Different code, same finding:
under 5, and more than ten times rarer than plain overlap.

## What it rests on

- `meps`: new starts and the preceding drug's stop, by month, with survey weights. Rules, drug pairs and
  file numbers: `_tools/counts/independent/RULES.md`. Scripts: `_tools/counts/meps_prepare.py`, then
  `meps_count.py`. Outputs: `counts/`.
- `eicu`: ordering inside intensive care, as a second setting. Its script is not here yet, so that figure
  has not been checked by anyone else.

## Assumptions that join the evidence to the claim

- [ ] Month-level survey data approximates day-level windows well enough for a tail measured in
  days. The survey hides exact days, so the upper bound is 13 in 1,000, or 18 if people often stop
  partway through a bottle.
- [ ] The labelled tail is the right window to count. For estimated persistence there is no
  labelled tail, and the window we used is our own construction.
- [ ] The drugs we could measure resemble the drugs where this matters. They were chosen by what
  the data covers, not by where the harm is.

## Rival explanations still alive

- [ ] The rate is low because the measurable drugs are the safe ones, and the dangerous pairs are
  concentrated where we cannot see them — separated by: the same count restricted to the pairs with
  the most serious labelled interactions.
- [ ] Setting drives it rather than frequency: 16 per 1,000 in intensive care against about 1 in
  the national survey suggests the question is "where", not "how often" — separated by: the same
  measurement in an outpatient record with day-level dates.

## What would flip this

- A day-level outpatient record showing the rate above 5 per 1,000. Our own pre-set bar makes that
  the deciding number, and we are bound by it.
