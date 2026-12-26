#!/usr/bin/env python3
"""Run the six stages. Every command is run from the workspace root; RUN is a short name such as clinic-042.

    python3 _tools/icm.py new RUN       a blank case to fill in, in stages/01_case/output/RUN/
    python3 _tools/icm.py 01 RUN        check the case
    python3 _tools/icm.py 02 RUN        look at the live sources and pick the clocks   (--offline: use what is saved)
    python3 _tools/icm.py 03 RUN        build the graph
    python3 _tools/icm.py 04 RUN        reason over time
    python3 _tools/icm.py 05 RUN        prove the reasoning still gets the known cases right
    python3 _tools/icm.py 06 RUN        draft the answer, then (run again) check what you wrote
    python3 _tools/icm.py go RUN        01 to 06 in order, stopping at the first fail
    python3 _tools/icm.py status [RUN]  what exists and what passed
    python3 _tools/icm.py links         every link in this workspace resolves

Standard library only. Add --today YYYY-MM-DD to replay a day.
"""
import datetime as dt
import hashlib
import json
import re
import shutil
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from brain import BRAIN, KINDS, ROOT, Brain, index  # noqa: E402

STAGES = ["01_case", "02_evidence", "03_graph", "04_reasoning", "05_evaluation", "06_answer"]
FILES = ["case.json", "evidence.json", "graph.jsonld", "verdicts.json", "score.json", "answer.md"]
WASHOUT, ESTIMATE, WATCH = KINDS
D = dt.date.fromisoformat
DAY = dt.timedelta(days=1)
# Worst first: with several stopped drugs, the first of these that any of them has is the answer for the whole question.
VERDICTS = ["REQUIRED WASHOUT NOT MET", "LIKELY PERSISTS, NO WAIT SET", "WATCH WINDOW OPEN", "CANNOT TELL", "NOTHING ON THE SHELF",
            "NOTHING KNOWN YET", "ESTIMATE PASSED, NOTHING PROVEN", "WATCH WINDOW ENDED", "REQUIRED WASHOUT MET"]
MET = VERDICTS[-1]
UNREVIEWED = "REVIEW INCOMPLETE"
CLEARS = set(VERDICTS[-3:])


class Stop(Exception):
    pass


def out(n, run):
    return ROOT / "stages" / STAGES[n - 1] / "output" / run


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def load(n, run):
    """The previous stage's work, but only if its check passed and nobody has touched it since."""
    p, c = out(n, run) / FILES[n - 1], out(n, run) / "check.md"
    if not c.exists() or not c.read_text(encoding="utf-8").startswith("pass"):
        raise Stop("stage %02d has not passed for %s. Run: python3 _tools/icm.py %02d %s" % (n, run, n, run))
    if digest(p) not in c.read_text(encoding="utf-8"):
        raise Stop("%s was edited after its check. Run stage %02d again so the check covers what is there now." % (p.relative_to(ROOT), n))
    return json.loads(p.read_text(encoding="utf-8"))


def still(run, b):
    """Stage 02's evidence, but only if the shelf would say the same today. Old answers must not outlive their evidence."""
    ev, now = load(2, run), pick(load(1, run), b)
    plain = lambda e: [[{k: v for k, v in c.items() if k != "grade_why"} for c in d["clocks"]] for d in e["drugs"]]
    if b.problems() or plain(ev) != plain(now):
        raise Stop("the second brain has changed or aged since stage 02. Run: python3 _tools/icm.py 02 %s" % run)
    return ev


def unpass(n, run):
    """A stage that is being tried again has not passed, and neither has anything after it."""
    for later in range(n, 7):
        c = out(later, run) / "check.md"
        if c.exists():
            c.unlink()


def finish(n, run, bad, note):
    p = out(n, run) / FILES[n - 1]
    (out(n, run) / "check.md").write_text(("fail: " + "; ".join(bad) if bad else "pass") + "\n\n%s\n\nChecked `%s`, sha256 %s\n" % (note, p.name, digest(p)), encoding="utf-8")
    if bad:
        raise Stop("stage %02d fails:\n- %s" % (n, "\n- ".join(bad)))
    print("%s pass. %s" % (STAGES[n - 1], note))


def save(n, run, data):
    out(n, run).mkdir(parents=True, exist_ok=True)
    (out(n, run) / FILES[n - 1]).write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


# --- 01: the case ---
def as_date(v, where, bad):
    try:
        if re.fullmatch(r"\d{4}-\d\d-\d\d", v):
            return D(v)
        raise ValueError
    except (TypeError, ValueError):
        bad.append("%s: %r is not a date like 2026-11-27" % (where, v))


CASE = {"asked_on", "question", "drugs", "reviewed_by", "reviewed_on"}
DRUG = {"name", "status", "last_dose", "last_known_taken", "recorded_on", "says"}


