# Quick run of the five pathways with normal water; prints key 2030 and 2035 results
import pandas as pd, pickle
import model as M, scenarios as S
pd.set_option('display.width', 250)
p = M.default_params()
out, mods = [], {}
mcp, cp = S.run_pathway("CP", p)
for pw in S.PATHWAYS:
    m, df = (mcp, cp) if pw == "CP" else S.run_pathway(pw, p, cp_ref=cp)
    df["pathway"] = pw; out.append(df); mods[pw] = M.decisions(m)
all_ = pd.concat(out)
all_.to_csv("core_ref.csv", index=False)
pickle.dump(mods, open("decisions_ref.pkl", "wb"))
k = all_[all_.year.isin([2030, 2035])]
cols = ['pathway','year','co2','re_share','invest_overnight','vre_curtail','npv_cost','cost_total','cap_solar','cap_wind','cap_battery_gw','cap_battery_gwh','cap_ccgt_new','cap_ocgt_new','cap_hydro','cap_nuclear','gen_coal_imp','gen_coal_thar','gen_rlng_ccgt','gen_hydro','gen_solar','gen_wind','gen_unserved','co2_over']
print(k[cols].round(1).to_string())
