"""CityLight Stage 1: audit -> clean -> features -> evidence -> investment plan -> exports. Run: python pipeline.py"""
import pandas as pd, numpy as np, re, json, os, itertools
from scipy import stats
# MODE picks which version of the brief is run (run_all.py runs all three, in this order):
#   original     = first brief: Rs 100M, Rs 20M floor per region, raw meter data            -> output_original/
#   corrected100 = same brief, but with the Rural meter fault corrected (isolates the data effect) -> output_corrected100/
#   revised      = emergency memo: Rs 70M, >=1 funded feeder per region, Rural meters corrected   -> output/  (the submission)
MODE = os.environ.get('MODE', 'revised')
OUT = {'original': 'output_original', 'corrected100': 'output_corrected100', 'revised': 'output'}[MODE]
RAW = 'raw'; os.makedirs(OUT + '/web', exist_ok=True)
MONTHS = [str(p) for p in pd.period_range('2025-11', '2026-10', freq='M')]
REVISED = MODE == 'revised'
METER_FIX = MODE != 'original'                 # memo item 3: Rural grid meters over-reported supply by 14% (Sep-Dec 2025)
FIX_REGION, FIX_FACTOR, FIX_START, FIX_END = 'Rural', 1.14, '2025-09', '2025-12'   # recorded = actual x 1.14
BUDGET = 70 if REVISED else 100              # Rs M (memo item 1: lender withdrew; Rs 70M is a hard ceiling)
REGMIN = 0 if REVISED else 20                # old rule: Rs M floor per region (infeasible at Rs 70M: 4 x 20 > 70)
MINFEED = 1 if REVISED else 0                # memo item 2: at least one feeder in every region must be improved
CH = 20                                       # Rs value of one avoided outage hour per consumer
OPT = {'A': ('Anti-theft cabling', 12, .30, .50), 'T': ('Transformer upgrade', 15, .45, .70),
       'S': ('Smart metering', 8, .35, .60), 'C': ('Community recovery programme', 3, .10, .25)}
AUDIT = []
def log(f, issue, action, n, why):
    if n: AUDIT.append(dict(file=f, issue=issue, action=action, records=int(n), rationale=why))

# ---------------------------------------------------------------- helpers
def fid(x):
    m = re.match(r'^(?:FEEDER|F)-?(\d+)(.*)$', re.sub(r'\s+', '', str(x).upper()))
    return (f'F{int(m[1]):02d}', bool(m[2].strip('-'))) if m else (None, False)
def std_names(df, f, renamed_ids):
    raw = df['feeder'].astype(str).copy(); r = df['feeder'].map(fid); df['feeder'] = r.str[0]
    log(f, 'inconsistent feeder names (case, spaces, "F-01", "Feeder 1")', 'standardised to F## id', ((raw != df['feeder']) & ~r.str[1]).sum(), 'same feeder written several ways; joins would silently lose rows')
    log(f, 'feeder renamed mid-year (F12-N, F26B)', 'mapped back to original id using field notes', (r.str[1] & df['feeder'].isin(renamed_ids)).sum(), 'field notes confirm the rename; history must stay on one feeder')
    nm = df['feeder'].isna(); log(f, 'unmappable feeder name', 'dropped', nm.sum(), 'cannot be attributed to any feeder'); return df[~nm].copy()
def pmonth(s):
    s = str(s).strip()
    for fmt in ('%Y-%m', '%b-%y'):
        try:
            p = str(pd.to_datetime(s, format=fmt).to_period('M'))
            return p if p in MONTHS else None
        except Exception: pass
    return None
def clean_month(df, f):
    raw = df['month'].astype(str); df['month'] = raw.map(pmonth)
    log(f, 'month in non-standard format (e.g. Mar-26)', 'converted to YYYY-MM', (df['month'].notna() & ~raw.str.match(r'^\d{4}-\d{2}$')).sum(), 'unambiguous; true period recoverable')
    bad = df['month'].isna(); log(f, 'invalid / impossible / out-of-window month (2026-13, 2026-02-30, TBD ...)', 'dropped', bad.sum(), 'period cannot be recovered, so the value cannot be placed in time (feeder-month becomes a gap, not a guess)')
    return df[~bad].copy()
def drop_dups(df, f):
    d = df.duplicated(); log(f, 'exact duplicate rows', 'dropped', d.sum(), 'identical in every field; double counts energy, money or outages'); return df[~d].copy()
def fix_scale(df, f, cols, label):
    for c in cols:
        med = df.groupby('feeder')[c].transform('median'); r = df[c] / med
        fx = (r > 6) & (r < 18) & (df[c] / 10 / med).between(.6, 1.6)
        df.loc[fx, c] /= 10; log(f, f'{label}: extra-zero typo in {c} (about 10x feeder median)', 'divided by 10 (corrected)', fx.sum(), 'dividing by 10 lands within 0.6-1.6x of the feeder median (allows seasonality): a hand-entry slip, not demand')
    return df
def num(v):
    return np.nan if pd.isna(v) else float(re.sub(r'[^0-9.\-]', '', str(v)) or 'nan')

