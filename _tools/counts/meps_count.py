"""How often is a new drug started inside the labelled tail of one just stopped? MEPS 2013-2023.
Run: python meps_count.py <folder with rx.parquet and fy.parquet>. Rules: independent/RULES.md."""
import sys, re, numpy as np, pandas as pd
D = sys.argv[1] if len(sys.argv) > 1 else '.'
EARLY = 'early' in sys.argv  # sensitivity: patient stops at a random point in the last supply, not at its end
N, rng = 200, np.random.default_rng(862)
BAD = r'TOPICAL|OPHTHALMIC|PRILOCAINE|OTIC|NASAL'
TCA = r'TRIPTYL|IMIPRAMINE|DESIPRAMINE|DOXEPIN|CLOMIPRAMINE'
SHORT = r'CLARITHRO|ERYTHROMYCIN|FLUCONAZOLE|NIRMATRELVIR'
PAIRS = {  # name: (stopped, started, days)
 'P1 fluoxetine > CYP2D6 drug': (r'FLUOXETINE', TCA + r'|FLECAINIDE|PROPAFENONE', 35),
 'P2 CYP3A4/P-gp inhibitor > colchicine': (r'CLARITHROMYCIN|ERYTHROMYCIN|FLUCONAZOLE|DILTIAZEM|VERAPAMIL|KETOCONAZOLE|RITONAVIR|CYCLOSPORINE|^RANOLAZINE', r'COLCHICINE', 14),
 'S1 opioid > naltrexone': (r'CODONE|MORPH|CODEINE|TRAMADOL|FENTANYL|BUPRENORPHINE|METHADONE|TAPENTADOL', r'(?<!METHYL)NALTREXONE', 10),
 'S2 ACE inhibitor > sacubitril-valsartan': (r'PRIL(?!OC)', r'SACUBITRIL', 1.5),
 'S3 amiodarone > interacting drug': (r'AMIODARONE', r'WARFARIN|DIGOXIN|SIMVASTATIN|LOVASTATIN|ATORVASTATIN|[A-Z]+OLOL|CARVEDILOL|LABETALOL|DILTIAZEM|VERAPAMIL|FLECAINIDE', 60),
 'S4 terbinafine > tricyclic': (r'TERBINAFINE', TCA, 28)}
def person(d):  # from 2018 the id carries the panel in front (AHRQ HC-210 notes); strip it so one person stays one person
    i = d.DUPERSID.astype(str).str.strip(); return d.PANEL.astype(int).astype(str) + '_' + i.where(i.str.len() < 10, i.str[2:])
def day(y, m):  # first day of month m, as a real calendar day count; m may run past 12
    t = np.asarray(y, float) * 12 + np.asarray(m, float) - 1
    return ((np.nan_to_num(t, nan=0) - 1970 * 12).astype('datetime64[M]').astype('datetime64[D]')).astype(float)

def classify(b, stop, astart, W):
    """1 = still taken, 2 = stopped and inside W, 0 = neither (or first drug began later)."""
    return np.where(astart > b, 0, np.where(b <= stop, 1, np.where(b <= stop + W, 2, 0)))

def rounds():
    f = pd.read_parquet(D + '/fy.parquet').query('YEAR<2024'); f['pid'] = person(f); out = []
    for i, s in enumerate((31, 42, 53)):
        g = f[['pid', 'YEAR']].copy(); g['slot'] = i
        for a in ('BEG', 'END'):
            m, y = f[f'{a}RFM{s}'], f[f'{a}RFY{s}']
            g[a] = np.where((m > 0) & (y > 0), day(y, m + (a == 'END')), np.nan)
        out.append(g)
    return pd.concat(out)

def load():
    r = pd.read_parquet(D + '/rx.parquet').query('YEAR>=2013 and YEAR<2024 and WT>0')
    lo = r.groupby(['YEAR', 'PANEL']).PURCHRD.transform('min')
    lo = np.where((r.YEAR == 2020) & (r.PANEL == 23), 5, lo)       # panel 23 has rounds 6-7 only in 2020
    r['slot'] = (r.PURCHRD - lo).astype(int)
    r['pid'] = person(r)
    r = r.merge(rounds(), on=['pid', 'YEAR', 'slot'], how='left').dropna(subset=['BEG', 'END'])
    own = np.where((r.RXBEGYRX > 0) & (r.RXBEGMM > 0), day(r.RXBEGYRX, r.RXBEGMM), np.where(r.RXBEGYRX > 0, day(r.RXBEGYRX, 1), -1e9))
    r['END'] = np.minimum(r.END, day(r.YEAR + 1, 1)); r['BEG0'] = r.BEG                      # a fill sits in its file's year
    r['BEG'] = np.minimum(np.maximum(np.maximum(r.BEG, day(r.YEAR, 1)), own), r.END - 1)    # and not before its own start date
    r['S0'] = own; r['S1'] = np.where((r.RXBEGYRX > 0) & (r.RXBEGMM > 0), day(r.RXBEGYRX, r.RXBEGMM + 1), np.where(r.RXBEGYRX > 0, day(r.RXBEGYRX + 1, 1), -1e9))
    r['n'] = r.RXDRGNAM.astype(str)
    return r[~r.n.str.contains(BAD)]

