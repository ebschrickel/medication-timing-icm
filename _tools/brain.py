#!/usr/bin/env python3
"""The second brain: look at the live sources, grade every clock, and say where the latest of everything is.

    python3 _tools/brain.py                       grade what is on the shelf, rewrite second-brain/_index.md
    python3 _tools/brain.py refresh [ID ...]      look at the live sources that are due (or the ones named; --all for every one)
    python3 _tools/brain.py papers                look for new papers on the clocks whose evidence is still open
    python3 _tools/brain.py find NAME             the official labels for a drug, to start a new source
    python3 _tools/brain.py diff ID               show what changed since the version a person accepted
    python3 _tools/brain.py accept ID --by "who" --why "what they checked"
    python3 _tools/brain.py reviewed CLOCK --by "who" --why "what they checked"
        accept, for a changed source, and reviewed, always: a person's decision, never an agent's. A new source's first version: anyone,
        and the tool refuses it unless every quoted sentence is really in it.

Standard library only. Add --today YYYY-MM-DD to replay a day.
One rule runs through it: old or changed evidence can still warn. It can never clear.
"""
import datetime as dt
import difflib
import hashlib
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BRAIN = ROOT / "second-brain"
WORDS = re.compile(r'^- `([\w-]+)` > ([\w-]+): "(.+)"\s*$', re.M)
# the label sections where timing rules live: their full text is kept, the rest only as fingerprints
TIMING = {"boxed_warning", "contraindications", "warnings", "warnings_and_cautions", "precautions", "drug_interactions", "dosage_and_administration", "clinical_pharmacology", "pharmacokinetics"}
FORMS = re.compile(r"(tab|cap|oral|daily|once|twice|weekly|monthly|extended|immediate|delayed|release|solution|inject|infusion|patch|dose|mcg|every|generic|brand|extract|pill|liquid|strength|milligram|hydrochlor|sodium|mouth|injection|taken|needed|with|week|days|month|hour|bedtime|morning|evening|night|food|water|last|for )")
KINDS = ("established washout", "estimated persistence", "surveillance window")


def flat(s):
    return re.sub(r"\s+", " ", s).strip()


def sha(s):
    return hashlib.sha256(flat(s).encode()).hexdigest()


def front(path):
    text = path.read_text(encoding="utf-8")
    end = text.find("\n---", 3)
    d = {}
    for line in text[3:end].splitlines():
        m = re.match(r"^(\w+):\s*(.*)$", line)
        if m:
            d[m.group(1)] = m.group(2).strip()
    return d, text[end + 4:]


