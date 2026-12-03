# CityLight Recovery Analysis: Report
*Stage 1 report, revised after the board's emergency memo (Rs 70M, one feeder per region, Rural meter correction). Every number below is written by `pipeline.py` from the same variables that feed the dashboard and public page, so figures agree across outputs.*


## 0. Emergency revision (board memo): what changed and why
Three facts changed: the budget fell from Rs 100M to **Rs 70M** (hard ceiling), the regulator now requires **at least one improved feeder in every one of the four regions** (this replaces my Rs 20M-per-region floor, which would cost Rs 80M and is impossible at Rs 70M), and the **Rural grid meters over-reported supplied energy by 14%** from Sep to Dec 2025 (recorded = actual x 1.14).

**Action 1: data corrected in the script.** In `pipeline.py` (`METER_FIX`), after the unit and typo repairs and before any screening, `supplied_mwh` of every Rural feeder for 2025-09 to 2025-12 is divided by 1.14. Billed energy, payments, peak load and outages are untouched. 19 feeder-months were changed and logged in `audit_log.csv`. All features, priority scores and the optimisation are recomputed from the corrected table. Run `python run_all.py` to rebuild the first plan, the correction-only plan and the revised plan side by side.

**Action 5: key figures before and after the correction.**
| Figure | Before | After | Change |
|---|---|---|---|
| Rural: energy not billed (loss %) | 21.8% | 20.3% | -1.4 pts |
| Rural: energy supplied (GWh a year) | 5.87 GWh | 5.77 GWh | -0.10 GWh |
| F35 (worst Rural feeder): loss % | 35.4% | 34.1% | -1.4 pts |
| Rural: average monthly loss, Nov-Dec 2025 only (%) | 20.9% | 9.9% | -11.1 pts |
| Rural: average monthly loss, Jan-Oct 2026 (unaffected months) (%) | 20.4% | 20.4% | +0.0 pts |
| Company: energy not billed (loss %) | 16.0% | 15.8% | -0.2 pts |

Rural feeders, before and after the correction (loss is billed energy missing from supplied energy):
| Feeder | Loss_before_pct | Loss_after_pct | Rank_before | Rank_after |
|---|---|---|---|---|
| F35 | 35.4 | 34.1 | 8 | 7 |
| F31 | 24.6 | 23.2 | 2 | 2 |
| F37 | 23.3 | 21.8 | 4 | 4 |
| F39 | 21.7 | 20.3 | 15 | 16 |
| F40 | 20.1 | 18.6 | 13 | 13 |
| F36 | 18.0 | 17.1 | 20 | 21 |
| F32 | 17.1 | 15.5 | 7 | 8 |
| F38 | 16.4 | 14.8 | 3 | 3 |
| F33 | 15.2 | 13.6 | 9 | 11 |
| F34 | 14.0 | 12.2 | 16 | 17 |

**Action 2: revised plan.** 7 feeders, Rs 70M, expected benefit Rs 58.1M a year at mid effectiveness (first plan: 9 feeders, Rs 98M, Rs 69.8M). Every region has at least one funded feeder: Rural through F40 only. Spend and funded feeders by region:
| region | Feeders_before | Feeders_after | Spend_before_Rs_M | Spend_after_Rs_M |
|---|---|---|---|---|
| Central | 3 | 3 | 35 | 35 |
| Industrial | 2 | 1 | 20 | 12 |
| Rural | 2 | 1 | 20 | 3 |
| Suburban | 2 | 2 | 23 | 20 |

