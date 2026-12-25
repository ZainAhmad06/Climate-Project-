import copy
import pandas as pd
import inputs as I
import model as M
import profiles as P

IRB = str(__import__("pathlib").Path(__file__).resolve().parent / "data" / "irb")  # folder with the IRB runoff files
# the five pathways and their names
PATHWAYS = ["CP", "LC", "NDC-U", "NDC-C", "HighRE"]
NAMES = {"CP": "Current Policy (IGCEP)", "LC": "Least-cost, no target", "NDC-U": "NDC 3.0 unconditional (-17%)",
         "NDC-C": "NDC 3.0 conditional (-50%)", "HighRE": "High Renewables (60%)"}


# hydro inflow multipliers for a water future: REF, CLIM, TREATY or COMPOUND
def lens_factors(lens):
    Y = I.YEARS
    if lens == "REF":
        return None
    f = {}
    if lens in ("CLIM", "COMPOUND"):
        f = P.climate_factors(IRB, "7p0", Y)
        dry, _ = P.dry_year_factors(IRB, "7p0")
        for c in ["indus", "jhelum"]:          # make 2035 a dry year
            for mo in P.MONTHS:
                f[(c, 2035, mo)] = dry[(c, mo)]
    if lens in ("TREATY", "COMPOUND"):
        # treaty test: from 2027 cut the India-side share of Jhelum inflow by 30% Oct-Mar and 10% Apr-Sep
        share_indw = 115.2 / (115.2 + 0.5 * 83.3)
        for y in Y:
            for mo in P.MONTHS:
                base = f.get(("jhelum", y, mo), 1.0)
                cut = (0.30 if mo in (10, 11, 12, 1, 2, 3) else 0.10) if y >= 2027 else 0.0
                f[("jhelum", y, mo)] = base * (1 - share_indw * cut)
                f.setdefault(("indus", y, mo), 1.0)
    for c in ["indus", "jhelum"]:
        for mo in P.MONTHS:
            f[(c, 2025, mo)] = 1.0   # keep 2025 at observed flows
    return f


# yearly CO2 caps falling linearly to the 2035 cut below Current Policy
def co2_caps(cp_df, cut):
    return {y: float(cp_df.loc[cp_df.year == y, "co2"].iloc[0]) * (1 - cut * (y - 2025) / 10)
            for y in I.YEARS if y > 2025}


# yearly renewable share rising linearly from 35% in 2025
def re_targets(share):
    s25 = 0.35
    return {y: s25 + (share - s25) * (y - 2025) / 10 for y in I.YEARS if y > 2025}


# build, solve and return results for one pathway
def run_pathway(pw, p, cp_ref=None, fixed=None):
    kw = {}
    if pw in I.CO2_CUT_2035:
        kw["co2_cap"] = co2_caps(cp_ref, I.CO2_CUT_2035[pw])
    if pw == "HighRE":
        kw["re_share"] = re_targets(I.RE_SHARE_2035)
    m = M.build(pw, p, fixed=fixed, **kw)
    M.solve(m)
    return m, M.results(m, p)