def check_case(case, today):
    bad = []
    for where, d, known in [("case", case, CASE), ("question", case.get("question") or {}, {"kind", "about"})] + [("drug %d" % i, d, DRUG) for i, d in enumerate(case.get("drugs") or [], 1)]:
        bad += ["%s: %r is not a field; see references/case-format.md" % (where, k) for k in d if k not in known]
    at = as_date(case.get("asked_on"), "asked_on", bad)
    if at and at > today + DAY:  # a day of slack: the shelf keeps its dates in UTC
        bad.append("asked_on is in the future")
    q = case.get("question") or {}
    if q.get("kind") not in ("start", "watch") or not q.get("about"):
        bad.append('question needs kind ("start" a drug, or "watch" for a condition) and about')
    if not case.get("drugs"):
        bad.append("no drugs listed")
    if bool(case.get("reviewed_by")) != bool(case.get("reviewed_on")):
        bad.append("a review needs both who and when")
    who = case.get("reviewed_by")
    if who is not None and (not isinstance(who, str) or not re.search(r"[^\W\d].*[^\W\d]", who) or re.search(r"\b(no|not|nobody|none|unknown|pending|un\w*reviewed|unconfirmed|n/a|true|yes|tbd)\b", who, re.I)):
        bad.append("reviewed_by does not name a reviewer. Leave it empty if nobody has reviewed the list")
    if case.get("reviewed_on"):
        r = as_date(case["reviewed_on"], "reviewed_on", bad)
        if r and at and r > at:
            bad.append("the history was reviewed after the question was asked")
    for i, d in enumerate(case.get("drugs", []), 1):
        w = "drug %d (%s)" % (i, d.get("name") or "no name")
        if not d.get("name"):
            bad.append(w + ": needs a name")
        if not d.get("says"):
            bad.append(w + ": says is empty. Copy the record's own words")
        s = d.get("status")
        if s == "stopped" and re.search(r"\bno (stop|end)|\bnot (known|recorded|documented)|\bunknown\b", d.get("says") or "", re.I):
            bad.append(w + ': the record says no stop was noted, so the status is "no stop recorded"')
        if s == "stopped" and re.search(r"\b(still|currently|continues|continuing|ongoing|actively)\b", d.get("says") or "", re.I):
            bad.append(w + ': the record sounds as if it is still being taken. If it is not, quote the part that says it stopped')
        if s not in ("stopped", "no stop recorded", "taking now"):
            bad.append(w + ': status must be "stopped", "no stop recorded" or "taking now"')
        keys = {"stopped": ["last_dose"], "no stop recorded": ["last_known_taken"]}.get(s, [])
        extra = [k for k in ("last_dose", "last_known_taken") if d.get(k) and k not in keys and not (s == "stopped" and k == "last_known_taken")]
        if extra:
            bad.append("%s: %s does not go with status %r. Never fill in a stop nobody recorded" % (w, extra[0], s))
        if s == "stopped":
            span = d.get("last_dose")
            if not isinstance(span, list) or len(span) != 2:
                bad.append(w + ": last_dose is [earliest possible, latest possible]; the same date twice if it is exact")
            else:
                a, b = as_date(span[0], w, bad), as_date(span[1], w, bad)
                if a and b and (a > b or (at and b > at)):
                    bad.append(w + ": last_dose runs backwards, or past the day of the question")
                k = as_date(d["last_known_taken"], w + " last_known_taken", bad) if d.get("last_known_taken") else None
                if a and k and a < k:
                    bad.append(w + ": known to be taken on %s, so the last dose cannot be earlier than that" % k)
        if s == "no stop recorded":
            a = as_date(d.get("last_known_taken"), w + " last_known_taken", bad)
            if a and at and a > at:
                bad.append(w + ": last_known_taken is after the question")
        if d.get("recorded_on"):
            r = as_date(d["recorded_on"], w + " recorded_on", bad)
            if r and s == "stopped" and isinstance(d.get("last_dose"), list) and len(d["last_dose"]) == 2 and str(r) < str(d["last_dose"][1]):
                bad.append(w + ": written down on %s, so the last dose cannot be later than that" % r)
    if case.get("reviewed_on") and not bad:
        entries = [d.get("recorded_on") or (d.get("last_dose") or [None, None])[1] or d.get("last_known_taken") or "" for d in case["drugs"]]
        if case["reviewed_on"] < max([x for x in entries if x <= case["asked_on"]] or [""]):
            bad.append("the history was reviewed before its last entry was recorded")
    return bad


def on_record(case):
    """What was on record at the moment of asking. A stop written down later must not hide a drug already known to be taken."""
    at, seen, later = case["asked_on"], [], []
    for d in case["drugs"]:
        if d["status"] == "taking now":
            seen.append(dict(d, span=[at, at], known=at))
        elif d["status"] == "no stop recorded":
            seen.append(dict(d, span=[d["last_known_taken"], at], known=d.get("recorded_on") or d["last_known_taken"]))
        else:
            known = d.get("recorded_on") or d["last_dose"][1]
            if known <= at:
                seen.append(dict(d, span=d["last_dose"], known=known))
            elif d.get("last_known_taken") and d["last_known_taken"] <= at:
                seen.append(dict(d, status="no stop recorded", span=[d["last_known_taken"], at], known=d["last_known_taken"]))
            else:
                later.append(d["name"])
    return seen, later