**Action 4: feeders that entered or left the plan.**
Left: F18, F35. Entered: none (there is no spare money to add anyone, and the first plan already covered all four regions). Scaled down: F22, F40.
| Feeder | Region | Consumers | Change | Before | After | Reason |
|---|---|---|---|---|---|---|
| F18 | Industrial | 1660 | Left the plan | Smart metering (Rs 8M) | none (Rs 0M) | Was funded for smart metering (Rs 8M, about Rs 4.9M a year). Dropped because of the budget cut (Rs 100M to Rs 70M), not the meter correction: with the correction alone and Rs 100M the plan for this feeder was unchanged. It returned Rs 0.62M a year per Rs 1M, against Rs 0.83M for the Rs 70M plan as a whole, so it was the cheapest place to cut. Its loss was 12.2% before and 12.2% after the meter correction, so the correction does not explain the drop. |
| F22 | Suburban | 4870 | Scaled down | Anti-theft cabling + Community recovery programme (Rs 15M) | Anti-theft cabling (Rs 12M) | Was anti-theft cabling + community recovery programme (Rs 15M); now anti-theft cabling (Rs 12M). Dropped: community recovery programme. Saves Rs 3M and gives up about Rs 2.1M a year of benefit. Cause: the budget cut (Rs 100M to Rs 70M), not the meter correction: with the correction alone and Rs 100M the plan for this feeder was unchanged. |
| F35 | Rural | 1419 | Left the plan | Anti-theft cabling (Rs 12M) | none (Rs 0M) | Was funded for anti-theft cabling (Rs 12M, about Rs 3.6M a year). Dropped because of the budget cut (Rs 100M to Rs 70M), not the meter correction: with the correction alone and Rs 100M the plan for this feeder was unchanged. It returned Rs 0.30M a year per Rs 1M, against Rs 0.83M for the Rs 70M plan as a whole, so it was the cheapest place to cut. Its loss was 35.4% before and 34.1% after the meter correction, so the correction does not explain the drop. |
| F40 | Rural | 1762 | Scaled down | Smart metering (Rs 8M) | Community recovery programme (Rs 3M) | Was smart metering (Rs 8M); now community recovery programme (Rs 3M). Dropped: smart metering; added: community recovery programme. Saves Rs 5M and gives up about Rs 1.0M a year of benefit. Cause: the budget cut (Rs 100M to Rs 70M), not the meter correction: with the correction alone and Rs 100M the plan for this feeder was unchanged. |

