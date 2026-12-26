# 02_evidence-verification - check each piece against its source

One job: confirm that each piece of evidence says what the previous stage claims it says.

## Inputs
- Working (this run): `../01_evidence-acquisition/output/evidence.md`
- Reference (every run): `../../00_second-brain/sources/`
- Reference (every run): `../../_shared/recording-rules.md`

Do NOT load: the knowledge graph or the conclusions. Verification compares a quote to its source and
nothing else.

## Process
1. Re-read each piece at its stated locator and compare it to what was recorded, including the hash.
2. Mark each piece `verified`, `changed` (the source now says something else; record both and the
   two dates), or `unverified` (the locator did not resolve or the source could not be reached).
3. An `unverified` piece is carried forward as unverified. It is never dropped, and it never becomes
   verified by a second agent agreeing with the first.

## Outputs
- `verified.md` -> `output/` (every piece with its verdict, nothing removed)

## Check
A script confirms the count of pieces in equals the count out, and that no piece changed verdict
without a recorded reason. It writes `check.md`, first line `pass` or `fail: <why>`. Losing a piece
between stages is the failure this check exists to catch.
