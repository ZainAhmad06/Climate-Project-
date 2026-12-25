"""Run MESSAGEix-Pakistan (NEST repo) scenarios for the Climate Change and
Governance project and export power-sector results to CSV.

Place this file in NEST-Pakistan/MESSAGEix-Pakistan/ (next to data/, scripts/)
and run from that folder, e.g.

    python run_messageix.py --all

Runs (each ~5-30 min depending on the laptop):
  cm            Current Measures, as published (interest rate 5%)
  ndc-u         NDC unconditional (-15% 2030, -17% 2035 vs CM), as published
  ndc-c         NDC conditional (-50%), as published
  cm-r12        Current Measures with a 12% interest rate (Pakistan-realistic)
  ndc-c-r12     NDC conditional with a 12% interest rate
The last two are new: they test the "price of conditionality" in the
whole-economy model.
"""
import argparse, sys, time
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
import ixmp, message_ix
from scripts.reserve_margin import update_reserve_margin
from scripts.emissions import bound_emissions

RUNS = {
    "cm":        dict(xlsx="MESSAGEix-Pakistan-CurrentMeasures-SSP2.xlsx", ndc=None, rate=None),
    "ndc-u":     dict(xlsx="MESSAGEix-Pakistan-NDC-U-SSP2.xlsx", ndc="NDC-U", rate=None),
    "ndc-c":     dict(xlsx="MESSAGEix-Pakistan-NDC-C_NZ-SSP2.xlsx", ndc="NDC-C", rate=None),
    "cm-r12":    dict(xlsx="MESSAGEix-Pakistan-CurrentMeasures-SSP2.xlsx", ndc=None, rate=0.12),
    "ndc-c-r12": dict(xlsx="MESSAGEix-Pakistan-NDC-C_NZ-SSP2.xlsx", ndc="NDC-C", rate=0.12),
}
GROUPS = [("coal", ("coal_", "igcc")), ("oil", ("foil_", "loil_")), ("gas", ("gas_",)),
          ("nuclear", ("nuc_",)), ("hydro", ("hydro_",)), ("wind", ("wind_",)),
          ("solar_utility", ("solar_res", "csp_")), ("bio", ("bio_",)), ("import", ("elec_imp",)),
          ("solar_rooftop", ("solar_pv_RC", "solar_pv_I"))]
NODE = "R12_PAK"


def group_of(t):
    for g, prefixes in GROUPS:
        if t.startswith(prefixes):
            return g
    return None


def try_commit(s, msg):
    try:
        s.commit(msg)
    except Exception:
        pass


def build_and_solve(mp, name, cfg):
    s = message_ix.Scenario(mp, model="MESSAGEix-Pakistan-CCG", scenario=name, version="new")
    s.read_excel(str(ROOT / "data" / cfg["xlsx"]), add_units=True, commit_steps=False, init_items=True)
    try_commit(s, "read workbook")
    update_reserve_margin(s, [NODE], contin=0.15)
    if cfg["ndc"] or cfg["rate"]:
        s.check_out()
        if cfg["ndc"]:
            bound_emissions(s, NODE, cfg["ndc"], ROOT / "data" / "emissionAllocation.xlsx")
        if cfg["rate"]:
            ir = s.par("interestrate"); ir["value"] = cfg["rate"]; s.add_par("interestrate", ir)
            dr = s.par("drate"); dr["value"] = cfg["rate"]; s.add_par("drate", dr)
        s.commit(f"{name} settings")
    t = time.time()
    s.solve(case=f"CCG__{name}")
    print(f"{name}: solved in {time.time() - t:.0f}s, OBJ = {float(s.var('OBJ')['lvl']):.1f}")
    return s


def export(s, name, out):
    act = s.var("ACT")
    sec = s.par("output", filters={"commodity": ["electr"]})
    techs = set(sec.technology)
    act = act[act.technology.isin(techs)].copy()
    act["group"] = act.technology.map(group_of)
    act = act.dropna(subset=["group"])
    gen = act.groupby(["group", "year_act"]).lvl.sum().unstack(0).fillna(0) * 8.76  # GWa -> TWh
    gen.columns = [f"gen_{c}_TWh" for c in gen.columns]
    cap = s.var("CAP")
    cap = cap[cap.technology.isin(techs)].copy()
    cap["group"] = cap.technology.map(group_of)
    cap = cap.dropna(subset=["group"]).groupby(["group", "year_act"]).lvl.sum().unstack(0).fillna(0)
    cap.columns = [f"cap_{c}_GW" for c in cap.columns]
    # power-sector CO2 from emission factors (TCE_CO2, carbon units) x activity
    ef = s.par("emission_factor", filters={"emission": ["TCE_CO2"]})
    ef = ef[ef.technology.isin(techs)]
    m = act.merge(ef, left_on=["node_loc", "technology", "year_vtg", "year_act", "mode"],
                  right_on=["node_loc", "technology", "year_vtg", "year_act", "mode"], suffixes=("", "_ef"))
    co2 = (m.lvl * m.value).groupby(m.year_act).sum() * 44 / 12
    emiss = s.var("EMISS", filters={"emission": ["TCE"], "type_tec": ["all"]})
    emiss = emiss.groupby("year").lvl.sum() * 44 / 12
    inv = s.var("CAP_NEW").merge(s.par("inv_cost"), left_on=["node_loc", "technology", "year_vtg"],
                                 right_on=["node_loc", "technology", "year_vtg"])
    inv["power"] = inv.technology.isin(techs)
    invest = (inv.lvl * inv.value).groupby([inv.year_vtg, inv.power]).sum().unstack().fillna(0)
    invest = invest.rename(columns={True: "invest_power_MUSD", False: "invest_other_MUSD"})
    df = gen.join(cap, how="outer").join(co2.rename("co2_power_from_ef")).join(emiss.rename("ghg_all_CO2eq"))
    df = df.join(invest)
    df.index.name = "year"
    df["scenario"] = name
    df["objective"] = float(s.var("OBJ")["lvl"])
    df = df.reset_index()
    df = df[(df.year >= 2020) & (df.year <= 2050)]
    df.to_csv(out / f"messageix_{name}.csv", index=False)
    print(f"  wrote {out / f'messageix_{name}.csv'}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("runs", nargs="*", help=f"any of {list(RUNS)}")
    ap.add_argument("--all", action="store_true")
    a = ap.parse_args()
    names = list(RUNS) if a.all else a.runs
    if not names:
        ap.error("name at least one run or use --all")
    out = ROOT / "output" / "ccg"; out.mkdir(parents=True, exist_ok=True)
    mp = ixmp.Platform(backend="jdbc", driver="hsqldb", path=str(ROOT / "output" / "ccg_db" / "db"))
    for n in names:
        try:
            export(build_and_solve(mp, n, RUNS[n]), n, out)
        except Exception as e:
            print(f"{n}: FAILED -> {e!r}  (copy this line into the chat)")
    mp.close_db()
    print("done. Send the CSV files in", out)