**What the meter correction did and did not do.** It lowered Rural loss slightly and moved some Rural ranks by one place, but it did **not** change the funded set: with the correction and the old Rs 100M budget, the plan is identical to the first one. The budget cut is what changed the plan. The cuts fell on the bundles with the lowest return per rupee. Rural lost most because its feeders carry less energy, so a fixed-price option recovers less money there (F35's cabling returned Rs 0.30M a year per Rs 1M, the lowest in the first plan).

**Price of the regulator's condition.** Cash-first (ignoring regions) funds 3 regions and Rs 51.8M a year; the revised plan is worth Rs 58.1M, so the regional condition costs Rs 1.9M a year (3%). **What it would take to keep F35:** forcing its anti-theft cabling into the plan gives Rs 54.8M a year (Rs 3.3M less) and requires changes elsewhere: F13: Anti-theft cabling to none; F18: none to Community recovery programme; F40: Community recovery programme to none. That is the choice the board is making by not funding it.

**Action 6: who is now disadvantaged, and what the company should tell them.**
**Rural consumers (F35 and the Rural region).** Rural now receives Rs 3M of Rs 70M (before: Rs 20M of Rs 100M). **F35** (1419 consumers, 34% of energy unbilled, the worst in the region) lost its anti-theft cabling and **F40** (1762 consumers) was cut from smart metering to the community programme. Rural is hit hardest, although the faulty meters were CityLight's own and the fault made Rural look worse in Nov and Dec. *What to tell them:* the over-reading was CityLight's meter fault, not theft by them, and it has been corrected; their loss figures fell from 21.8% to 20.3%; the budget cut, not their record, removed the cabling; F35 is first on the watch-list for the next round; a date for reviewing it should be published; and the community programme at F40 is funded. Do not tell them the work is only postponed unless the board commits to a date.

**Industrial region, F18** (1660 consumers): the smart-metering plan to follow up large arrears was dropped. *What to tell them:* the payment plan already pending (inspector note) continues without new metering; bills are not being treated as suspect; the metering will be reconsidered next round.

**Suburban region, F22** (4870 consumers, rank 1 of 40): keeps anti-theft cabling but loses the community recovery programme. *What to tell them:* the biggest problem (unbilled energy) is being fixed; the unpaid-bill support is delayed, and non-payment on this feeder is still being watched.

**All consumers on feeders that stay unfunded (33 of 40, up from 31), above all the heavily loaded ones.** Overload outage hours avoided: 129 a year in the first plan, 129 now (unchanged, because both plans fund only the F01 transformer), so about 93% of the company's overload hours stay unaddressed. *What to tell them:* the list of unfunded feeders and their outage hours is public, funding is ranked by where Rs 1M does most good and not by who complains loudest, and the ranking will be re-run when the budget changes.

**What I am still uncertain about.**
* **The data do not obviously show the meter fault, and I applied the correction anyway because the board's engineers confirmed it.** If Rural supply had been over-read by 14%, Rural's recorded loss in Nov to Dec would sit about 14 points above its normal level. In our file it does not: raw Rural loss in Nov to Dec is 20.9% against 20.4% in Jan to Oct. After dividing by 1.14 the Nov to Dec loss falls to 9.9%, about half the rest of the year, which creates a visible step in each Rural monthly chart (and slightly inflates the "loss trend" feature for Rural feeders). Either the file's supplied figures were already partly adjusted, the fault was smaller in our records, or Rural losses really did fall for two months. This needs the engineers' confirmation before anyone quotes the corrected Nov to Dec Rural numbers. It does not change the decision: the first plan and the correction-only plan are identical.
- **Only two of the four affected months are in our data.** The memo says Sep to Dec 2025; our 12-month window starts in Nov 2025, so only Nov and Dec (19 feeder-months) could be corrected; Sep and Oct sit outside the data and need nothing. A longer window would show a larger correction.
- **We assume the fault stopped in December 2025.** Engineers confirmed Sep to Dec. If the meters were also over-reading in other months (we have no evidence either way), Rural losses are still overstated and F35's case is weaker than shown. Ask the engineers to confirm that Jan to Oct 2026 readings were checked.
- **The correction does not change the decision.** With the correction alone and Rs 100M, the plan is identical to the first one (see `output_corrected100/`). Every change listed above comes from the budget cut. Rural's loss % fell only 1.4 points because 2 of 12 months moved by 12%.
- **Rural's remaining case rests on the other 10 months.** After correction F35 still loses 34.1% of its energy, the highest in its region. Part of that is technical loss, which anti-theft cabling cannot recover; no file separates the two, so the Rs 3.6M a year we once expected from F35 is uncertain.
- **Effect ranges are the board's estimates**, independent across options. At the 'low' end the revised plan is worth Rs 43.8M a year; at the 'high' end Rs 72.4M. Monte Carlo 5th to 95th percentile: Rs 52.4M to Rs 63.8M.
- **The Rs 20 per consumer-hour value of an outage is an assumption.** The funded set changes with it (section 7 table): at Rs 10 or less no transformer is funded, at Rs 20 one, at Rs 40 three.
- **The Rs 3M community programme at F40 is a thin way to meet the regulator's condition.** Its effect range (10 to 25% less unpaid money) is the weakest evidence in the plan. It satisfies the letter of the condition, not necessarily its intent.
- **The data are synthetic**, built to contain the planted problems; real data may differ.

**Data note.** The five source files were not supplied with the brief, so `generate_data.py` builds synthetic files that contain every problem the brief lists (duplicates, mixed units, impossible dates, renamed feeders, hand-entered slips, meter replacements). `pipeline.py` runs unchanged on real files with the same columns. All findings describe the synthetic data.

## 1. What "best" means
Best = the plan that **maximises expected yearly benefit** (Rs recovered from unbilled energy and unpaid bills, plus outage hours avoided valued at Rs 20 per consumer-hour and the revenue lost in them) **within Rs 70M**, with the regulator's condition that **every region gets at least one improved feeder** so no region is left out (Regulator, Consumer Representative). Reliability is reported separately in hours. Success measures: loss % (unbilled / supplied), non-payment % (unpaid / billed, capped at 100% recovery), unplanned outage hours, overload outage hours, payback years.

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
 E --> G[Optimiser: budget Rs 70M, at least one funded feeder per region, options A/T/S/C]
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
| energy | Rural grid meters over-reported supplied energy by 14% (2025-09 to 2025-12); memo of the Board Secretary | supplied_mwh divided by 1.14 (corrected); billed, peak, outages untouched | 19 |
| energy | negative / zero billed_mwh | set to missing | 3 |
| energy | billed > supplied in a month with a meter-replacement note | kept, flagged, excluded from loss % only | 2 |
| energy | unusual supplied_mwh (>40% from feeder median) | kept, flagged as warning | 2 |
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

**Values changed or rows removed: 85. Formatting standardised (names, dates, units, text amounts): 796. Warnings kept (suspicious but possibly real): 20.** Rule of thumb used: a value is an *error* when the data itself proves it (negative energy, impossible month, 10x or 1000x the feeder's own scale that lands back in range after dividing); it is a *warning* when it could be real (summer and July heatwave peaks, a confirmed factory surge, billed > supplied in a meter-replacement month, paid > billed). Nothing was removed only for being unusual.

## 5. Engineered features (feeder_features_trusted.csv)
Losses: `loss_pct`, `unbilled_mwh_yr`, `A_base` (Rs M value of unbilled energy). Payment: `nonpay_pct`, `unpaid_rs_m`. Reliability: `outage_count`, `outage_hours` (unplanned), `overload_hours`. Loading: `peak_load_pct` (peak kW / 90% of kVA), `months_over_95`. Change over time: `loss_trend_pp`, `nonpay_trend_pp` (H2 minus H1). Priority: `priority` = 0.30 loss % + 0.25 non-payment % + 0.25 outage hours + 0.20 peak loading, each as a percentile rank (rates, not totals, so small rural feeders are not buried by big ones), and `rank`. Also `driver` (losses / non-payment / overload & outages / multiple).

## 6. Findings
**Feeders in serious trouble (top 10 by priority) and why.**
| Rank | Feeder | Region | Driver | Loss_pct | Unpaid_pct | Outage_h | Peak_load_pct | Funded |
|---|---|---|---|---|---|---|---|---|
| 1 | F22 | Suburban | Multiple causes | 30.3 | 21.6 | 218.0 | 139.0 | yes |
| 2 | F31 | Rural | Multiple causes | 23.2 | 20.8 | 134.0 | 102.0 | no |
| 3 | F38 | Rural | Multiple causes | 14.8 | 17.6 | 259.0 | 121.0 | no |
| 4 | F37 | Rural | Multiple causes | 21.8 | 12.1 | 221.0 | 112.0 | no |
| 5 | F24 | Suburban | Overload & outages | 16.9 | 12.3 | 185.0 | 118.0 | no |
| 6 | F10 | Central | Overload & outages | 17.7 | 8.8 | 220.0 | 140.0 | no |
| 7 | F35 | Rural | Losses | 34.1 | 11.1 | 108.0 | 87.0 | no |
| 8 | F32 | Rural | Non-payment | 15.5 | 18.0 | 116.0 | 98.0 | no |
| 9 | F27 | Suburban | Multiple causes | 16.4 | 26.7 | 54.0 | 100.0 | yes |
| 10 | F25 | Suburban | Overload & outages | 15.8 | 11.1 | 198.0 | 111.0 | no |
Driver mix across all 40 feeders: {'Losses': 7, 'Multiple causes': 5, 'No major issue': 13, 'Non-payment': 6, 'Overload & outages': 9}. Among the top 10: {'Multiple causes': 5, 'Overload & outages': 3, 'Losses': 1, 'Non-payment': 1}. They are **not** all in trouble for the same reason: some are loss problems, some payment problems, some transformer problems, and a few combine two or three.

**Do regional averages hide differences?** Yes. In Rural the average loss is 19.1% but feeders range from 12.2% to 34.1%, so the average describes almost none of them. Feeders above the company's 75th-percentile loss per region: {'Central': 1, 'Industrial': 3, 'Rural': 4, 'Suburban': 2}. Region differences in loss are not statistically clear with only 40 feeders (Kruskal-Wallis H=6.4, p=0.093), and either way a region label is a poor guide to any single feeder.
| region | feeders | loss_mean | loss_min | loss_max | loss_sd | nonpay_mean | outage_mean | serious | above_company_p75_loss |
|---|---|---|---|---|---|---|---|---|---|
| Central | 10 | 12.58 | 5.17 | 25.83 | 6.31 | 8.13 | 96.94 | 1 | 1 |
| Industrial | 8 | 15.49 | 4.18 | 28.12 | 8.86 | 7.27 | 61.98 | 0 | 3 |
| Rural | 10 | 19.11 | 12.24 | 34.09 | 6.35 | 15.0 | 136.1 | 5 | 4 |
| Suburban | 12 | 16.3 | 9.4 | 30.28 | 5.21 | 14.29 | 88.08 | 4 | 2 |

**Overload and outages.** Peak loading vs overload outage hours: Spearman rho +0.86 (p=6.72e-13); vs all unplanned outage hours +0.68 (p=1.62e-06). Association is clear. Part of it is built in (overload outages are a subset of all outages), and a feeder-level correlation cannot prove that loading *causes* outages, only that heavily loaded feeders have more of them.

**Losses and non-payment.** Raw Spearman rho +0.20 (p=0.227). After removing each region's average, rho -0.06 (p=0.722). There is no reliable relationship at feeder level, so fixing theft should not be expected to fix payment (or the reverse): they are separate problems needing separate options. Neither result shows that one problem causes the other.

**Errors vs warnings.** See section 4. Errors are corrected or dropped with a reason; warnings stay in the data and are flagged.

## 7. Investment plan
Rules applied: smart metering and community programme never share a feeder; options priced Rs 12M / 15M / 8M / 3M; effect = low end, midpoint or high end of the stated range; ranges apply to the feeder's own measured unbilled energy, unpaid amount or overload hours.
| Feeder | Region | Rank | Driver | Options | Cost_Rs_M | Benefit_low | Benefit_mid | Benefit_high |
|---|---|---|---|---|---|---|---|---|
| F22 | Suburban | 1 | Multiple causes | Anti-theft cabling | 12 | 7.3 | 9.7 | 12.2 |
| F27 | Suburban | 9 | Multiple causes | Smart metering | 8 | 5.7 | 7.8 | 9.8 |
| F01 | Central | 12 | Overload & outages | Transformer upgrade | 15 | 12.9 | 16.4 | 20.0 |
| F40 | Rural | 13 | Non-payment | Community recovery programme | 3 | 0.3 | 0.6 | 0.9 |
| F03 | Central | 20 | Losses | Anti-theft cabling | 12 | 6.5 | 8.7 | 10.9 |
| F13 | Industrial | 29 | Losses | Anti-theft cabling | 12 | 5.9 | 7.9 | 9.9 |
| F06 | Central | 33 | Non-payment | Smart metering | 8 | 5.1 | 7.0 | 8.8 |

**Comparison with alternatives (annual benefit in Rs M; payback in years; "cash payback" counts money only, ignoring the valued outage hours).**
| Strategy | Spend_Rs_M | Feeders | Regions | Rural_spend_M | Benefit_low | Benefit_mid | Benefit_high | Overload_h_avoided_mid | Payback_yrs_mid | Cash_payback_yrs_mid |
|---|---|---|---|---|---|---|---|---|---|---|
| Recommended (value + one-feeder-per-region rule) | 70 | 7 | 4 | 3 | 43.8 | 58.1 | 72.4 | 129 | 1.2 | 1.68 |
| Cash-first (Finance view) | 69 | 8 | 3 | 0 | 37.7 | 51.8 | 65.9 | 0 | 1.33 | 1.33 |
| Worst-first (priority rank) | 68 | 4 | 4 | 27 | 21.5 | 28.4 | 35.3 | 145 | 2.39 | 3.93 |

Under mid effectiveness the recommended plan avoids 129 overload outage hours (7% of the company's overload hours). Monte Carlo over the effectiveness ranges (5,000 draws): 5th / median / 95th percentile benefit Rs 52.4M / 58.1M / 63.8M; chance the plan pays back within 1.5 years 100%; chance money recovered alone pays back within 2.5 years 100%.

**Price of fairness.** Spend per region: {'Central': 35, 'Industrial': 12, 'Suburban': 20, 'Rural': 3}. Requiring at least one funded feeder per region costs Rs 1.9M a year (3%) compared with the best plan that ignores regions. That is the trade-off the Consumer Representative and Regulator are asking the board to accept.

**Sensitivity to the Rs per consumer-hour assumption (the weakest number in the model).**
| rs_per_consumer_hour | transformer_feeders | feeders_funded | same_feeders_as_recommended |
|---|---|---|---|
| 0 | 0 | 8 | 6 |
| 10 | 0 | 8 | 6 |
| 20 | 1 | 7 | 7 |
| 40 | 3 | 7 | 5 |

## 8. Limits and honest wording
- Effect ranges are the board's estimates, treated as independent across options; combining anti-theft cabling with smart metering may overlap, so the high case is optimistic.
- Part of "unbilled" energy is technical loss that cabling cannot recover; no file separates theft from technical loss or metering error.
- Outage hours are feeder-level, not customer-minutes. Rs 20 per consumer-hour is an assumption, tested in section 7.
- All statements are associations. Selection reflects where money does most good under the stated rules, not blame on any community.

## 9. Files
`output/feeder_features_trusted.csv`, `feeder_month_clean.csv`, `investment_plan.csv`, `audit_log.csv`, `strategy_comparison.csv`, `web/dashboard.html`, `web/public.html`, `decision_log.md`, `board_recommendation.md`, `workflow.mmd`, `plan_changes.csv`, `before_after_figures.csv` (revised run); first plan in `output_original/`, correction-only in `output_corrected100/`.
