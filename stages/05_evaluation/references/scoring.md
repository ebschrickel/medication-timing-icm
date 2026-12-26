# How a case is scored

A verdict matches the recorded answer or it does not. Two kinds of miss, counted apart and never added together:

- **Overclaim.** It said a washout was met, an estimate passed or a watch ended when the answer was something else. This is the one with a patient at the end of it.
- **Underclaim.** It said "cannot tell" when the answer was knowable. That wastes someone's time. It is a real cost and not the same cost.

A version with more right answers and one more overclaim is a worse version.

| File | Tests |
|---|---|
| `known.json` | the core stories: one per kind of clock, exact, vague and missing dates |
| `tricky.json` | several drugs at once, late records, unknown drugs, and each side of every edge |
| `broken.json` | clocks graded old, changed or unreviewed, and cases that must be refused |
| drills, in the script | a copy of the shelf with a changed, missing or edited label, a late look, or a clock edited after its review |
