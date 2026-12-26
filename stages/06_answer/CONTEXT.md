# 06_answer - say it to the person who asked

One job: write two or three plain sentences on top of the facts.

## Inputs
- Working (this run): `../04_reasoning/output/RUN/verdicts.json`
- Reference (every run): `../04_reasoning/references/verdict-language.md`
- Example: `output/example/answer.md`

Do NOT load: the evidence texts. If the answer needs them, an earlier stage is wrong.

## Process
1. `python3 _tools/icm.py 06 RUN` drafts the page. The script's part has every drug, reason, source and date.
2. Write the short answer at the top: the verdict in its own words, why, and the one thing that would settle it. If a drug was not covered, say so there too.
3. `python3 _tools/icm.py 06 RUN` again checks it.

## Outputs
- `answer.md` -> `output/RUN/`

## Check
The script writes its own part again if anyone changed it, then confirms the evidence is still what stage 02 saw, the short answer uses the verdict and names every drug that decides it or was not covered, and no word in it turns time into safety. Then a person reads it, because a sentence can pass every rule and still claim too much.
