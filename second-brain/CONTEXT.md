# The second brain: what is known, and whether it is still true

One job: hold every fact the stages use, each with its source, and know when it stops being current. It is a shelf, not a stage. Stages take their facts from here and nowhere else.

## Find the latest

Open [_index.md](_index.md). One row per clock: the drug, the question, the days, and a grade. Then open the one file it names. If the drug is not there, the shelf does not know, and the honest answer is "nothing on the shelf".

| Shelf | One file per | Holds |
|---|---|---|
| `clocks/` | stopped drug and question | how long it may matter, which kind of clock, the exact words it rests on, what could make it wrong |
| `sources/` | document | where it is, how often to look, what it can and cannot say |
| `evidence/` | version seen | the text itself, dated and fingerprinted. Added to, never edited. `log.jsonl` is every look, including failed ones |
| `pins.json` | source | which version was accepted, by whom, and why |
| `reviews.json` | clock | who qualified has read it, and a fingerprint of what they read. Edit the clock and the review no longer counts |
| `names.json` | drug or topic | other names, public identifiers, which drugs belong to a group |
| `population/` | finding | what we counted in public records. Never used to answer about one person |

## Keep it current

Stage 02 looks at the live sources for the drugs in front of it, once a day each. Dated documents that cannot change are not looked at again. To refresh the whole shelf, from the workspace root:

1. `python3 _tools/brain.py refresh --all` looks at every source.
2. `python3 _tools/brain.py papers` looks for new papers on the clocks that have no settled end.
3. Read "What needs doing" and "Worth a glance" in `_index.md`.

| Grade | Means | What it can do |
|---|---|---|
| **current** | looked at in time, and the section still says the same | warn and clear |
| **changed** | the section reads differently from the accepted version | warn only |
| **stale** | nobody has looked within its limit | warn only |
| **cannot tell** | never reached, or never accepted | warn only |
| **draft** | nobody qualified has reviewed the clock | warn only |

## When a source changes

1. `python3 _tools/brain.py diff ID` shows the sentences that moved. Show them to a person. **You do not decide.**
2. If the rule moved, correct the clock: new days, new words, `known_from` the day the new version was posted, which turns it back into a draft until someone qualified reads it.
3. The person accepts: `python3 _tools/brain.py accept ID --by "who" --why "what they checked"`. If the clock changed, they also sign it: `python3 _tools/brain.py reviewed CLOCK --by "who" --why "what they checked"`.
4. If a known case in stage 05 rested on the old rule, its answer changes in the same commit, with the reason.

## When a drug is missing

1. `python3 _tools/brain.py find NAME` lists its official labels. Prefer the brand's own label.
2. Copy `_templates/source.md` to `sources/ID.md`, fill it in, and run `python3 _tools/brain.py refresh ID`. The text is now saved. Of a paper, only the sentences a clock quotes are kept: read the abstract at PubMed, and refresh again once the clock is written.
3. Add the drug to `names.json`: its other names, and the group it belongs to if there is one. If the drug is only missing from a group, this may be all you need. Changing who a clock speaks for also needs a new review.
4. Copy `_templates/clock.md` to `clocks/DRUG-TOPIC.md` and fill in every field, with the exact words from the saved text. Then `python3 _tools/brain.py accept ID --by "..." --why "first version"`. It refuses if the words are not there.
5. The new clock is a draft. It can warn at once, and clears nothing until someone qualified has read it and signed it with `python3 _tools/brain.py reviewed CLOCK --by "who" --why "what they checked"`. Never sign for them.

**Left out on purpose:** selegiline is not in the MAO inhibitor group. A physician decided that on 2026-12-26. Do not add it. A question about it gets "nothing on the shelf", which means this folder does not know, not that no wait is needed.

## Check

`python3 _tools/brain.py` rebuilds `_index.md` and fails if a clock is not exactly one kind, a quoted sentence is not in the accepted text, or saved evidence was edited. It catches mistakes and drift. It cannot stop someone who sets out to forge a record, so keep this folder in git, where every change has a name on it.