# ---------------------------------------------------------------- load + audit
reg = pd.read_csv(f'{RAW}/feeder_register.csv'); notes = pd.read_csv(f'{RAW}/field_notes.csv')
reg['feeder'] = reg['feeder'].map(lambda x: fid(x)[0]); notes['feeder'] = notes['feeder'].map(lambda x: fid(x)[0])
renamed = set(notes.loc[notes.type == 'rename', 'feeder']); meter = {(r.feeder, r.date[:7]) for r in notes[notes.type == 'meter'].itertuples()}
genuine = {(r.feeder, r.date[:7]) for r in notes[notes.note.str.contains('genuine')].itertuples()}
# energy
E = pd.read_csv(f'{RAW}/energy_records.csv'); E = drop_dups(E, 'energy'); E = std_names(E, 'energy', renamed); E = clean_month(E, 'energy')
k = E['unit'].astype(str).str.lower().eq('kwh'); E.loc[k, ['supplied_mwh', 'billed_mwh']] /= 1000
log('energy', 'rows labelled kWh mixed with MWh', 'converted to MWh', k.sum(), 'unit column says kWh; values were 1000x too large')
med = E.groupby('feeder')['supplied_mwh'].transform('median'); sk = E['supplied_mwh'] > 300 * med; E.loc[sk, ['supplied_mwh', 'billed_mwh']] /= 1000
log('energy', 'unit-less rows ~1000x feeder median (silent kWh)', 'divided by 1000', sk.sum(), 'magnitude only plausible as kWh recorded under an MWh label')
E = E.drop(columns='unit'); E = fix_scale(E, 'energy', ['supplied_mwh', 'billed_mwh', 'peak_kw'], 'energy')
# --- memo item 3: confirmed grid-meter fault. Only supplied energy is affected (billed, payments, peak load, outages are not).
# Done AFTER the unit / typo fixes (so the 1.14 is applied to a value in MWh) and BEFORE any median-based screening.
E['supplied_raw_mwh'] = E['supplied_mwh']
if METER_FIX:
    _reg = pd.read_csv(f'{RAW}/feeder_register.csv'); _reg['feeder'] = _reg['feeder'].map(lambda x: fid(x)[0])
    fx = E.feeder.isin(_reg.loc[_reg.region == FIX_REGION, 'feeder']) & E.month.between(FIX_START, FIX_END) & E.supplied_mwh.notna()
    E.loc[fx, 'supplied_mwh'] = E.loc[fx, 'supplied_mwh'] / FIX_FACTOR
    log('energy', f'{FIX_REGION} grid meters over-reported supplied energy by 14% ({FIX_START} to {FIX_END}); memo of the Board Secretary',
        'supplied_mwh divided by 1.14 (corrected); billed, peak, outages untouched', fx.sum(),
        f'recorded = actual x 1.14 (engineers confirmed). Only {FIX_START[:4]}-11 and -12 fall inside our 12-month window; Sep-Oct 2025 are outside it, so there is nothing to fix there')
for c in ('supplied_mwh', 'billed_mwh', 'peak_kw'):
    ex = E[c] > 3 * E.groupby('feeder')[c].transform('median'); E.loc[ex, c] = np.nan
    log('energy', f'extreme {c} (>3x feeder median) that no simple correction explains', 'set to missing', ex.sum(), 'cannot be trusted and would dominate loss %; no inspector note confirms it')
for c in ('supplied_mwh', 'billed_mwh'):
    ng = E[c] <= 0 if c == 'supplied_mwh' else E[c] < 0; E.loc[ng, c] = np.nan
    log('energy', f'negative / zero {c}', 'set to missing', ng.sum(), 'energy cannot be negative; record kept so the other fields still count')
kd = E.duplicated(['feeder', 'month']); log('energy', 'two different records for the same feeder-month', 'kept first', kd.sum(), 'one reading per feeder-month'); E = E[~kd]
E['key'] = list(zip(E.feeder, E.month)); bg = E.billed_mwh > E.supplied_mwh
E['meter_flag'] = bg & E.key.isin(meter)
log('energy', 'billed > supplied in a month with a meter-replacement note', 'kept, flagged, excluded from loss % only', E.meter_flag.sum(), 'field supervisor says readings were unreliable that month: a WARNING explained by the notes')
log('energy', 'billed > supplied with no explanation', 'kept, flagged as warning', (bg & ~E.meter_flag).sum(), 'cannot be proven wrong; feeder-year totals dampen it')
for c in ('supplied_mwh', 'billed_mwh', 'peak_kw'):
    m_ = E.groupby('feeder')[c].transform('median'); un = ((E[c] / m_ - 1).abs() > .4) & E[c].notna(); g_ = un & E.key.isin(genuine)
    log('energy', f'unusual {c} (>40% from feeder median)', 'kept, flagged as warning', un.sum(), 'seasonal / heatwave peaks and surges are real; ' + (f'{g_.sum()} corroborated as genuine by inspector note' if g_.sum() else 'none corroborated'))
