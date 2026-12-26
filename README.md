# Medication timing: does a stopped drug still matter?

A medication list shows what someone takes. It rarely shows what they stopped, and a stopped drug can still act. Fluoxetine is off the list on Monday, and an MAO inhibitor started on Tuesday can still set off a fatal reaction.

This is a folder an AI agent walks through to answer that question for one patient, one day, and one new drug or one scan. It gives the answer in words that never turn "enough time has passed" into "it is safe".

## Use it

Give this folder to any AI agent that can read files and run Python 3.9 or newer, and say:

> Read AGENTS.md. Here is a medication history, and here is my question.

There is nothing to install. To watch it work on an invented patient:

```
python3 _tools/icm.py go example
```

The finished answer for that patient is [here](stages/06_answer/output/example/answer.md).

## How it stays current

The [second brain](second-brain/CONTEXT.md) holds seven clocks. Each quotes the exact words it rests on, from an FDA label or a paper. When someone asks a question, the folder looks at the live label or paper behind it, unless it already has that day, and compares.

- Same words: the clock counts in full.
- Different words, or nobody has looked in time: the clock **can still warn, and can no longer clear** anyone, until a person has read what changed.

[This page](second-brain/_index.md) always says where the latest version of everything is, and what needs doing.

## Three kinds of clock

| Kind | Example | When it ends |
|---|---|---|
| Established washout | fluoxetine before an MAO inhibitor, 35 days | the required interval has elapsed. No more than that |
| Estimated persistence | amiodarone before sofosbuvir, 130 to 535 days | the estimate has passed. Nothing is proven |
| Surveillance window | PML after natalizumab, at least six months | the recommended watch is over. The risk may not be |

[Why they must never become one countdown](_shared/categories.md).

## What has been tested, and what has not

**The software.** On every run it re-proves 73 invented cases with known answers, including missing dates, late records and cases it must refuse. It then damages a copy of its own evidence eight ways, such as a changed label or an edited clock, and confirms each one is noticed. Two ways of counting have to agree before an answer comes out.

**Two outsiders tried to break it** before this version: an AI agent that had never seen it, and a second company's model reading the code. Both got it to say a washout was met when it was not, by editing evidence, by contradicting dates, or just by writing "fluoxetine 40 mg". Those holes are closed and most are now permanent tests. It guards against mistakes and drift, not against someone who sets out to forge a record.

**Not the medicine.** Nobody has tried this on real patients. A physician reviewed the seven clocks. Seven clocks is a small shelf: for any other drug it says "nothing on the shelf", which means it does not know.

**Two counts behind it**, both from public records, both repeated by a second AI model that saw only the rules: [about half of the FDA entries for a stopped drug do not say when it stopped](second-brain/population/C1-stop-dates-are-usually-missing.md), and [starting a new drug too soon after stopping another looks uncommon](second-brain/population/C2-starting-inside-the-tail-is-uncommon.md) for the drugs we could measure.

## Method and credit

Built on Interpretable Context Methodology (Van Clief and McDermott, arXiv:2603.16021, MIT): the folders are the architecture, each stage has a contract, and every step ends at a check. None of the ingredients here is new. What is offered is a method that runs, that you can read from end to end, and that knows when its own knowledge has gone stale.

## Licence

[MIT](LICENSE). This is a research method. It is not medical advice and not a medical device, and nothing in it has been validated for clinical use. Anyone using it near real care is responsible for validating it there.
