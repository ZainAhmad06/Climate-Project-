# NEST (MESSAGEix-Pakistan) cross-check — 7 Dec 2026

Setup: NEST repo main, message_ix/ixmp 3.9.0, GAMS 54.7, solved with HiGHS (not CPLEX as in the published study), on Mustafa's Windows PC. All runs Optimal.

## Runs
| Scenario | Objective (5%) | Power CO2 Mt 2030 / 2035 / 2050 |
|---|---|---|
| Current Measures (CM) | 24,215.66 | 109.4 / 172.5 / 372.7 |
| NDC-U | 24,206.09 | 84.1 / 121.8 / 290.0 |
| NDC-C | 32,399.47 | 12.6 / 34.6 / 109.9 |
| Net Zero | 47,199.09 | 56.6 / 51.2 / 0.0 |
| CM at 12% interest | (not comparable) | 93.4 / 150.9 / 337.7 |
| NDC-C at 12% interest | (not comparable) | 14.6 / 49.0 / 134.2 |

Power CO2 = ACT x relation_activity(CO2_cc) x 44/12 (NEST plants carry no emission_factor).

## Findings safe to show
1. NDC-U is essentially free in both models: NEST objective -0.04% vs CM with -29% power CO2 in 2035 (Tier 1: NDC-U +$3m vs least-cost, -17% vs CP in 2035).
2. Price of conditionality holds in NEST: undiscounted economy-wide cost 2025-2050, NDC-C premium over CM rises from +32% at 5% to +38% at 12% (about 25% larger). At 12% NDC-C 2035 power CO2 is 42% higher (49.0 vs 34.6 Mt): dearer capital makes the conditional path both dearer and dirtier. Same direction as Tier 1.
3. Levels differ: NEST generation in 2035 is 434 TWh (CM) vs Tier 1 grid demand 198 TWh, because NEST is whole-economy with its own demand path. Compare directions and percentages, not absolute levels.

## Artefacts found (scenario-data gaps, not solver bugs) — do not quote as findings
- A1 Hydro: hydro_lc has no capacity or growth limit after 2030, so NDC-C/Net Zero build ~7 GW/yr to 46-52 GW by 2035, up to the hydro_pot cap (30 GWa = 263 TWh). Potential plausible; build speed not.
- A2 NDC-C 2030: 183 GW solar_res1; of +228 TWh vs CM, ~123 TWh is curtailed and ~62 TWh goes to storage; only ~37 TWh is extra end use. Net of curtailment ~406 TWh.
- A3 CM oil: foil_ppl calibration bound ends in 2025; with coal imports capped and fuel-oil imports unbounded, oil runs at 85% CF (~50 TWh 2030, ~+15 Mt CO2/yr). Real fleet runs at ~5%.
Governance point: model outputs are only as good as the build-rate and calibration limits in the scenario data.