log('energy', 'missing billed_mwh / peak_kw', 'left missing (no imputation)', E[['billed_mwh', 'peak_kw']].isna().any(axis=1).sum(), 'month excluded from the affected ratio only')
# billing
B = pd.read_csv(f'{RAW}/billing_records.csv'); B = drop_dups(B, 'billing'); B = std_names(B, 'billing', renamed); B = clean_month(B, 'billing')
tx = B['billed_pkr'].astype(str).str.contains('[A-Za-z,]'); log('billing', 'amounts stored as text ("Rs 1,234,567")', 'stripped to numbers', tx.sum(), 'text breaks sums')
B['billed_pkr'] = B['billed_pkr'].map(num); B['paid_pkr'] = B['paid_pkr'].map(num)
r = B['billed_pkr'] / B.groupby('feeder')['billed_pkr'].transform('median'); th = r < .01; B.loc[th, ['billed_pkr', 'paid_pkr']] *= 1000
log('billing', 'amounts in Rs thousand mixed with Rs', 'multiplied by 1000', th.sum(), 'value ~0.1% of the feeder median')
B['tariff_category'] = B['tariff_category'].astype(str).str.strip().str.lower().map(lambda s: 'Domestic' if s.startswith('dom') else 'Industrial' if s.startswith('ind') else 'Agricultural' if s.startswith('agri') else 'Commercial' if s.startswith('com') else s.title())
pg = B.paid_pkr > B.billed_pkr; log('billing', 'paid > billed', 'kept, recovery capped at 100%', pg.sum(), 'likely advance / arrears payment; cannot count as extra recovery')
B['paid_eff'] = np.minimum(B.paid_pkr, B.billed_pkr); log('billing', 'missing paid amount', 'left missing', B.paid_pkr.isna().sum(), 'month excluded from non-payment only')
kd = B.duplicated(['feeder', 'month']); log('billing', 'two different records for the same feeder-month', 'kept first', kd.sum(), 'one bill per feeder-month'); B = B[~kd]
# outages
O = pd.read_csv(f'{RAW}/outage_logs.csv'); O = drop_dups(O, 'outages'); O = std_names(O, 'outages', renamed)
def pt(s):
    a = pd.to_datetime(s, format='%Y-%m-%d %H:%M', errors='coerce'); b = pd.to_datetime(s.where(a.isna()), format='%d/%m/%Y %H:%M', errors='coerce'); return a.fillna(b), a.isna() & b.notna()
O['start'], f1 = pt(O['start']); O['restored'], f2 = pt(O['restored'])
log('outages', 'dd/mm/yyyy timestamps mixed with ISO', 'parsed with explicit day-first format', (f1 | f2).sum(), 'slash dates are day-first in this source; no month-first ambiguity left')
def cause(c):
    c = str(c).lower()
    for key, v in (('over', 'Overload'), ('fault', 'Fault'), ('flt', 'Fault'), ('weather', 'Weather'), ('storm', 'Weather'), ('plan', 'Planned'), ('theft', 'Theft/tapping'), ('tap', 'Theft/tapping')):
        if key in c: return v
    return 'Unknown'
cs = O['cause'].astype(str); O['cause'] = O['cause'].map(cause)
log('outages', 'cause spelled many ways (OVERLOAD, Over-load, FLT)', 'mapped to 6 standard causes', (O.cause.ne(cs)).sum() - O.cause.eq('Unknown').sum(), 'needed for overload analysis')
log('outages', 'missing cause', 'labelled Unknown (not counted as overload)', O.cause.eq('Unknown').sum(), 'conservative: never inflates overload evidence')
O = O.dropna(subset=['start']); O['hours'] = (O.restored - O.start).dt.total_seconds() / 3600
bad = (O.hours < 0) | (O.hours > 720) | O.hours.isna(); good_med = O[~bad].groupby('cause')['hours'].median()
log('outages', 'restoration before start', 'hours replaced by cause median, event kept', (O.hours < 0).sum(), 'the outage happened; its duration is unknown')
log('outages', 'outage longer than 30 days', 'hours replaced by cause median, event kept', (O.hours > 720).sum(), 'almost certainly a missing restoration entry, not a 40-day outage')
O['hours_imputed'] = bad; O.loc[bad, 'hours'] = O.loc[bad, 'cause'].map(good_med).fillna(good_med.median())
O['month'] = O.start.dt.strftime('%Y-%m'); O = O[O.month.isin(MONTHS)]; O['unplanned'] = O.cause.ne('Planned')
# register
reg['transformer_kva'] = reg['transformer_kva'].astype(float)
# cross-file check: implied tariff
x = E.merge(B, on=['feeder', 'month']); x['tariff_kwh'] = x.billed_pkr / (x.billed_mwh * 1000); bt = (x.tariff_kwh < 15) | (x.tariff_kwh > 80)
log('energy+billing', 'billed MWh and billed Rs disagree (implied tariff outside Rs 15-80 per kWh)', 'kept, flagged; feeder tariff = median over months', bt.sum(), 'files disagree for that month; median is robust to it')
audit = pd.DataFrame(AUDIT); audit.to_csv(f'{OUT}/audit_log.csv', index=False)

# ---------------------------------------------------------------- trusted monthly table
idx = pd.MultiIndex.from_product([reg.feeder, MONTHS], names=['feeder', 'month']).to_frame(index=False)
Om = O.groupby(['feeder', 'month']).agg(outages=('hours', 'size'), unplanned_hours=('hours', lambda s: s[O.loc[s.index, 'unplanned']].sum()),
                                         overload_hours=('hours', lambda s: s[O.loc[s.index, 'cause'].eq('Overload')].sum())).reset_index()
M = idx.merge(E[['feeder', 'month', 'supplied_mwh', 'billed_mwh', 'peak_kw', 'meter_flag']], how='left').merge(B[['feeder', 'month', 'billed_pkr', 'paid_pkr', 'paid_eff']], how='left').merge(Om, how='left')
M[['outages', 'unplanned_hours', 'overload_hours']] = M[['outages', 'unplanned_hours', 'overload_hours']].fillna(0); M['meter_flag'] = M.meter_flag.fillna(False).astype(bool)
okL = M.supplied_mwh.notna() & M.billed_mwh.notna() & ~M.meter_flag; okP = M.billed_pkr.notna() & M.paid_pkr.notna()
M['loss_pct'] = np.where(okL, (M.supplied_mwh - M.billed_mwh) / M.supplied_mwh * 100, np.nan)
M['recovery_pct'] = np.where(okP, M.paid_eff / M.billed_pkr * 100, np.nan)
M = M.merge(reg[['feeder', 'region']]); M.round(3).to_csv(f'{OUT}/feeder_month_clean.csv', index=False)

