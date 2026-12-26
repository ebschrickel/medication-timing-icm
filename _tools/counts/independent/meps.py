# meps.py
import calendar
import datetime as dt
import itertools
import re
import shutil
import sys
import time
import urllib.error
import urllib.request
import zipfile
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd
import pyreadstat


BASE = "https://meps.ahrq.gov/data_files/pufs/"
CACHE = Path(sys.argv[1]) / "meps"
CACHE.mkdir(parents=True, exist_ok=True)

SEED = 846213
DRAWS = 200
YEARS = range(2013, 2024)

RX_FILES = dict(zip(YEARS, [
    160, 168, 178, 188, 197, 206, 213, 220, 229, 239, 248
]))
PERSON_FILES = dict(zip(YEARS, [
    163, 171, 181, 192, 201, 209, 216, 224, 233, 243, 251
]))

P1_FIRST = ("fluoxetine",)
P1_SECOND = (
    "amitriptyline", "nortriptyline", "protriptyline",
    "imipramine", "desipramine", "doxepin",
    "clomipramine", "trimipramine", "flecainide", "propafenone",
)
P2_FIRST = (
    "clarithromycin", "erythromycin", "fluconazole",
    "diltiazem", "verapamil", "ketoconazole",
    "ritonavir", "cyclosporine", "ranolazine",
)
P2_SECOND = ("colchicine",)
FIRST = P1_FIRST + P2_FIRST
SECOND = P1_SECOND + P2_SECOND
SHORT_SUPPLY = {"clarithromycin", "erythromycin", "fluconazole"}

ALIASES = {
    "fluoxetine": r"fluoxetine|prozac|sarafem|symbyax|selfemra",
    "amitriptyline": r"amitriptyline|elavil|vanatrip|endep|limbitrol|triavil",
    "nortriptyline": r"nortriptyline|pamelor|aventyl",
    "protriptyline": r"protriptyline|vivactil",
    "imipramine": r"imipramine|tofranil",
    "desipramine": r"desipramine|norpramin",
    "doxepin": r"doxepin|sinequan|silenor",
    "clomipramine": r"clomipramine|anafranil",
    "trimipramine": r"trimipramine|surmontil",
    "flecainide": r"flecainide|tambocor",
    "propafenone": r"propafenone|rythmol",
    "clarithromycin": r"clarithromycin|biaxin|prevpac|omeclamox",
    "erythromycin": r"erythromycin|ery[\s-]*tab|eryc|eryped|"
                    r"e[\s.]*e[\s.]*s|erythrocin|pce|pediazole",
    "fluconazole": r"fluconazole|diflucan",
    "diltiazem": r"diltiazem|cardizem|cartia|tiazac|taztia|"
                 r"dilt[\s-]*(?:xr|cd)|diltia|dilacor|matzim",
    "verapamil": r"verapamil|calan|verelan|isoptin|covera|tarka",
    "ketoconazole": r"ketoconazole|nizoral",
    "ritonavir": r"ritonavir|norvir|kaletra|paxlovid|viekira|technivie",
    "cyclosporine": r"cyclosporine|ciclosporin|cyclosporin|"
                    r"neoral|sandimmune|gengraf",
    "ranolazine": r"ranolazine|ranexa|aspruzyo",
    "colchicine": r"colchicine|colcrys|mitigare|gloperba|lodoco",
}

PATTERNS = {
    drug: re.compile(r"(?<![a-z])(?:" + pattern + r")(?![a-z])", re.I)
    for drug, pattern in ALIASES.items()
}

EXCLUDED = re.compile(
    r"\b(?:topical|top|topi|ophthalmic|ophth|oph|opht|otic|nasal|"
    r"intranasal|cream|creme|crm|oint|ointment|ung|gel|lotion|lotn|"
    r"shampoo|shamp|foam|spray|drops|gtt|gtts|eye|ear|skin|"
    r"dermal|transdermal|vaginal|suppository|patch|"
    r"restasis|cequa|verkazia|vevye|erygel|emgel|akne[\s-]*mycin|"
    r"benzamycin|ilotycin|xolegel|extina|kuric|zonalon|prudoxin)\b",
    re.I,
)
NONORAL = re.compile(
    r"\b(?:iv|intravenous|injection|injectable|inj|infusion|parenteral)\b",
    re.I,
)


