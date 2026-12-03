"""Creates the five raw CityLight files in ./raw with the data-quality problems named in the brief.
Only needed because the lab's source files were not supplied. pipeline.py works on any files with the same columns."""
import numpy as np, pandas as pd, os
rng = np.random.default_rng(7)
os.makedirs('raw', exist_ok=True)
# region, n, consumers range, MWh/consumer/month, base loss, base non-payment, consumer types, tariff category, Rs/kWh
REG = [('Central', 10, (3000, 6000), .026, .12, .08, 'Homes;Shops', 'Domestic', 42),
       ('Industrial', 8, (700, 1800), .10, .09, .05, 'Factories;Shops', 'Industrial', 36),
       ('Suburban', 12, (2500, 5000), .030, .17, .14, 'Homes;Shops', 'Domestic', 42),
       ('Rural', 10, (600, 2000), .045, .22, .17, 'Homes;Farms', 'Agricultural', 30)]
F, i = [], 1
for reg, n, cr, upc, lb, nb, ty, cat, tar in REG:
    for _ in range(n):
        c = int(rng.integers(*cr)); loss = float(np.clip(rng.normal(lb, .04), .04, .4))
        F.append(dict(i=i, region=reg, consumers=c, mwh=c*upc*rng.uniform(.85, 1.15), loss=loss,
                      nonpay=float(np.clip(rng.normal(nb, .035)+.25*(loss-lb), .01, .4)), ratio=float(np.clip(rng.normal(.8, .15), .5, 1.2)),
                      tariff=tar*rng.uniform(.95, 1.05), types=ty, cat=cat, slope=rng.normal(0, .0012))); i += 1
for k in (3, 14, 22, 35): F[k-1]['loss'] += .14          # theft-heavy
for k in (13, 17): F[k-1]['loss'] += .20                 # hidden inside a "healthy" Industrial region
for k in (6, 18, 27): F[k-1]['nonpay'] += .15            # payment-heavy
for k in (14, 22): F[k-1]['nonpay'] += .08               # mixed
for k in (1, 10, 24, 33, 38): F[k-1]['ratio'] = rng.uniform(1.12, 1.3)  # overloaded transformers
F[21]['ratio'] = 1.15; F[13]['slope'] = .004             # F22 mixed; F14 deteriorating
months = [str(p) for p in pd.period_range('2025-11', '2026-10', freq='M')]
REN = {12: 'F12-N', 26: 'F26B'}                          # feeders renamed from 2026-05
def nm(k, t):
    if k in REN and t >= 6: return REN[k]
    return rng.choice([f'F{k:02d}', f'f{k:02d}', f'F-{k:02d}', f'Feeder {k}', f'F{k:02d} '], p=[.7, .08, .08, .08, .06])
E, B, O = [], [], []
for f in F:
    k = f['i']; cap = f['mwh']*1.25*1000/720*1.55/(f['ratio']*.9)
    f['cap'] = round(cap, -1)
    for t, m in enumerate(months):
        mo = int(m[5:]); summer = 5 <= mo <= 8
        s = 1.25 if summer else (.9 if mo in (12, 1, 2) else 1)
        sup = f['mwh']*s*rng.normal(1, .05)
        if k == 15 and m == '2026-03': sup *= 1.7        # genuine factory surge (confirmed by inspector)
        loss = float(np.clip(f['loss']+f['slope']*(t-6)+rng.normal(0, .01), .02, .55))
        bil = sup*(1-loss)
        if (k, m) in [(9, '2026-03'), (20, '2026-06'), (37, '2026-02')]: bil = sup*rng.uniform(1.03, 1.08)  # meter replaced
        peak = sup*1000/720*1.55*(1.1 if m == '2026-07' else 1)*rng.normal(1, .04)
        E.append([nm(k, t), m, sup, bil, peak, 'MWh'])
        bpk = bil*1000*f['tariff']; npr = float(np.clip(f['nonpay']+rng.normal(0, .015), .0, .6))
        B.append([nm(k, t), m, f['cat'], bpk, bpk*(1-npr)])
        lam = {'Overload': max(0, f['ratio']-.8)*14*(2 if summer else .5), 'Fault': .5*(1.8 if f['region'] == 'Rural' else 1),
               'Weather': .3*(2 if summer else 1), 'Planned': .15, 'Theft/tapping': f['loss']*1.5}
        for cause, l in lam.items():
            for _ in range(rng.poisson(l)):
                mean = {'Overload': 3, 'Fault': 4.5 if f['region'] == 'Rural' else 2.5, 'Weather': 5, 'Planned': 3, 'Theft/tapping': 1.2}[cause]
                st = pd.Timestamp(f'{m}-01')+pd.Timedelta(days=int(rng.integers(0, 28)), hours=int(rng.integers(0, 24)), minutes=int(rng.choice([0, 15, 30, 45])))
                O.append([nm(k, t), st, st+pd.Timedelta(hours=float(np.clip(rng.exponential(mean), .25, 20))), cause])