# ---------------------------------------------------------------- feature engineering (one row per feeder)
rows = []
for r_ in reg.itertuples():
    g = M[M.feeder == r_.feeder]; ge = g[okL[g.index]]; gb = g[okP[g.index]]
    sup_yr = g.supplied_mwh.mean() * 12; bil_rs_yr = g.billed_pkr.mean() * 12
    loss = 1 - ge.billed_mwh.sum() / ge.supplied_mwh.sum(); npay = 1 - gb.paid_eff.sum() / gb.billed_pkr.sum()
    tar = (g.billed_pkr / g.billed_mwh).median()                       # Rs per MWh (realised)
    mw = sup_yr / 8760; oh = g.overload_hours.sum()
    h1, h2 = g.iloc[:6], g.iloc[6:]
    rows.append(dict(feeder=r_.feeder, region=r_.region, consumers=r_.consumers, transformer_kva=r_.transformer_kva, supplied_mwh_yr=sup_yr,
                     loss_pct=loss * 100, nonpay_pct=npay * 100, unbilled_mwh_yr=loss * sup_yr, unpaid_rs_m=npay * bil_rs_yr / 1e6, tariff_rs_mwh=tar,
                     outage_count=g.outages.sum(), outage_hours=g.unplanned_hours.sum(), overload_hours=oh,
                     peak_load_pct=g.peak_kw.max() / (r_.transformer_kva * .9) * 100, months_over_95=int((g.peak_kw / (r_.transformer_kva * .9) >= .95).sum()),
                     loss_trend_pp=h2.loss_pct.mean() - h1.loss_pct.mean(), nonpay_trend_pp=(100 - h2.recovery_pct.mean()) - (100 - h1.recovery_pct.mean()),
                     A_base=loss * sup_yr * tar / 1e6, unpaid_base=npay * bil_rs_yr / 1e6, T_per_hour=(mw * tar + r_.consumers * CH) / 1e6))
Fd = pd.DataFrame(rows); Fd['T_base'] = Fd.overload_hours * Fd.T_per_hour
pr = lambda s: s.rank(pct=True) * 100
Fd['priority'] = .30 * pr(Fd.loss_pct) + .25 * pr(Fd.nonpay_pct) + .25 * pr(Fd.outage_hours) + .20 * pr(Fd.peak_load_pct)
Fd['rank'] = Fd.priority.rank(ascending=False, method='first').astype(int)
q = lambda c: Fd[c].quantile(.75)
Fd['f_loss'] = Fd.loss_pct >= q('loss_pct'); Fd['f_pay'] = Fd.nonpay_pct >= q('nonpay_pct'); Fd['f_rel'] = ((Fd.overload_hours >= q('overload_hours')) & (Fd.overload_hours > 0)) | (Fd.peak_load_pct >= 100)
nfl = Fd[['f_loss', 'f_pay', 'f_rel']].sum(axis=1)
Fd['driver'] = np.where(nfl >= 2, 'Multiple causes', np.where(Fd.f_loss, 'Losses', np.where(Fd.f_pay, 'Non-payment', np.where(Fd.f_rel, 'Overload & outages', 'No major issue'))))
Fd['serious'] = Fd['rank'] <= 10

# ---------------------------------------------------------------- evidence
R = {}
company = dict(supplied_gwh=Fd.supplied_mwh_yr.sum() / 1000,
               unpaid_m=Fd.unpaid_rs_m.sum(), outage_hours=Fd.outage_hours.sum(), overload_hours=Fd.overload_hours.sum(), unbilled_value_m=Fd.A_base.sum())
company['loss_pct'] = Fd.unbilled_mwh_yr.sum() / Fd.supplied_mwh_yr.sum() * 100; company['nonpay_pct'] = Fd.unpaid_rs_m.sum() / (Fd.unpaid_rs_m / (Fd.nonpay_pct / 100)).sum() * 100
rg = Fd.groupby('region').agg(feeders=('feeder', 'size'), loss_mean=('loss_pct', 'mean'), loss_min=('loss_pct', 'min'), loss_max=('loss_pct', 'max'), loss_sd=('loss_pct', 'std'),
                              nonpay_mean=('nonpay_pct', 'mean'), outage_mean=('outage_hours', 'mean'), serious=('serious', 'sum')).round(2)
rg['above_company_p75_loss'] = Fd.groupby('region').f_loss.sum(); rg.to_csv(f'{OUT}/region_summary.csv')
kw = stats.kruskal(*[g.loss_pct.values for _, g in Fd.groupby('region')])
sp = lambda a, b: stats.spearmanr(a, b)
w_l = Fd.loss_pct - Fd.groupby('region').loss_pct.transform('mean'); w_p = Fd.nonpay_pct - Fd.groupby('region').nonpay_pct.transform('mean')
R['stats'] = dict(load_vs_overload=sp(Fd.peak_load_pct, Fd.overload_hours), load_vs_outage=sp(Fd.peak_load_pct, Fd.outage_hours), loss_vs_nonpay=sp(Fd.loss_pct, Fd.nonpay_pct),
                  loss_vs_nonpay_within_region=sp(w_l, w_p), kruskal=(kw.statistic, kw.pvalue))
