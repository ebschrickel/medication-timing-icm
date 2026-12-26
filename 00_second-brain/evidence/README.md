---
type: reference
description: How the append-only evidence log works, and why nothing in it is ever edited.
---

# The evidence log

One file per fetch, named `YYYY-MM-DD-<source-id>-<short-topic>.md`. Each carries, in frontmatter:
`source`, `fetched_at`, `true_as_of`, `locator`, `sha256`, and `supersedes` when it replaces an
earlier record by id.

**Nothing here is ever edited.** A correction is a new file that names what it supersedes. The old
file stays and is still readable, because the graph has to answer both "what do we know now" and
"what did we believe when we wrote that" without losing either.

This folder is empty until a stage fetches something. An empty log is an honest state: it says no
evidence has been gathered in this copy of the workspace, which is different from saying there is
none.
