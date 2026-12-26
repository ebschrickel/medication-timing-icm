# 01_evidence-acquisition - fetch what the worklist asked for

One job: fetch evidence for the conclusions the worklist named, and write it down unverified.

## Inputs
- Working (this run): `../../00_second-brain/output/worklist.md`
- Reference (every run): `../../00_second-brain/sources/` (where each source is, and how to cite inside it)
- Reference (every run): `../../_shared/recording-rules.md`

Do NOT load: the conclusions themselves. Fetching while reading the conclusion you are about to
support is how an agent finds what it expected to find.

## Process
1. If the worklist is empty, stop. This stage has nothing to do and should not invent work.
2. For each source named, fetch only what the listed conclusions rest on. Record for each piece:
   the source id, the exact locator, what was read, when it was fetched, and a sha256 of the bytes.
3. If a source cannot be reached, write it down as unreachable and set `reachable: no` in that
   source's file. Do not substitute another source silently; a substitution is a new source with
   its own file.
4. Write nothing to `../../00_second-brain/conclusions/`. This stage gathers; it does not conclude.

## Outputs
- `evidence.md` -> `output/` (one section per piece, each with its locator and hash)
- Appended copies -> `../../00_second-brain/evidence/`, one file per fetch, never edited afterwards

## Check
A script confirms every piece carries a source id that exists on the shelf, a locator, and a hash,
and that no piece was written without one. It writes `check.md` beside the output, first line
`pass` or `fail: <why>`. A piece without provenance is not evidence; it is a memory.