R['stats'] = {k: [float(v[0]), float(v[1])] for k, v in R['stats'].items()}

# ---------------------------------------------------------------- investment optimisation
SUBS = [''] + [''.join(c) for n in (1, 2, 3) for c in itertools.combinations('ATSC', n) if not ('S' in c and 'C' in c)]
cost = lambda s: sum(OPT[o][1] for o in s)
eff = lambda o, t: OPT[o][2] + (OPT[o][3] - OPT[o][2]) * t
def parts(f, s, t=.5, ch=CH):
    a = f.A_base * eff('A', t) if 'A' in s else 0; p = sum(f.unpaid_base * eff(o, t) for o in 'SC' if o in s)
    h = f.overload_hours * eff('T', t) if 'T' in s else 0; tv = h * ((f.T_per_hour * 1e6 - f.consumers * CH + f.consumers * ch) / 1e6)
    return dict(cash=a + p, theft=a, unpaid=p, hours=h, rel=tv)
def gk(groups, B):
    dp = np.zeros(B + 1); ch = []
    for g in groups:
        nd = np.full(B + 1, -1e18); pk = np.zeros(B + 1, int)
        for i, (c, v, _) in enumerate(g):
            if c > B: continue
            cand = np.full(B + 1, -1e18); cand[c:] = dp[:B + 1 - c] + v; bt_ = cand > nd; nd = np.where(bt_, cand, nd); pk = np.where(bt_, i, pk)
        dp = nd; ch.append(pk)
    return dp, ch
def trace(groups, ch, b):
    out = [None] * len(groups)
    for gi in range(len(groups) - 1, -1, -1):
        c = groups[gi][ch[gi][b]]; out[gi] = c; b -= c[0]
    return out
def solve(valfn, regmin=REGMIN, minfeed=MINFEED):
    """Exact optimum. Per region: best value for every spend b, optionally forcing >= minfeed funded feeders (try each feeder as the forced one);
    across regions: knapsack over those curves, optionally with a Rs floor per region."""
    byreg = {}
    for r_, g in Fd.groupby('region'):
        fs = list(g.itertuples()); groups = [[(cost(s), valfn(f, s), (f.feeder, s)) for s in SUBS] for f in fs]
        if not minfeed:
            dp, ch = gk(groups, BUDGET); byreg[r_] = [(dp, lambda b, groups=groups, ch=ch: trace(groups, ch, b))]
        else:                                          # force feeder j to take a non-empty bundle; region curve = best over j
            opts = []
            for j in range(len(fs)):
                gj = [grp if i != j else [c for c in grp if c[0] > 0] for i, grp in enumerate(groups)]; dp, ch = gk(gj, BUDGET)
                opts.append((dp, lambda b, gj=gj, ch=ch: trace(gj, ch, b)))
            byreg[r_] = opts
    def curve(opts):
        best = np.full(BUDGET + 1, -1e18); who = np.zeros(BUDGET + 1, int)
        for j, (dp, _) in enumerate(opts): bt_ = dp > best; best = np.where(bt_, dp, best); who = np.where(bt_, j, who)
        return best, who
    cur = {r_: curve(o) for r_, o in byreg.items()}; lo = max(regmin, 1 if minfeed else 0)
    top = [[(b, cur[r_][0][b], b) for b in range(lo, BUDGET + 1) if cur[r_][0][b] > -1e17] for r_ in byreg]; dp, ch = gk(top, BUDGET); alloc = trace(top, ch, BUDGET)
    plan = {}
    for r_, a in zip(byreg, alloc):
        b = a[0]; 
        for ctr in byreg[r_][cur[r_][1][b]][1](b): plan[ctr[2][0]] = ctr[2][1]
    return plan
def evaluate(plan, t, ch=CH):
    P = dict(spend=0, cash=0, theft=0, unpaid=0, hours=0, rel=0)
    for f in Fd.itertuples():
        s = plan.get(f.feeder, ''); P['spend'] += cost(s)
        for k_, v in parts(f, s, t, ch).items(): P[k_] += v
    P['total'] = P['cash'] + P['rel']; P['payback_total_yrs'] = P['spend'] / P['total'] if P['total'] else None; P['payback_cash_yrs'] = P['spend'] / P['cash'] if P['cash'] else None
    P['feeders'] = sum(1 for s in plan.values() if s); P['regions'] = Fd[Fd.feeder.isin([k_ for k_, s in plan.items() if s])].region.nunique()
    P['rural_spend'] = sum(cost(s) for k_, s in plan.items() if Fd.set_index('feeder').region[k_] == 'Rural'); return P
rec = solve(lambda f, s: sum(parts(f, s, .5).get(k_, 0) for k_ in ('cash', 'rel')))
cashp = solve(lambda f, s: parts(f, s, .5, 0)['cash'] + parts(f, s, .5, 0)['rel'], regmin=0, minfeed=0)   # Finance view: money only, no region rule at all
worst, spent, covered = {}, 0, set()                                                         # worst-first: fix every flagged cause on top-priority feeders
NREG = Fd.region.nunique(); CMIN = cost('C')
for f in Fd.sort_values('rank').itertuples():
    s = ('A' if f.f_loss else '') + ('T' if f.f_rel else '') + ('S' if f.f_pay else '') or 'C'
    # keep enough money back to fund the cheapest option (Rs 3M) in every region not yet covered (only matters when MINFEED > 0)
    reserve = lambda: CMIN * MINFEED * len(set(Fd.region) - covered - {f.region})
    while cost(s) + spent + reserve() > BUDGET and len(s) > 1: s = s[:-1]
    if cost(s) + spent + reserve() <= BUDGET: worst[f.feeder] = s; spent += cost(s); covered.add(f.region)
