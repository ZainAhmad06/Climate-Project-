# Validation: lets the model dispatch the 2025 fleet freely and compares the mix with observed 2025 generation
import pandas as pd, model as M, inputs as I
p = dict(M.default_params(), calibrate=False, rlng_floor=False)
m = M.build("CP", p); M.solve(m)
r = M.results(m, p); r = r[r.year == 2025].iloc[0]
model = {"hydro": r.gen_hydro, "nuclear": r.gen_nuclear, "gas": r.gen_rlng_ccgt + r.gen_gas_dom,
         "coal": r.gen_coal_imp + r.gen_coal_thar, "wind": r.gen_wind, "rfo": r.gen_rfo,
         "bio": r.gen_bio, "solar": r.gen_solar}
df = pd.DataFrame({"observed_TWh": I.CALIB_2025, "model_TWh": model})
df["diff_pct"] = (df.model_TWh / df.observed_TWh - 1) * 100
tot = df.sum(numeric_only=True)
df.loc["total"] = [tot.observed_TWh, tot.model_TWh, (tot.model_TWh / tot.observed_TWh - 1) * 100]
co2_obs = 20.5 * 0.99 + 26.4 * 0.354 + 17.0 * 0.561 + 3.0 * 0.734
print(df.round(1)); print("CO2 model", round(r.co2, 1), "Mt; peak-slice adequacy unserved", round(r.gen_unserved, 2))
df.round(2).to_csv("out/validation_2025.csv")
