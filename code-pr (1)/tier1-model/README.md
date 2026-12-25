# Tier 1 power-sector model (Pakistan, 2025-2035)

Least-cost capacity expansion and dispatch, 12 months x 3 daily slices
(day 07-17, evening 17-23, night 23-07), monthly hydro budgets driven by
Indus runoff from message-ix-models-IRB, batteries, CO2 caps.

## Run
```
pip install pyomo highspy pandas matplotlib pvlib openpyxl
python run_all.py      # ~2 minutes, 120 runs -> out/results_all.csv
python figures.py      # -> out/fig/*.png
python validate.py     # 2025 free-dispatch check vs NEPRA mix
```
## Files
- `inputs.py` every assumption with its source (exported to out/assumptions.csv)
- `profiles.py` solar, wind, demand and hydro time profiles; IRB climate factors
- `model.py` the linear program (Pyomo, HiGHS solver)
- `scenarios.py` pathways (CP, LC, NDC-U, NDC-C, HighRE) and stress lenses
  (REF, CLIM = RCP7.0 + dry 2035, TREATY, COMPOUND)
- `data/irb/` the four IRB runoff files used