STRAT = {('Recommended (value + one-feeder-per-region rule)' if REVISED else 'Recommended (value + fairness floor)'): rec, 'Cash-first (Finance view)': cashp, 'Worst-first (priority rank)': worst}
comp = []
for n, p in STRAT.items():
    for lab, t in (('low', 0), ('mid', .5), ('high', 1)):
        e = evaluate(p, t); comp.append(dict(strategy=n, scenario=lab, **{k_: round(v, 3) if v is not None else None for k_, v in e.items()}))
comp = pd.DataFrame(comp); comp.to_csv(f'{OUT}/strategy_comparison.csv', index=False)
rng = np.random.default_rng(1); draws = np.zeros(5000); cdraw = np.zeros(5000)
for f in Fd.itertuples():
    for o in rec.get(f.feeder, ''):
        u = rng.uniform(OPT[o][2], OPT[o][3], 5000); base = f.A_base if o == 'A' else f.unpaid_base if o in 'SC' else f.T_base
        draws += base * u; cdraw += base * u if o != 'T' else 0
mc = dict(p5=np.percentile(draws, 5), p50=np.percentile(draws, 50), p95=np.percentile(draws, 95), p_payback_le_1_5y=(draws * 1.5 >= evaluate(rec, .5)['spend']).mean(),
          p_cash_payback_le_2_5y=(cdraw * 2.5 >= evaluate(rec, .5)['spend']).mean())
sens = []
for ch in (0, 10, 20, 40):
    p = solve(lambda f, s: sum(parts(f, s, .5, ch)[k_] for k_ in ('cash', 'rel'))); a = set(k_ for k_, s in p.items() if s)
    sens.append(dict(rs_per_consumer_hour=ch, transformer_feeders=sum('T' in s for s in p.values()), feeders_funded=len(a), same_feeders_as_recommended=len(a & {k_ for k_, s in rec.items() if s})))
sens = pd.DataFrame(sens); sens.to_csv(f'{OUT}/sensitivity_value_of_outage_hour.csv', index=False)

# ---------------------------------------------------------------- trusted feeder dataset with plan + expected performance
Fd['plan'] = Fd.feeder.map(lambda k_: rec.get(k_, '')); Fd['cost_m'] = Fd.plan.map(cost); Fd['selected'] = Fd.plan.ne('')
for lab, t in (('low', 0), ('mid', .5), ('high', 1)):
    Fd[f'benefit_{lab}_m'] = [sum(parts(f, f.plan, t)[k_] for k_ in ('cash', 'rel')) for f in Fd.itertuples()]
t = .5
Fd['exp_loss_pct'] = [f.loss_pct * (1 - eff('A', t)) if 'A' in f.plan else f.loss_pct for f in Fd.itertuples()]
Fd['exp_nonpay_pct'] = [f.nonpay_pct * (1 - eff([o for o in 'SC' if o in f.plan][0], t)) if ('S' in f.plan or 'C' in f.plan) else f.nonpay_pct for f in Fd.itertuples()]
Fd['exp_overload_hours'] = [f.overload_hours * (1 - eff('T', t)) if 'T' in f.plan else f.overload_hours for f in Fd.itertuples()]
Fd['exp_outage_hours'] = Fd.outage_hours - (Fd.overload_hours - Fd.exp_overload_hours)
cl, cn = company['loss_pct'], company['nonpay_pct']
# ---------------------------------------------------------------- what changed versus the first brief (memo action 4)
ON = lambda p: ' + '.join(OPT[o][0].lower() for o in p) or 'nothing'
if MODE == 'original': Fo, Fc, rec_c = Fd.copy(), Fd.copy(), rec
else:
    Fo = pd.read_csv('output_original/feeder_features_trusted.csv', keep_default_na=False, na_values=['']); Fo['plan'] = Fo.plan.fillna('')
    Fc = pd.read_csv('output_corrected100/feeder_features_trusted.csv', keep_default_na=False, na_values=['']) if MODE == 'revised' else Fo; Fc['plan'] = Fc.plan.fillna('')
Fo, Fc = Fo.set_index('feeder'), Fc.set_index('feeder')
for c_, src in (('loss_pct_orig', 'loss_pct'), ('rank_orig', 'rank'), ('plan_orig', 'plan'), ('cost_orig', 'cost_m'), ('benefit_mid_orig', 'benefit_mid_m'), ('supplied_mwh_yr_orig', 'supplied_mwh_yr')): Fd[c_] = Fd.feeder.map(Fo[src])
Fd['plan_corr100'] = Fd.feeder.map(Fc.plan)
plan_rate = Fd.benefit_mid_m.sum() / max(Fd.cost_m.sum(), 1)
def change(f):
    po, pn = f.plan_orig, f.plan
    if po == pn: return 'Unchanged', ''
    gone, new = [o for o in po if o not in pn], [o for o in pn if o not in po]
    db, dc = f.benefit_mid_orig - f.benefit_mid_m, f.cost_orig - f.cost_m
    cause = ('the budget cut (Rs 100M to Rs 70M), not the meter correction: with the correction alone and Rs 100M the plan for this feeder was unchanged' if f.plan_corr100 == po
             else 'the meter correction')
    if po and not pn:
        return 'Left the plan', (f'Was funded for {ON(po)} (Rs {f.cost_orig}M, about Rs {f.benefit_mid_orig:.1f}M a year). Dropped because of {cause}. It returned Rs {f.benefit_mid_orig / f.cost_orig:.2f}M a year per Rs 1M, '
                                 f'against Rs {plan_rate:.2f}M for the Rs {BUDGET}M plan as a whole, so it was the cheapest place to cut. Its loss was {f.loss_pct_orig:.1f}% before and {f.loss_pct:.1f}% after the meter correction, so the correction does not explain the drop.')
    if pn and not po:
        return 'Entered the plan', f'Newly funded for {ON(pn)} (Rs {f.cost_m}M).'
    return 'Scaled down' if f.cost_m < f.cost_orig else 'Changed', (f'Was {ON(po)} (Rs {f.cost_orig}M); now {ON(pn)} (Rs {f.cost_m}M). Dropped: {ON(gone)}' + (f'; added: {ON(new)}' if new else '') +
                                                                    f'. Saves Rs {dc}M and gives up about Rs {db:.1f}M a year of benefit. Cause: {cause}.')
