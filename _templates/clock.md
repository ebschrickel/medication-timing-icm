---
type: clock
drug: {name in names.json}
about: {drug, group or condition in names.json}
category: {exactly one of: established washout | estimated persistence | surveillance window}
lower_days: {before this many days it is surely still running}
upper_days: {from this many days it is over, or none if the source gives no end}
known_from: {YYYY-MM-DD, the day the youngest source was posted}
known_from_why: {only if the fact was public earlier than that: how you know; otherwise delete the line}
search: {optional: a PubMed search that would find a better answer; delete the line if there is none}
advice: {what the source says to do meanwhile, or none}
---

# {Drug: what the clock says, in one line}

{What it means and what it does not. Why this kind of clock and not another.}

## Words it rests on

- `{source-id}` > {section}: "{the exact words, copied from the saved text}"

## What could make it wrong

- {a sentence that could turn out to be true}
