---
type: reference
description: How evidence, conclusions and their doubts are written down, so a stranger can audit them.
---

# How anything gets written down here

**Two dates on every record.** When the fact was true in the world, and when we learned it. A fact
that changed keeps both rows, so the graph can answer "what do we know now" and "what did we
believe in March" without losing either.

**Nothing is overwritten.** A correction is a new record that supersedes an old one by id. The old
one stays, marked superseded. Deleting is how a knowledge base quietly becomes unauditable.

**Provenance a stranger can verify.** Each piece of evidence names its source id, the exact
location inside it, and a hash of what was read. Without the hash, "we checked" is a claim about
us rather than about the source.

**A source's staleness is the source's own property.** A drug label is checked every 90 days. A
textbook chapter is not. Each file on the sources shelf states its own interval and when it was
last reached. A source nobody can reach is `reachable: no`, and every conclusion resting on it
grades `cannot tell` until someone reaches it.

**Dependencies are scoped per conclusion.** A conclusion names the facts that could *flip* it, not
every fact it touches. A change elsewhere is recorded and triggers nothing. Without that, one
superseded label invalidates the workspace and the agent re-runs forever.

**Assumptions and rivals are checkboxes.** In every conclusion file, `- [ ]` is open and `- [x]` is
resolved. `validity.py` counts the open ones; any open box makes the conclusion `contested`. This
is deliberately crude: a box is hard to leave ambiguous, and an assumption nobody wrote as a
sentence that could be false is not an assumption, it is a habit.