ch_ = [change(f) for f in Fd.itertuples()]; Fd['change'] = [c[0] for c in ch_]; Fd['change_reason'] = [c[1] for c in ch_]
def why(f):
    if f.selected:
        rs = [f'{OPT[o][0].lower()} ({"unbilled energy" if o == "A" else "overload outages" if o == "T" else "unpaid bills"})' for o in f.plan]
        return (f'Rank {f.rank}/40 (priority {f.priority:.0f}/100). Main driver: {f.driver.lower()}. Losses {f.loss_pct:.1f}% (company {cl:.1f}%), unpaid {f.nonpay_pct:.1f}% (company {cn:.1f}%), '
                f'{f.outage_hours:.0f} unplanned outage hours ({f.overload_hours:.0f} from overload). Funded: {", ".join(rs)} for Rs {f.cost_m}M; mid-case benefit Rs {f.benefit_mid_m:.1f}M a year.')
    return (f'Rank {f.rank}/40 (priority {f.priority:.0f}/100). Main driver: {f.driver.lower()}. Not funded: the available options would return less per rupee here than on the feeders chosen, '
            f'or the budget ran out before this feeder. Kept on the watch-list for the next round.' + (f' CHANGE VERSUS FIRST PLAN: {f.change_reason}' if f.change != 'Unchanged' else ''))
def pub(f):
    if f.selected:
        return (f'{f.feeder} ({f.region}) was chosen because the network serving this area has {f.outage_hours:.0f} hours of unplanned outages and {f.loss_pct:.0f}% of supplied energy is not billed. '
                f'The planned work targets the equipment and metering, not the people who live here. Expected: unbilled energy {f.loss_pct:.0f}% to {f.exp_loss_pct:.0f}%, overload outage hours {f.overload_hours:.0f} to {f.exp_overload_hours:.0f}.'
                + (f' With the smaller budget the work here is reduced from {ON(f.plan_orig)} to {ON(f.plan)}.' if f.change in ('Scaled down', 'Changed') else ''))
    if f.change == 'Left the plan':
        return (f'{f.feeder} ({f.region}) was in our first plan and is not funded now. CityLight\'s investment budget fell from Rs 100M to Rs 70M, and this was one of the places where the cut had to fall. '
                f'The need has not gone away: {f.loss_pct:.0f}% of the electricity supplied here is not billed and {f.outage_hours:.0f} hours of unplanned outage were recorded. '
                f'It stays at the top of the watch-list for the next round, but the board has not yet committed money or a date. This is a ranking of where limited money does most good, not a judgement of this community.')
    return (f'{f.feeder} ({f.region}) was not chosen in this round. The Rs {BUDGET}M budget covers {int(Fd.selected.sum())} of 40 feeders, and on the measures used the money recovers more or restores more hours elsewhere. '
            f'This is a ranking of where money does most good, not a judgement of this community; it stays on the watch-list.')
Fd['why'] = [why(f) for f in Fd.itertuples()]; Fd['why_public'] = [pub(f) for f in Fd.itertuples()]
Fd.drop(columns=['f_loss', 'f_pay', 'f_rel']).round(3).to_csv(f'{OUT}/feeder_features_trusted.csv', index=False)
Fd[Fd.selected][['feeder', 'region', 'plan', 'cost_m', 'benefit_low_m', 'benefit_mid_m', 'benefit_high_m', 'driver', 'rank']].round(2).to_csv(f'{OUT}/investment_plan.csv', index=False)
rec0 = solve(lambda f, s: sum(parts(f, s, .5)[k_] for k_ in ('cash', 'rel')), regmin=0, minfeed=0); reg_spend = {r_: int(sum(cost(s) for k_, s in rec.items() if Fd.set_index('feeder').region[k_] == r_)) for r_ in Fd.region.unique()}
assert min(reg_spend.values()) >= REGMIN, reg_spend
reg_n = Fd[Fd.selected].groupby('region').size().reindex(Fd.region.unique()).fillna(0).astype(int).to_dict()
assert min(reg_n.values()) >= MINFEED, reg_n; assert evaluate(rec, .5)['spend'] <= BUDGET
R.update(fair_cost=evaluate(rec0, .5)['total'] - evaluate(rec, .5)['total'], fair_cost_pct=(1 - evaluate(rec, .5)['total'] / evaluate(rec0, .5)['total']) * 100, reg_spend=reg_spend, company=company, mc={k_: float(v) for k_, v in mc.items()}, rec_mid=evaluate(rec, .5), rec_low=evaluate(rec, 0), rec_high=evaluate(rec, 1), rec_hours_company=company['outage_hours'])

