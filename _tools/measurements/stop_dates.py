"""When a drug is reported as withdrawn, does the report say when? openFDA, 40 random days, 2016-2025. Added after the exchange.
Run: python measure_stop_dates.py"""
import json, random, statistics as st, urllib.request, urllib.parse, datetime as dt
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
        return json.load(urllib.request.urlopen(url(100, int(x * max(1, min(n, 25000) - 99))), timeout=60))['results']
    except urllib.error.HTTPError as e:
        if e.code == 404: return []   # no reports that day
        raise
with ThreadPoolExecutor(4) as ex: R = [r for r in ex.map(get, todo) if r]
rows = []
for r in R:
    c = [0, 0, 0, 0]
    for z in r:
        for d in z['patient']['drug']:
            if d.get('actiondrug') == '1':
                c[0] += 1; c[1] += 'drugenddate' in d; c[2] += d.get('drugenddateformat') == '102'; c[3] += d.get('drugstartdateformat') == '102'
    rows.append(c)
T = [sum(x) for x in zip(*rows)]
B = [[sum(x) for x in zip(*random.choices(rows, k=len(rows)))] for _ in range(4000)]   # resample whole days
print('days', len(R), 'reports', sum(map(len, R)), 'withdrawn drug entries', T[0])
for i, n in ((1, 'any stop date'), (2, 'exact stop date'), (3, 'exact start date')):
    q = sorted(b[i] / b[0] for b in B); print(f'{n}: {T[i]} = {T[i]/T[0]:.1%} (95% {q[100]:.1%} to {q[3899]:.1%})')
