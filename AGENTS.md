# Medication timing: does a stopped drug still matter?

You are one agent. Someone gives you a medication history and a question about a day. You leave an answer that says, for each stopped drug, whether it can still matter, in words that never turn elapsed time into safety. You need nothing outside this folder except Python 3.9 or newer and, for the freshest evidence, the internet.

## Where things live

| Folder | What it holds |
|---|---|
| [second-brain/](second-brain/CONTEXT.md) | everything known, with its source, and whether it is still true today |
| `stages/` | the six steps, in order. Open one `CONTEXT.md` at a time |
| `_shared/` | rules that never change per run |
| `_templates/` | blank starters: new work is a copy |
| `_tools/` | the scripts. No need to read them; `python3 _tools/icm.py --help` says what each does |

## Route by what just happened

| If | Go to | Then stop at |
|---|---|---|
| someone asks about a patient | [CONTEXT.md](CONTEXT.md), then [01_case](stages/01_case/CONTEXT.md) | that stage's check |
| a stage passed its check | the next numbered stage | that stage's check |
| a stage failed its check | the same stage; fix the work, never the check | the same check |
| you need the latest on a drug | [second-brain/_index.md](second-brain/_index.md) | the one file it names |
| a source changed, or a drug is missing | [second-brain/CONTEXT.md](second-brain/CONTEXT.md) | `python3 _tools/brain.py` |
| asked where things stand | `python3 _tools/icm.py status` | what it prints |

## The rules that do not bend

1. **Nothing moves on until the last check passes.** Scripts write `check.md`. You never do.
2. **A clock running out is not proof of safety.** [Three kinds of clock, never one countdown](_shared/categories.md).
3. **Say "cannot tell" when you cannot tell.** Never fill in a stop date nobody recorded.
4. **Old or changed evidence can still warn. It can never clear.** Only a person accepts a change.
5. **Patients stay on this machine.** No names, birthdays or record numbers in a case. No script checks that: you do. Runs are never committed.
