# Findings about populations: what we counted in public records

One job: hold what was counted, how, and what is still open under each number. None of it is used to answer about one person.

| Folder | Holds |
|---|---|
| `C1` and `C2`, here | the two findings, their assumptions, and the rival explanations still alive |
| `counts/` | what the scripts printed, and the sample of reports itself |
| `sources/` | the public records, and what each can and cannot say |

## Redo a count

- Stop dates, one second, no internet: `python3 _tools/counts/stop_dates.py --from second-brain/population/counts/faers-sample.csv`
- Stop dates, drawn again from the FDA, about ten seconds: the same without `--from`.
- New starts, about 200 MB of public survey files: `meps_prepare.py`, then `meps_count.py`, both in `_tools/counts/`. They need pandas, pyarrow and pyreadstat.
- Either one with somebody else's code: `_tools/counts/independent/`.

An open box, `- [ ]`, is something that could still make the finding wrong. While one is open the finding is graded **contested**, however fresh its data.

## Check

`python3 _tools/brain.py` grades both findings in `../_index.md`.