def download(stem):
    for ext in ("dta", "xpt"):
        out = CACHE / f"{stem}.{ext}"
        if out.exists() and out.stat().st_size:
            return out

    errors = []
    for suffix, ext in (("dta", "dta"), ("ssp", "xpt")):
        filename = f"{stem}{suffix}.zip"
        archive = CACHE / filename

        for rel in (f"{stem}/{filename}", filename):
            url = BASE + rel
            try:
                if not archive.exists() or not zipfile.is_zipfile(archive):
                    tmp = archive.with_suffix(".part")
                    for attempt in range(3):
                        try:
                            req = urllib.request.Request(
                                url, headers={"User-Agent": "MEPS-count/1.0"}
                            )
                            with urllib.request.urlopen(req, timeout=60) as src:
                                with tmp.open("wb") as dst:
                                    shutil.copyfileobj(src, dst)
                            if not zipfile.is_zipfile(tmp):
                                raise zipfile.BadZipFile(url)
                            tmp.replace(archive)
                            break
                        except urllib.error.HTTPError as exc:
                            if exc.code in (403, 404, 410) or attempt == 2:
                                raise
                            time.sleep(2 ** attempt)
                        except (urllib.error.URLError, TimeoutError):
                            if attempt == 2:
                                raise
                            time.sleep(2 ** attempt)

                with zipfile.ZipFile(archive) as z:
                    members = [
                        m for m in z.infolist()
                        if m.filename.lower().endswith(
                            (".dta",) if ext == "dta" else (".xpt", ".ssp")
                        ) and not Path(m.filename).name.startswith("._")
                    ]
                    if not members:
                        raise ValueError(f"No {ext} dataset in {archive}")
                    member = max(members, key=lambda m: m.file_size)
                    out = CACHE / f"{stem}.{ext}"
                    tmp = out.with_suffix(".extracting")
                    with z.open(member) as src, tmp.open("wb") as dst:
                        shutil.copyfileobj(src, dst)
                    tmp.replace(out)
                    return out

            except (OSError, ValueError, zipfile.BadZipFile) as exc:
                errors.append(f"{url}: {exc}")

    raise RuntimeError("Could not download " + stem + "\n" + "\n".join(errors))


def read_data(path, wanted, person=False):
    reader = (pyreadstat.read_dta if path.suffix == ".dta"
              else pyreadstat.read_xport)
    _, meta = reader(str(path), metadataonly=True)
    names = {c.upper(): c for c in meta.column_names}

    selected = [
        original for upper, original in names.items()
        if upper in wanted or (
            person and re.fullmatch(r"(?:BEG|END)RF[MY]\d+", upper)
        )
    ]
    df, _ = reader(str(path), usecols=selected,
                   disable_datetime_conversion=True)
    df.columns = df.columns.str.upper()
    return df


def numeric(df, col):
    if col not in df:
        return np.full(len(df), -1, dtype=np.int64)
    return pd.to_numeric(df[col], errors="coerce").fillna(-1).to_numpy(
        dtype=np.int64
    )


def person_keys(df, year):
    ids = df["DUPERSID"].astype(str).str.strip().str.replace(
        r"\.0+$", "", regex=True
    )
    panels = numeric(df, "PANEL")
    keys = []
    for raw, panel in zip(ids, panels):
        prefix = str(panel)
        if year >= 2018 and raw.startswith(prefix) and len(raw) > 8:
            raw = raw[len(prefix):]
        keys.append((int(panel), raw.lstrip("0") or "0"))
    return keys


