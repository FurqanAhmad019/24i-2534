# CityLight Recovery Analysis: Report
*Stage 1 report, revised after the board's emergency memo (Rs 70M, one feeder per region, Rural meter correction). Every number below is written by `pipeline.py` from the same variables that feed the dashboard and public page, so figures agree across outputs.*


**Data note.** The five source files were not supplied with the brief, so `generate_data.py` builds synthetic files that contain every problem the brief lists (duplicates, mixed units, impossible dates, renamed feeders, hand-entered slips, meter replacements). `pipeline.py` runs unchanged on real files with the same columns. All findings describe the synthetic data.

## 1. What "best" means
Best = the plan that **maximises expected yearly benefit** (Rs recovered from unbilled energy and unpaid bills, plus outage hours avoided valued at Rs 20 per consumer-hour and the revenue lost in them) **within Rs 100M**, with a **fairness floor of Rs 20M per region** so no region is left out (Regulator, Consumer Representative). Reliability is reported separately in hours. Success measures: loss % (unbilled / supplied), non-payment % (unpaid / billed, capped at 100% recovery), unplanned outage hours, overload outage hours, payback years.

## 2. Tools and justification
| Tool | Why |
|---|---|
| Python (pandas, numpy, scipy) | One re-runnable script; audit trail; exact tests; no manual clicks |
| Knapsack dynamic programming | Exact optimum for 40 feeders x 12 option bundles under a budget (no heuristic guesswork) |
| Self-contained HTML/JS dashboard | Boardroom BI with related tables and calculated measures; runs offline, any laptop (Power BI/Tableau are not installed) |
| D3.js v7 | Explicit control of enter / update / exit and transitions, as Stage 3 requires |

## 3. Workflow
```mermaid
flowchart LR
 A[5 raw files: register, energy, billing, outages, notes] --> B[Audit: duplicates, units, dates, names, signs, outliers]
 B --> B2[Board memo: Rural supplied energy / 1.14 for 2025-09..12, logged]
 B2 --> C[Clean + log every change to audit_log.csv]
 C --> D[Join on feeder + month: feeder_month_clean.csv]
 D --> E[Features: 11 per feeder + priority score]
 E --> F[Evidence: regions, Spearman, Kruskal-Wallis]
 E --> G[Optimiser: budget Rs 100M, Rs 20M floor per region, options A/T/S/C]
 G --> H[Scenarios low / mid / high + Monte Carlo + payback]
 H --> I[feeder_features_trusted.csv + investment_plan.csv]
 I --> J[Stage 2: dashboard.html boardroom BI]
 I --> K[Stage 3: public.html D3 story]
 I --> L[Report, decision log, board one-pager]
 I --> M[Compare with first plan: plan_changes.csv, before/after]
```

## 4. Audit: what was wrong, what changed, how many rows
| file | issue | action | records |
|---|---|---|---|
| energy | exact duplicate rows | dropped | 12 |
| energy | inconsistent feeder names (case, spaces, "F-01", "Feeder 1") | standardised to F## id | 152 |
| energy | feeder renamed mid-year (F12-N, F26B) | mapped back to original id using field notes | 12 |
| energy | month in non-standard format (e.g. Mar-26) | converted to YYYY-MM | 4 |
| energy | invalid / impossible / out-of-window month (2026-13, 2026-02-30, TBD ...) | dropped | 6 |
| energy | rows labelled kWh mixed with MWh | converted to MWh | 10 |
| energy | unit-less rows ~1000x feeder median (silent kWh) | divided by 1000 | 4 |
| energy | energy: extra-zero typo in supplied_mwh (about 10x feeder median) | divided by 10 (corrected) | 5 |
| energy | energy: extra-zero typo in peak_kw (about 10x feeder median) | divided by 10 (corrected) | 3 |
| energy | negative / zero billed_mwh | set to missing | 3 |
| energy | billed > supplied in a month with a meter-replacement note | kept, flagged, excluded from loss % only | 2 |
| energy | unusual supplied_mwh (>40% from feeder median) | kept, flagged as warning | 1 |
| energy | unusual billed_mwh (>40% from feeder median) | kept, flagged as warning | 2 |
| energy | unusual peak_kw (>40% from feeder median) | kept, flagged as warning | 14 |
| energy | missing billed_mwh / peak_kw | left missing (no imputation) | 15 |
| billing | exact duplicate rows | dropped | 10 |
| billing | inconsistent feeder names (case, spaces, "F-01", "Feeder 1") | standardised to F## id | 137 |
| billing | feeder renamed mid-year (F12-N, F26B) | mapped back to original id using field notes | 12 |
| billing | amounts stored as text ("Rs 1,234,567") | stripped to numbers | 15 |
| billing | amounts in Rs thousand mixed with Rs | multiplied by 1000 | 6 |
| billing | paid > billed | kept, recovery capped at 100% | 10 |
| billing | missing paid amount | left missing | 5 |
| outages | exact duplicate rows | dropped | 8 |
| outages | inconsistent feeder names (case, spaces, "F-01", "Feeder 1") | standardised to F## id | 395 |
| outages | feeder renamed mid-year (F12-N, F26B) | mapped back to original id using field notes | 42 |
| outages | dd/mm/yyyy timestamps mixed with ISO | parsed with explicit day-first format | 20 |
| outages | cause spelled many ways (OVERLOAD, Over-load, FLT) | mapped to 6 standard causes | 12 |
| outages | missing cause | labelled Unknown (not counted as overload) | 10 |
| outages | restoration before start | hours replaced by cause median, event kept | 6 |
| outages | outage longer than 30 days | hours replaced by cause median, event kept | 3 |

