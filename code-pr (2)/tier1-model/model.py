# Tier 1 model: builds and solves the least-cost power-sector linear program (Pyomo + HiGHS)
import copy
import pyomo.environ as pyo
import pandas as pd
import inputs as I
import profiles as P

# time slices and hourly profiles used by every run
H = P.slice_hours()
SL = [(m, s) for m in P.MONTHS for s in P.SLICES]
SOLAR = P.solar_cf()
WIND = P.wind_cf()
DSHAPE = P.demand_shape()
NEW_TECHS = ["solar", "wind", "ccgt_new", "ocgt_new", "nuclear_new"]


# capital recovery factor: turns an upfront cost into equal yearly payments at rate r over n years
def crf(r, n):
    return r * (1 + r) ** n / ((1 + r) ** n - 1)


# straight-line value between the 2025 and 2035 figures
def interp(d, y):
    a, b = d[2025], d[2035]
    return a + (b - a) * (y - 2025) / 10


# base-case settings; sensitivities override one of these
def default_params():
    return dict(wacc=I.WACC, demand_growth=I.DEMAND_GROWTH, rlng_mult=1.0,
                solar_capex_mult=1.0, battery_capex_mult=1.0,
                hydro=None, rlng_floor=True, allow_db=True)


# grid demand in year y, growing at a fixed annual rate
def demand_twh(y, p):
    return I.DEMAND_2025_TWH * (1 + p["demand_growth"]) ** (y - 2025)


# rooftop solar added since 2025, rising linearly to the 2035 figure
def rooftop_gw(y):
    return I.ROOFTOP_ADD_2035_GW * max(0, y - 2025) / 10


