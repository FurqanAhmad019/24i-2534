# CityLight open-ended lab: how to run
1. `python generate_data.py`  (only if you have no real files; writes raw/*.csv with planted problems)
2. `python pipeline.py`       (audit, clean, features, evidence, optimiser, exports, report, web pages)
Needs Python 3 with pandas, numpy, scipy. Re-running rebuilds everything in output/ from raw/.
Open output/web/dashboard.html (Stage 2) and output/web/public.html (Stage 3; needs internet once for D3 from cdnjs).
Edit assumptions at the top of pipeline.py (BUDGET, REGMIN, CH, OPT effect ranges) and re-run: every figure updates together.

## Emergency revision (board memo)
`python run_all.py` rebuilds three versions in order: `output_original/` (first brief), `output_corrected100/` (Rural meter fix only, Rs 100M) and `output/` (the submission: Rs 70M, at least one funded feeder per region, Rural meter fix).
Switches live at the top of `pipeline.py` (MODE, BUDGET, MINFEED, FIX_REGION/FIX_FACTOR/FIX_START/FIX_END). The meter fix is applied to `supplied_mwh` only and is logged in `audit_log.csv`.
Revision outputs: `output/plan_changes.csv`, `output/before_after_figures.csv`, report section 0, and the "What changed" panels in `web/dashboard.html` and `web/public.html`.
