# Decision log
| # | Decision | Alternatives considered | Reason |
|---|---|---|---|
| 1 | Define "best" as yearly benefit within Rs 70M plus at least one funded feeder per region | Pure cash return; pure reliability | Finance, Engineer, Consumer Rep and Regulator all get a stated share; floor makes fairness testable |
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
| 13 | Value of an avoided outage hour = revenue lost + Rs 20 per consumer | Revenue only | Revenue alone ignores the Chief Engineer and Regulator; sensitivity in report |
| 14 | Exact knapsack optimiser | Greedy ranking | Greedy mis-handles bundles and the Rs 70M cap |
| 15 | Rejected alternative: Cash-first (Finance view) | Worst-first | See board one-pager |
| 16 | Memo: correct Rural supplied energy by dividing by 1.14 for 2025-09..12, inside the script, after unit fixes and before outlier screens | Edit the CSV by hand; scale all Rural months | Reproducible and logged; memo says billed, payments, peak and outages are unaffected, and only the stated months |
| 17 | Memo: replace the Rs 20M-per-region floor with at least one funded feeder per region | Keep Rs 20M floor | 4 x Rs 20M = Rs 80M exceeds the new Rs 70M ceiling; the regulator asked for one feeder |
| 18 | Run three versions (original, correction only, revised) from one script | Compare by hand | Separates the effect of the data correction from the effect of the budget cut; feeds plan_changes.csv |
| 19 | Cash-first alternative kept as reference but ignores the regional condition | Force it to comply | Shows what the regulator's condition costs |
