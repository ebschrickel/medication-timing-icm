#!/usr/bin/env python3
"""Grade every conclusion this workspace holds, and say which stages have to run.

    python -I _tools/validity.py [--today YYYY-MM-DD] [--root DIR]

Run it from anywhere; the root is the folder holding _tools/. Standard library only.

Four grades, in the order they are decided:

  cannot tell  a source this conclusion rests on could not be reached or verified
  stale        a source passed its own refresh interval, or the conclusion passed its recheck date
  contested    the evidence is current and an assumption or rival explanation is still open
  current      everything checked in time and nothing left open

"contested" is the one most systems leave out. Refreshing tells you when to re-ask a question. It
does not tell you when to doubt the answer, and a conclusion can rest on current, accurate evidence
and still be wrong.

Writes output/validity.md, output/worklist.md and output/check.md under 00_second-brain/.
Exits 1 when the workspace cannot grade itself: an unknown source, a bad date, a named stage that
does not exist. That is a hard stop, not a warning.
"""
import datetime as dt
import re
import sys
from pathlib import Path

GRADES = ("cannot tell", "stale", "contested", "current")


def frontmatter(text):
    out = {}
    if not text.startswith("---"):
        return out, text
    end = text.find("\n---", 3)
    if end == -1:
        return out, text
    for line in text[3:end].splitlines():
        m = re.match(r"^([A-Za-z_]+):\s*(.*)$", line.strip())
        if m:
            out[m.group(1)] = m.group(2).strip()
    return out, text[end + 4:]


def listed(value):
    return [v.strip() for v in (value or "").split(",") if v.strip()]


def date(value, where, problems):
    try:
        return dt.date.fromisoformat((value or "").strip())
    except ValueError:
        problems.append("%s: cannot read the date %r" % (where, value))
        return None


def open_boxes(body):
    """Count unticked checkboxes under the assumption and rival headings, and quote the first."""
    items, live = [], False
    for line in body.splitlines():
        h = re.match(r"^#{2,3}\s+(.*)$", line)
        if h:
            t = h.group(1).lower()
            live = t.startswith("assumptions") or t.startswith("rival")
            continue
        if live and re.match(r"^\s*-\s*\[ \]", line):
            items.append(re.sub(r"^\s*-\s*\[ \]\s*", "", line).strip())
    return items


def main():
    args = sys.argv[1:]
    today = dt.date.today()
    root = Path(__file__).resolve().parent.parent
    if "--today" in args:
        i = args.index("--today")
        today = dt.date.fromisoformat(args[i + 1])
        del args[i:i + 2]
    if "--root" in args:
        i = args.index("--root")
        root = Path(args[i + 1]).resolve()
        del args[i:i + 2]

    brain = root / "00_second-brain"
    problems, sources = [], {}
    for f in sorted((brain / "sources").glob("*.md")):
        front, _ = frontmatter(f.read_text(encoding="utf-8"))
        sid = front.get("id") or f.stem
        checked = date(front.get("last_checked"), f.name, problems)
        try:
            every = int(front.get("refresh_days", "0"))
        except ValueError:
            problems.append("%s: refresh_days is not a number" % f.name)
            every = 0
        sources[sid] = {
            "file": f.name,
            "reachable": (front.get("reachable", "yes").lower() == "yes"),
            "last_checked": checked,
            "refresh_days": every,
            "due": (checked + dt.timedelta(days=every)) if checked and every else None,
        }

    stages = {p.name[:2]: p.name for p in sorted((root / "stages").iterdir()) if p.is_dir()}
    rows, worklist = [], {}

    for f in sorted((brain / "conclusions").glob("*.md")):
        front, body = frontmatter(f.read_text(encoding="utf-8"))
        cid = front.get("id") or f.stem
        recheck = date(front.get("recheck_after"), f.name, problems)
        cited = listed(front.get("sources"))
        wanted = listed(front.get("stages"))
        for s in cited:
            if s not in sources:
                problems.append("%s: cites the source %r, which has no file on the shelf" % (f.name, s))
        for s in wanted:
            if s not in stages:
                problems.append("%s: names stage %r, which this workspace does not have" % (f.name, s))

        unreachable = [s for s in cited if s in sources and not sources[s]["reachable"]]
        overdue = [s for s in cited if s in sources and sources[s]["due"] and sources[s]["due"] < today]
        openly = open_boxes(body)

        if unreachable:
            grade, why = "cannot tell", "cannot reach " + ", ".join(unreachable)
        elif overdue or (recheck and recheck < today):
            bits = (["%s is past its refresh interval" % s for s in overdue]
                    + (["the recheck date has passed"] if recheck and recheck < today else []))
            grade, why = "stale", "; ".join(bits)
        elif openly:
            grade, why = "contested", "%d open: %s" % (len(openly), openly[0][:80])
        else:
            grade, why = "current", "every source checked in time, nothing open"

        rows.append((cid, f.name, grade, why, recheck, openly, wanted))
        if grade != "current":
            for s in wanted:
                worklist.setdefault(s, []).append(cid)

    out = brain / "output"
    out.mkdir(exist_ok=True)

    lines = ["# Validity, as of %s" % today, "",
             "Written by `_tools/validity.py`. Do not edit: it is rebuilt every run.", "",
             "| Conclusion | Grade | Why | Recheck after |", "|---|---|---|---|"]
    for cid, name, grade, why, recheck, openly, wanted in rows:
        lines.append("| [%s](../conclusions/%s) | **%s** | %s | %s |" % (cid, name, grade, why, recheck or "not set"))
    lines += ["", "## What is open", ""]
    any_open = False
    for cid, name, grade, why, recheck, openly, wanted in rows:
        if openly:
            any_open = True
            lines.append("**%s**" % cid)
            lines += ["- %s" % o for o in openly]
            lines.append("")
    if not any_open:
        lines += ["Nothing is open. Every assumption and rival explanation on the shelf is ticked.", ""]
    lines += ["## Sources", "", "| Source | Reachable | Last checked | Due |", "|---|---|---|---|"]
    for sid, s in sorted(sources.items()):
        lines.append("| `%s` | %s | %s | %s |" % (sid, "yes" if s["reachable"] else "**no**",
                                                  s["last_checked"], s["due"] or "not set"))
    (out / "validity.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    wl = ["# Worklist, as of %s" % today, "",
          "Written by `_tools/validity.py`. Run these stages in this order; skip none.", ""]
    if worklist:
        wl += ["| Stage | Because of |", "|---|---|"]
        for s in sorted(worklist):
            wl.append("| [%s](../../stages/%s/CONTEXT.md) | %s |" % (stages[s], stages[s], ", ".join(sorted(set(worklist[s])))))
        wl += ["", "A stage listed here runs even if its output already exists: the knowledge under it moved."]
    else:
        wl += ["**Nothing to run.** Every conclusion is current. Answer from `../conclusions/`, and",
               "say in the answer which conclusions you used and when they were last checked."]
    (out / "worklist.md").write_text("\n".join(wl) + "\n", encoding="utf-8")

    verdict = "pass" if not problems else "fail: " + "; ".join(problems[:5])
    (out / "check.md").write_text(verdict + "\n\nGraded %d conclusions against %d sources on %s.\n"
                                  % (len(rows), len(sources), today), encoding="utf-8")

    for p in problems:
        print(p)
    counts = {g: sum(1 for r in rows if r[2] == g) for g in GRADES}
    print("%d conclusions: %s" % (len(rows), ", ".join("%d %s" % (counts[g], g) for g in GRADES if counts[g])))
    print("worklist: %s" % (", ".join(stages[s] for s in sorted(worklist)) or "empty"))
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
