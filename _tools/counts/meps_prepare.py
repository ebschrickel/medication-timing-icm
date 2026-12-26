"""Fetch the public MEPS files and make the two tables meps_count.py reads. Run: python meps_prepare.py <folder>
Needs pandas, pyarrow, pyreadstat. About 200 MB. Nothing to sign."""
import sys, io, re, zipfile, tempfile, os, urllib.request, urllib.error, pandas as pd, pyreadstat
from concurrent.futures import ProcessPoolExecutor
D = sys.argv[1]
RX = {248: 2023, 239: 2022, 229: 2021, 220: 2020, 213: 2019, 206: 2018, 197: 2017, 188: 2016, 178: 2015, 168: 2014, 160: 2013}   # prescribed medicines
FY = {251: 2023, 243: 2022, 233: 2021, 224: 2020, 216: 2019, 209: 2018, 201: 2017, 192: 2016, 181: 2015, 171: 2014, 163: 2013}   # one row per person
KEEP = {'rx': 'DUPERSID PANEL PURCHRD RXBEGMM RXBEGYRX RXNAME RXDRGNAM RXDAYSUP'.split(), 'fy': 'DUPERSID PANEL VARSTR VARPSU'.split()}
def get(job):
    kind, n, year = job; f = f'h{n}a' if kind == 'rx' else f'h{n}'
    for ext in ('dta', 'ssp'):
        for path in (f'{f}/{f}{ext}', f'{f}{ext}'):
            try: raw = urllib.request.urlopen(f'https://meps.ahrq.gov/data_files/pufs/{path}.zip', timeout=120).read()
            except urllib.error.HTTPError: continue
            with tempfile.TemporaryDirectory() as t:
                z = zipfile.ZipFile(io.BytesIO(raw)); z.extractall(t)
                d = (pyreadstat.read_dta if ext == 'dta' else pyreadstat.read_xport)(os.path.join(t, z.namelist()[0]))[0]
            d.columns = d.columns.str.upper(); w = next(c for c in d if re.match(r'PERWT\d\dF$', c))
            dates = [c for c in d if re.match(r'(BEG|END)RF[MY]\d\d$', c)] if kind == 'fy' else ['VARSTR', 'VARPSU']
            return kind, d[list(dict.fromkeys(KEEP[kind] + dates))].assign(WT=d[w], YEAR=year)
    raise SystemExit(f'could not fetch {f}')
if __name__ == '__main__':
    with ProcessPoolExecutor(6) as ex: R = list(ex.map(get, [('rx', n, y) for n, y in RX.items()] + [('fy', n, y) for n, y in FY.items()]))
    for k in ('rx', 'fy'): pd.concat([d for j, d in R if j == k]).to_parquet(f'{D}/{k}.parquet')
