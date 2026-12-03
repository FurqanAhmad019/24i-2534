# Decision log
| # | Decision | Alternatives considered | Reason |
|---|---|---|---|
| 1 | Define "best" as yearly benefit within Rs 100M plus a Rs 20M floor per region | Pure cash return; pure reliability | Finance, Engineer, Consumer Rep and Regulator all get a stated share; floor makes fairness testable |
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
| 14 | Exact knapsack optimiser | Greedy ranking | Greedy mis-handles bundles and the Rs 100M cap |
| 15 | Rejected alternative: Cash-first (Finance view) | Worst-first | See board one-pager |

