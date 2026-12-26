# 03_knowledge-graph - put verified evidence into the graph, with its dates

One job: turn verified evidence into triples that carry when they were true and when we learned them.

## Inputs
- Working (this run): `../02_evidence-verification/output/verified.md`
- Reference (every run): `../../_shared/categories.md`
- Reference (every run): `../../_shared/recording-rules.md`

Do NOT load: the reasoning stage's rules. The graph records what is; it does not decide what follows.

## Process
1. Give every drug statement exactly one category from `../../_shared/categories.md`. A statement
   that will not fit one category is not recorded until someone decides which it is.
2. Give every triple two dates: when it was true in the world, and when we learned it.
3. Supersede, never overwrite. A changed fact is a new triple that names the id it replaces.
4. Leave unverified evidence out of the graph and list it separately, so a later stage can say what
   it could not use.

## Outputs
- `graph.ttl` -> `output/`
- `excluded.md` -> `output/` (the unverified pieces, with why)

## Check
A reasoner loads the graph and confirms it is consistent and that the three categories stay
disjoint. It writes `check.md`, first line `pass` or `fail: <why>`. If a single drug ends up in two
categories, the graph is wrong and the run stops here.