@lru_cache(maxsize=None)
def month_bounds(year, month):
    if not (1900 <= year <= 2100 and 1 <= month <= 12):
        return None
    return (
        dt.date(year, month, 1).toordinal(),
        dt.date(year, month, calendar.monthrange(year, month)[1]).toordinal(),
    )


def round_numbers(year, panel):
    age = year - (1995 + panel)
    if age == 0:
        return (1, 2, 3)
    if age == 1:
        return (3, 4, 5)
    if panel in (23, 24) and age == 2:
        return (6, 7)
    if panel in (23, 24) and age == 3:
        return (7, 8, 9)
    return ()


def round_columns(df, year, panel):
    rounds = round_numbers(year, panel)
    available = {
        c[6:] for c in df.columns
        if c.startswith("BEGRFM") and c[6:].isdigit()
        and all(prefix + c[6:] in df.columns for prefix in
                ("BEGRFY", "ENDRFM", "ENDRFY"))
    }

    mapping = {}
    conventional = ("31", "42", "53")

    for i, rnd in enumerate(rounds):
        choices = []
        if rnd >= 6:
            choices.extend([str(rnd), f"0{rnd}", f"{rnd}{rnd}"])
            choices.extend(sorted(
                s for s in available if str(rnd) in s and len(s) > 1
            ))
        choices.append(conventional[i])
        choices.extend([str(rnd), f"0{rnd}"])
        for suffix in choices:
            if suffix in available and suffix not in mapping.values():
                mapping[rnd] = suffix
                break

    return mapping


def load_persons(path, year, observation, periods, design, annual):
    weight = f"PERWT{year % 100:02d}F"
    required = {"DUPERSID", "PANEL", "VARSTR", "VARPSU", weight}
    df = read_data(path, required, person=True)
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"{year} person file missing {sorted(missing)}")

    keys = person_keys(df, year)
    panels = numeric(df, "PANEL")
    strata = numeric(df, "VARSTR")
    psus = numeric(df, "VARPSU")
    weights = pd.to_numeric(df[weight], errors="coerce").fillna(0).to_numpy()

    for i, key in enumerate(keys):
        annual[key, year] = (float(weights[i]), int(strata[i]), int(psus[i]))
        if weights[i] > 0 and strata[i] > 0 and psus[i] > 0:
            design[int(strata[i])].add(int(psus[i]))

    for panel in np.unique(panels):
        idx = np.flatnonzero(panels == panel)
        mapping = round_columns(df, year, int(panel))
        if not mapping:
            raise ValueError(f"No round calendar for {year}, panel {panel}")

        for rnd, suffix in mapping.items():
            by = numeric(df, "BEGRFY" + suffix)
            bm = numeric(df, "BEGRFM" + suffix)
            ey = numeric(df, "ENDRFY" + suffix)
            em = numeric(df, "ENDRFM" + suffix)

            good = idx[
                (by[idx] > 0) & (ey[idx] > 0)
                & (bm[idx] >= 1) & (bm[idx] <= 12)
                & (em[idx] >= 1) & (em[idx] <= 12)
            ]
            for i in good:
                begin = month_bounds(int(by[i]), int(bm[i]))
                end = month_bounds(int(ey[i]), int(em[i]))
                if begin is None or end is None or begin[0] > end[1]:
                    continue

                key = keys[i]
                lo, hi = begin[0], end[1]
                observation[key] = min(observation.get(key, lo), lo)
                old = periods.get((key, rnd))
                if old is not None:
                    lo, hi = min(lo, old[0]), max(hi, old[1])
                periods[key, rnd] = (lo, hi)


@lru_cache(maxsize=None)
def identify(name):
    if not name or EXCLUDED.search(name):
        return ()
    hits = []
    for drug, pattern in PATTERNS.items():
        if pattern.search(name):
            if drug in ("erythromycin", "ketoconazole") and NONORAL.search(name):
                continue
            hits.append(drug)
    return tuple(hits)


