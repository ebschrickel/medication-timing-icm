# 00_second-brain - what is known, and whether it still holds

One job: grade everything this workspace believes, and say what has to be re-run.

## Inputs
- Reference (every run): `sources/` (one file per source, each stating its own refresh interval)
- Reference (every run): `conclusions/` (one file per conclusion, with its assumptions and rivals)
- Reference (every run): `../_shared/recording-rules.md`
- Working (this run): `evidence/` (the append-only log, if a stage has added to it)

Do NOT load: the stage folders, or `../entry/`. This folder decides what runs; it does not do the
science.

## Process
1. Run `python -I ../_tools/validity.py` from this folder, or from the workspace root.
2. Read `output/validity.md`. For every conclusion not graded `current`, the script has already
   listed the stages named in that conclusion's `stages:` field.
3. If a source is `reachable: no`, do not quietly drop the conclusions resting on it. They grade
   `cannot tell` and the answer must say so.
4. If you learn something new, append it to `evidence/` and add or amend a conclusion by copying
   `../_templates/conclusion.md`. Never edit a superseded record; supersede it by id.

## Outputs
- `validity.md` -> `output/`
- `worklist.md` -> `output/` (the stages to run, lowest number first; empty means answer from the conclusions)

## Check
`python -I ../_tools/validity.py` writes `output/check.md` itself. It fails when a conclusion cites
a source that does not exist, when a date is missing or unparseable, or when a conclusion names a
stage the workspace does not have. A fail here stops the run: a workspace that cannot grade its own
knowledge has no business answering a question about a patient.