# ---------------------------------------------------------------- revision facts (memo actions 4-6) shared by report, dashboard and public page
def rloss(df, reg_=None, sup='supplied_mwh_yr'):
    d = df if reg_ is None else df[df.region == reg_]; return d.unbilled_mwh_yr.sum() / d[sup].sum() * 100
Fo_ = Fo.reset_index(); Mo_ = pd.read_csv('output_original/feeder_month_clean.csv') if MODE != 'original' else M
nd = lambda d: d[(d.region == 'Rural') & d.month.isin(['2025-11', '2025-12'])].loss_pct.mean()
rest = lambda d: d[(d.region == 'Rural') & ~d.month.isin(['2025-11', '2025-12'])].loss_pct.mean()
R0 = json.load(open('output_original/results.json')) if MODE != 'original' else None
rv = None
if R0:
    reg_before = Fo_[Fo_.plan != ''].groupby('region').agg(n=('feeder', 'size'), spend=('cost_m', 'sum')).reindex(sorted(Fd.region.unique())).fillna(0).astype(int)
    reg_after = Fd[Fd.selected].groupby('region').agg(n=('feeder', 'size'), spend=('cost_m', 'sum')).reindex(sorted(Fd.region.unique())).fillna(0).astype(int)
    f35 = Fd[Fd.region == 'Rural'].sort_values('loss_pct_orig', ascending=False).iloc[0]
    rv = dict(mode=MODE, budget_before=100, budget_after=BUDGET, factor=FIX_FACTOR, fix_region=FIX_REGION, fix_window=f'{FIX_START} to {FIX_END}', rows_fixed=int(audit.loc[audit.issue.str.contains('grid meters'), 'records'].sum()) if audit.issue.str.contains('grid meters').any() else 0,
              figures=[dict(label='Rural: energy not billed (loss %)', before=rloss(Fo_, 'Rural'), after=rloss(Fd, 'Rural'), unit='%'),
                       dict(label='Rural: energy supplied (GWh a year)', before=Fo_[Fo_.region == 'Rural'].supplied_mwh_yr.sum() / 1000, after=Fd[Fd.region == 'Rural'].supplied_mwh_yr.sum() / 1000, unit=' GWh'),
                       dict(label=f'{f35.feeder} (worst Rural feeder): loss %', before=float(f35.loss_pct_orig), after=float(f35.loss_pct), unit='%'),
                       dict(label='Rural: average monthly loss, Nov-Dec 2025 only (%)', before=float(nd(Mo_)), after=float(nd(M)), unit='%'),
                       dict(label='Rural: average monthly loss, Jan-Oct 2026 (unaffected months) (%)', before=float(rest(Mo_)), after=float(rest(M)), unit='%'),
                       dict(label='Company: energy not billed (loss %)', before=rloss(Fo_), after=company['loss_pct'], unit='%')],
              plan_before=dict(n=int((Fo_.plan != '').sum()), spend=int(Fo_.cost_m.sum()), benefit=float(R0['rec_mid']['total']), hours=float(R0['rec_mid']['hours'])),
              plan_after=dict(n=int(Fd.selected.sum()), spend=int(Fd.cost_m.sum()), benefit=float(R['rec_mid']['total']), hours=float(R['rec_mid']['hours'])),
              regions=[dict(region=r_, n_before=int(reg_before.loc[r_, 'n']), n_after=int(reg_after.loc[r_, 'n']), spend_before=int(reg_before.loc[r_, 'spend']), spend_after=int(reg_after.loc[r_, 'spend'])) for r_ in reg_after.index],
              changes=[dict(feeder=f.feeder, region=f.region, change=f.change, before=f.plan_orig, after=f.plan, before_name=ON(f.plan_orig) if f.plan_orig else 'none', after_name=ON(f.plan) if f.plan else 'none', cost_before=int(f.cost_orig), cost_after=int(f.cost_m), reason=f.change_reason, consumers=int(f.consumers)) for f in Fd.itertuples() if f.change != 'Unchanged'])
R['revision'] = rv

# ---------------------------------------------------------------- web payload
payload = dict(revision=rv, budget=BUDGET, opts={k_: dict(name=v[0], cost=v[1], lo=v[2], hi=v[3]) for k_, v in OPT.items()}, company=company, ch=CH,
               feeders=Fd.round(3).drop(columns=['f_loss', 'f_pay', 'f_rel']).to_dict('records'),
               monthly=M[['feeder', 'region', 'month', 'loss_pct', 'recovery_pct', 'unplanned_hours', 'supplied_mwh']].round(2).where(lambda d: d.notna(), None).to_dict('records'))
for nm_ in ('dashboard', 'public'):
    t_ = open(f'web_templates/{nm_}.html').read().replace('/*__DATA__*/null', json.dumps(payload, default=float)); open(f'{OUT}/web/{nm_}.html', 'w').write(t_)
json.dump(dict(R, strategies=comp.to_dict('records'), sensitivity=sens.to_dict('records'), regions=rg.reset_index().to_dict('records')), open(f'{OUT}/results.json', 'w'), indent=1, default=float)
exec(open('make_report.py').read())
print(audit[['file', 'issue', 'records']].to_string()); print(comp[comp.scenario == 'mid'].to_string()); print(sens); print(R['stats']); print(mc); print(Fd[Fd.selected][['feeder', 'region', 'plan', 'rank']].to_string())
