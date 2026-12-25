# Runs all 120 model runs and saves the results to out/
import pandas as pd, pickle, itertools, time
from pathlib import Path
import inputs as I, model as M, scenarios as S

OUT = Path("out"); OUT.mkdir(exist_ok=True)
LENSES = ["REF", "CLIM", "TREATY", "COMPOUND"]
t0 = time.time()
base = M.default_params()
rows = []

# label a results table with its run settings
def tag(df, **kw):
    for k, v in kw.items():
        df[k] = v
    return df

# 1) the five pathways with normal water
mcp, cp = S.run_pathway("CP", base)
plans = {"CP": (mcp, cp)}
for pw in S.PATHWAYS[1:]:
    plans[pw] = S.run_pathway(pw, base, cp_ref=cp)
for pw, (m, df) in plans.items():
    rows.append(tag(df.copy(), pathway=pw, lens="REF", mode="planned", sens="base"))
    M.dispatch(m, 2035).assign(pathway=pw, lens="REF").to_csv(OUT / f"dispatch2035_{pw}_REF.csv", index=False)
dec = {pw: M.decisions(m) for pw, (m, _) in plans.items()}

# 2) water futures: (a) keep the normal-water build plan, (b) re-plan knowing the stress
for lens in LENSES[1:]:
    p = dict(base, hydro=S.lens_factors(lens))
    for pw in S.PATHWAYS:
        m, df = S.run_pathway(pw, p, cp_ref=cp, fixed=dec[pw])
        rows.append(tag(df, pathway=pw, lens=lens, mode="unprepared", sens="base"))
        if lens == "COMPOUND":
            M.dispatch(m, 2035).assign(pathway=pw, lens=lens).to_csv(OUT / f"dispatch2035_{pw}_{lens}.csv", index=False)
        m, df = S.run_pathway(pw, p, cp_ref=cp)
        rows.append(tag(df, pathway=pw, lens=lens, mode="planned", sens="base"))

# 3) one-at-a-time sensitivities: gas price, solar and battery costs, demand, take-or-pay, cost of capital, no Diamer-Bhasha
SENS = {"rlng_low": dict(rlng_mult=8 / 11.5), "rlng_high": dict(rlng_mult=15 / 11.5),
        "solar_low": dict(solar_capex_mult=0.8), "solar_high": dict(solar_capex_mult=1.25),
        "battery_low": dict(battery_capex_mult=0.7), "battery_high": dict(battery_capex_mult=1.4),
        "demand_low": dict(demand_growth=0.025), "demand_high": dict(demand_growth=0.055),
        "no_takeorpay": dict(rlng_floor=False), "cp_no_db": dict(allow_db=False)}
for wacc in [0.04, 0.06, 0.08, 0.10, 0.12, 0.15, 0.18]:
    SENS[f"wacc_{int(wacc*100):02d}"] = dict(wacc=wacc)
for name, over in SENS.items():
    p = dict(base, **over)
    mcp_s, cp_s = S.run_pathway("CP", p)
    rows.append(tag(cp_s.copy(), pathway="CP", lens="REF", mode="planned", sens=name))
    for pw in S.PATHWAYS[1:]:
        # CO2 caps stay those of the base-case Current Policy run
        _, df = S.run_pathway(pw, p, cp_ref=cp)
        rows.append(tag(df, pathway=pw, lens="REF", mode="planned", sens=name))

# save all results and the assumption table
allr = pd.concat(rows, ignore_index=True)
allr.to_csv(OUT / "results_all.csv", index=False)
pd.DataFrame(I.ASSUMPTIONS, columns=["category", "item", "value", "unit", "source"]).to_csv(OUT / "assumptions.csv", index=False)
print("runs:", allr.groupby(["pathway", "lens", "mode", "sens"]).ngroups, "time", round(time.time() - t0, 1), "s")