# build the model for one pathway; co2_cap and re_share are yearly targets, fixed holds an earlier run's build plan
def build(pathway, p, co2_cap=None, fixed=None, re_share=None):
    Y = I.YEARS
    m = pyo.ConcreteModel()
    hyd = p["hydro"] or {}
    hf = lambda c, y, mo: hyd.get((c, y, mo), 1.0)   # hydro inflow multiplier for a water future

    # --- investment variables (new capacity built in year y, GW)
    m.new = pyo.Var(NEW_TECHS, Y, within=pyo.NonNegativeReals)   # new solar, wind, gas and nuclear GW
    m.bp = pyo.Var(Y, within=pyo.NonNegativeReals)   # battery power GW
    m.be = pyo.Var(Y, within=pyo.NonNegativeReals)   # battery energy GWh
    m.db = pyo.Var(Y, within=pyo.NonNegativeReals)   # Diamer-Bhasha GW
    # nothing new is built in the base year; Diamer-Bhasha not before 2032, new nuclear not before 2033
    for t in NEW_TECHS:
        m.new[t, 2025].fix(0)
    m.bp[2025].fix(0); m.be[2025].fix(0); m.db[2025].fix(0)
    for y in Y:
        if y < 2032:
            m.db[y].fix(0)
        if y < 2033:
            m.new["nuclear_new", y].fix(0)
    # caps on total Diamer-Bhasha and new nuclear capacity
    m.db_tot = pyo.Constraint(expr=sum(m.db[y] for y in Y) <= I.DB["cap"])
    m.nn_tot = pyo.Constraint(expr=sum(m.new["nuclear_new", y] for y in Y) <= 1.2)
    # batteries hold between 2 and 6 hours of storage
    m.bh = pyo.Constraint(Y, rule=lambda m, y: sum(m.be[k] for k in Y if k <= y)
                          <= I.BATTERY["max_hours"] * sum(m.bp[k] for k in Y if k <= y))
    m.bh2 = pyo.Constraint(Y, rule=lambda m, y: sum(m.be[k] for k in Y if k <= y)
                           >= 2 * sum(m.bp[k] for k in Y if k <= y))

    # sum of a build variable up to year y
    def cum(var_fn, y):
        return sum(var_fn(k) for k in Y if k <= y)

    # installed capacity = existing fleet + everything built so far
    def cap(t, y):
        c = I.existing(t, y)
        if t in NEW_TECHS:
            c = c + cum(lambda k: m.new[t, k], y)
        return c

    m.cap = cap
    for y in Y:   # yearly build limits
        for t, lim in I.BUILD_LIMIT.items():
            if t in NEW_TECHS and (pathway != "CP" or t not in ("solar", "wind")):
                m.new[t, y].setub(lim)
        m.bp[y].setub(I.BUILD_LIMIT["battery"])
    bP = lambda y: cum(lambda k: m.bp[k], y)
    bE = lambda y: cum(lambda k: m.be[k], y)
    dbc = lambda y: cum(lambda k: m.db[k], y)

    # --- pathway build rules
    # Current Policy follows the IGCEP build list: fixed solar and wind, no batteries, Diamer-Bhasha in 2034
    if pathway == "CP":
        for y in Y:
            m.bp[y].fix(0); m.be[y].fix(0); m.new["nuclear_new", y].fix(0)
            for t in ["solar", "wind"]:
                prev = I.IGCEP_VRE_2035[t] * max(0, y - 2026) / 9
                now = I.IGCEP_VRE_2035[t] * max(0, y - 2025) / 9 if y >= 2026 else 0
                m.new[t, y].fix(max(0.0, min(now, I.IGCEP_VRE_2035[t]) - prev) if y >= 2026 else 0)
            m.db[y].fix(I.DB["cap"] if y == 2034 else 0)
    if not p["allow_db"]:
        for y in Y:
            m.db[y].fix(0)
    if fixed is not None:   # stress test: keep the earlier build plan, only extra gas peakers allowed
        for t in NEW_TECHS:
            for y in Y:
                val = max(0.0, round(fixed["new"][(t, y)], 6))
                m.new[t, y].setub(None)
                if t != "ocgt_new":
                    m.new[t, y].fix(val)
                else:
                    m.new[t, y].unfix(); m.new[t, y].setlb(val)
        for y in Y:
            for var, key in ((m.bp, "bp"), (m.be, "be"), (m.db, "db")):
                var[y].setub(None); var[y].fix(max(0.0, round(fixed[key][y], 6)))

    # --- dispatch variables (GWh)
    TH = [t for t, d in I.TECH.items() if d["kind"] == "thermal"]
    m.g = pyo.Var(TH + ["solar", "wind"], Y, SL, within=pyo.NonNegativeReals)   # thermal, solar and wind generation
    m.hg = pyo.Var(["indus", "jhelum"], Y, SL, within=pyo.NonNegativeReals)        # hydro generation
    m.spill = pyo.Var(["indus", "jhelum"], Y, P.MONTHS, within=pyo.NonNegativeReals)  # water spilled
    m.st = pyo.Var(["indus", "jhelum"], Y, P.MONTHS, within=pyo.NonNegativeReals)     # reservoir storage
    m.ch = pyo.Var(Y, SL, within=pyo.NonNegativeReals)    # battery charging
    m.dis = pyo.Var(Y, SL, within=pyo.NonNegativeReals)   # battery discharging
    m.uns = pyo.Var(Y, SL, within=pyo.NonNegativeReals)   # unserved energy

    # grid load in a slice = demand minus rooftop solar output
    def load(y, sl):
        d = demand_twh(y, p) * 1000 * DSHAPE[sl]
        roof = rooftop_gw(y) * SOLAR[sl] * I.ROOFTOP_PERF * H[sl]
        return d - roof

    m.load = load

    # hydro capacity of a cluster in year y
    def hcap(c, y):
        base = sum(g for (_, cl, g, yr, cf, _) in I.HYDRO if cl == c and yr <= y)
        return base + (dbc(y) if c == "indus" else 0)

    # hydro energy arriving in a month: average output x monthly shape x water-future multiplier
    def hinflow(c, y, mo):
        ann = sum(g * cf * 8760 for (_, cl, g, yr, cf, _) in I.HYDRO if cl == c and yr <= y)
        e = ann * P.HYDRO_SHAPE[mo - 1] * hf(c, y, mo)
        if c == "indus":
            e = e + dbc(y) * I.DB["cf"] * 8760 * P.HYDRO_SHAPE[mo - 1] * hf(c, y, mo)
        return e

    # usable reservoir storage of a cluster
    def hstore(c, y):
        s = I.HYDRO_STORAGE_TWH[c] * 1000
        if c == "indus":
            s = s + dbc(y) / I.DB["cap"] * I.DB["storage_twh"] * 1000
        return s

    m.hcap, m.hinflow = hcap, hinflow

    cons = m.cons = pyo.ConstraintList()
    for y in Y:
        for sl in SL:
            h = H[sl]
            # generation cannot exceed available capacity in the slice
            for t in TH:
                cons.add(m.g[t, y, sl] <= cap(t, y) * I.TECH[t]["avail"] * h)
            cons.add(m.g["solar", y, sl] <= cap("solar", y) * SOLAR[sl] * h)
            cons.add(m.g["wind", y, sl] <= cap("wind", y) * WIND[sl] * h)
            for c in ["indus", "jhelum"]:
                cons.add(m.hg[c, y, sl] <= hcap(c, y) * 0.95 * h)
            cons.add(m.dis[y, sl] <= bP(y) * h)
            cons.add(m.ch[y, sl] <= bP(y) * h)
            # energy balance: supply meets load in every slice
            cons.add(sum(m.g[t, y, sl] for t in TH) + m.g["solar", y, sl] + m.g["wind", y, sl]
                     + m.hg["indus", y, sl] + m.hg["jhelum", y, sl]
                     + m.dis[y, sl] - m.ch[y, sl] + m.uns[y, sl] == load(y, sl))
            # adequacy: firm capacity covers the hourly peak plus the reserve margin
            firm = (sum(cap(t, y) * I.TECH[t]["avail"] for t in TH)
                    + cap("solar", y) * SOLAR[sl] * 0.8 + cap("wind", y) * min(WIND[sl], 0.10)
                    + bP(y)
                    + sum(m.hg[c, y, sl] for c in ["indus", "jhelum"]) / h * 1.2)
            cons.add(firm + m.uns[y, sl] / h >= (1 + I.RESERVE_MARGIN) * P.PEAK_WITHIN_SLICE * load(y, sl) / h)
        # battery: discharge = charge x round-trip efficiency, limited by stored energy
        for mo in P.MONTHS:
            days = P.DAYS_IN_MONTH[mo - 1]
            cons.add(sum(m.dis[y, (mo, s)] for s in P.SLICES)
                     == I.BATTERY["rte"] * sum(m.ch[y, (mo, s)] for s in P.SLICES))
            cons.add(sum(m.dis[y, (mo, s)] for s in P.SLICES) <= bE(y) * days)
            # hydro: storage this month = last month + inflow - generation - spill
            for c in ["indus", "jhelum"]:
                prev = m.st[c, y, 12] if mo == 1 else m.st[c, y, mo - 1]
                cons.add(m.st[c, y, mo] == prev + hinflow(c, y, mo)
                         - sum(m.hg[c, y, (mo, s)] for s in P.SLICES) - m.spill[c, y, mo])
                cons.add(m.st[c, y, mo] <= hstore(c, y))
        # domestic gas use is capped by a declining supply
        cons.add(sum(m.g["gas_dom", y, sl] for sl in SL)
                 <= I.DOM_GAS_2025_TWH * 1000 * (1 - I.DOM_GAS_DECLINE) ** (y - 2025))
        # minimum imported-gas (RLNG) burn under take-or-pay contracts
        if p["rlng_floor"] and y > 2025:
            m.add_component(f"rlng_floor_{y}", pyo.Constraint(expr=sum(
                m.g["rlng_ccgt", y, sl] + m.g["ccgt_new", y, sl] + m.g["ocgt_new", y, sl] for sl in SL)
                >= I.RLNG_FLOOR_TWH[y] * 1000))

    # coal generation can grow at most 15% a year from its 2025 level
    for y in Y[1:]:
        cons.add(sum(m.g[t, y, sl] for t in ["coal_imp", "coal_thar"] for sl in SL)
                 <= I.CALIB_2025["coal"] * 1000 * (1 + I.COAL_GROWTH_MAX) ** (y - 2025))

    # fix 2025 generation to observed values
    c25 = I.CALIB_2025
    if not p.get("calibrate", True):
        c25 = None
    def ann(t, y=2025):
        return sum(m.g[t, y, sl] for sl in SL)
    if c25:
        cons.add(ann("nuclear") == c25["nuclear"] * 1000)
        cons.add(ann("coal_imp") + ann("coal_thar") == c25["coal"] * 1000)
        cons.add(ann("rlng_ccgt") + ann("gas_dom") == c25["gas"] * 1000)
        cons.add(ann("rfo") == c25["rfo"] * 1000)

    # CO2 emissions (Mt) = generation x emission factor
    m.co2 = pyo.Expression(Y, rule=lambda m, y: sum(
        m.g[t, y, sl] * I.TECH[t]["ef"] for t in TH for sl in SL) / 1000)
    m.co2cap = pyo.ConstraintList()
    m.co2_slack = pyo.Var(Y, within=pyo.NonNegativeReals)   # amount the CO2 cap is missed, heavily penalised
    if co2_cap:
        for y, v in co2_cap.items():
            m.co2cap.add(m.co2[y] - m.co2_slack[y] <= v)
    else:
        for y in Y:
            m.co2_slack[y].fix(0)
    m.re_slack = pyo.Var(Y, within=pyo.NonNegativeReals)
    if not re_share:
        for y in Y:
            m.re_slack[y].fix(0)
    if re_share:   # renewable share target (High Renewables pathway)
        for y, v in re_share.items():
            ren = (sum(m.g[t, y, sl] for t in ["solar", "wind", "bio"] for sl in SL)
                   + sum(m.hg[c, y, sl] for c in ["indus", "jhelum"] for sl in SL))
            tot = sum(load(y, sl) for sl in SL)
            cons.add(ren + m.re_slack[y] >= v * tot)

    # --- costs ($M)
    r = p["wacc"]
    # overnight capital cost, $/kW
    def capex(t, y):
        c = interp(I.TECH[t]["capex"], y)
        if t == "solar":
            c *= p["solar_capex_mult"]
        return c

    # fuel and variable cost, $/MWh
    def fuel(t):
        f = I.TECH[t]["fuel"]
        if t in ("rlng_ccgt", "ccgt_new", "ocgt_new"):
            f *= p["rlng_mult"]
        return f

    # one year's cost: annualised investment, fixed O&M, fuel, unserved energy and target penalties
    def year_cost(y):
        inv = sum(m.new[t, k] * capex(t, k) * crf(r, I.TECH[t]["life"]) for t in NEW_TECHS for k in Y if k <= y)
        inv += sum((m.bp[k] * interp(I.BATTERY["capex_p"], k) + m.be[k] * interp(I.BATTERY["capex_e"], k))
                   * p["battery_capex_mult"] * (crf(r, I.BATTERY["life"]) + I.BATTERY["fom_frac"])
                   for k in Y if k <= y)
        inv += sum(m.db[k] * I.DB["capex"] * crf(r, I.DB["life"]) for k in Y if k <= y)
        fom = sum(cap(t, y) * I.TECH[t]["fom"] for t in I.TECH)
        fom += (hcap("indus", y) + hcap("jhelum", y)) * I.HYDRO_FOM
        var = sum(m.g[t, y, sl] * fuel(t) for t in I.TECH for sl in SL) / 1000
        uns = sum(m.uns[y, sl] for sl in SL) * I.VOLL / 1000
        slack = m.co2_slack[y] * 1000.0 + m.re_slack[y] * 1000.0  # penalties: target missed
        return inv, fom, var, uns, slack

    m.year_cost = year_cost
    # objective: minimise the discounted sum of yearly costs, 2025-2035
    m.obj = pyo.Objective(expr=sum(sum(year_cost(y)) / (1 + I.DISCOUNT) ** (y - 2025) for y in Y))
    m.TH = TH
    return m


