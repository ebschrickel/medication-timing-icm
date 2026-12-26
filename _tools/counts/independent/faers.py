# faers.py
import datetime as dt
import hashlib
import json
import random
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

import numpy as np


API = "https://api.fda.gov/drug/event.json"
SEED = 731942
N_DAYS = 40
PAGE_SIZE = 100
MAX_SKIP = 25000
BOOTSTRAPS = 20000
CACHE = Path(sys.argv[1]) / "faers"
CACHE.mkdir(parents=True, exist_ok=True)

last_request = 0.0


def fetch(day, limit, skip):
    global last_request

    params = {
        "search": f"receivedate:{day} AND patient.drug.actiondrug:1",
        "limit": limit,
        "skip": skip,
    }
    url = API + "?" + urllib.parse.urlencode(params)
    key = hashlib.sha256(url.encode()).hexdigest()
    path = CACHE / f"{day}_{key}.json"

    if path.exists():
        return json.loads(path.read_bytes())

    for attempt in range(6):
        delay = 0.65 - (time.monotonic() - last_request)
        if delay > 0:
            time.sleep(delay)

        last_request = time.monotonic()
        req = urllib.request.Request(
            url, headers={"User-Agent": "FAERS-day-sample/1.0"}
        )

        try:
            with urllib.request.urlopen(req, timeout=30) as response:
                data = json.load(response)

            if "results" not in data or "meta" not in data:
                raise ValueError(f"Unexpected openFDA response for {day}")

        except urllib.error.HTTPError as exc:
            if exc.code == 404:
                data = {"meta": {"results": {"total": 0}}, "results": []}
            elif exc.code == 429 or 500 <= exc.code < 600:
                if attempt == 5:
                    raise
                retry = exc.headers.get("Retry-After", "")
                time.sleep(float(retry) if retry.isdigit() else 2 ** attempt)
                continue
            else:
                raise
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError):
            if attempt == 5:
                raise
            time.sleep(2 ** attempt)
            continue

        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(data), encoding="utf-8")
        tmp.replace(path)
        return data

    raise RuntimeError(f"Could not retrieve {day}")


def sample_day(day, rng):
    first = fetch(day, 1, 0)
    total = int(first["meta"]["results"]["total"])

    if total == 0:
        return [0, 0, 0, 0, 0]

    last_page = min((total - 1) // PAGE_SIZE, MAX_SKIP // PAGE_SIZE)
    skip = PAGE_SIZE * rng.randint(0, last_page)
    reports = fetch(day, PAGE_SIZE, skip)["results"]

    entries = dated = exact = 0

    for report in reports:
        for drug in report.get("patient", {}).get("drug", []) or []:
            if str(drug.get("actiondrug", "")).strip() != "1":
                continue

            entries += 1
            end = drug.get("drugenddate")
            if end is not None and str(end).strip():
                dated += 1
                if str(drug.get("drugenddateformat", "")).strip() == "102":
                    exact += 1

    return [len(reports), entries, dated, exact, entries - dated]


def main():
    rng = random.Random(SEED)
    start = dt.date(2016, 1, 1)
    end = dt.date(2025, 12, 28)
    offsets = rng.sample(range((end - start).days + 1), N_DAYS)
    days = [(start + dt.timedelta(days=i)).strftime("%Y%m%d")
            for i in offsets]

    counts = np.asarray([sample_day(day, rng) for day in days],
                        dtype=np.int64)
    totals = counts.sum(axis=0)

    if totals[1] == 0:
        raise RuntimeError("No withdrawn drug entries in sampled reports")

    boot_rng = np.random.default_rng(SEED + 1)
    indices = boot_rng.integers(0, N_DAYS, size=(BOOTSTRAPS, N_DAYS))
    boot = counts[indices].sum(axis=1)
    boot = boot[boot[:, 1] > 0]

    estimates = totals[2:] / totals[1]
    replicates = boot[:, 2:] / boot[:, 1, None]
    lower, upper = np.quantile(replicates, [0.025, 0.975], axis=0)

    print("FAERS withdrawn drug entries")
    print(f"Random seed: {SEED}")
    print(f"Days sampled: {N_DAYS}")
    print(f"Days with reports: {np.count_nonzero(counts[:, 0])}")
    print(f"Reports counted: {totals[0]:,}")
    print(f"Withdrawn drug entries counted: {totals[1]:,}")
    print(f"Whole-day bootstrap replicates: {len(boot):,}")
    print()

    labels = ["Any end date", "Exact end day", "No end date"]
    for i, label in enumerate(labels):
        print(f"{label}: {totals[i + 2]:,} / {totals[1]:,} "
              f"= {estimates[i]:.2%} "
              f"(95% CI {lower[i]:.2%} to {upper[i]:.2%})")


if __name__ == "__main__":
    main()