def load_rx(path, year, history):
    wanted = {
        "DUPERSID", "PANEL", "PURCHRD", "RXBEGMM", "RXBEGYRX",
        "RXBEGYR", "RXNAME", "RXDRGNAM", "RXDAYSUP",
    }
    df = read_data(path, wanted)
    required = {"DUPERSID", "PANEL", "PURCHRD", "RXBEGMM", "RXNAME"}
    if required - set(df.columns):
        raise ValueError(f"{year} prescription file missing "
                         f"{sorted(required - set(df.columns))}")

    yrcol = "RXBEGYRX" if "RXBEGYRX" in df else "RXBEGYR"
    if yrcol not in df:
        raise ValueError(f"No start year in {year} prescription file")

    names = df["RXNAME"].fillna("").astype(str).str.strip()
    if "RXDRGNAM" in df:
        names = names + " " + df["RXDRGNAM"].fillna("").astype(str).str.strip()

    codes, unique = pd.factorize(names, sort=False)
    matches = [identify(s) for s in unique]
    keep = np.array([bool(m) for m in matches], dtype=bool)
    idx = np.flatnonzero((codes >= 0) & keep[codes])
    if not len(idx):
        return

    sub = df.iloc[idx]
    keys = person_keys(sub, year)
    rounds = numeric(sub, "PURCHRD")
    years = numeric(sub, yrcol)
    months = numeric(sub, "RXBEGMM")
    supply = numeric(sub, "RXDAYSUP")

    for j, i in enumerate(idx):
        rnd = int(rounds[j])
        if rnd <= 0:
            continue
        key = keys[j]
        begin = month_bounds(int(years[j]), int(months[j]))
        days = int(supply[j]) if supply[j] > 0 else None

        for drug in matches[codes[i]]:
            history[key][drug].append((rnd, year, begin, days))


def earliest(records):
    known = [r[2] for r in records if r[2] is not None]
    return min(known) if known else None


def uniform_days(rng, bounds):
    return rng.integers(bounds[0], bounds[1] + 1, size=DRAWS)


def first_exposure(rng, key, drug, records, periods):
    first_round = min(r[0] for r in records)
    last_round = max(r[0] for r in records)
    first_period = periods.get((key, first_round))
    last_period = periods.get((key, last_round))

    if last_period is None:
        raise ValueError(f"Missing last-fill calendar for {key}, "
                         f"round {last_round}, {drug}")

    start = earliest(records)
    if start is None:
        if first_period is None:
            raise ValueError(f"Missing first-fill calendar for {key}, "
                             f"round {first_round}, {drug}")
        start = first_period

    began = uniform_days(rng, start)
    lo, hi = last_period

    # The last fill cannot precede initiation.
    lower = np.maximum(lo, began)
    upper = np.maximum(hi, lower)
    fill = rng.integers(lower, upper + 1)

    supplies = [r[3] for r in records
                if r[0] == last_round and r[3] is not None]
    days = float(np.median(supplies)) if supplies else (
        10.0 if drug in SHORT_SUPPLY else 30.0
    )
    return began, fill + days, last_round


def make_starts(history, observation, periods, annual):
    rng = np.random.default_rng(SEED)
    results = []
    zero_weight = 0
    no_observation = 0

    for key in sorted(history):
        drugs = history[key]
        exposures = {}

        for target in SECOND:
            if target not in drugs:
                continue

            records = drugs[target]
            begin = earliest(records)
            if begin is None:
                continue

            if key not in observation:
                no_observation += 1
                continue
            if begin[0] < observation[key]:
                continue

            first_round, first_year = min((r[0], r[1]) for r in records)
            if (key, first_year) not in annual:
                raise ValueError(f"Missing person record for {key}, {first_year}")

            weight, stratum, psu = annual[key, first_year]
            if weight <= 0:
                zero_weight += 1
                weight = 0.0
            elif stratum <= 0 or psu <= 0:
                raise ValueError(f"Missing survey design for {key}, {first_year}")

            pair = "P1" if target in P1_SECOND else "P2"
            candidates = P1_FIRST if pair == "P1" else P2_FIRST
            window = 35 if pair == "P1" else 14
            start_days = uniform_days(rng, begin)
            still = np.zeros(DRAWS, dtype=bool)
            inside = np.zeros(DRAWS, dtype=bool)

            for drug in candidates:
                if drug not in drugs:
                    continue
                if drug not in exposures:
                    exposures[drug] = first_exposure(
                        rng, key, drug, drugs[drug], periods
                    )

                began, stopped, last_round = exposures[drug]
                eligible = began <= start_days
                active = eligible & (
                    (last_round > first_round) | (start_days < stopped)
                )
                gap = start_days - stopped
                recent = eligible & (gap >= 0) & (gap <= window)

                still |= active
                inside |= recent

            inside &= ~still
            results.append((
                pair, weight, stratum, psu,
                float(inside.mean()), float(still.mean())
            ))

    return results, zero_weight, no_observation