def run(r, obs, A, B, W):
    a, b = r[r.n.str.contains(A)], r[r.n.str.contains(B)]
    k = b.sort_values(['S0', 'S1', 'PURCHRD', 'YEAR']).groupby(['pid', 'n']).first().reset_index()  # earliest reported start
    k = k[k.RXBEGMM.between(1, 12) & (k.RXBEGYRX > 2000)]
    k['b0'], k['b1'] = k.S0, k.S1; k = k[k.b0 >= k.pid.map(obs)]
    k['PURCHRD'] = [q for q in b.groupby(['pid', 'n']).PURCHRD.min().reindex(pd.MultiIndex.from_frame(k[['pid', 'n']]))]
    P = np.zeros((len(k), 3)); few = np.zeros((len(k), 2), bool)
    ag = {p: g for p, g in a[a.pid.isin(k.pid)].groupby('pid')}
    for i, (p, b0, b1, rb) in enumerate(zip(k.pid, k.b0, k.b1, k.PURCHRD)):
        bs = rng.uniform(b0, b1, N); best = np.zeros(N, int); could = blocked = False
        for name, g in (ag[p].groupby('n') if p in ag else ()):
            ra = g.PURCHRD.max(); L = g[g.PURCHRD == ra]; e = g.sort_values(['S0', 'S1']).iloc[0]; lo, hi = e.S0, e.S1   # earliest reported start
            s0 = rng.uniform(lo, hi, N) if hi > lo else np.full(N, lo)
            if ra > rb: c = np.where(s0 <= bs, 1, 0); blocked |= hi <= b0
            else:
                last = rng.uniform(L.BEG.values[:, None], L.END.values[:, None], (len(L), N)).max(0)
                ds = L.RXDAYSUP[(L.RXDAYSUP > 0) & (L.RXDAYSUP < 400)]
                sup = ds.median() if len(ds) else 10 if re.search(SHORT, name) else 30
                c = classify(bs, last + sup * (rng.uniform(0, 1, N) if EARLY else 1), s0, W)
                # exact, not drawn: does ANY allowed set of days put this start inside the tail?
                could |= lo < b1 and L.BEG.max() + (0 if EARLY else sup) < b1 - 1 and b0 <= L.END.max() + sup + W
            best = np.where((best == 1) | (c == 1), 1, np.maximum(best, c))
        P[i] = [(best == j).mean() for j in range(3)]; few[i] = [(best == 2).all(), could and not blocked]
    k[['none', 'active', 'inside']] = P; k[['sure', 'could']] = few.astype(int)
    return k

def rate(k, c):
    w = k.WT; p = (w * k[c]).sum() / w.sum(); z = w * (k[c] - p) / w.sum()
    u = z.groupby([k.VARSTR, k.VARPSU]).sum(); v = 0
    for _, g in u.groupby(level=0):
        if len(g) > 1: v += len(g) / (len(g) - 1) * ((g - g.mean()) ** 2).sum()
        else: v += float(g.iloc[0]) ** 2
    se = v ** .5; return [round(1000 * x, 1) for x in (p, max(0, p - 1.96 * se), p + 1.96 * se)]

if __name__ == '__main__':
    assert list(classify(np.array([5, 15, 50, 5]), 10, np.array([0, 0, 0, 9]), 35)) == [1, 2, 0, 0]
    r = load(); obs = r.groupby('pid').BEG0.min(); allk = {}
    print('fills', len(r), 'people', r.pid.nunique())
    for n, (A, B, W) in PAIRS.items(): allk[n] = run(r, obs, A, B, W)
    allk['P1+P2 MAIN'] = pd.concat([allk[n] for n in list(PAIRS)[:2]])
    rows = []
    for n, k in allk.items():
        rows.append([n, len(k), round(k.active.sum(), 1), round(k.inside.sum(), 1), int(k.sure.sum()), int(k.could.sum()),
                     rate(k, 'inside'), rate(k, 'could')[0], rate(k, 'active'), int((k.WT * k.inside).sum() / 11), int((k.WT * k.active).sum() / 11)])
    print(pd.DataFrame(rows, columns='pair starts active inside sure could inside/1000[CI] ceiling/1000 active/1000[CI] inside_US_yr active_US_yr'.split()).to_string())
