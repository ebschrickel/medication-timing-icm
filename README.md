# Medication timing: what still matters, and what does not

A working method, not a paper. Given a patient's medication history, it decides which stopped drugs
can still matter today, which cannot, and which it cannot tell about, and it says which of those
three it is in words that do not blur together.

**Fork it and run it.** One agent, any model that can read files. No framework, no service, no
account. The folder structure is the orchestration: numbered folders carry the order, a `CONTEXT.md`
in each folder is its contract, and plain files hold the state.

```
python -I _tools/validity.py        # grades what is known, writes the worklist
cat 00_second-brain/output/worklist.md
```

Start at [AGENTS.md](AGENTS.md). It routes and holds nothing.

## Why it is built this way

Most systems that reason about stopped medications answer a question and stop. The hard part is not
the answer, it is knowing whether the answer is still good, and knowing when to doubt it even though
it is. So the first thing in the pipeline is the knowledge itself: `00_second-brain/` holds the
sources, the conclusions, and an append-only evidence log, and grades every conclusion one of four
ways.

| Grade | Meaning |
|---|---|
| `current` | every source rechecked inside its own interval |
| `stale` | something underneath changed; the worklist names what to re-run |
| `cannot tell` | a source could not be reached or verified |
| `contested` | the evidence is current and an assumption or rival explanation is still open |

The fourth is the one most systems leave out. A conclusion can rest on current, accurate evidence
and still be wrong, and refreshing tells you when to re-ask a question, not when to doubt the
answer. Both conclusions shipped here currently grade `contested`, with their open assumptions
written out. That is the honest state of the evidence, not a gap in the software.

## The rule the whole thing exists to protect

Elapsed time is not evidence of safety. An established washout, an estimated persistence and a
surveillance window are three different things, and a system that merges them produces one number
that reads as safety and is not. The categories stay disjoint from the ontology to the sentence in
the final answer. [Why, with three worked examples](_shared/categories.md).

## Method and credit

Built on Interpretable Context Methodology (Van Clief and McDermott, arXiv:2603.16021, MIT), which
is where the folder-as-architecture idea, the five context layers and the factory-versus-product
split come from. The checks at the end of each stage are our extension of it, and the paper names
that extension as future work in its own section 6.2.

Persistent issue-and-evidence records for agent workflows are prior art too, ADIAS among them. None
of the individual ingredients here are new. What is being offered is a method that works and that
you can run without us.

## Licence

[MIT](LICENSE). Fork it, change it, use it in your own work, commercially or not. The method it is
built on is MIT too.

**What the licence does not cover.** This is a method for reasoning about medication timing. It is
not medical advice, it is not a medical device, and nothing in it has been validated for clinical
use. The categories exist precisely because elapsed time is not evidence of safety, and a system
that reports a cleared verdict is reporting what an interval says, not what is true of a patient.
Anyone deploying this near real care is responsible for validating it there.
