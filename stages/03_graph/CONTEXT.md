# 03_graph - tie drugs, clocks and sources together

One job: record who depends on what, and when each thing became known.

## Inputs
- Working (this run): `../02_evidence/output/RUN/evidence.json`
- Reference (every run): `../../_shared/recording-rules.md`

Do NOT load: the reasoning rules. The graph records what is; it does not decide what follows.

## Process
1. `python3 _tools/icm.py 03 RUN` writes the graph as JSON-LD: plain JSON that any knowledge-graph tool can also read.
2. If it fails, the fault is upstream. Fix it there and run that stage again.

## Outputs
- `graph.jsonld` -> `output/RUN/`

## Check
The same command confirms each clock is exactly one kind, nothing points at something missing, everything says when it became known, no clock is used before it was known, the day counts match the dates, and the evidence files are the ones that were read.