# solve with HiGHS and stop if the solution is not optimal
def solve(m):
    opt = pyo.SolverFactory("appsi_highs")
    res = opt.solve(m, load_solutions=True)
    assert str(res.solver.termination_condition) == "optimal", res.solver.termination_condition
    return m


# yearly results table: generation, capacity, costs, CO2
def results(m, p):
    Y = I.YEARS
    v = pyo.value
    rows = []
    for y in Y:
        gen = {t: sum(v(m.g[t, y, sl]) for sl in SL) / 1000 for t in m.TH + ["solar", "wind"]}
        gen["hydro"] = sum(v(m.hg[c, y, sl]) for c in ["indus", "jhelum"] for sl in SL) / 1000
        gen["rooftop"] = sum(rooftop_gw(y) * SOLAR[sl] * I.ROOFTOP_PERF * H[sl] for sl in SL) / 1000
        gen["battery_out"] = sum(v(m.dis[y, sl]) for sl in SL) / 1000
        gen["unserved"] = sum(v(m.uns[y, sl]) for sl in SL) / 1000
        capd = {t: v(m.cap(t, y)) for t in I.TECH}
        capd["hydro"] = v(m.hcap("indus", y)) + v(m.hcap("jhelum", y))
        capd["battery_gw"] = sum(v(m.bp[k]) for k in Y if k <= y)
        capd["battery_gwh"] = sum(v(m.be[k]) for k in Y if k <= y)
        capd["rooftop_add"] = rooftop_gw(y)
        inv, fom, var, uns, slack = [v(x) for x in m.year_cost(y)]
        capex_on = sum(v(m.new[t, y]) * interp(I.TECH[t]["capex"], y) for t in NEW_TECHS)
        capex_on += v(m.bp[y]) * interp(I.BATTERY["capex_p"], y) + v(m.be[y]) * interp(I.BATTERY["capex_e"], y)
        capex_on += v(m.db[y]) * I.DB["capex"]
        avail_vre = sum(v(m.cap("solar", y)) * SOLAR[sl] * H[sl] + v(m.cap("wind", y)) * WIND[sl] * H[sl] for sl in SL) / 1000
        spill = sum(v(m.spill[c, y, mo]) for c in ["indus", "jhelum"] for mo in P.MONTHS) / 1000
        rows.append(dict(year=y, co2=v(m.co2[y]), co2_over=v(m.co2_slack[y]), re_short_twh=v(m.re_slack[y]) / 1000,
                         cost_inv=inv, cost_fom=fom, cost_fuel=var, cost_unserved=uns,
                         cost_total=inv + fom + var + uns, demand=sum(m.load(y, sl) for sl in SL) / 1000,
                         hydro_spill=spill, invest_overnight=capex_on,
                         vre_curtail=avail_vre - gen["solar"] - gen["wind"],
                         re_share=(gen["solar"] + gen["wind"] + gen["hydro"] + gen["bio"]) / (sum(m.load(y, sl) for sl in SL) / 1000),
                         **{f"gen_{k}": x for k, x in gen.items()}, **{f"cap_{k}": x for k, x in capd.items()}))
    df = pd.DataFrame(rows)
    df["npv_cost"] = sum(df.cost_total / (1 + I.DISCOUNT) ** (df.year - 2025))
    return df


# the build plan of a solved run, to reuse in stress tests
def decisions(m):
    v = pyo.value
    return dict(new={(t, y): v(m.new[t, y]) for t in NEW_TECHS for y in I.YEARS},
                bp={y: v(m.bp[y]) for y in I.YEARS}, be={y: v(m.be[y]) for y in I.YEARS},
                db={y: v(m.db[y]) for y in I.YEARS})


# hourly-slice dispatch for one year
def dispatch(m, y):
    v = pyo.value
    out = []
    for sl in SL:
        d = dict(month=sl[0], slice=sl[1], hours=H[sl], load=m.load(y, sl))
        for t in m.TH + ["solar", "wind"]:
            d[t] = v(m.g[t, y, sl])
        d["hydro"] = sum(v(m.hg[c, y, sl]) for c in ["indus", "jhelum"])
        d["battery"] = v(m.dis[y, sl]) - v(m.ch[y, sl])
        d["unserved"] = v(m.uns[y, sl])
        out.append(d)
    return pd.DataFrame(out)
