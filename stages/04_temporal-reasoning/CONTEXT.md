# 04_temporal-reasoning - which clocks ran out, and which only passed a bound

One job: decide, per drug, what elapsed time licenses, in the words its category allows.

## Inputs
- Working (this run): `../03_knowledge-graph/output/graph.ttl`
- Reference (every run): `../../_shared/categories.md`
- Reference (every run): `references/verdict-language.md`

Do NOT load: the reporting stage's templates. Deciding and phrasing are separate jobs on purpose.

## Process
1. For each past drug, find its category and its bound.
2. Say **has run out** only for an established washout. For estimated persistence and surveillance
   windows say **the bound has passed**, and keep those as different sentences all the way to the
   output.
3. Return **cannot tell** where the graph has no dated end, and say what is missing. A blank end
   date is never filled in by inference here.
4. Never sum or average across categories. There is no combined countdown, and producing one would
   be the exact error this workspace exists to prevent.

## Outputs
- `verdicts.md` -> `output/` (one row per drug: category, bound, verdict, what is missing)

## Check
A script confirms no verdict uses washout language for a non-washout clock, and that every drug
with no dated end is reported as `cannot tell` rather than cleared. It writes `check.md`, first line
`pass` or `fail: <why>`.