E = pd.DataFrame(E, columns=['feeder', 'month', 'supplied_mwh', 'billed_mwh', 'peak_kw', 'unit'])
Bl = pd.DataFrame(B, columns=['feeder', 'month', 'tariff_category', 'billed_pkr', 'paid_pkr'])
O = pd.DataFrame(O, columns=['feeder', 'start', 'restored', 'cause'])
reg = pd.DataFrame([dict(feeder=f"F{f['i']:02d}", region=f['region'], consumer_types=f['types'], consumers=f['consumers'], transformer_kva=f['cap']) for f in F])
reg.to_csv('raw/feeder_register.csv', index=False)

def pick(n, N, used):
    ix = [j for j in rng.permutation(N) if j not in used][:n]; used.update(ix); return ix
# ---- energy mess
u = set(); N = len(E)
ix = pick(10, N, u); E.loc[ix, ['supplied_mwh', 'billed_mwh']] *= 1000; E.loc[ix, 'unit'] = 'kWh'   # flagged kWh rows
ix = pick(4, N, u); E.loc[ix, ['supplied_mwh', 'billed_mwh']] *= 1000                                # silent kWh rows
ix = pick(5, N, u); E.loc[ix, 'supplied_mwh'] *= 10                                                  # extra-zero typos
ix = pick(3, N, u); E.loc[ix, 'peak_kw'] *= 10                                                       # hand-entered peaks
ix = pick(3, N, u); E.loc[ix, 'billed_mwh'] *= -1
ix = pick(8, N, u); E.loc[ix, 'billed_mwh'] = np.nan
ix = pick(4, N, u); E.loc[ix, 'peak_kw'] = np.nan
ix = pick(4, N, u); E.loc[ix, 'month'] = [pd.Period(m).strftime('%b-%y') for m in E.loc[ix, 'month']]    # recoverable formats
ix = pick(6, N, u); E.loc[ix, 'month'] = ['2026-13', '2026-00', '2026-02-30', 'TBD', '2025-02', '13/2026']
E = pd.concat([E, E.sample(12, random_state=3)]).sample(frac=1, random_state=4)
E.to_csv('raw/energy_records.csv', index=False)
# ---- billing mess
u = set(); N = len(Bl); Bl['billed_pkr'] = Bl['billed_pkr'].astype(object); Bl['paid_pkr'] = Bl['paid_pkr'].astype(object)
ix = pick(6, N, u); Bl.loc[ix, ['billed_pkr', 'paid_pkr']] = Bl.loc[ix, ['billed_pkr', 'paid_pkr']].astype(float)/1000   # in Rs thousand
ix = pick(15, N, u); Bl.loc[ix, 'billed_pkr'] = ['Rs ' + format(float(v), ',.0f') for v in Bl.loc[ix, 'billed_pkr']]
ix = pick(9, N, u)
for j in ix:
    v = Bl.at[Bl.index[j], 'billed_pkr']
    if not isinstance(v, str): Bl.at[Bl.index[j], 'paid_pkr'] = float(v)*1.1                                                # advance payments