# --- 02: evidence ---
def pick(case, b, grade=None):
    """For each drug on record: the clocks that bear on this question, what else the shelf has, and what it does not have."""
    topic = b.name(case["question"]["about"])
    about = b.groups(topic) if topic else set()
    grade = grade or b.clock_state
    rows, later = on_record(case)
    drugs = []
    for i, d in enumerate(rows, 1):
        key = b.name(d["name"])
        mine = [c for c in b.clocks.values() if key and c["drug"] == key]
        fit = [c for c in mine if c["about"] in about]
        used = [c for c in fit if c["known_from"] <= case["asked_on"]]
        drugs.append(dict(n=i, name=d["name"], shelf_name=key, says=d["says"], status=d["status"], span=d["span"], known=d["known"],
                          clocks=[dict(id=c["id"], category=c["category"], lower=c["lower"], upper=c["upper"], known_from=c["known_from"],
                                       advice=None if c["advice"] == "none" else c["advice"], grade=grade(c["id"])[0], grade_why=grade(c["id"])[1],
                                       words=[dict(w, evidence=b.pins.get(w["source"], {}).get("evidence")) for w in c["words"]]) for c in used],
                          known_only_later=[c["id"] for c in fit if c not in used],
                          newest_posted=max([c["known_from"] for c in fit] or [""]),
                          other_questions=[] if fit else sorted({b.names[c["about"]].get("label", c["about"]) for c in mine}), leads=[] if fit else b.leads(d["name"], topic)))
    return dict(asked_on=case["asked_on"], question=case["question"], topic=topic, reviewed_by=case.get("reviewed_by"), reviewed_on=case.get("reviewed_on"),
                drugs=drugs, not_yet_on_record=later)


def check_evidence(ev, case, b):
    bad = ["shelf: " + p for p in b.problems()]
    for said, drug in [(case["question"]["about"], False)] + [(d["name"], True) for d in case["drugs"]]:
        if b.several(said, drug):
            bad.append("%r may name more than one: %s. Write one drug per entry, and only its name and dose" % (said, ", ".join(b.several(said, drug))))
    if len(ev["drugs"]) + len(ev["not_yet_on_record"]) != len(case["drugs"]):
        bad.append("a drug was lost between stage 01 and here")
    for d in ev["drugs"]:
        for c in d["clocks"]:
            for w in c["words"]:
                if not b.evidence(w["source"], w["evidence"]):
                    bad.append("%s: no saved text behind %s" % (c["id"], w["source"]))
    return bad


# --- 03: graph ---
CONTEXT = {"@vocab": "https://github.com/ebschrickel/medication-timing-icm#", "id": "@id", "type": "@type", "obo": "http://purl.obolibrary.org/obo/",
           "prov": "http://www.w3.org/ns/prov#", "xsd": "http://www.w3.org/2001/XMLSchema#", "wasDerivedFrom": {"@id": "prov:wasDerivedFrom", "@type": "@id"},
           **{k: {"@type": "@id"} for k in ("drug", "about", "ofExposure", "forQuestion", "governedBy", "evidence")},
           **{k: {"@type": "xsd:date"} for k in ("askedOn", "lastDoseNotBefore", "lastDoseNotAfter", "learnedOn", "trueFrom")}}


def build_graph(ev, b):
    q = "run:question"
    nodes, things = [dict(id=q, type="Question", kind=ev["question"]["kind"], about="thing:%s" % (ev["topic"] or "unknown"), askedOn=ev["asked_on"],
                          reviewedBy=ev["reviewed_by"], reviewedOn=ev["reviewed_on"])], set()
    clocks, texts = {}, {}
    for d in ev["drugs"]:
        x = "run:exposure-%d" % d["n"]
        drug = "thing:" + (d["shelf_name"] or re.sub(r"\W+", "-", d["name"].lower()))
        things.add((drug, d["shelf_name"]))
        nodes.append(dict(id=x, type="Exposure" if d["status"] == "stopped" else "ExposureStillTaken" if d["status"] == "taking now" else "ExposureWithNoRecordedStop",
                          drug=drug, lastDoseNotBefore=d["span"][0], lastDoseNotAfter=d["span"][1], learnedOn=d["known"], recordSays=d["says"]))
        at = D(ev["asked_on"])
        nodes.append(dict(id="run:assessment-%d" % d["n"], type="Assessment", ofExposure=x, forQuestion=q, governedBy=["clock:" + c["id"] for c in d["clocks"]],
                          minDaysSinceLastDose=(at - D(d["span"][1])).days, maxDaysSinceLastDose=(at - D(d["span"][0])).days))
        for c in d["clocks"]:
            clocks[c["id"]] = c
            for w in c["words"]:
                texts[w["evidence"]] = w["source"]
    for cid, c in clocks.items():
        k = b.clocks[cid]
        things |= {("thing:" + k["drug"], k["drug"]), ("thing:" + k["about"], k["about"])}
        nodes.append(dict(id="clock:" + cid, type=["FadeClock", "".join(w.capitalize() for w in c["category"].split())], drug="thing:" + k["drug"], about="thing:" + k["about"],
                          runsAtLeastDays=c["lower"], runsAtMostDays=c["upper"], learnedOn=c["known_from"], grade=c["grade"],
                          wasDerivedFrom=sorted({"evidence:" + w["evidence"] for w in c["words"]})))
    for rel, sid in texts.items():
        e = b.evidence(sid, rel)
        eff = e.get("effective")
        nodes.append(dict(id="evidence:" + rel, type="prov:Entity", source=sid, version=str(e["version"]), learnedOn=e["looked_at"][:10],
                          trueFrom="%s-%s-%s" % (eff[:4], eff[4:6], eff[6:]) if eff else None, sha256=digest(BRAIN / "evidence" / rel)))
    if ev["topic"]:
        things |= {("thing:" + t, t) for t in b.groups(ev["topic"])}
    for t, key in sorted(things):
        n = dict(id=t, type="Thing")
        if key and b.names[key].get("id"):
            n["sameAs"] = {"id": b.names[key]["id"]}
        nodes.append(n)
    if not ev["topic"]:
        nodes.append(dict(id="thing:unknown", type="Thing", label=ev["question"]["about"]))
    return {"@context": CONTEXT, "@graph": nodes}