class Brain:
    def __init__(self, today=None, base=BRAIN):
        self.base = Path(base)
        self.today = today or dt.datetime.now(dt.timezone.utc).date()  # the log is in UTC, so "today" is too
        self.names = json.loads((self.base / "names.json").read_text(encoding="utf-8"))
        self.sources = {f.stem: front(f)[0] for f in sorted((self.base / "sources").glob("*.md"))}
        self.clocks, self.unreadable = {}, []
        for f in sorted((self.base / "clocks").glob("*.md")):
            d, body = front(f)
            if not {"drug", "about", "category", "known_from", "advice"} <= set(d) or not d.get("lower_days", "").isdigit() or not re.fullmatch(r"\d+|none", d.get("upper_days", "")):
                self.unreadable.append("clocks/%s: not filled in yet. It needs every field of _templates/clock.md, with whole numbers of days" % f.name)
                continue
            d.update(id=f.stem, file=f, words=[dict(source=a, section=b, quote=c) for a, b, c in WORDS.findall(body)],
                     lower=int(d["lower_days"]), upper=None if d["upper_days"] == "none" else int(d["upper_days"]))
            self.clocks[f.stem] = d
        self.reviews = json.loads((self.base / "reviews.json").read_text(encoding="utf-8"))
        self.pins = json.loads((self.base / "pins.json").read_text(encoding="utf-8"))
        log = self.base / "evidence" / "log.jsonl"
        self.log = [json.loads(x) for x in log.read_text(encoding="utf-8").splitlines() if x] if log.exists() else []

    # --- names ---
    def name(self, said):
        """The shelf's name for a drug or topic, or None if the shelf has never heard of it."""
        found = self.names_in(said)
        return found[0] if len(found) == 1 else None

    def names_in(self, said):
        """Every shelf name in what was said, so "fluoxetine 40 mg" and "phenelzine (Nardil)" are understood. Two different ones is a question for a person."""
        s = flat(said).lower().replace("\u2019", "'")
        known = {key: [x.lower() for x in [key, d.get("label", key)] + d.get("also", [])] for key, d in self.names.items()}
        exact = [k for k, v in known.items() if s in v]
        return exact or [k for k, v in known.items() if any(re.search(r"(?<![^\W\d])%s(?![^\W\d])" % re.escape(x), s) for x in v)]

    def several(self, said, drug=True):
        """The separate drugs in one entry, if there is more than one. A second drug must never vanish behind the first."""
        s = flat(said).lower().replace("\u2019", "'")
        if any(s == x.lower() for key, d in self.names.items() for x in [key, d.get("label", key)] + d.get("also", [])):
            return []
        parts = [p.strip(" ()") for p in re.split(r"[/+&;,]|\b(?:and|or|plus|with|then)\b", s)]
        parts = [p for p in parts if re.match(r"[a-z]{3}", p) and not FORMS.match(p)]
        shelf = self.names_in(said)
        if len(shelf) > 1 or len({self.name(p) or p for p in parts}) > 1:
            return shelf if len(shelf) > 1 else parts
        if shelf and drug:  # one drug recognised: every other word must be explained, or it may be a second drug, misspelled
            for x in sorted([shelf[0], self.names[shelf[0]].get("label", "")] + self.names[shelf[0]].get("also", []), key=len, reverse=True):
                s = s.replace(x.lower(), " ") if x else s
            left = [x for x in re.findall(r"[^\W\d_]{4,}", s) if not FORMS.match(x)]
            return shelf + left if left else []
        return []

    def leads(self, said, topic):
        """Saved label text that names a drug the shelf has no clock for. A lead to read, never an answer."""
        near = {w["source"] for c in self.clocks.values() if topic and (c["drug"] == topic or c["about"] in self.groups(topic)) for w in c["words"]}
        word = re.compile(r"\b%s\b" % re.escape(re.split(r"[^\w'-]", flat(said).lower())[0] or "?"))
        return ["%s, %s" % (s, k.replace("_", " ")) for s in sorted(near) for k, v in (self.evidence(s) or {"sections": {}})["sections"].items() if word.search(v.get("text", "").lower())]

    def groups(self, key):
        return {key} | {k for k, d in self.names.items() if key in d.get("members", [])}

    # --- evidence on disk ---
    def evidence(self, sid, rel=None):
        rel = rel or self.pins.get(sid, {}).get("evidence")
        p = self.base / "evidence" / rel if rel else None
        return json.loads(p.read_text(encoding="utf-8")) if p and p.exists() else None

    def watched(self, sid):
        return sorted({w["section"] for c in self.clocks.values() for w in c["words"] if w["source"] == sid})

    def digest(self, rel):
        return hashlib.sha256((self.base / "evidence" / rel).read_bytes()).hexdigest()

    def fingerprint(self, cid):
        """Everything about a clock that a reviewer approved, which drugs it speaks for, and how often its sources must be looked at. Change any of it and the approval no longer counts."""
        c = self.clocks[cid]
        ends = [c["drug"], c["about"]] + sorted(self.names.get(c["about"], {}).get("members", []))
        who = [[k, sorted(self.names.get(k, {}).items())] for k in ends]
        rests = [[s, sorted((k, v) for k, v in self.sources.get(s, {}).items() if k in ("kind", "set_id", "pmid", "refresh_days"))] for s in sorted({w["source"] for w in c["words"]})]
        return sha(json.dumps([who, rests] + [c[k] for k in ("drug", "about", "category", "lower", "upper", "known_from", "advice", "words")]))[:16]

    def first_posted(self, sid):
        """The day the first version we ever accepted was posted."""
        pin = self.pins.get(sid)
        while pin and pin.get("before"):
            pin = pin["before"]
        posted = (self.evidence(sid, pin["evidence"]) or {}).get("posted") if pin else None
        return dt.datetime.strptime(posted, "%b %d, %Y").date() if posted else None

    # --- grades ---
    def source_state(self, sid):
        """current / changed / stale / cannot tell, and why, in words that can go straight into an answer."""
        s, pin = self.sources.get(sid), self.evidence(sid)
        if s is None:
            return "cannot tell", "there is no such source on the shelf"
        if pin is None:
            return "cannot tell", "no version of it has been accepted yet"
        if s["kind"] == "fixed":
            return "current", "a dated document that will not change; read on %s" % pin["looked_at"][:10]
        looks = [x for x in self.log if x["source"] == sid and x["at"][:10] <= str(self.today)]
        good = [x for x in looks if x["result"] in ("same", "new", "behind")]
        if not good:
            return "cannot tell", "it has never been reached"
        last = good[-1]
        failed = " (a look on %s failed)" % looks[-1]["at"][:10] if looks[-1]["result"] == "unreachable" else ""
        if last["result"] == "behind":
            return "changed", "a newer version was posted and its text could not be read yet" + failed
        now = self.evidence(sid, last["evidence"])
        moved = [k for k in self.watched(sid) if now["sections"].get(k, {}).get("sha256") != pin["sections"].get(k, {}).get("sha256")]
        if moved:
            return "changed", "%s changed in version %s, and nobody has accepted it yet" % (", ".join(moved), now["version"]) + failed
        age = (self.today - dt.date.fromisoformat(last["at"][:10])).days
        if age > int(s["refresh_days"]):
            return "stale", "last confirmed %s, %d days ago; the limit is %s" % (last["at"][:10], age, s["refresh_days"]) + failed
        return "current", "confirmed %s against version %s" % (last["at"][:10], now["version"]) + failed

    def clock_state(self, cid):
        c = self.clocks[cid]
        states = {w["source"]: self.source_state(w["source"]) for w in c["words"]}
        for g in ("cannot tell", "changed", "stale"):
            bad = ["%s: %s" % (s, why) for s, (x, why) in states.items() if x == g]
            if bad:
                return g, "; ".join(bad)
        r = self.reviews.get(cid)
        if not r:
            return "draft", "nobody qualified has reviewed this clock"
        if r["fingerprint"] != self.fingerprint(cid):
            return "draft", "it was edited after its review on %s" % r["on"]
        return "current", "; ".join("%s: %s" % (s, why) for s, (_, why) in states.items())

    def problems(self):
        """What makes the shelf unusable, as opposed to merely old."""
        out = list(self.unreadable)
        owner = {}
        for key, d in self.names.items():
            for x in {flat(x).lower() for x in [key, d.get("label", key)] + d.get("also", [])}:
                if x in owner:
                    out.append("names.json: %r is both %s and %s" % (x, owner[x], key))
                owner[x] = key
        for cid, c in self.clocks.items():
            if c["category"] not in KINDS:
                out.append("%s: category must be exactly one of: %s" % (cid, ", ".join(KINDS)))
            if self.name(c["drug"]) != c["drug"] or self.name(c["about"]) != c["about"]:
                out.append("%s: drug or about is not in names.json" % cid)
            if c["category"] == KINDS[0] and c["upper"] is None:
                out.append("%s: an established washout needs an end" % cid)
            if not c["words"]:
                out.append("%s: rests on no quoted words" % cid)
            for w in c["words"]:
                e = self.evidence(w["source"])
                if len(w["quote"].split()) < 5:
                    out.append("%s: too short a quote to rest on: %s" % (cid, w["quote"]))
                if w["source"] not in self.sources:
                    out.append("%s: cites %s, which is not on the shelf" % (cid, w["source"]))
                elif e and flat(w["quote"]) not in flat(e["sections"].get(w["section"], {}).get("text", "")):
                    out.append("%s: these words are not in the accepted %s: %s" % (cid, w["source"], w["quote"]))
            first = max([d for d in (self.first_posted(w["source"]) for w in c["words"]) if d] or [dt.date.min])
            if dt.date.fromisoformat(c["known_from"]) < first and not c.get("known_from_why"):
                out.append("%s: known_from is earlier than its youngest source, posted %s, and known_from_why does not say how that can be" % (cid, first))
        for x in [dict(x, evidence=x["evidence"], sha256=x["sha256"]) for x in list(self.pins.values()) + [r for r in self.log if r.get("evidence")]]:
            if not (self.base / "evidence" / x["evidence"]).exists() or self.digest(x["evidence"]) != x["sha256"]:
                out.append("%s is missing or was edited after it was saved" % x["evidence"])
        for sid in self.sources:
            for f in sorted((self.base / "evidence" / sid).glob("*.json")):
                for k, v in json.loads(f.read_text(encoding="utf-8"))["sections"].items():
                    if "text" in v and sha(v["text"]) != v["sha256"]:
                        out.append("%s: %s was edited after it was saved" % (f.name, k))
        return sorted(set(out))

    # --- looking ---
    def look(self, sid):
        """One look at a live source. Appends to the log, saves new evidence, never touches a pin or a clock."""
        s = self.sources[sid]
        if s["kind"] == "fixed":
            return None
        row = dict(at=dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), source=sid)
        try:
            e = LOOK[s["kind"]](s, self.watched(sid), [w["quote"] for c in self.clocks.values() for w in c["words"] if w["source"] == sid])
            behind = e.pop("behind", None)
            rel = "%s/%s_%s.json" % (sid, re.sub(r"[^\w.-]", "-", str(e["version"])), sha("".join(k + v["sha256"] + "text" * ("text" in v) for k, v in sorted(e["sections"].items())))[:8])
            p = self.base / "evidence" / rel
            new = not p.exists()
            if new:
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(json.dumps(dict(source=sid, looked_at=row["at"], **e), indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
            row.update(result="behind" if behind else "new" if new else "same", version=str(e["version"]), evidence=rel, sha256=self.digest(rel))
            if behind:
                row["why"] = behind
        except Exception as x:  # any failure is the same fact: we could not look
            row.update(result="unreachable", why="%s: %s" % (type(x).__name__, str(x)[:160]))
        self.log.append(row)
        with (self.base / "evidence" / "log.jsonl").open("a", encoding="utf-8") as f:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
        return row

    def looked_today(self, sid):
        """A failed look does not count: the next run tries again."""
        return any(x["source"] == sid and x["at"][:10] == str(self.today) and x["result"] != "unreachable" for x in self.log)

    def due(self):
        return [s for s, d in self.sources.items() if d["kind"] != "fixed" and self.source_state(s)[0] != "current"]


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "medication-timing-icm"})
    for wait in (2, 5, None):
        try:
            with urllib.request.urlopen(req, timeout=40) as r:
                return r.read().decode("utf-8")
        except urllib.error.HTTPError as e:
            if e.code != 429 or wait is None:
                raise
            time.sleep(wait)


