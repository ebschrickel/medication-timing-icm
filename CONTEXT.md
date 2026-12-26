# The six stages, and what each owes the next

| Stage | You do | The script does | Leaves |
|---|---|---|---|
| [01 case](stages/01_case/CONTEXT.md) | turn the history into dates, blanks left blank | refuses impossible dates, and a stop date where the record gives none | `case.json` |
| [02 evidence](stages/02_evidence/CONTEXT.md) | read what it found and what it lacks | looks at the live sources, picks the clocks | `evidence.json` |
| [03 graph](stages/03_graph/CONTEXT.md) | nothing, unless it fails | ties drugs, clocks and sources together, with dates | `graph.jsonld` |
| [04 reasoning](stages/04_reasoning/CONTEXT.md) | read the verdict | works out each clock two ways and compares | `verdicts.json` |
| [05 evaluation](stages/05_evaluation/CONTEXT.md) | nothing, unless it fails | re-proves the reasoning on every known case | `score.json` |
| [06 answer](stages/06_answer/CONTEXT.md) | write the short answer | writes the facts, checks your words | `answer.md` |

Start: `python3 _tools/icm.py new RUN`, where RUN is a short name with no patient details in it. Fill in the case. Then `python3 _tools/icm.py go RUN` runs every stage and stops at the first thing that needs you.

Each stage reads only the one before it, its own references, and the second brain. A stage refuses work that was edited after its check, so edit freely and run that stage again.

A finished run, on an invented patient, is in each stage's `output/example/`.