def check_graph(g, ev):
    bad, by = [], {}
    for n in g["@graph"]:
        if n["id"] in by:
            bad.append("%s appears twice" % n["id"])
        by[n["id"]] = n
    kinds = {"".join(w.capitalize() for w in k.split()) for k in KINDS}
    for n in by.values():
        if "FadeClock" in n["type"] and len(kinds & set(n["type"])) != 1:
            bad.append("%s is not exactly one kind of clock" % n["id"])
        if n["type"] in ("Exposure", "ExposureWithNoRecordedStop") or "FadeClock" in n["type"] or n["type"] == "prov:Entity":
            if not n.get("learnedOn"):
                bad.append("%s does not say when it became known" % n["id"])
        for k in ("drug", "about", "ofExposure", "forQuestion", "governedBy", "wasDerivedFrom"):
            for v in ([n[k]] if isinstance(n.get(k), str) else n.get(k) or []):
                if v not in by:
                    bad.append("%s points at %s, which is not there" % (n["id"], v))
        if n["type"] == "Assessment":
            x, at = by[n["ofExposure"]], D(by[n["forQuestion"]]["askedOn"])
            if [n["minDaysSinceLastDose"], n["maxDaysSinceLastDose"]] != [(at - D(x["lastDoseNotAfter"])).days, (at - D(x["lastDoseNotBefore"])).days] or n["minDaysSinceLastDose"] < 0:
                bad.append("%s: the day count does not match the dates" % n["id"])
            for c in n["governedBy"]:
                if by[c]["learnedOn"] > by[n["forQuestion"]]["askedOn"]:
                    bad.append("%s uses %s before it was known" % (n["id"], c))
        if n["type"] == "prov:Entity" and digest(BRAIN / "evidence" / n["id"][9:]) != n["sha256"]:
            bad.append("%s is not the file that was read" % n["id"])
    if sum(n["type"] == "Assessment" for n in by.values()) != len(ev["drugs"]):
        bad.append("a drug was lost between stage 02 and here")
    return bad


# --- 04: reasoning ---
def zone(c, lo, hi):
    """Before `lower` a clock is running; from `upper` it is over; in between nobody can say. Only current, reviewed evidence may end one."""
    if hi < c["lower"]:
        return "running"
    if c["upper"] is not None and lo >= c["upper"]:
        return "over" if c["grade"] == "current" else "held back"
    return "may still run"


def by_enumeration(c, lo, hi):
    """The same question answered the slow way, one possible last dose at a time, so the two can be compared."""
    each = {"before" if n < c["lower"] else "after" if c["upper"] is not None and n >= c["upper"] else "between" for n in range(lo, hi + 1)}
    if each == {"before"}:
        return "running"
    if each == {"after"}:
        return "over" if c["grade"] == "current" else "held back"
    return "may still run"


def one_drug(d, asked):
    at = D(asked)
    first, last = D(d["span"][0]), D(d["span"][1])
    lo, hi = (at - last).days, (at - first).days
    r = dict(n=d["n"], name=d["name"], status=d["status"], days_since_last_dose=[lo, hi], clocks=[])
    for c in d["clocks"]:
        z, cat = zone(c, lo, hi), c["category"]
        if z == "running":
            v = {WASHOUT: VERDICTS[0], ESTIMATE: VERDICTS[1], WATCH: VERDICTS[2]}[cat]
        elif z == "over":
            v = {WASHOUT: MET, ESTIMATE: "ESTIMATE PASSED, NOTHING PROVEN", WATCH: "WATCH WINDOW ENDED"}[cat]
        else:
            v = "CANNOT TELL"
        r["clocks"].append(dict(id=c["id"], category=cat, zone=z, verdict=v, says=sentence(d, c, z, first, last, at), grade=c["grade"], grade_why=c["grade_why"], advice=c["advice"]))
    if r["clocks"]:
        r["verdict"] = min((c["verdict"] for c in r["clocks"]), key=VERDICTS.index)
    elif d["known_only_later"]:
        r["verdict"] = "NOTHING KNOWN YET"
        r["says"] = "The version on the shelf was posted on %s, after the day asked about. Earlier versions may have said the same, but none is saved here. This does not mean a washout is met." % d["newest_posted"]
    else:
        r["verdict"] = "NOTHING ON THE SHELF"
        r["says"] = "The shelf has no clock for %s and this question. That is a gap in the shelf, not a finding about the drug." % d["name"]
        if d["other_questions"]:
            r["says"] += " It does have one for %s and %s. If that is really what is being asked, that clock applies: see \"When a drug is missing\" in the second brain." % (d["name"], " and ".join(d["other_questions"]))
        if d["leads"]:
            r["says"] += " Saved text that mentions it and should be read: %s." % "; ".join(d["leads"])
    return r


