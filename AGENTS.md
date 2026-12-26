# Medication timing: what still matters, and what does not

Given a patient's medication history and a question about today, this workspace says which stopped
drugs can still matter, which cannot, and which it cannot tell about. One agent runs it. Nothing in
it needs the organization that wrote it.

## Where things live

| Folder | What it holds |
|---|---|
| `00_second-brain/` | what is known, where it came from, and whether it is still good |
| `stages/` | the pipeline, in execution order |
| `_shared/` | factory: rules that never change per run |
| `_templates/` | blank starters; a new conclusion or source is a copy, not a blank page |
| `_tools/` | `validity.py`: grades what is known and writes the worklist |

## Route by what just happened

| If | Go to | Then stop at |
|---|---|---|
| starting any run, always | run `python -I _tools/validity.py` | read `00_second-brain/output/worklist.md` |
| the worklist is empty | answer from [the conclusions](00_second-brain/conclusions/) | the answer |
| the worklist names stages | the lowest-numbered one it names | that stage's check |
| a stage passed its check | the next stage the worklist names | that stage's check |
| a source changed or a new one arrived | [the sources shelf](00_second-brain/sources/) | `validity.py` again |
| asked for status | scan `stages/*/output/` and every `check.md` | report what exists |

## The rules that do not bend

1. **Nothing moves on until the last check passes.** A check writes `check.md`, first line `pass`
   or `fail: <why>`.
2. **A clock running out is not proof of safety.** Never collapse an established washout, an
   estimated persistence and a surveillance window into one countdown.
   [Why](_shared/categories.md).
3. **Say "cannot tell" when you cannot tell.** An unreachable source is not an agreeing source.
4. **Nothing is overwritten.** Evidence is appended with two dates.
   [How](_shared/recording-rules.md).

**Why `00_` is numbered but is not a stage.** It is the shelf the whole pipeline reads and writes,
so by the method it belongs at the root. It carries a number because it is also the first thing you
run, every time, and its output decides what else runs. Both facts are true and the number is the
one that matters when you are standing here deciding what to do.
