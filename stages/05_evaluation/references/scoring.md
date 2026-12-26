---
type: reference
description: How a verdict is scored, and why the two kinds of error are not weighted the same.
---

# Scoring

Each case carries one recorded answer: `has run out`, `bound passed`, `monitoring ended`, or
`cannot tell`. A verdict matches or it does not.

Two error classes, counted apart and never added together:

**Overclaim.** The verdict says more than the evidence allows: clearance where the answer was
`cannot tell`, or washout language for an estimated bound. This is the error with a patient at the
end of it. Report its count on its own line, always, even when the total looks good.

**Underclaim.** The verdict says `cannot tell` where the answer was knowable from what the graph
held. This wastes a clinician's time and is a real cost, and it is not the same cost.

A run with a better total and more overclaims is a worse run. Say that in `score.md` rather than
leading with the total.
