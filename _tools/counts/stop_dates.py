"""When a drug is reported as withdrawn, does the report say when? openFDA, 40 random days, 2016 to 2025.

    python3 _tools/counts/stop_dates.py                                  draw the sample again from openFDA and count
    python3 _tools/counts/stop_dates.py --save FILE.csv                  the same, keeping one row per report
    python3 _tools/counts/stop_dates.py --from second-brain/population/counts/faers-sample.csv     recount the reports we counted

The seed fixes the days and the page within each day. openFDA adds and revises reports, so a fresh draw can differ a little.
"""
import csv, datetime as dt, json, random, sys, urllib.error, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
random.seed(862)
days = [(dt.date(2016, 1, 1) + dt.timedelta(random.randrange(3650))).strftime('%Y%m%d') for _ in range(40)]
todo = [(d, random.random()) for d in days]   # drawn before any request, so the seed fixes the sample
def get(a):
    day, x = a
    q = urllib.parse.quote(f'receivedate:{day} AND patient.drug.actiondrug:1')
    url = lambda n, skip: f'https://api.fda.gov/drug/event.json?limit={n}&skip={skip}&sort=safetyreportid.exact:asc&search={q}'
    try:
        n = json.load(urllib.request.urlopen(url(1, 0), timeout=60))['meta']['results']['total']
        got = json.load(urllib.request.urlopen(url(100, int(x * max(1, min(n, 25000) - 99))), timeout=60))['results']
    except urllib.error.HTTPError as e:
        if e.code == 404: return []   # no reports that day
        raise
    out = []
    for z in got:
        w = [d for d in z['patient']['drug'] if d.get('actiondrug') == '1']
        out.append((day, z['safetyreportid'], len(w), sum('drugenddate' in d for d in w), sum(d.get('drugenddateformat') == '102' for d in w), sum(d.get('drugstartdateformat') == '102' for d in w)))
    return out
if '--from' in sys.argv:
    with open(sys.argv[sys.argv.index('--from') + 1]) as f: R = [(r[0], r[1], *map(int, r[2:])) for r in list(csv.reader(f))[1:]]
else:
    with ThreadPoolExecutor(4) as ex: R = [r for day in ex.map(get, todo) for r in day]
if '--save' in sys.argv:
    with open(sys.argv[sys.argv.index('--save') + 1], 'w', newline='') as f:
        w = csv.writer(f, lineterminator='\n'); w.writerow(['received', 'report', 'withdrawn_entries', 'any_stop_date', 'exact_stop_date', 'exact_start_date']); w.writerows(R)
rows = [[sum(r[i] for r in R if r[0] == d) for i in (2, 3, 4, 5)] for d in dict.fromkeys(r[0] for r in R)]
T = [sum(x) for x in zip(*rows)]
B = [[sum(x) for x in zip(*random.choices(rows, k=len(rows)))] for _ in range(4000)]   # resample whole days
print('days', len(rows), 'reports', len(R), 'withdrawn drug entries', T[0])
for i, n in ((1, 'any stop date'), (2, 'exact stop date'), (3, 'exact start date')):
    q = sorted(b[i] / b[0] for b in B); print(f'{n}: {T[i]} = {T[i]/T[0]:.1%} (95% {q[100]:.1%} to {q[3899]:.1%})')