def look_label(s, watched, quotes):
    """DailyMed says which version is newest; openFDA serves the same label's text in named sections."""
    hist = json.loads(fetch("https://dailymed.nlm.nih.gov/dailymed/services/v2/spls/%s/history.json" % s["set_id"]))["data"]["history"]
    newest = max(hist, key=lambda h: h["spl_version"])
    r = json.loads(fetch("https://api.fda.gov/drug/label.json?limit=1&search=set_id:%22" + s["set_id"] + "%22"))["results"][0]
    text = {k: " ".join(v) for k, v in r.items() if isinstance(v, list) and all(isinstance(x, str) for x in v) and not k.endswith("_table")}
    posted = {h["spl_version"]: h["published_date"] for h in hist}.get(int(r["version"]))
    e = dict(version=r["version"], effective=r["effective_time"], posted=posted,
             sections={k: dict(sha256=sha(v), **({"text": v} if k in TIMING or k in watched else {})) for k, v in sorted(text.items())})
    if int(r["version"]) < newest["spl_version"]:
        e["behind"] = "DailyMed has version %s, posted %s; the text service still has %s" % (newest["spl_version"], newest["published_date"], r["version"])
    return e


def look_pubmed(s, watched, quotes):
    """The abstract's quoted sentences, a fingerprint of the rest (abstracts are not ours to republish), and whether the paper has been retracted, corrected or questioned since."""
    a = ET.fromstring(fetch("https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi?db=pubmed&retmode=xml&id=" + s["pmid"])).find("PubmedArticle")
    abstract = " ".join("".join(x.itertext()) for x in a.iter("AbstractText"))
    flags = sorted({x.text for x in a.iter("PublicationType") if x.text and "etract" in x.text}
                   | {x.get("RefType") for x in a.iter("CommentsCorrections") if re.match("Retraction|Erratum|ExpressionOfConcern|Update|Corrected", x.get("RefType", ""))})
    kept = [x for x in re.split(r"(?<=[.;]) (?=[A-Z])", flat(abstract)) if any(flat(q) in x or x in flat(q) for q in quotes)]
    abstract = " ".join(kept) + " [The whole abstract is on PubMed. Its fingerprint on this look: %s]" % sha(abstract)[:16]
    status = "; ".join(flags) or "no retraction, correction or concern on record"
    time.sleep(0.4)
    return dict(version=s["pmid"], effective=None, posted=None, sections={k: dict(sha256=sha(v), text=v) for k, v in (("abstract", abstract), ("status", status))})


