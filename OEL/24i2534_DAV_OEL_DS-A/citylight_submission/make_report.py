# executed inside pipeline.py so every figure is read from the same variables
def md(df, cols=None):
    df = df if cols is None else df[cols]
    return '| ' + ' | '.join(map(str, df.columns)) + ' |\n|' + '---|' * len(df.columns) + '\n' + '\n'.join('| ' + ' | '.join(map(str, r)) + ' |' for r in df.values)
S = lambda n, sc: comp[(comp.strategy == n) & (comp.scenario == sc)].iloc[0]
N0, N1, N2 = list(STRAT)[0], list(STRAT)[1], list(STRAT)[2]
rm, rl, rh = S(N0, 'mid'), S(N0, 'low'), S(N0, 'high'); cm = S(N1, 'mid'); wm = S(N2, 'mid')
sel = Fd[Fd.selected].sort_values('rank'); st = R['stats']; mcr = R['mc']
opt_names = {k_: v[0] for k_, v in OPT.items()}

REV_MD = REV_BOARD = ''
if rv:
    g_ = Fd.set_index('feeder'); ch = rv['changes']; fig = rv['figures']; reg_t = pd.DataFrame(rv['regions'])
    F35 = f35.feeder
    fig_tab = pd.DataFrame([dict(Figure=x['label'], Before=f"{x['before']:.{2 if 'GWh' in x['unit'] else 1}f}{x['unit']}", After=f"{x['after']:.{2 if 'GWh' in x['unit'] else 1}f}{x['unit']}", Change=f"{x['after'] - x['before']:+.{2 if 'GWh' in x['unit'] else 1}f}{' pts' if x['unit'] == '%' else x['unit']}") for x in fig])
    rur = Fd[Fd.region == 'Rural'].sort_values('loss_pct', ascending=False)
    rur_tab = pd.DataFrame(dict(Feeder=rur.feeder, Loss_before_pct=rur.loss_pct_orig.round(1), Loss_after_pct=rur.loss_pct.round(1), Rank_before=rur.rank_orig, Rank_after=rur['rank']))
    ch_tab = pd.DataFrame([dict(Feeder=c['feeder'], Region=c['region'], Consumers=c['consumers'], Change=c['change'], Before=f"{' + '.join(opt_names[o] for o in c['before']) or 'none'} (Rs {c['cost_before']}M)",
                                After=f"{' + '.join(opt_names[o] for o in c['after']) or 'none'} (Rs {c['cost_after']}M)", Reason=c['reason']) for c in ch])
    reg_tab = reg_t.rename(columns={'n_before': 'Feeders_before', 'n_after': 'Feeders_after', 'spend_before': 'Spend_before_Rs_M', 'spend_after': 'Spend_after_Rs_M'})
    pb, pa = rv['plan_before'], rv['plan_after']; entered = [c for c in ch if c['change'] == 'Entered the plan']; left = [c for c in ch if c['change'] == 'Left the plan']; scaled = [c for c in ch if c['change'] in ('Scaled down', 'Changed')]
    ch_tab.to_csv(f'{OUT}/plan_changes.csv', index=False); fig_tab.to_csv(f'{OUT}/before_after_figures.csv', index=False)
    # price of protecting the worst Rural feeder (what it would take to keep it)
    prot = solve(lambda f, s: sum(parts(f, s, .5)[k_] for k_ in ('cash', 'rel')) + (1e4 if (f.feeder == F35 and 'A' in s) else 0)); ep = evaluate(prot, .5)
    prot_drop = [k_ for k_, v in rec.items() if v and not prot.get(k_)]; prot_cut = {k_: (rec[k_], prot.get(k_, '')) for k_ in rec if rec.get(k_) != prot.get(k_, '') and k_ != F35}
    prot_txt = '; '.join(f"{k_}: {' + '.join(opt_names[o] for o in a) or 'none'} to {' + '.join(opt_names[o] for o in b) or 'none'}" for k_, (a, b) in prot_cut.items())
    R['protect_worst_rural'] = dict(feeder=F35, benefit=ep['total'], benefit_recommended=rm.total, cost=ep['spend'], changes=prot_txt, rural_spend=ep['rural_spend'])
    gc = lambda k_: int(g_.loc[k_, 'consumers']); lost_ben = rm.total - ep['total']
    unc = f"""* **The data do not obviously show the meter fault, and I applied the correction anyway because the board's engineers confirmed it.** If Rural supply had been over-read by 14%, Rural's recorded loss in Nov to Dec would sit about 14 points above its normal level. In our file it does not: raw Rural loss in Nov to Dec is {fig[3]['before']:.1f}% against {fig[4]['before']:.1f}% in Jan to Oct. After dividing by 1.14 the Nov to Dec loss falls to {fig[3]['after']:.1f}%, about half the rest of the year, which creates a visible step in each Rural monthly chart (and slightly inflates the "loss trend" feature for Rural feeders). Either the file's supplied figures were already partly adjusted, the fault was smaller in our records, or Rural losses really did fall for two months. This needs the engineers' confirmation before anyone quotes the corrected Nov to Dec Rural numbers. It does not change the decision: the first plan and the correction-only plan are identical.
- **Only two of the four affected months are in our data.** The memo says Sep to Dec 2025; our 12-month window starts in Nov 2025, so only Nov and Dec ({rv['rows_fixed']} feeder-months) could be corrected; Sep and Oct sit outside the data and need nothing. A longer window would show a larger correction.
- **We assume the fault stopped in December 2025.** Engineers confirmed Sep to Dec. If the meters were also over-reading in other months (we have no evidence either way), Rural losses are still overstated and F35's case is weaker than shown. Ask the engineers to confirm that Jan to Oct 2026 readings were checked.
- **The correction does not change the decision.** With the correction alone and Rs 100M, the plan is identical to the first one (see `output_corrected100/`). Every change listed above comes from the budget cut. Rural's loss % fell only {abs(fig[0]['after'] - fig[0]['before']):.1f} points because 2 of 12 months moved by 12%.
- **Rural's remaining case rests on the other 10 months.** After correction {F35} still loses {g_.loc[F35, 'loss_pct']:.1f}% of its energy, the highest in its region. Part of that is technical loss, which anti-theft cabling cannot recover; no file separates the two, so the Rs {g_.loc[F35, 'benefit_mid_m'] if g_.loc[F35, 'selected'] else g_.loc[F35, 'benefit_mid_orig']:.1f}M a year we once expected from F35 is uncertain.
- **Effect ranges are the board's estimates**, independent across options. At the 'low' end the revised plan is worth Rs {R['rec_low']['total']:.1f}M a year; at the 'high' end Rs {R['rec_high']['total']:.1f}M. Monte Carlo 5th to 95th percentile: Rs {mcr['p5']:.1f}M to Rs {mcr['p95']:.1f}M.
- **The Rs 20 per consumer-hour value of an outage is an assumption.** The funded set changes with it (section 7 table): at Rs 10 or less no transformer is funded, at Rs 20 one, at Rs 40 three.
- **The Rs 3M community programme at F40 is a thin way to meet the regulator's condition.** Its effect range (10 to 25% less unpaid money) is the weakest evidence in the plan. It satisfies the letter of the condition, not necessarily its intent.
- **The data are synthetic**, built to contain the planted problems; real data may differ."""
    dis = f"""**Rural consumers (F35 and the Rural region).** Rural now receives Rs {int(reg_t.loc[reg_t.region == 'Rural', 'spend_after'].iloc[0])}M of Rs {BUDGET}M (before: Rs {int(reg_t.loc[reg_t.region == 'Rural', 'spend_before'].iloc[0])}M of Rs 100M). **{F35}** ({gc(F35)} consumers, {g_.loc[F35, 'loss_pct']:.0f}% of energy unbilled, the worst in the region) lost its anti-theft cabling and **F40** ({gc('F40')} consumers) was cut from smart metering to the community programme. Rural is hit hardest, although the faulty meters were CityLight's own and the fault made Rural look worse in Nov and Dec. *What to tell them:* the over-reading was CityLight's meter fault, not theft by them, and it has been corrected; their loss figures fell from {fig[0]['before']:.1f}% to {fig[0]['after']:.1f}%; the budget cut, not their record, removed the cabling; {F35} is first on the watch-list for the next round; a date for reviewing it should be published; and the community programme at F40 is funded. Do not tell them the work is only postponed unless the board commits to a date.

**Industrial region, F18** ({gc('F18')} consumers): the smart-metering plan to follow up large arrears was dropped. *What to tell them:* the payment plan already pending (inspector note) continues without new metering; bills are not being treated as suspect; the metering will be reconsidered next round.

**Suburban region, F22** ({gc('F22')} consumers, rank 1 of 40): keeps anti-theft cabling but loses the community recovery programme. *What to tell them:* the biggest problem (unbilled energy) is being fixed; the unpaid-bill support is delayed, and non-payment on this feeder is still being watched.

**All consumers on feeders that stay unfunded ({40 - pa['n']} of 40, up from {40 - pb['n']}), above all the heavily loaded ones.** Overload outage hours avoided: {pb['hours']:.0f} a year in the first plan, {pa['hours']:.0f} now ({'unchanged, because both plans fund only the F01 transformer' if round(pb['hours']) == round(pa['hours']) else 'lower'}), so about {100 - pa['hours'] / company['overload_hours'] * 100:.0f}% of the company's overload hours stay unaddressed. *What to tell them:* the list of unfunded feeders and their outage hours is public, funding is ranked by where Rs 1M does most good and not by who complains loudest, and the ranking will be re-run when the budget changes."""
    REV_MD = f"""
## 0. Emergency revision (board memo): what changed and why
Three facts changed: the budget fell from Rs 100M to **Rs {BUDGET}M** (hard ceiling), the regulator now requires **at least one improved feeder in every one of the four regions** (this replaces my Rs 20M-per-region floor, which would cost Rs 80M and is impossible at Rs 70M), and the **Rural grid meters over-reported supplied energy by 14%** from Sep to Dec 2025 (recorded = actual x 1.14).

**Action 1: data corrected in the script.** In `pipeline.py` (`METER_FIX`), after the unit and typo repairs and before any screening, `supplied_mwh` of every Rural feeder for 2025-09 to 2025-12 is divided by 1.14. Billed energy, payments, peak load and outages are untouched. {rv['rows_fixed']} feeder-months were changed and logged in `audit_log.csv`. All features, priority scores and the optimisation are recomputed from the corrected table. Run `python run_all.py` to rebuild the first plan, the correction-only plan and the revised plan side by side.

**Action 5: key figures before and after the correction.**
{md(fig_tab)}

Rural feeders, before and after the correction (loss is billed energy missing from supplied energy):
{md(rur_tab)}

**Action 2: revised plan.** {pa['n']} feeders, Rs {pa['spend']}M, expected benefit Rs {pa['benefit']:.1f}M a year at mid effectiveness (first plan: {pb['n']} feeders, Rs {pb['spend']}M, Rs {pb['benefit']:.1f}M). Every region has at least one funded feeder: Rural through F40 only. Spend and funded feeders by region:
{md(reg_tab)}

**Action 4: feeders that entered or left the plan.**
Left: {', '.join(c['feeder'] for c in left) or 'none'}. Entered: {', '.join(c['feeder'] for c in entered) or 'none (there is no spare money to add anyone, and the first plan already covered all four regions)'}. Scaled down: {', '.join(c['feeder'] for c in scaled) or 'none'}.
{md(ch_tab)}

**What the meter correction did and did not do.** It lowered Rural loss slightly and moved some Rural ranks by one place, but it did **not** change the funded set: with the correction and the old Rs 100M budget, the plan is identical to the first one. The budget cut is what changed the plan. The cuts fell on the bundles with the lowest return per rupee. Rural lost most because its feeders carry less energy, so a fixed-price option recovers less money there (F35's cabling returned Rs {g_.loc[F35, 'benefit_mid_orig'] / g_.loc[F35, 'cost_orig']:.2f}M a year per Rs 1M, the lowest in the first plan).

**Price of the regulator's condition.** Cash-first (ignoring regions) funds {int(cm.regions)} regions and Rs {cm.total:.1f}M a year; the revised plan is worth Rs {rm.total:.1f}M, so the regional condition costs Rs {R['fair_cost']:.1f}M a year ({R['fair_cost_pct']:.0f}%). **What it would take to keep {F35}:** forcing its anti-theft cabling into the plan gives Rs {ep['total']:.1f}M a year (Rs {lost_ben:.1f}M less) and requires changes elsewhere: {prot_txt or 'none'}. That is the choice the board is making by not funding it.

**Action 6: who is now disadvantaged, and what the company should tell them.**
{dis}

**What I am still uncertain about.**
{unc}
"""
    REV_BOARD = f"""
**Emergency revision.** Budget Rs 100M to Rs {BUDGET}M; regulator's condition (one improved feeder in each of 4 regions) met; Rural meters corrected (supplied / 1.14, Nov to Dec 2025 in our window). Key figure: Rural loss {fig[0]['before']:.1f}% before correction, {fig[0]['after']:.1f}% after; company loss {fig[5]['before']:.1f}% to {fig[5]['after']:.1f}%. **Left the plan:** {', '.join(c['feeder'] + ' (' + c['region'] + ')' for c in left) or 'none'}. **Entered:** {', '.join(c['feeder'] for c in entered) or 'none'}. **Scaled down:** {', '.join(c['feeder'] for c in scaled) or 'none'}. The correction did not change the decision; the budget cut did. Most disadvantaged: Rural consumers (Rural receives Rs {int(reg_t.loc[reg_t.region == 'Rural', 'spend_after'].iloc[0])}M, down from Rs {int(reg_t.loc[reg_t.region == 'Rural', 'spend_before'].iloc[0])}M). Keeping {F35} would cost Rs {lost_ben:.1f}M a year of benefit elsewhere. Details, reasons and the message for affected communities: report section 0.
"""
sel_tab = pd.DataFrame(dict(Feeder=sel.feeder, Region=sel.region, Rank=sel['rank'], Driver=sel.driver, Options=sel.plan.map(lambda s: ' + '.join(opt_names[o] for o in s)), Cost_Rs_M=sel.cost_m,
                            Benefit_low=sel.benefit_low_m.round(1), Benefit_mid=sel.benefit_mid_m.round(1), Benefit_high=sel.benefit_high_m.round(1)))