**Values changed or rows removed: 66. Formatting standardised (names, dates, units, text amounts): 796. Warnings kept (suspicious but possibly real): 19.** Rule of thumb used: a value is an *error* when the data itself proves it (negative energy, impossible month, 10x or 1000x the feeder's own scale that lands back in range after dividing); it is a *warning* when it could be real (summer and July heatwave peaks, a confirmed factory surge, billed > supplied in a meter-replacement month, paid > billed). Nothing was removed only for being unusual.

## 5. Engineered features (feeder_features_trusted.csv)
Losses: `loss_pct`, `unbilled_mwh_yr`, `A_base` (Rs M value of unbilled energy). Payment: `nonpay_pct`, `unpaid_rs_m`. Reliability: `outage_count`, `outage_hours` (unplanned), `overload_hours`. Loading: `peak_load_pct` (peak kW / 90% of kVA), `months_over_95`. Change over time: `loss_trend_pp`, `nonpay_trend_pp` (H2 minus H1). Priority: `priority` = 0.30 loss % + 0.25 non-payment % + 0.25 outage hours + 0.20 peak loading, each as a percentile rank (rates, not totals, so small rural feeders are not buried by big ones), and `rank`. Also `driver` (losses / non-payment / overload & outages / multiple).

## 6. Findings
**Feeders in serious trouble (top 10 by priority) and why.**
| Rank | Feeder | Region | Driver | Loss_pct | Unpaid_pct | Outage_h | Peak_load_pct | Funded |
|---|---|---|---|---|---|---|---|---|
| 1 | F22 | Suburban | Multiple causes | 30.3 | 21.6 | 218.0 | 139.0 | yes |
| 2 | F31 | Rural | Multiple causes | 24.6 | 20.8 | 134.0 | 102.0 | no |
| 3 | F38 | Rural | Multiple causes | 16.4 | 17.6 | 259.0 | 121.0 | no |
| 4 | F37 | Rural | Multiple causes | 23.3 | 12.1 | 221.0 | 112.0 | no |
| 5 | F24 | Suburban | Overload & outages | 16.9 | 12.3 | 185.0 | 118.0 | no |
| 6 | F10 | Central | Overload & outages | 17.7 | 8.8 | 220.0 | 140.0 | no |
| 7 | F32 | Rural | Non-payment | 17.1 | 18.0 | 116.0 | 98.0 | no |
| 8 | F35 | Rural | Losses | 35.4 | 11.1 | 108.0 | 87.0 | yes |
| 9 | F33 | Rural | Overload & outages | 15.2 | 11.5 | 238.0 | 109.0 | no |
| 10 | F27 | Suburban | Multiple causes | 16.4 | 26.7 | 54.0 | 100.0 | yes |
Driver mix across all 40 feeders: {'Losses': 7, 'Multiple causes': 5, 'No major issue': 13, 'Non-payment': 6, 'Overload & outages': 9}. Among the top 10: {'Multiple causes': 5, 'Overload & outages': 3, 'Non-payment': 1, 'Losses': 1}. They are **not** all in trouble for the same reason: some are loss problems, some payment problems, some transformer problems, and a few combine two or three.

**Do regional averages hide differences?** Yes. In Rural the average loss is 20.6% but feeders range from 14.0% to 35.4%, so the average describes almost none of them. Feeders above the company's 75th-percentile loss per region: {'Central': 1, 'Industrial': 3, 'Rural': 4, 'Suburban': 2}. Region differences in loss are statistically clear (Kruskal-Wallis H=8.2, p=0.0418), and either way a region label is a poor guide to any single feeder.
| region | feeders | loss_mean | loss_min | loss_max | loss_sd | nonpay_mean | outage_mean | serious | above_company_p75_loss |
|---|---|---|---|---|---|---|---|---|---|
| Central | 10 | 12.58 | 5.17 | 25.83 | 6.31 | 8.13 | 96.94 | 1 | 1 |
| Industrial | 8 | 15.49 | 4.18 | 28.12 | 8.86 | 7.27 | 61.98 | 0 | 3 |
| Rural | 10 | 20.58 | 13.96 | 35.44 | 6.28 | 15.0 | 136.1 | 6 | 4 |
| Suburban | 12 | 16.3 | 9.4 | 30.28 | 5.21 | 14.29 | 88.08 | 3 | 2 |

**Overload and outages.** Peak loading vs overload outage hours: Spearman rho +0.86 (p=6.72e-13); vs all unplanned outage hours +0.68 (p=1.62e-06). Association is clear. Part of it is built in (overload outages are a subset of all outages), and a feeder-level correlation cannot prove that loading *causes* outages, only that heavily loaded feeders have more of them.

**Losses and non-payment.** Raw Spearman rho +0.22 (p=0.183). After removing each region's average, rho -0.06 (p=0.725). There is no reliable relationship at feeder level, so fixing theft should not be expected to fix payment (or the reverse): they are separate problems needing separate options. Neither result shows that one problem causes the other.

**Errors vs warnings.** See section 4. Errors are corrected or dropped with a reason; warnings stay in the data and are flagged.

## 7. Investment plan
Rules applied: smart metering and community programme never share a feeder; options priced Rs 12M / 15M / 8M / 3M; effect = low end, midpoint or high end of the stated range; ranges apply to the feeder's own measured unbilled energy, unpaid amount or overload hours.
| Feeder | Region | Rank | Driver | Options | Cost_Rs_M | Benefit_low | Benefit_mid | Benefit_high |
|---|---|---|---|---|---|---|---|---|
| F22 | Suburban | 1 | Multiple causes | Anti-theft cabling + Community recovery programme | 15 | 8.5 | 11.9 | 15.2 |
| F35 | Rural | 8 | Losses | Anti-theft cabling | 12 | 2.7 | 3.6 | 4.4 |
| F27 | Suburban | 10 | Multiple causes | Smart metering | 8 | 5.7 | 7.8 | 9.8 |
| F01 | Central | 12 | Overload & outages | Transformer upgrade | 15 | 12.9 | 16.4 | 20.0 |
| F40 | Rural | 13 | Non-payment | Smart metering | 8 | 1.2 | 1.7 | 2.1 |
| F03 | Central | 21 | Losses | Anti-theft cabling | 12 | 6.5 | 8.7 | 10.9 |
| F18 | Industrial | 23 | Non-payment | Smart metering | 8 | 3.6 | 4.9 | 6.2 |
| F13 | Industrial | 28 | Losses | Anti-theft cabling | 12 | 5.9 | 7.9 | 9.9 |
| F06 | Central | 33 | Non-payment | Smart metering | 8 | 5.1 | 7.0 | 8.8 |

**Comparison with alternatives (annual benefit in Rs M; payback in years; "cash payback" counts money only, ignoring the valued outage hours).**
| Strategy | Spend_Rs_M | Feeders | Regions | Rural_spend_M | Benefit_low | Benefit_mid | Benefit_high | Overload_h_avoided_mid | Payback_yrs_mid | Cash_payback_yrs_mid |
|---|---|---|---|---|---|---|---|---|---|---|
| Recommended (value + fairness floor) | 98 | 9 | 4 | 20 | 52.2 | 69.8 | 87.3 | 129 | 1.4 | 1.84 |
| Cash-first (Finance view) | 100 | 10 | 3 | 0 | 50.3 | 67.8 | 85.3 | 0 | 1.48 | 1.48 |
| Worst-first (priority rank) | 99 | 5 | 2 | 61 | 24.7 | 33.1 | 41.4 | 235 | 3.0 | 4.79 |

Under mid effectiveness the recommended plan avoids 129 overload outage hours (7% of the company's overload hours). Monte Carlo over the effectiveness ranges (5,000 draws): 5th / median / 95th percentile benefit Rs 63.8M / 69.9M / 75.8M; chance the plan pays back within 1.5 years 88%; chance money recovered alone pays back within 2.5 years 100%.

**Price of fairness.** Spend per region: {'Central': 35, 'Industrial': 20, 'Suburban': 23, 'Rural': 20}. Requiring at least Rs 20M per region costs Rs 8.8M a year (11%) compared with the best plan that ignores regions. That is the trade-off the Consumer Representative and Regulator are asking the board to accept.

**Sensitivity to the Rs per consumer-hour assumption (the weakest number in the model).**
| rs_per_consumer_hour | transformer_feeders | feeders_funded | same_feeders_as_recommended |
|---|---|---|---|
| 0 | 0 | 10 | 8 |
| 10 | 0 | 10 | 8 |
| 20 | 1 | 9 | 9 |
| 40 | 4 | 8 | 6 |

## 8. Limits and honest wording
* Effect ranges are the board's estimates, treated as independent across options; combining anti-theft cabling with smart metering may overlap, so the high case is optimistic.
* Part of "unbilled" energy is technical loss that cabling cannot recover; no file separates theft from technical loss or metering error.
* Outage hours are feeder-level, not customer-minutes. Rs 20 per consumer-hour is an assumption, tested in section 7.
* All statements are associations. Selection reflects where money does most good under the stated rules, not blame on any community.

## 9. Files
`output/feeder_features_trusted.csv`, `feeder_month_clean.csv`, `investment_plan.csv`, `audit_log.csv`, `strategy_comparison.csv`, `web/dashboard.html`, `web/public.html`, `decision_log.md`, `board_recommendation.md`, `workflow.mmd`.
