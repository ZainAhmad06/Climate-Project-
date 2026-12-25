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

## Data sources and method notes
These notes were moved out of the code comments; `inputs.py` also keeps a source for every assumption in `ASSUMPTIONS`.
- **Time slices:** 12 months x 3 daily blocks in Pakistan Standard Time: day 07:00-17:00, evening 17:00-23:00 (system peak), night 23:00-07:00.
- **Solar:** pvlib clear-sky (Ineichen) output for Bahawalpur (Quaid-e-Azam Solar Park), scaled month by month to long-term monthly GHI for south Punjab (approximate climatology, consistent with the ESMAP/World Bank Solar Atlas and NASA POWER at about 29.4N 71.7E), then to a 19.5% annual capacity factor.
- **Wind:** monthly hub-height (~100 m) wind speeds for the Gharo-Jhimpir corridor (approximate, consistent with ESMAP/World Bank Pakistan wind mapping), with a stronger afternoon and evening sea breeze; converted with a Rayleigh distribution and a generic 3 MW-class power curve, then scaled to a 29% annual capacity factor (NEPRA fleet 25-33%; NEST's 2025 calibration implies about 24%).
- **Demand shape:** monthly shares from NEPRA monthly generation statistics (NTDC + K-Electric, approximate).
- **Hydro shape:** average monthly share of hydro output, WAPDA/NEPRA monthly data FY2019-FY2024 (approximate). Water futures scale it by IRB runoff ratios (delta-change).
- **Hydro clusters:** Indus-Kabul (Tarbela, Ghazi Barotha, Chashma, Warsak, Dasu, Mohmand, Diamer-Bhasha) is fed by upper Indus (CHN), Kabul (AFG) and northern Pakistani units; Jhelum (Mangla, Neelum-Jhelum, Karot, Suki Kinari) by western-river headwaters in Indian-administered Kashmir (INDW) plus Pakistani units. Pakistani units count at half weight.
- **IRB runoff:** files in `data/irb/` are copied from message-ix-models-IRB `data/water/availability`. Climate ratios use the 5-year mean monthly runoff ('5y_m', 'low' variant), smoothed over 3 months for routing and storage lag, limited to 0.5-1.5, and interpolated between 5-year points. The dry year is the 10th-percentile year of the RCP7.0 monthly series in 2025-2044.
- **Treaty test:** hypothetical; from 2027 the India-side (INDW) share of Jhelum-cluster inflow is cut by 30% in October-March and 10% in April-September.
- **Reservoir storage:** usable inter-month storage is Tarbela and Mangla live storage x head, halved for IRSA irrigation release rules.
- **2025 calibration:** observed 2025 generation from the NEST policy table (from NEPRA State of Industry 2024), fixed in the base year as MESSAGEix does with historical activity. Grid demand in 2025 equals the sum of this generation.
- **Coal growth limit:** an analogue of MESSAGEix's growth_activity_up constraint.
- **Nuclear:** C-5 is committed (IGCEP: 4.73 GW gross by 2035).
- **Stress tests:** "unprepared" runs keep the build plan made for normal water and may only add gas peakers, which are reported separately.
- **CO2 caps:** sensitivities keep the caps from the base-case Current Policy run, because a pledge does not move with the assumptions.
- **Revised IGCEP:** April 2026 draft, medium case: about 12.4 GW utility solar and 8.9 GW wind installed by 2035 (Dawn, 24 April 2026).