def summarize(label, rows, design):
    n = len(rows)
    denominator = sum(r[1] for r in rows)
    print(label)
    print(f"  New starts: {n:,}")

    if denominator <= 0:
        print("  Inside window per 1,000: unavailable")
        print("  Still taking per 1,000: unavailable")
        return

    rate = sum(r[1] * r[4] for r in rows) / denominator
    still = sum(r[1] * r[5] for r in rows) / denominator

    # Taylor linearization of the survey-weighted ratio.
    # Include sampled PSUs with zero qualifying starts.
    totals = defaultdict(float)
    for _, weight, stratum, psu, inside, _ in rows:
        if weight > 0:
            totals[stratum, psu] += weight * (inside - rate) / denominator

    variance = 0.0
    singletons = []
    for stratum, psus in design.items():
        values = np.array([totals[stratum, p] for p in sorted(psus)])
        m = len(values)
        if m >= 2:
            variance += m / (m - 1) * np.sum((values - values.mean()) ** 2)
        elif m == 1:
            singletons.append(values[0])

    # Center singleton strata at the overall linearized mean of zero.
    variance += sum(v * v for v in singletons)
    se = np.sqrt(max(0.0, variance))
    lo = max(0.0, rate - 1.959963984540054 * se)
    hi = min(1.0, rate + 1.959963984540054 * se)

    print(f"  Inside window per 1,000: {1000 * rate:.3f} "
          f"(95% CI {1000 * lo:.3f} to {1000 * hi:.3f})")
    print(f"  Still taking per 1,000: {1000 * still:.3f}")


def main():
    stems = list(itertools.chain(
        (f"h{PERSON_FILES[y]}" for y in YEARS),
        (f"h{RX_FILES[y]}a" for y in YEARS),
    ))

    paths = {}
    with ThreadPoolExecutor(max_workers=4) as pool:
        futures = {pool.submit(download, stem): stem for stem in stems}
        for future in as_completed(futures):
            paths[futures[future]] = future.result()

    observation = {}
    periods = {}
    design = defaultdict(set)
    annual = {}
    history = defaultdict(lambda: defaultdict(list))

    for year in YEARS:
        load_persons(paths[f"h{PERSON_FILES[year]}"], year,
                     observation, periods, design, annual)
        load_rx(paths[f"h{RX_FILES[year]}a"], year, history)

    rows, zero_weight, no_observation = make_starts(
        history, observation, periods, annual
    )

    print("MEPS prescribed medicines, 2013-2023")
    print(f"Random seed: {SEED}")
    print(f"Day-placement draws per start: {DRAWS}")
    print(f"Survey strata: {len(design):,}")
    print(f"Survey clusters: {sum(map(len, design.values())):,}")
    print(f"Starts with zero or missing weight: {zero_weight:,}")
    print(f"Candidates excluded for missing observation dates: "
          f"{no_observation:,}")
    print()

    for pair in ("P1", "P2"):
        summarize(pair, [r for r in rows if r[0] == pair], design)
        print()
    summarize("Pooled", rows, design)


if __name__ == "__main__":
    main()