def look_papers(b):
    """New papers are leads for a person to read. They never change a clock or a grade by themselves."""
    p = b.base / "evidence" / "papers.json"
    seen = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
    for cid, c in b.clocks.items():
        if not c.get("search"):
            continue
        r = json.loads(fetch("https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi?db=pubmed&retmode=json&retmax=500&term=" + urllib.parse.quote(c["search"])))["esearchresult"]
        old = seen.get(cid, {})
        same = old.get("search") == c["search"]
        new = [x for x in r["idlist"] if same and x not in old["ids"]]
        seen[cid] = dict(search=c["search"], since=old["since"] if same else str(b.today), looked=str(b.today), ids=sorted(set(r["idlist"]) | set(old["ids"] if same else [])),
                         unread=(old["unread"] if same else []) + new)
        print("%-24s %d papers, %d new" % (cid, len(r["idlist"]), len(new)))
        time.sleep(0.4)
    p.write_text(json.dumps(seen, indent=1) + "\n", encoding="utf-8")


LOOK = {"label": look_label, "pubmed": look_pubmed}


def index(b):
    """second-brain/_index.md: the one page that says where the latest of everything is, and what needs doing."""
    L = ["# Where the latest is, as of %s" % b.today, "",
         "Written by `_tools/brain.py`. Do not edit: it is rebuilt every time.", "",
         "Find the drug, open the one file. **current** means the source was looked at in time and still says the same.",
         "Anything else can still warn, but cannot clear a drug until it is dealt with.", "",
         "| Stopped drug | Question about | Clock | Kind | Days | Grade |", "|---|---|---|---|---|---|"]
    todo, glance = [], []
    for cid, c in b.clocks.items():
        g, why = b.clock_state(cid)
        span = str(c["lower"]) if c["lower"] == c["upper"] else "%d to %s" % (c["lower"], c["upper"] if c["upper"] else "no known end")
        if g == "draft":
            todo.append("**Someone qualified** reads [%s](clocks/%s.md), then signs it with `python3 _tools/brain.py reviewed %s`. Until then it can warn but not clear." % (cid, cid, cid))
        L.append("| %s | %s | [%s](clocks/%s.md) | %s | %s | **%s** |" % (c["drug"], b.names[c["about"]].get("label", c["about"]), cid, cid, c["category"], span, g))
    L += ["", "## The sources under them", "", "| Source | Grade | Why | Latest saved text |", "|---|---|---|---|"]
    for sid in b.sources:
        g, why = b.source_state(sid)
        seen = [x for x in b.log if x["source"] == sid and x.get("evidence")]
        rel = seen[-1]["evidence"] if seen else b.pins.get(sid, {}).get("evidence")
        L.append("| [%s](sources/%s.md) | **%s** | %s | %s |" % (sid, sid, g, why, "[open](evidence/%s)" % rel if rel else "none"))
        if g == "changed":
            todo.append("**A person** reads `python3 _tools/brain.py diff %s`, fixes the clock if the rule moved, then accepts it." % sid)
        elif sid not in b.pins and seen:
            todo.append("New source: check the quoted words in the saved text, then `python3 _tools/brain.py accept %s --by ... --why ...`." % sid)
        elif g != "current":
            todo.append("Run `python3 _tools/brain.py refresh %s`." % sid)
        if seen and sid in b.pins:
            a, z = b.evidence(sid)["sections"], b.evidence(sid, rel)["sections"]
            other = [k for k in sorted(set(a) | set(z)) if k not in b.watched(sid) and a.get(k, {}).get("sha256") != z.get(k, {}).get("sha256")]
            if other:
                glance.append("%s: these other sections changed since it was accepted, and may hold a new warning: %s." % (sid, ", ".join(other)))
    p = b.base / "evidence" / "papers.json"
    for cid, x in (json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}).items():
        if x["unread"]:
            glance.append("%s: %d new papers since %s, unread: %s" % (cid, len(x["unread"]), x["since"], ", ".join("[%s](https://pubmed.ncbi.nlm.nih.gov/%s/)" % (i, i) for i in x["unread"][:20])))
    L += ["", "## What needs doing", ""] + (["- " + t for t in todo] or ["Nothing. Every source was looked at in time, still says what the clocks say it says, and every clock has been reviewed."])
    L += ["", "## Worth a glance", ""] + (["- " + x for x in glance] or ["Nothing new."])
    L += ["", "## Findings about populations", "", "Not used to answer about one person. Each lists what is still open under it.", "",
          "| Finding | Grade | Open points |", "|---|---|---|"]
    for f in sorted((b.base / "population").glob("C[0-9]*.md")):
        d, body = front(f)
        n = len(re.findall(r"^- \[ \]", body, re.M))
        g = "stale" if dt.date.fromisoformat(d["recheck_after"]) < b.today else "contested" if n else "current"
        L.append("| [%s](population/%s) | **%s** | %d |" % (d["description"], f.name, g, n))
    (b.base / "_index.md").write_text("\n".join(L) + "\n", encoding="utf-8")