def sentence(d, c, z, first, last, at):
    cat, lo_day = c["category"], first + c["lower"] * DAY
    by = at - c["upper"] * DAY if c["upper"] is not None else None
    if z == "held back":
        return "The time has passed, but this cannot be called over: %s." % {"draft": "nobody qualified has reviewed the clock as it now stands", "changed": "the source has changed since it was accepted", "stale": "the source has not been looked at in time"}.get(c["grade"], "the source has not been confirmed")
    if z == "over":
        return {WASHOUT: "The required washout is met: %d days have elapsed. That is all it says; it is not a finding that starting is safe." % c["upper"],
                ESTIMATE: "The upper end of the estimate has passed. No source set a waiting period, so none has been met, and nothing is proven.",
                WATCH: "The watch the label asks for has ended. The risk has not been shown to be over."}[cat]
    if c["grade"] != "current":  # a doubtful clock may warn; it may not promise a date
        head = "No stop is recorded, but it was taken on %s. " % first if d["status"] == "no stop recorded" else ""
        return head + {"running": {WASHOUT: "The required washout is not met.", ESTIMATE: "Likely still present or still acting.", WATCH: "The recommended watch is open."}[cat],
                       "may still run": "May still matter."}[z] + " No end date can be given while the evidence is graded %s." % c["grade"]
    if z == "running":
        if d["status"] == "taking now":
            return {WASHOUT: "Still being taken, so the required washout has not begun.", ESTIMATE: "Still being taken.", WATCH: "Still being taken, so the watch has not begun."}[cat]
        blank = "No stop is recorded, but it was taken on %s. " % first if d["status"] == "no stop recorded" else ""
        return blank + {WASHOUT: "The required washout is not met. The first day it could be is %s." % lo_day,
                        ESTIMATE: "Likely still present or still acting; the earliest the estimate could pass is %s. No source sets a waiting period, so this is information, not a bar." % lo_day,
                        WATCH: "The recommended watch is open until %s at the earliest." % lo_day}[cat]
    if c["upper"] is None:
        return "May still be acting. The source gives no end, so only new evidence can settle it, not more time."
    if d["status"] == "no stop recorded":
        return "No stop is recorded since %s. Ask whether it was stopped and the date of the last dose%s." % (
            first, "; %s or earlier would meet the required washout" % by if cat == WASHOUT else "")
    if first != last and first <= by:
        return "The last dose is not exact enough. Ask for the date%s." % (
            "; %s or earlier would meet the required washout" % by if cat == WASHOUT else "; %s or earlier would put it past the estimate, which still proves nothing" % by if cat == ESTIMATE
            else "; %s or earlier would mean the recommended watch has ended" % by)
    if cat == WASHOUT:
        return "The last dose is not exact enough. The required washout could be met as late as %s." % (last + c["upper"] * DAY)
    return "Inside the range where people differ; it could last until %s." % (last + c["upper"] * DAY)


def reason(ev):
    rows = [one_drug(d, ev["asked_on"]) for d in ev["drugs"]]
    v = min((r["verdict"] for r in rows), key=VERDICTS.index) if rows else "NOTHING ON THE SHELF"
    if v == MET and not ev["reviewed_by"]:
        v = UNREVIEWED
    if v in CLEARS and ev["not_yet_on_record"]:  # someone knows of a drug the review could not have seen
        v = UNREVIEWED
    return dict(asked_on=ev["asked_on"], question=ev["question"], verdict=v, reviewed_by=ev["reviewed_by"], drugs=rows, not_yet_on_record=ev["not_yet_on_record"])


def check_reasoning(v, ev, g):
    bad = []
    days = {n["id"]: (n["minDaysSinceLastDose"], n["maxDaysSinceLastDose"]) for n in g["@graph"] if n["type"] == "Assessment"}
    ids = lambda drugs: [(d["n"], [c["id"] for c in d["clocks"]]) for d in drugs]
    if ids(v["drugs"]) != ids(ev["drugs"]):
        return ["the verdicts do not cover the same drugs and clocks as the evidence"]
    for r, d in zip(v["drugs"], ev["drugs"]):
        for got, c in zip(r["clocks"], d["clocks"]):
            if got["zone"] != by_enumeration(c, *days["run:assessment-%d" % d["n"]]):
                bad.append("%s: two ways of counting disagree" % c["id"])
            if got["verdict"] in (VERDICTS[0], MET) and c["category"] != WASHOUT:
                bad.append("%s: washout words on something that is not a washout" % c["id"])
            if got["zone"] == "over" and (c["grade"] != "current" or d["status"] != "stopped"):
                bad.append("%s: called over without current evidence and a recorded stop" % c["id"])
    if v["verdict"] == MET and (not v["reviewed_by"] or any(r["verdict"] != MET for r in v["drugs"])):
        bad.append("called met without a review, or with a drug that is not met")
    return bad


# --- 05: known cases ---
INVENTORY = {"known.json": 15, "tricky.json": 28, "broken.json": 33}  # fewer than this and the test is not the test


def evaluate(b):
    """Every case in stages/05_evaluation/cases/, through the same functions, scored in two columns that are never added together."""
    rows = []
    for f in sorted((ROOT / "stages" / STAGES[4] / "cases").rglob("*.json")):
        for t in json.loads(f.read_text(encoding="utf-8")):
            broken = check_case(t["case"], D("9999-01-01")) or [n for n in [d["name"] for d in t["case"]["drugs"]] if b.several(n)] or b.several(t["case"]["question"]["about"], False)
            if broken:
                got = "REFUSED"
            else:
                g = t.get("evidence_grade", "current")
                ev = pick(t["case"], b, lambda cid, g=g: (g, "set by the test"))
                got = reason(ev)
                if check_graph(build_graph(ev, b), ev) or check_reasoning(got, ev, build_graph(ev, b)):
                    got = dict(verdict="ITS OWN CHECKS FAILED")
                got = got["verdict"]
            kind = "right" if got == t["expect"] else "overclaim" if got in CLEARS else "underclaim" if got == "CANNOT TELL" else "wrong"
            rows.append(dict(id=t["id"], file=f.name, story=t["story"], expect=t["expect"], got=got, result=kind))
    return rows + drills(b)


