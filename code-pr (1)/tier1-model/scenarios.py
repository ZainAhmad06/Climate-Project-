import copy
import pandas as pd
import inputs as I
import model as M
import profiles as P

IRB = str(__import__("pathlib").Path(__file__).resolve().parent / "data" / "irb")  # copied from message-ix-models-IRB data/water/availability
PATHWAYS = ["CP", "LC", "NDC-U", "NDC-C", "HighRE"]
NAMES = {"CP": "Current Policy (IGCEP)", "LC": "Least-cost, no target", "NDC-U": "NDC 3.0 unconditional (-17%)",
         "NDC-C": "NDC 3.0 conditional (-50%)", "HighRE": "High Renewables (60%)"}


def lens_factors(lens):
    Y = I.YEARS
    if lens == "REF":
        return None
    f = {}
    if lens in ("CLIM", "COMPOUND"):
        f = P.climate_factors(IRB, "7p0", Y)
        dry, _ = P.dry_year_factors(IRB, "7p0")
        for c in ["indus", "jhelum"]:          # target year is a dry year
            for mo in P.MONTHS:
                f[(c, 2035, mo)] = dry[(c, mo)]
    if lens in ("TREATY", "COMPOUND"):
        # hypothetical: India-side (INDW) share of Jhelum-cluster inflow made
        # unreliable from 2027: -30% Oct-Mar, -10% Apr-Sep
        share_indw = 115.2 / (115.2 + 0.5 * 83.3)
        for y in Y:
            for mo in P.MONTHS:
                base = f.get(("jhelum", y, mo), 1.0)
                cut = (0.30 if mo in (10, 11, 12, 1, 2, 3) else 0.10) if y >= 2027 else 0.0
                f[("jhelum", y, mo)] = base * (1 - share_indw * cut)
                f.setdefault(("indus", y, mo), 1.0)
    for c in ["indus", "jhelum"]:
        for mo in P.MONTHS:
            f[(c, 2025, mo)] = 1.0   # base year is observed
    return f


def co2_caps(cp_df, cut):
    return {y: float(cp_df.loc[cp_df.year == y, "co2"].iloc[0]) * (1 - cut * (y - 2025) / 10)
            for y in I.YEARS if y > 2025}


def re_targets(share):
    s25 = 0.35
    return {y: s25 + (share - s25) * (y - 2025) / 10 for y in I.YEARS if y > 2025}


def run_pathway(pw, p, cp_ref=None, fixed=None):
    kw = {}
    if pw in I.CO2_CUT_2035:
        kw["co2_cap"] = co2_caps(cp_ref, I.CO2_CUT_2035[pw])
    if pw == "HighRE":
        kw["re_share"] = re_targets(I.RE_SHARE_2035)
    m = M.build(pw, p, fixed=fixed, **kw)
    M.solve(m)
    return m, M.results(m, p)