def main():
    a = sys.argv[1:]
    def opt(k):
        if k in a:
            i = a.index(k); v = a[i + 1]; del a[i:i + 2]
            return v
    day, who, why = opt("--today"), opt("--by"), opt("--why")
    b = Brain(dt.date.fromisoformat(day) if day else None)
    cmd, ids = (a[0] if a else "index"), a[1:]
    if cmd == "find" and ids:
        for x in json.loads(fetch("https://dailymed.nlm.nih.gov/dailymed/services/v2/spls.json?pagesize=25&drug_name=" + urllib.parse.quote(" ".join(ids))))["data"]:
            print("%s  %s  %s" % (x["setid"], x["published_date"], x["title"]))
        return
    unknown = [i for i in ids if i != "--all" and i not in (b.clocks if cmd == "reviewed" else b.sources)]
    if unknown or cmd not in ("index", "refresh", "papers", "diff", "accept", "reviewed"):
        sys.exit("Unknown: %s\n%s" % (", ".join(unknown) or cmd, __doc__))
    if cmd == "refresh":
        for sid in (list(b.sources) if "--all" in ids else ids or b.due()):
            r = b.look(sid)
            print("%-24s %s" % (sid, "fixed document, nothing to look for" if r is None else r["result"] + (": " + r["why"] if "why" in r else ", version " + r["version"])))
    elif cmd == "papers":
        look_papers(b)
    elif cmd in ("diff", "accept", "reviewed") and len(ids) != 1:
        sys.exit("Name one source, or for reviewed, one clock.")
    elif cmd == "reviewed":
        if not (who and why):
            sys.exit('Say who read the clock and what they checked: --by "a pharmacist" --why "read it against the label"')
        b.reviews[ids[0]] = dict(by=who, on=str(b.today), why=why, fingerprint=b.fingerprint(ids[0]))
        (b.base / "reviews.json").write_text(json.dumps(b.reviews, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        print("review of %s recorded" % ids[0])
    elif cmd in ("diff", "accept"):
        sid = ids[0]
        seen = [x for x in b.log if x["source"] == sid and x.get("evidence")]
        if not seen:
            sys.exit("Nothing saved for %s yet: run refresh first." % sid)
        rel, old = seen[-1]["evidence"], b.evidence(sid)
        new = b.evidence(sid, rel)
        if cmd == "diff":
            if not old:
                sys.exit("Nothing accepted yet. The saved text is second-brain/evidence/%s" % rel)
            cut = lambda e, k: re.split(r"(?<=[.;:]) ", flat(e["sections"].get(k, {}).get("text", "(section not present)")))
            for k in b.watched(sid):
                d = [x for x in difflib.unified_diff(cut(old, k), cut(new, k), "accepted, version %s" % old["version"], "latest, version %s" % new["version"], lineterm="", n=1)]
                print("## %s: %s" % (k, "no change" if not d else "changed"))
                print("\n".join(d))
            other = [k for k in sorted(set(old["sections"]) | set(new["sections"])) if k not in b.watched(sid)
                     and old["sections"].get(k, {}).get("sha256") != new["sections"].get(k, {}).get("sha256")]
            print("## Other sections that changed, worth a glance: " + (", ".join(other) or "none"))
        else:
            if not (who and why):
                sys.exit('Say who decided and what they checked: --by "a physician" --why "read the diff; the 5 weeks still stands"')
            lost = [w["quote"] for c in b.clocks.values() for w in c["words"] if w["source"] == sid
                    and flat(w["quote"]) not in flat(new["sections"].get(w["section"], {}).get("text", ""))]
            if lost:
                sys.exit("Not accepted. These quoted words are no longer in it, so the clock has to be rewritten first:\n- " + "\n- ".join(lost))
            b.pins[sid] = dict(evidence=rel, sha256=b.digest(rel), version=new["version"], accepted_by=who, accepted_on=str(b.today), why=why, before=b.pins.get(sid))
            (BRAIN / "pins.json").write_text(json.dumps(b.pins, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
            print("accepted %s version %s" % (sid, new["version"]))
    b = Brain(b.today)
    index(b)
    bad = b.problems()
    grades = [b.clock_state(c)[0] for c in b.clocks]
    print("\n".join("PROBLEM  " + p for p in bad) + ("\n" if bad else "") +
          "%d clocks: %s. See second-brain/_index.md" % (len(grades), ", ".join("%d %s" % (grades.count(g), g) for g in dict.fromkeys(grades))))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