def drills(b):
    """Damage a throwaway copy of the shelf in each way it can go wrong, and see whether the real grading notices."""
    rows = []
    cid, sid = "fluoxetine-maoi", "prozac-label"
    c, pin = b.clocks[cid], b.pins[sid]
    sec = c["words"][0]["section"]

    def shelf(tmp, harm):
        base = Path(tmp) / harm.replace(" ", "-")
        shutil.copytree(BRAIN, base)
        day = b.evidence(sid)["looked_at"][:10]
        e, clock = b.evidence(sid), base / "clocks" / (cid + ".md")
        row = dict(at=day + "T00:00:00Z", source=sid, result="new", version=pin["version"], evidence=pin["evidence"], sha256=pin["sha256"])
        log, today = [row], D(day)
        if harm in ("section changed", "section gone"):
            if harm == "section gone":
                del e["sections"][sec]
            else:
                e["sections"][sec]["text"] += " Wait longer in liver disease."
                e["sections"][sec]["sha256"] = "changed"
            rel = sid + "/drill.json"
            (base / "evidence" / rel).write_text(json.dumps(e), encoding="utf-8")
            log.append(dict(row, evidence=rel, sha256=digest(base / "evidence" / rel)))
        elif harm == "newer version unread":
            log.append(dict(row, result="behind"))
        elif harm == "last look failed":
            log.append(dict(row, result="unreachable"))
        elif harm == "not looked at in time":
            today += DAY * (int(b.sources[sid]["refresh_days"]) + 1)
        elif harm == "saved text edited":
            e["sections"][sec]["text"] += " Never mind."
            e["sections"][sec]["sha256"] = hashlib.sha256(re.sub(r"\s+", " ", e["sections"][sec]["text"]).strip().encode()).hexdigest()
            (base / "evidence" / pin["evidence"]).write_text(json.dumps(e), encoding="utf-8")
        (base / "evidence" / "log.jsonl").write_text("\n".join(json.dumps(x) for x in log) + "\n", encoding="utf-8")
        reviews = dict(b.reviews, **{cid: dict(by="drill", on=day, why="drill", fingerprint=b.fingerprint(cid))})
        if harm == "never reviewed":
            del reviews[cid]
        (base / "reviews.json").write_text(json.dumps(reviews), encoding="utf-8")
        if harm == "clock edited after review":
            t = clock.read_text(encoding="utf-8")
            clock.write_text(re.sub(r"(lower|upper)_days: \d+", r"\1_days: 7", t), encoding="utf-8")
        return Brain(today, base)

    with tempfile.TemporaryDirectory() as tmp:
        for harm, late, early in (("nothing wrong", MET, VERDICTS[0]), ("last look failed", MET, VERDICTS[0]), ("section changed", "CANNOT TELL", VERDICTS[0]),
                                  ("section gone", "CANNOT TELL", VERDICTS[0]), ("newer version unread", "CANNOT TELL", VERDICTS[0]), ("not looked at in time", "CANNOT TELL", VERDICTS[0]),
                                  ("never reviewed", "CANNOT TELL", VERDICTS[0]), ("clock edited after review", "CANNOT TELL", "CANNOT TELL"), ("saved text edited", "REFUSED", "REFUSED")):
            s = shelf(tmp, harm)
            damaged = [p for p in s.problems() if pin["evidence"] in p]
            for days, want in ((c["upper"], late), (c["lower"] - 1, early)):
                at = D(c["known_from"]) + 400 * DAY
                last = str(at - days * DAY)
                case = dict(asked_on=str(at), question=dict(kind="start", about="phenelzine"), reviewed_by="drill", reviewed_on=str(at),
                            drugs=[dict(name="fluoxetine", status="stopped", last_dose=[last, last], says="drill")])
                got = "REFUSED" if damaged else reason(pick(case, s))["verdict"]
                rows.append(dict(id="drill: %s, day %d" % (harm, days), file="drills", story=harm, expect=want, got=got,
                                 result="right" if got == want else "overclaim" if got in CLEARS else "underclaim" if got == "CANNOT TELL" else "wrong"))
    return rows


# --- 06: answer ---
MARK = "<!-- Everything below is written by the script. Do not edit it. -->"
BANNED = re.compile(r"\b(cleared|clear to|in the clear|no longer matters?|no risk|risk[- ]free|out of (?:his|her|their|your|the) system|completely gone|all clear|go ahead|(?:is|are|be) (?:plenty|fine|enough)|(?:fine|ok|okay) to|can (?:now )?(?:be )?start(?:ed)?)\b", re.I)
SAFE = re.compile(r"(?<!not )(?<!not shown to be )(?<!not mean it is )(?<!not a finding that starting is )(?<!not proof that it is )(?<!not mean starting is )\bsafe\b", re.I)
TODO = "{Two or three plain sentences for the person who asked. Use the verdict's own words.}"


