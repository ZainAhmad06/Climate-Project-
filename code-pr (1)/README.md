# Sun, Snow and Sovereignty: code and data

Code, input data and processed results for the ENGG562/ENV462 term project *Sun, Snow and Sovereignty: Pakistan's power-sector NDC under climate-shifted Indus flows and conditional finance*.

All results in the term paper and slides come from the **Tier 1 model** in `tier1-model/`: a linear program written in Python with Pyomo and solved with the open-source HiGHS solver. Separately, on 7 December 2026 we ran NEST (MESSAGEix-Pakistan, from https://github.com/LUMS-WIT/NEST-Pakistan) as a cross-check: GAMS 54.7 under the free Personal Licence, solved with the open-source HiGHS solver rather than CPLEX as in the published study. All scenarios solved to optimality. NEST agrees with the Tier 1 model in direction (the unconditional NDC is essentially free; a 12% instead of 5% interest rate makes the conditional NDC dearer and dirtier), but its levels differ because it models the whole economy, and some of its scenario data lack build-rate and calibration limits. Its summary results and caveats are in `messageix-results/`. **The headline numbers in the paper come from the Tier 1 model, not from NEST.**

## Quick start (about 3 minutes)

```bash
python -m venv .venv && source .venv/bin/activate     # Python 3.11+; tested on 3.13
pip install -r requirements.txt
bash reproduce.sh
```

`reproduce.sh` runs every step below, then `check_reproduction.py`, which compares the fresh outputs in `tier1-model/out/` with the reference outputs in `tier1-model/results_reference/`. A successful run ends with `Reproduced exactly.` (tested 5 December 2026: every file matched with zero difference).

## Steps

| Step | Command (in `tier1-model/`) | Output | Used for |
|---|---|---|---|
| 1 | `python run_all.py` | `out/results_all.csv` (120 runs × 11 years), `out/dispatch2035_*.csv`, `out/assumptions.csv` | Every number in the paper |
| 2 | `python figures.py` | `out/fig/f1`-`f9`, `out/abatement_cost.csv` | Figures 2-8; cost per tonne |
| 3 | `python key_figure.py` | `out/fig/f0_key_figure.png`, `out/fig/m1_workflow.png` | Figure 1 (key figure), Figure 9 (workflow) |
| 4 | `python revised_igcep.py` | `out/cp_revised_igcep.csv` | April 2026 IGCEP sensitivity (Output 1) |
| 5 | `python validate.py` | printed table | 2025 validation (Methods note) |
| 6 | `python check_reproduction.py` | printed check | Reproducibility |

Figure numbers in the term paper map to files as follows: Fig 1 `f0_key_figure`, Fig 2 `f3_cost_vs_emissions`, Fig 3 `f1_mix_2035`, Fig 4 `f4_price_of_conditionality`, Fig 5 `f9_abatement_cost`, Fig 6 `f5_hydro_lenses`, Fig 7 `f6_stress_impacts`, Fig 8 `f8_sensitivity`, Fig 9 `m1_workflow`. `f2_co2_paths` and `f7_dispatch_ndcc` appear in the full report.

## Repository layout

```
requirements.txt         pinned Python dependencies
reproduce.sh             runs the whole workflow and checks the result
tier1-model/
  inputs.py              every assumption with its source (exported to out/assumptions.csv)
  profiles.py            solar, wind, demand and hydro profiles; IRB climate factors (delta-change)
  model.py               the linear program (Pyomo), solved with HiGHS
  scenarios.py           pathways (CP, LC, NDC-U, NDC-C, HighRE) and water lenses (REF, CLIM, TREATY, COMPOUND)
  run_all.py             full experiment: 5 pathways x 4 lenses x planned/unprepared + 17 sensitivities
  run_core.py            quick run of the five reference pathways only
  figures.py, key_figure.py   figures
  revised_igcep.py       Current Policy with the April 2026 IGCEP renewables
  validate.py            2025 free-dispatch check against NEPRA
  check_reproduction.py  compares out/ with results_reference/
  data/irb/              IRB runoff files used (see Data sources)
  results_reference/     outputs as reported in the paper
messageix-kit/           how we ran the NEST cross-check (see its README)
messageix-results/       NEST cross-check summary (nest_summary.csv) and findings with caveats
explorer/index.html      interactive scenario explorer (self-contained; data embedded from results_all.csv)
```

## Model in brief

Least-cost capacity expansion and dispatch for Pakistan's grid, 2025-2035, one national node, 12 months × 3 daily slices (day 07-17, evening 17-23, night 23-07). Minimises discounted system cost (capital annuities at the cost of capital, fixed O&M, fuel). Constraints: energy balance per slice, 10% reserve margin, declining domestic gas, RLNG take-or-pay floor, build limits, CO2 caps (NDC pathways), 60% renewable share (HighRE). 2025 generation is fixed to observed values. NPV reported at a 10% social discount rate; capital at 12% real in the base case. Hydro: monthly budgets for an Indus-Kabul and a Jhelum cluster, scaled by the ratio of scenario to reference runoff from the IRB data. See the Methods note in the term paper for justification and limitations.

## Data sources

| Data | Source | Accessed |
|---|---|---|
| Indus runoff (REF, RCP2.6, RCP7.0) | LUMS-WIT, *message-ix-models-IRB*, branch `Ahmad-Faraz`, https://github.com/LUMS-WIT/message-ix-models-IRB | November 2026 |
| 2025 generation and fleet | NEST-Pakistan policy table (from NEPRA State of Industry 2024), https://github.com/LUMS-WIT/NEST-Pakistan, branch `debuging_dev_NEST` | November 2026 |
| Capacity plan and demand | NTDC/NGC, IGCEP 2025-35 Rev. 2, https://nepra.org.pk/Admission%20Notices/2025/08%20Aug/IGCEP_2025-35_R2.pdf | November 2026 |
| Technology costs | IRENA (2024) Renewable Power Generation Costs in 2023; NREL Annual Technology Baseline 2024; BNEF 2024 | November 2026 |
| Revised IGCEP (April 2026) | Dawn, 24 April 2026, https://www.dawn.com/news/1994552 | December 2026 |

Every individual assumption, its value, unit and source is listed in `tier1-model/inputs.py` and exported to `out/assumptions.csv`. Several values (for example the take-or-pay floor and some profiles) are the authors' own assumptions and are labelled as such.

## AI use

Code in this repository was written with the help of Claude (Anthropic) via Claude Code. It was verified by the 2025 validation against NEPRA, by the exact reproduction check above, and by checking reported numbers and figures against the result files. See the AI use disclaimer in the term paper.

## Authors

Mustafa Ali Faisal, Syed Ali Hassan Abdi, Zain Ahmad, Owais Amir (LUMS).
