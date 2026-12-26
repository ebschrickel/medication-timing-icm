# 01_case - turn a history into dates

One job: write down what the record says about each past drug, and leave blank what it does not say.

## Inputs
- Working (this run): the history and the question, as the person gave them
- Reference (every run): `references/case-format.md`
- Example: `output/example/case.json`

Do NOT load: the second brain. Knowing which drugs matter changes what you write down.

## Process
1. `python3 _tools/icm.py new RUN` makes a blank case.
2. List every past drug in the history, not only the ones you think matter. The script says which it knows nothing about.
3. Copy the record's own words into `says`.
4. A vague date becomes the earliest and latest day it could be. A missing stop stays missing: use `no stop recorded`.
5. Leave out names, birthdays and record numbers.
6. Leave `reviewed_by` empty unless a named person has said the list is complete. Ask who can.

## Outputs
- `case.json` -> `output/RUN/`

## Check
`python3 _tools/icm.py 01 RUN` refuses impossible dates, a stop date on a drug with no recorded stop, a missing quote, or a review dated wrongly. It cannot know what you left out: read the history once more against the list.