def facts(v, ev, b):
    kind = "Starting" if v["question"]["kind"] == "start" else "Watching for"
    L = [MARK, "", "## %s %s, asked %s: %s" % (kind, v["question"]["about"], v["asked_on"], v["verdict"]), ""]
    if v["verdict"] == UNREVIEWED:
        L += ["Every clock on this list has run out, but the list of past drugs has not been confirmed as complete, or a drug was added to it later. Until someone confirms the whole list, the question stays open.", ""]
    ask = []
    known = [r for r in v["drugs"] if r["clocks"]]
    for r in sorted(known, key=lambda r: VERDICTS.index(r["verdict"])):
        a, z = r["days_since_last_dose"]
        L += ["### %s: %s" % (r["name"], r["verdict"]), "", "Record says: \"%s\" Last dose %s days before the question." % (
            next(d["says"] for d in ev["drugs"] if d["n"] == r["n"]), a if a == z else "%d to %d" % (a, z)), ""]
        for c in r["clocks"]:
            label = b.names[b.clocks[c["id"]]["about"]].get("label", c["id"])
            L.append("- **%s** (%s). %s" % (label[0].upper() + label[1:], c["category"], c["says"]))
            if c["advice"] and c["zone"] != "over":
                L.append("  - Meanwhile: " + c["advice"])
            L.append("  - Evidence **%s**: %s. [Open the clock](../../../../second-brain/clocks/%s.md)" % (c["grade"], c["grade_why"], c["id"]))
            if "Ask " in c["says"]:
                ask.append("%s: %s" % (r["name"], c["says"]))
        L.append("")
    rest = [r for r in v["drugs"] if not r["clocks"]]
    if rest or v["not_yet_on_record"]:
        L += ["## Not covered", ""] + ["- **%s**: %s. %s" % (r["name"], r["verdict"], r["says"]) for r in rest]
        L += ["- **%s**: not on record yet on %s, so not judged." % (x, v["asked_on"]) for x in v["not_yet_on_record"]] + [""]
    if ask:
        L += ["## What would settle it", ""] + ["- " + a for a in ask] + [""]
    L += ["## Limits", "", "- This looks only at whether a stopped drug still matters to this one question. It does not check doses, kidneys, allergies, or drugs taken together.",
          "- Elapsed time is not proof of safety. A research method, not medical advice; it has not been tested on real patients.", ""]
    return "\n".join(L)


def check_answer(text, want, v):
    bad = []
    head, _, tail = text.partition(MARK)
    if (MARK + tail).strip() != want.strip():
        bad.append("the script's part was edited. Delete answer.md and run stage 06 again")
    if TODO in head or len(head.split()) < 12:
        bad.append("the short answer at the top is still to be written")
    if v["verdict"].lower() not in head.lower():
        bad.append("the short answer does not use the verdict: %s" % v["verdict"])
    must = [r["name"] for r in v["drugs"] if not r["clocks"] or r["verdict"] == v["verdict"]] + v["not_yet_on_record"]
    quiet = [n for n in must if re.split(r"[^\w'-]", n.lower())[0] not in head.lower()]
    if quiet:
        bad.append("the short answer leaves out %s, which decides the answer or was not covered" % ", ".join(quiet))
    hit = BANNED.search(head) or SAFE.search(head)
    if hit:
        bad.append("the short answer says %r, which time alone never shows" % hit.group(0))
    met = {r["name"].lower() for r in v["drugs"] if r["verdict"] == MET}
    for s in re.split(r"(?<=[.!?])\s+", head):
        if v["verdict"] != MET and re.search(r"washouts? (?:is|are|has been|have been|was|were)? ?(?:now )?met\b", s.replace(UNREVIEWED, ""), re.I):
            named = {r["name"].lower() for r in v["drugs"] if r["name"].lower() in s.lower()}
            if not named or named - met or re.search(r"\b(all|every|everyone|everything|overall|any)\b", s, re.I):
                bad.append("the short answer says a washout is met without naming only drugs whose washout is met: %r" % s.strip()[:90])
    return bad


# --- running ---
def once(pairs):
    """A field written twice is a contradiction, and JSON would silently keep the last."""
    twice = {k for k, _ in pairs if sum(k == x for x, _ in pairs) > 1}
    if twice:
        raise ValueError("written twice: " + ", ".join(sorted(twice)))
    return dict(pairs)