ix = pick(5, N, u); Bl.loc[ix, 'paid_pkr'] = np.nan
ix = pick(6, N, u); Bl.loc[ix, 'tariff_category'] = ['domestic', 'DOM ', 'industrial', 'Domestic ', 'agri', 'Commercial'][:6]
Bl = pd.concat([Bl, Bl.sample(10, random_state=5)]).sample(frac=1, random_state=6)
Bl.to_csv('raw/billing_records.csv', index=False)
# ---- outage mess
u = set(); N = len(O); O['cause'] = O['cause'].astype(object)
for c, v in (('Overload', ['overload', 'OVERLOAD ', 'Over-load', 'Overloaded']), ('Fault', ['fault', 'FLT'])):
    ix = [j for j in pick(40, N, u) if O.at[O.index[j], 'cause'] == c][:6]; O.loc[O.index[ix], 'cause'] = [v[q % len(v)] for q in range(len(ix))]
ix = pick(10, N, u); O.loc[O.index[ix], 'cause'] = np.nan
ix = pick(6, N, u); st = O.loc[O.index[ix], 'start']; O.loc[O.index[ix], 'restored'] = st-pd.Timedelta(hours=3)     # restored before start
ix = pick(3, N, u); O.loc[O.index[ix], 'restored'] = O.loc[O.index[ix], 'start']+pd.Timedelta(days=40)             # 40-day outages
O['start'] = O['start'].dt.strftime('%Y-%m-%d %H:%M'); O['restored'] = O['restored'].dt.strftime('%Y-%m-%d %H:%M')
ix = pick(20, N, u)
for j in ix:
    for c in ('start', 'restored'):
        O.at[O.index[j], c] = pd.Timestamp(O.at[O.index[j], c]).strftime('%d/%m/%Y %H:%M')                           # dd/mm/yyyy
O = pd.concat([O, O.sample(8, random_state=8)]).sample(frac=1, random_state=9)
O.to_csv('raw/outage_logs.csv', index=False)
# ---- field notes
N_ = [('F12', '2026-05-01', 'rename', 'Feeder F12 renamed to F12-N'), ('F26', '2026-05-01', 'rename', 'Feeder F26 renamed to F26B'),
      ('F09', '2026-03-15', 'meter', 'Meter replaced; readings unreliable for the month'), ('F20', '2026-06-10', 'meter', 'Meter replaced; readings unreliable for the month'),
      ('F37', '2026-02-12', 'meter', 'Meter replaced; readings unreliable for the month'),
      ('F15', '2026-03-20', 'inspection', 'Factory restart surge confirmed by inspector; genuine demand'),
      ('F03', '2026-04-02', 'inspection', 'Illegal tapping found on several spans'), ('F14', '2026-04-20', 'inspection', 'Illegal tapping and bypassed meters found'),
      ('F01', '2026-06-05', 'inspection', 'Transformer overheating, oil leak'), ('F10', '2026-06-18', 'inspection', 'Transformer overheating'),
      ('F24', '2026-07-02', 'inspection', 'Transformer overloaded, tripping'), ('F06', '2026-05-09', 'inspection', 'Many consumers disputing bills'),
      ('F18', '2026-05-22', 'inspection', 'Large industrial arrears, payment plan pending'), ('F30', '2026-06-01', 'hand', 'Readings entered by hand for the month')]
pd.DataFrame(N_, columns=['feeder', 'date', 'type', 'note']).to_csv('raw/field_notes.csv', index=False)
print({k: len(v) for k, v in dict(energy=E, billing=Bl, outages=O).items()}, 'raw files written')