top10 = Fd.sort_values('rank').head(10); top_tab = pd.DataFrame(dict(Rank=top10['rank'], Feeder=top10.feeder, Region=top10.region, Driver=top10.driver, Loss_pct=top10.loss_pct.round(1), Unpaid_pct=top10.nonpay_pct.round(1),
                                                                      Outage_h=top10.outage_hours.round(0), Peak_load_pct=top10.peak_load_pct.round(0), Funded=top10.selected.map({True: 'yes', False: 'no'})))
cmp_tab = pd.DataFrame([dict(Strategy=n, Spend_Rs_M=int(S(n, 'mid').spend), Feeders=int(S(n, 'mid').feeders), Regions=int(S(n, 'mid').regions), Rural_spend_M=int(S(n, 'mid').rural_spend),
                             Benefit_low=round(S(n, 'low').total, 1), Benefit_mid=round(S(n, 'mid').total, 1), Benefit_high=round(S(n, 'high').total, 1),
                             Overload_h_avoided_mid=round(S(n, 'mid').hours), Payback_yrs_mid=round(S(n, 'mid').payback_total_yrs, 2), Cash_payback_yrs_mid=round(S(n, 'mid').payback_cash_yrs, 2)) for n in STRAT])
drv = Fd.groupby('driver').size().to_dict(); trouble_drv = top10.driver.value_counts().to_dict()
wr = rg.loc[rg.loss_max.sub(rg.loss_mean).idxmax()]; wreg = rg.loss_max.sub(rg.loss_mean).idxmax()
errs = audit[audit.action.str.contains('dropped|divided|multiplied|set to missing|replaced')]; tidy = audit[audit.action.str.contains('standardised|mapped|parsed|converted')]; warns = audit[audit.action.str.contains('flagged')]
pct_hours = rm.hours / company['overload_hours'] * 100
fmt = lambda p: f'{p[0]:+.2f} (p={p[1]:.3g})'
head = f'Recommended plan: {int(rm.feeders)} feeders, Rs {int(rm.spend)}M, expected benefit Rs {rm.total:.1f}M a year (low Rs {rl.total:.1f}M, high Rs {rh.total:.1f}M), payback {rm.payback_total_yrs:.1f} years at mid effectiveness'