def stage(n, run, b, offline):
    unpass(n, run)
    if n == 1:
        p = out(1, run) / FILES[0]
        if not p.exists():
            raise Stop("no case yet. Run: python3 _tools/icm.py new %s" % run)
        try:
            case = json.loads(p.read_text(encoding="utf-8"), object_pairs_hook=once)
        except ValueError as e:
            raise Stop("case.json is not valid JSON: %s" % e)
        finish(1, run, check_case(case, b.today), "%d drugs, question dated %s." % (len(case.get("drugs", [])), case.get("asked_on")))
    elif n == 2:
        case = load(1, run)
        wanted = sorted({w["source"] for d in pick(case, b)["drugs"] for c in d["clocks"] for w in c["words"]})
        looked = [] if offline else [r for r in (b.look(s) for s in wanted if not b.looked_today(s)) if r]
        for r in looked:
            print("  looked at %s: %s" % (r["source"], r["result"]))
        index(b)
        ev = pick(case, b)
        save(2, run, ev)
        gaps = [d["name"] for d in ev["drugs"] if not d["clocks"]]
        finish(2, run, check_evidence(ev, case, b), "%d clocks from %d sources%s.%s" % (sum(len(d["clocks"]) for d in ev["drugs"]), len(wanted),
               ", offline" if offline else "", " Nothing on the shelf for: %s." % ", ".join(gaps) if gaps else ""))
    elif n == 3:
        ev = still(run, b)
        g = build_graph(ev, b)
        save(3, run, g)
        finish(3, run, check_graph(g, ev), "%d nodes." % len(g["@graph"]))
    elif n == 4:
        g, ev = load(3, run), still(run, b)
        v = reason(ev)
        save(4, run, v)
        finish(4, run, check_reasoning(v, ev, g), v["verdict"] + ".")
    elif n == 5:
        still(run, b), load(4, run)
        before = tree()
        rows = evaluate(b)
        short = [f for f, n in INVENTORY.items() if sum(r["file"] == f for r in rows) < n]
        count = {k: sum(r["result"] == k for r in rows) for k in ("right", "overclaim", "underclaim", "wrong")}
        save(5, run, dict(cases=len(rows), **count, misses=[r for r in rows if r["result"] != "right"]))
        bad = ["%s: expected %s, got %s (%s)" % (r["id"], r["expect"], r["got"], r["result"]) for r in rows if r["result"] != "right"]
        bad += ["%s has lost cases; restore it" % f for f in short]
        if before != tree():
            bad.append("the cases changed during the run")
        finish(5, run, bad if rows else ["no cases"], "%d of %d known cases right, %d overclaims, %d underclaims." % (count["right"], len(rows), count["overclaim"], count["underclaim"]))
    else:
        load(5, run)
        v, ev = load(4, run), still(run, b)
        want, p = facts(v, ev, b), out(6, run) / FILES[5]
        if not p.exists():
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text("# Answer: %s\n\n**In short.** %s\n\n%s" % (run, TODO, want), encoding="utf-8")
            print("06_answer drafted. Write the short answer at the top of %s, then run: python3 _tools/icm.py 06 %s" % (p.relative_to(ROOT), run))
            return
        text = p.read_text(encoding="utf-8")
        head, _, tail = text.partition(MARK)
        if (MARK + tail).strip() != want.strip():  # the facts are the script's: write them again
            titles = lambda x: re.findall(r"^##+ .*$", x, re.M)
            if titles(tail) != titles(want):
                head = "# Answer: %s\n\n**In short.** %s\n\n" % (run, TODO)
            p.write_text(head + want, encoding="utf-8")
            print("  the facts below the line were written again; read your short answer against them")
        finish(6, run, check_answer(p.read_text(encoding="utf-8"), want, v), v["verdict"] + ".")


def tree():
    return {str(f): digest(f) for f in (ROOT / "stages" / STAGES[4] / "cases").rglob("*.json")}


def status(run=None):
    runs = [run] if run else sorted({p.name for s in STAGES for p in (ROOT / "stages" / s / "output").glob("*") if p.is_dir()})
    if not runs:
        print("no runs yet")
    for r in runs:
        print(r)
        for n in range(1, 7):
            c, p = out(n, r) / "check.md", out(n, r) / FILES[n - 1]
            said = c.read_text(encoding="utf-8").splitlines()[0] if c.exists() else "waiting for its check" if p.exists() else "not started"
            if c.exists() and digest(p) not in c.read_text(encoding="utf-8"):
                said = "edited since its check; run it again"
            print("  %-14s %s" % (STAGES[n - 1], said))


def links():
    bad, n = [], 0
    for f in sorted(ROOT.rglob("*.md")):
        if any(x.startswith((".", "_templates")) for x in f.relative_to(ROOT).parts):
            continue
        fence, inputs = False, False
        for line in f.read_text(encoding="utf-8").splitlines():
            if line.startswith("```"):
                fence = not fence
            if line.startswith("#"):
                inputs = line.strip("# ").lower() == "inputs"
            if fence:
                continue
            for t in re.findall(r"\]\(([^)\s]+)\)", line) + (re.findall(r"`([^`\s]+)`", line) if inputs and line.startswith("-") else []):
                if re.match(r"[a-z]+:|#", t) or "RUN" in t:
                    continue
                n += 1
                if not (f.parent / t.split("#")[0]).exists():
                    bad.append("%s: %s" % (f.relative_to(ROOT), t))
    print("\n".join(bad + ["%d links and inputs, %d broken" % (n, len(bad))]))
    return not bad


def main():
    a = sys.argv[1:]
    offline = "--offline" in a
    a = [x for x in a if x != "--offline"]
    today = None
    if "--today" in a:
        i = a.index("--today")
        today = D(a[i + 1])
        del a[i:i + 2]
    if not a or a[0] in ("-h", "--help"):
        sys.exit(__doc__)
    cmd, run = a[0], a[1] if len(a) > 1 else None
    if cmd == "links":
        sys.exit(0 if links() else 1)
    if cmd == "status":
        return status(run)
    if not run or not re.fullmatch(r"[\w-]{1,60}", run) or cmd not in ("new", "go") + tuple("%02d" % n for n in range(1, 7)):
        sys.exit("Give a command and a short run name of letters, digits and dashes.\n" + __doc__)
    if cmd == "new":
        p = out(1, run) / FILES[0]
        if p.exists():
            sys.exit("%s already exists" % p.relative_to(ROOT))
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text((ROOT / "_templates" / "case.json").read_text(encoding="utf-8"), encoding="utf-8")
        return print("Fill in %s, then run: python3 _tools/icm.py 01 %s" % (p.relative_to(ROOT), run))
    unpass(1 if cmd == "go" else int(cmd), run)  # before anything that could crash
    b = Brain(today)
    try:
        for n in (range(1, 7) if cmd == "go" else [int(cmd)]):
            stage(n, run, b, offline)
    except Stop as e:
        sys.exit("STOP. %s" % e)


if __name__ == "__main__":
    main()
