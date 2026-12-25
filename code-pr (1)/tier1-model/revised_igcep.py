"""Sensitivity: Current Policy with the April 2026 revised IGCEP draft's larger
VRE build (about 12.4 GW utility solar and 8.9 GW wind installed by 2035,
Dawn 24 Apr 2026, medium case). Writes out/cp_revised_igcep.csv."""
import inputs as I, model as M, scenarios as S
p = M.default_params()
I.IGCEP_VRE_2035 = {"solar": 12.4 - 1.3, "wind": 8.94 - 1.85}   # additions over 2025 fleet
m, df = S.run_pathway("CP", p)
df.assign(pathway="CP-revised", lens="REF", mode="planned", sens="base").to_csv("out/cp_revised_igcep.csv", index=False)
print("NPV $bn", round(df.npv_cost.iloc[0] / 1000, 2), "cum CO2", round(df[df.year > 2025].co2.sum(), 1))