RULE_SHORT = 'at least one funded feeder per region' if REVISED else 'Rs 20M floor per region'
open(f'{OUT}/workflow.mmd', 'w').write(f'''flowchart LR
 A[5 raw files: register, energy, billing, outages, notes] --> B[Audit: duplicates, units, dates, names, signs, outliers]
 B --> B2[Board memo: Rural supplied energy / 1.14 for 2025-09..12, logged]
 B2 --> C[Clean + log every change to audit_log.csv]
 C --> D[Join on feeder + month: feeder_month_clean.csv]
 D --> E[Features: 11 per feeder + priority score]
 E --> F[Evidence: regions, Spearman, Kruskal-Wallis]
 E --> G[Optimiser: budget Rs {BUDGET}M, {RULE_SHORT}, options A/T/S/C]
 G --> H[Scenarios low / mid / high + Monte Carlo + payback]
 H --> I[feeder_features_trusted.csv + investment_plan.csv]
 I --> J[Stage 2: dashboard.html boardroom BI]
 I --> K[Stage 3: public.html D3 story]
 I --> L[Report, decision log, board one-pager]
 I --> M[Compare with first plan: plan_changes.csv, before/after]
''')
open(f'{OUT}/report.md', 'w').write(f'''# CityLight Recovery Analysis: Report
*Stage 1 report, revised after the board's emergency memo (Rs 70M, one feeder per region, Rural meter correction). Every number below is written by `pipeline.py` from the same variables that feed the dashboard and public page, so figures agree across outputs.*

{REV_MD}
**Data note.** The five source files were not supplied with the brief, so `generate_data.py` builds synthetic files that contain every problem the brief lists (duplicates, mixed units, impossible dates, renamed feeders, hand-entered slips, meter replacements). `pipeline.py` runs unchanged on real files with the same columns. All findings describe the synthetic data.

## 1. What "best" means
Best = the plan that **maximises expected yearly benefit** (Rs recovered from unbilled energy and unpaid bills, plus outage hours avoided valued at Rs {CH} per consumer-hour and the revenue lost in them) **within Rs {BUDGET}M**, with {"the regulator's condition that **every region gets at least one improved feeder**" if REVISED else f"a **fairness floor of Rs {REGMIN}M per region**"} so no region is left out (Regulator, Consumer Representative). Reliability is reported separately in hours. Success measures: loss % (unbilled / supplied), non-payment % (unpaid / billed, capped at 100% recovery), unplanned outage hours, overload outage hours, payback years.

## 2. Tools and justification
| Tool | Why |
|---|---|
| Python (pandas, numpy, scipy) | One re-runnable script; audit trail; exact tests; no manual clicks |
| Knapsack dynamic programming | Exact optimum for 40 feeders x 12 option bundles under a budget (no heuristic guesswork) |
| Self-contained HTML/JS dashboard | Boardroom BI with related tables and calculated measures; runs offline, any laptop (Power BI/Tableau are not installed) |
| D3.js v7 | Explicit control of enter / update / exit and transitions, as Stage 3 requires |

## 3. Workflow
```mermaid
{open(f"{OUT}/workflow.mmd").read()}```

## 4. Audit: what was wrong, what changed, how many rows
{md(audit, ['file', 'issue', 'action', 'records'])}

**Values changed or rows removed: {int(errs.records.sum())}. Formatting standardised (names, dates, units, text amounts): {int(tidy.records.sum())}. Warnings kept (suspicious but possibly real): {int(warns.records.sum())}.** Rule of thumb used: a value is an *error* when the data itself proves it (negative energy, impossible month, 10x or 1000x the feeder's own scale that lands back in range after dividing); it is a *warning* when it could be real (summer and July heatwave peaks, a confirmed factory surge, billed > supplied in a meter-replacement month, paid > billed). Nothing was removed only for being unusual.

## 5. Engineered features (feeder_features_trusted.csv)
Losses: `loss_pct`, `unbilled_mwh_yr`, `A_base` (Rs M value of unbilled energy). Payment: `nonpay_pct`, `unpaid_rs_m`. Reliability: `outage_count`, `outage_hours` (unplanned), `overload_hours`. Loading: `peak_load_pct` (peak kW / 90% of kVA), `months_over_95`. Change over time: `loss_trend_pp`, `nonpay_trend_pp` (H2 minus H1). Priority: `priority` = 0.30 loss % + 0.25 non-payment % + 0.25 outage hours + 0.20 peak loading, each as a percentile rank (rates, not totals, so small rural feeders are not buried by big ones), and `rank`. Also `driver` (losses / non-payment / overload & outages / multiple).

## 6. Findings
**Feeders in serious trouble (top 10 by priority) and why.**
{md(top_tab)}
Driver mix across all 40 feeders: {drv}. Among the top 10: {trouble_drv}. They are **not** all in trouble for the same reason: some are loss problems, some payment problems, some transformer problems, and a few combine two or three.

**Do regional averages hide differences?** Yes. In {wreg} the average loss is {wr.loss_mean:.1f}% but feeders range from {wr.loss_min:.1f}% to {wr.loss_max:.1f}%, so the average describes almost none of them. Feeders above the company's 75th-percentile loss per region: {rg.above_company_p75_loss.to_dict()}. Region differences in loss are {'statistically clear' if st['kruskal'][1] < .05 else 'not statistically clear with only 40 feeders'} (Kruskal-Wallis H={st['kruskal'][0]:.1f}, p={st['kruskal'][1]:.3g}), and either way a region label is a poor guide to any single feeder.
{md(rg.reset_index())}

**Overload and outages.** Peak loading vs overload outage hours: Spearman rho {fmt(st['load_vs_overload'])}; vs all unplanned outage hours {fmt(st['load_vs_outage'])}. Association is clear. Part of it is built in (overload outages are a subset of all outages), and a feeder-level correlation cannot prove that loading *causes* outages, only that heavily loaded feeders have more of them.

**Losses and non-payment.** Raw Spearman rho {fmt(st['loss_vs_nonpay'])}. After removing each region's average, rho {fmt(st['loss_vs_nonpay_within_region'])}. {'There is no reliable relationship at feeder level, so fixing theft should not be expected to fix payment (or the reverse): they are separate problems needing separate options.' if st['loss_vs_nonpay'][1] >= .05 else 'The raw link is partly a region effect (regions sit high or low on both); within regions it is weaker, so a third factor can drive both.'} Neither result shows that one problem causes the other.

**Errors vs warnings.** See section 4. Errors are corrected or dropped with a reason; warnings stay in the data and are flagged.

## 7. Investment plan
Rules applied: smart metering and community programme never share a feeder; options priced Rs 12M / 15M / 8M / 3M; effect = low end, midpoint or high end of the stated range; ranges apply to the feeder's own measured unbilled energy, unpaid amount or overload hours.
{md(sel_tab)}

**Comparison with alternatives (annual benefit in Rs M; payback in years; "cash payback" counts money only, ignoring the valued outage hours).**
{md(cmp_tab)}

Under mid effectiveness the recommended plan avoids {rm.hours:.0f} overload outage hours ({pct_hours:.0f}% of the company's overload hours). Monte Carlo over the effectiveness ranges (5,000 draws): 5th / median / 95th percentile benefit Rs {mcr['p5']:.1f}M / {mcr['p50']:.1f}M / {mcr['p95']:.1f}M; chance the plan pays back within 1.5 years {mcr['p_payback_le_1_5y'] * 100:.0f}%; chance money recovered alone pays back within 2.5 years {mcr['p_cash_payback_le_2_5y'] * 100:.0f}%.\n\n**Price of fairness.** Spend per region: {R['reg_spend']}. Requiring {'at least one funded feeder per region' if REVISED else f'at least Rs {REGMIN}M per region'} costs Rs {R['fair_cost']:.1f}M a year ({R['fair_cost_pct']:.0f}%) compared with the best plan that ignores regions. That is the trade-off the Consumer Representative and Regulator are asking the board to accept.

**Sensitivity to the Rs per consumer-hour assumption (the weakest number in the model).**
{md(sens)}

## 8. Limits and honest wording
- Effect ranges are the board's estimates, treated as independent across options; combining anti-theft cabling with smart metering may overlap, so the high case is optimistic.
- Part of "unbilled" energy is technical loss that cabling cannot recover; no file separates theft from technical loss or metering error.
- Outage hours are feeder-level, not customer-minutes. Rs {CH} per consumer-hour is an assumption, tested in section 7.
- All statements are associations. Selection reflects where money does most good under the stated rules, not blame on any community.

## 9. Files
`output/feeder_features_trusted.csv`, `feeder_month_clean.csv`, `investment_plan.csv`, `audit_log.csv`, `strategy_comparison.csv`, `web/dashboard.html`, `web/public.html`, `decision_log.md`, `board_recommendation.md`, `workflow.mmd`{', `plan_changes.csv`, `before_after_figures.csv` (revised run); first plan in `output_original/`, correction-only in `output_corrected100/`' if REVISED else ''}.
''')
open(f'{OUT}/decision_log.md', 'w').write(f'''# Decision log
| # | Decision | Alternatives considered | Reason |
|---|---|---|---|
| 1 | Define "best" as yearly benefit within Rs {BUDGET}M plus {'at least one funded feeder per region' if REVISED else f'a Rs {REGMIN}M floor per region'} | Pure cash return; pure reliability | Finance, Engineer, Consumer Rep and Regulator all get a stated share; floor makes fairness testable |
| 2 | Drop exact duplicate rows | Keep | Identical in every field, double counts |
| 3 | Convert kWh rows (flagged and 1000x silent) to MWh | Drop them | Value is correct once the unit is fixed |
| 4 | Divide 10x outliers by 10 only if the result is within 35% of the feeder median | Drop; keep | Hand-entry slip; leaves genuine surges alone |
| 5 | Keep surges, heatwave peaks, paid > billed, billed > supplied; flag as warnings | Remove | Could be real; inspector note confirms the F15 surge |
| 6 | Exclude meter-replacement months from loss % only | Exclude entire month | Field notes say readings unreliable; other fields still valid |
| 7 | Months with invalid dates dropped, not guessed | Guess month | Wrong placement is worse than a gap |
| 8 | Outage with negative or 30+ day duration: keep the event, use cause-median hours | Drop; keep raw | Outage happened; duration impossible |
| 9 | Planned outages excluded from reliability hours; Unknown cause never counted as overload | Include | Regulator measures unplanned supply; avoids inflating overload |
| 10 | Priority uses rates (percentile ranks), not totals | Rs totals | Totals favour big urban feeders |
| 11 | Realised tariff per feeder = median billed Rs / billed MWh | Single tariff | Industrial, domestic and agricultural tariffs differ |
| 12 | Effect = linear between low and high ends (slider t in 0..1) | Fixed midpoint | Lets users test assumptions; mid = 50% |
| 13 | Value of an avoided outage hour = revenue lost + Rs {CH} per consumer | Revenue only | Revenue alone ignores the Chief Engineer and Regulator; sensitivity in report |
| 14 | Exact knapsack optimiser | Greedy ranking | Greedy mis-handles bundles and the Rs {BUDGET}M cap |
| 15 | Rejected alternative: {N1} | Worst-first | See board one-pager |
{"""| 16 | Memo: correct Rural supplied energy by dividing by 1.14 for 2025-09..12, inside the script, after unit fixes and before outlier screens | Edit the CSV by hand; scale all Rural months | Reproducible and logged; memo says billed, payments, peak and outages are unaffected, and only the stated months |
| 17 | Memo: replace the Rs 20M-per-region floor with at least one funded feeder per region | Keep Rs 20M floor | 4 x Rs 20M = Rs 80M exceeds the new Rs 70M ceiling; the regulator asked for one feeder |
| 18 | Run three versions (original, correction only, revised) from one script | Compare by hand | Separates the effect of the data correction from the effect of the budget cut; feeds plan_changes.csv |
| 19 | Cash-first alternative kept as reference but ignores the regional condition | Force it to comply | Shows what the regulator's condition costs |""" if REVISED else ''}
''')
rej_note = f'Cash-first recovers more money (Rs {cm.cash:.1f}M a year vs Rs {rm.cash:.1f}M) but funds {int(cm.regions)} region(s) and avoids only {cm.hours:.0f} overload outage hours (recommended: {rm.hours:.0f}); rural spend Rs {int(cm.rural_spend)}M vs Rs {int(rm.rural_spend)}M.'
open(f'{OUT}/board_recommendation.md', 'w').write(f'''# CityLight board recommendation (one page)
**Decision.** Fund {int(rm.feeders)} feeders with Rs {int(rm.spend)}M of the Rs {BUDGET}M.

**Selected feeders and spending.**
{md(sel_tab, ['Feeder', 'Region', 'Options', 'Cost_Rs_M'])}

**Expected benefits (yearly).** Low Rs {rl.total:.1f}M, mid Rs {rm.total:.1f}M, high Rs {rh.total:.1f}M (of which money recovered at mid Rs {rm.cash:.1f}M). Payback: {rm.payback_total_yrs:.1f} years at mid (low {rl.payback_total_yrs:.1f}, high {rh.payback_total_yrs:.1f}); counting recovered money only, {rm.payback_cash_yrs:.1f} years at mid. Overload outage hours avoided at mid: {rm.hours:.0f} ({pct_hours:.0f}% of the company's overload hours). Every region receives {'at least one funded feeder' if REVISED else f'at least Rs {REGMIN}M'} (spend by region: {R['reg_spend']}); this fairness rule costs Rs {R['fair_cost']:.1f}M a year ({R['fair_cost_pct']:.0f}%) against a plan that ignores regions.

**Main risks.** (1) Effect ranges are estimates; Monte Carlo chance of payback within 1.5 years is {mcr['p_payback_le_1_5y'] * 100:.0f}%. (2) Part of "unbilled" energy is technical loss, so cabling may recover less. (3) The value of an avoided outage hour (Rs {CH} per consumer) is an assumption; changing it shifts the transformer choices (see report section 7). (4) Meter and renaming quirks may still hide errors.

**Rejected alternative: {N1}.** {rej_note}

{REV_BOARD}
**One question our data cannot answer.** How much of each feeder's unbilled energy is theft, technical loss or metering error? No file separates them, and anti-theft cabling only helps with the first.
''')