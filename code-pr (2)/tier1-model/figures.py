# Draws the results figures (F1-F9) from out/results_all.csv and writes out/abatement_cost.csv
import pandas as pd, numpy as np, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from pathlib import Path
import scenarios as S, profiles as P

OUT = Path("out/fig"); OUT.mkdir(parents=True, exist_ok=True)
d = pd.read_csv("out/results_all.csv")
SURF, INK, INK2, GRID = "#fcfcfb", "#0b0b0b", "#52514e", "#e4e3df"
TECH_ORDER = ["Coal", "Oil", "Gas", "Nuclear", "Hydro", "Wind", "Solar", "Bagasse"]
TECH_COL = dict(zip(TECH_ORDER, ["#eb6834", "#6250d6", "#e34948", "#008300", "#2a78d6", "#1baf7a", "#eda100", "#e87ba4"]))
PW = S.PATHWAYS
PW_COL = dict(zip(PW, ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4"]))
PW_SHORT = {"CP": "Current Policy (IGCEP)", "LC": "Least-cost, no target", "NDC-U": "NDC-U (-17%)",
            "NDC-C": "NDC-C (-50%)", "HighRE": "High RE (60%)"}
plt.rcParams.update({"text.parse_math": False, "font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": GRID,
                     "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2,
                     "axes.facecolor": SURF, "figure.facecolor": SURF, "axes.grid": True,
                     "grid.color": GRID, "grid.linewidth": 0.6, "axes.spines.top": False,
                     "axes.spines.right": False, "axes.titlelocation": "left", "axes.titlesize": 12,
                     "axes.titleweight": "bold", "axes.titlecolor": INK})


# group generation into the technologies shown in the charts
def mix(row):
    return {"Coal": row.gen_coal_imp + row.gen_coal_thar, "Oil": row.gen_rfo,
            "Gas": row.gen_rlng_ccgt + row.gen_gas_dom + row.gen_ccgt_new + row.gen_ocgt_new,
            "Nuclear": row.gen_nuclear + row.gen_nuclear_new, "Hydro": row.gen_hydro,
            "Wind": row.gen_wind, "Solar": row.gen_solar, "Bagasse": row.gen_bio}


# select results by pathway, water future, mode, sensitivity and year
def sel(pw=None, lens="REF", mode="planned", sens="base", year=None):
    q = d[(d.lens == lens) & (d["mode"] == mode) & (d.sens == sens)]
    if pw: q = q[q.pathway == pw]
    if year: q = q[q.year == year]
    return q


# save a figure with an optional source note
def save(fig, name, note=None):
    if note:
        fig.text(0.01, -0.03, note, fontsize=7.5, color=INK2)
    fig.savefig(OUT / name, dpi=200, bbox_inches="tight")
    plt.close(fig)


# F1: 2035 generation mix by pathway ---------------------------------------
fig, ax = plt.subplots(figsize=(9, 4.2))
rows = [sel(pw, year=2035).iloc[0] for pw in PW]
base = sel("CP", year=2025).iloc[0]
labels = ["2025 (observed)"] + [PW_SHORT[p] for p in PW]
mixes = [mix(base)] + [mix(r) for r in rows]
co2 = [base.co2] + [r.co2 for r in rows]
y = np.arange(len(labels))[::-1]
left = np.zeros(len(labels))
for t in TECH_ORDER:
    vals = np.array([m[t] for m in mixes])
    ax.barh(y, vals, left=left, color=TECH_COL[t], height=0.62, edgecolor=SURF, linewidth=1.5, label=t)
    left += vals
for yi, l, c in zip(y, left, co2):
    ax.text(l + 2, yi, f"{c:.0f} MtCO2", va="center", fontsize=9, color=INK)
ax.set_yticks(y, labels); ax.set_xlabel("Grid generation, TWh (rooftop solar excluded)")
ax.set_xlim(0, max(left) * 1.17); ax.grid(axis="y", visible=False)
ax.set_title("Every target pathway cuts coal, not hydro: solar does the heavy lifting by 2035")
ax.legend(ncol=8, loc="upper center", bbox_to_anchor=(0.45, -0.16), frameon=False, fontsize=8.5,
          handlelength=1, columnspacing=1)
save(fig, "f1_mix_2035.png", "Tier 1 model, reference hydrology. Labels: power-sector CO2 in 2035.")

# F2: CO2 trajectories ------------------------------------------------------
fig, ax = plt.subplots(figsize=(8.4, 4.3))
ends = {}
for pw in ["HighRE", "LC", "NDC-U", "CP", "NDC-C"]:
    q = sel(pw)
    ax.plot(q.year, q.co2, color=PW_COL[pw], lw=2.4 if pw in ("CP", "NDC-C") else 1.8,
            marker="o", ms=3.2, zorder=3 if pw != "HighRE" else 2)
    ends[pw] = q.co2.iloc[-1]
lab_y = dict(ends); lab_y["LC"] = ends["LC"] + 1.6; lab_y["NDC-U"] = ends["NDC-U"] - 1.6
for pw, yv in lab_y.items():
    ax.text(2035.25, yv, f"{PW_SHORT[pw]}  {ends[pw]:.0f}", va="center", fontsize=8.5, color=PW_COL[pw], fontweight="bold")
ax.annotate("Committed hydro\n(Dasu, Mohmand) online", (2030, 43.3), xytext=(2027.6, 57), fontsize=7.8, color=INK2,
            arrowprops=dict(arrowstyle="-", color=INK2, lw=0.7))
ax.annotate("Diamer-Bhasha\n(CP only)", (2034, 51.2), xytext=(2032.2, 25), fontsize=7.8, color=INK2,
            arrowprops=dict(arrowstyle="-", color=INK2, lw=0.7))
ax.set_xlim(2025, 2038.3); ax.set_ylim(0, 68); ax.set_ylabel("Power-sector CO2, Mt per year")
ax.set_xticks(range(2025, 2036, 2))
ax.set_title("Least-cost planning alone beats the unconditional NDC; -50% needs a cap")
save(fig, "f2_co2_paths.png", "Tier 1 model, reference hydrology. NDC caps are set against the Current Policy trajectory, phased in linearly from 2025; 2035 values labelled.")

# F3: cost vs emissions ------------------------------------------------------
fig, ax = plt.subplots(figsize=(7.6, 4.4))
lc_npv = sel("LC").npv_cost.iloc[0] / 1000
pts = {}
for pw in PW:
    q = sel(pw)
    cum = q[q.year > 2025].co2.sum(); npv = q.npv_cost.iloc[0] / 1000 - lc_npv
    pts[pw] = (cum, npv)
    ax.scatter(cum, npv, s=110, color=PW_COL[pw], edgecolor=SURF, linewidth=2, zorder=3)
offs = {"CP": (-8, -14, "right"), "LC": (8, 8, "left"), "NDC-U": (-6, 10, "right"),
        "NDC-C": (8, 8, "left"), "HighRE": (-6, -16, "right")}
for pw, (cum, npv) in pts.items():
    dx, dy, ha = offs[pw]
    ax.annotate(f"{PW_SHORT[pw]}\n{npv:+.2f}bn, {cum:.0f} Mt", (cum, npv), xytext=(dx, dy), textcoords="offset points",
                fontsize=8, color=INK, ha=ha, va="center")
ax.annotate("", xy=pts["CP"], xytext=pts["LC"], arrowprops=dict(arrowstyle="->", color=INK2, lw=0.9, ls="--"))
ax.text((pts["CP"][0] + pts["LC"][0]) / 2 + 4, pts["CP"][1] / 2 - 0.05, "IGCEP premium:\n+$1.85bn, +87 Mt",
        fontsize=8, color=INK2)
ax.axhline(0, color=INK2, lw=0.8)
ax.set_xlim(340, 530); ax.set_ylim(-0.25, 2.15)
ax.set_xlabel("Cumulative CO2 2026-2035, Mt"); ax.set_ylabel("Extra system cost vs least-cost, NPV $bn")
ax.set_title("The official plan is the most expensive and the dirtiest option")
save(fig, "f3_cost_vs_emissions.png", "NPV 2025-35 at a 10% social discount rate; least-cost total = $37.8bn. Capital at 12% real; fixed O&M and fuel included.")

# F4: price of conditionality vs cost of capital ---------------------------
w = sorted([s for s in d.sens.unique() if s.startswith("wacc_")])
rates = [int(s[-2:]) for s in w]
pc, lc_co2 = [], []
for s in w:
    nc = sel("NDC-C", sens=s).npv_cost.iloc[0]; nu = sel("NDC-U", sens=s).npv_cost.iloc[0]
    pc.append((nc - nu) / 1000); lc_co2.append(sel("LC", sens=s, year=2035).co2.iloc[0])
cap35 = sel("NDC-C", year=2035).co2.iloc[0]
fig, axs = plt.subplots(1, 2, figsize=(10, 3.9))
axs[0].plot(rates, pc, color="#2a78d6", lw=2, marker="o", ms=4)
for r, v in zip(rates, pc):
    axs[0].annotate(f"${v:.2f}bn", (r, v), xytext=(0, 7), textcoords="offset points", ha="center", fontsize=8, color=INK)
axs[0].set_xlabel("Cost of capital, % real"); axs[0].set_ylabel("Extra NPV cost of NDC-C over NDC-U, $bn")
axs[0].set_title("Price of conditionality", fontsize=11)
axs[1].plot(rates, lc_co2, color="#eb6834", lw=2, marker="o", ms=4)
axs[1].axhline(cap35, color=INK2, lw=1, ls="--"); axs[1].text(4, cap35 + 1.2, "NDC-C 2035 level", fontsize=8, color=INK2)
axs[1].set_xlabel("Cost of capital, % real"); axs[1].set_ylabel("2035 CO2 with no target, Mt")
axs[1].set_title("Emissions when nobody imposes a target", fontsize=11)
fig.suptitle("Below ~6% cost of capital the 50% target is met for free: it is a finance problem",
             x=0.01, ha="left", fontsize=12, fontweight="bold", color=INK)
fig.tight_layout()
save(fig, "f4_price_of_conditionality.png", "NDC-C and NDC-U targets fixed in MtCO2 from the base case; only the cost of capital changes.")

# F5: monthly hydro under lenses --------------------------------------------
fig, ax = plt.subplots(figsize=(8, 4))
lens_col = {"REF": "#2a78d6", "CLIM": "#eb6834", "TREATY": "#1baf7a", "COMPOUND": "#eda100"}
lens_name = {"REF": "Reference hydrology", "CLIM": "RCP7.0, dry year", "TREATY": "Treaty stress test",
             "COMPOUND": "RCP7.0 dry year + treaty"}
mon = ["J", "F", "M", "A", "M", "J", "J", "A", "S", "O", "N", "D"]
import importlib, model as M
for lens in ["REF", "CLIM", "TREATY", "COMPOUND"]:
    f = S.lens_factors(lens) or {}
    vals = []
    for mo in P.MONTHS:
        tot = 0
        for c, gw, cf in [("indus", 6.9 + 1.53 * 0 + 0.8 * 0, 0), ]:
            pass
        e = 0
        for (_, cl, g, yr, cf, _) in __import__("inputs").HYDRO:
            if yr <= 2035:
                e += g * cf * 8760 * P.HYDRO_SHAPE[mo - 1] * f.get((cl, 2035, mo), 1.0)
        vals.append(e / 1000)
    ax.plot(range(12), vals, color=lens_col[lens], lw=2, marker="o", ms=3.5, label=f"{lens_name[lens]} ({sum(vals):.0f} TWh)")
ax.set_xticks(range(12), mon); ax.set_ylabel("Available hydro energy, TWh/month (2035 fleet)")
ax.legend(frameon=False, fontsize=8.2, loc="upper left", ncol=2); ax.set_ylim(0, 10.2)
ax.set_title("A dry RCP7.0 year removes far more hydro than the treaty stress test")
save(fig, "f5_hydro_lenses.png", "Monthly water-limited hydro energy for the 2035 fleet excluding Diamer-Bhasha. Source: IRB runoff (message-ix-models-IRB), delta-change on observed hydro shape.")

# F6: stress impacts 2035 -----------------------------------------------------
fig, axs = plt.subplots(1, 2, figsize=(10.5, 4))
lenses = ["CLIM", "TREATY", "COMPOUND"]
x = np.arange(len(PW)); wd = 0.26
for i, lens in enumerate(lenses):
    dc, dco = [], []
    for pw in PW:
        r0 = sel(pw, year=2035).iloc[0]; r1 = sel(pw, lens=lens, mode="unprepared", year=2035).iloc[0]
        dc.append((r1.cost_total - r0.cost_total) / 1000); dco.append(r1.co2 - r0.co2)
    axs[0].bar(x + (i - 1) * wd, dc, wd * 0.92, color=lens_col[lens], label=lens_name[lens])
    axs[1].bar(x + (i - 1) * wd, dco, wd * 0.92, color=lens_col[lens])
for ax, t, yl in [(axs[0], "Extra 2035 system cost", "$bn in 2035"), (axs[1], "Extra 2035 CO2 (0 = cap held)", "MtCO2")]:
    ax.set_xticks(x, ["Current\nPolicy", "Least-cost", "NDC-U", "NDC-C", "High RE"], fontsize=8.5); ax.set_title(t, fontsize=11)
    ax.set_ylabel(yl); ax.grid(axis="x", visible=False); ax.axhline(0, color=INK2, lw=0.8)
axs[0].legend(frameon=False, fontsize=8)
for xi in (2, 3):
    axs[1].text(xi, 0.25, "cap held,\npaid in fuel", ha="center", fontsize=7.8, color=INK2)
fig.suptitle("A dry RCP7.0 year costs $0.4-0.7bn in 2035, the treaty stress test about $0.1bn",
             x=0.01, ha="left", fontsize=12, fontweight="bold", color=INK)
fig.tight_layout()
save(fig, "f6_stress_impacts.png", "Capacity planned for reference hydrology, then operated under each stress lens (emergency peakers allowed).")

# F7: monthly dispatch 2035, NDC-C, REF vs COMPOUND --------------------------
fig, axs = plt.subplots(1, 2, figsize=(11, 4), sharey=True)
for ax, lens, title in [(axs[0], "REF", "Reference hydrology"), (axs[1], "COMPOUND", "RCP7.0 dry year + treaty stress")]:
    q = pd.read_csv(f"out/dispatch2035_NDC-C_{lens}.csv")
    q["Coal"] = q.coal_imp + q.coal_thar; q["Oil"] = q.rfo
    q["Gas"] = q.rlng_ccgt + q.gas_dom + q.ccgt_new + q.ocgt_new
    q["Nuclear"] = q.nuclear + q.nuclear_new; q["Hydro"] = q.hydro; q["Wind"] = q.wind
    q["Solar"] = q.solar; q["Bagasse"] = q.bio
    g = q.groupby("month")[TECH_ORDER].sum() / 1000
    ax.stackplot(range(12), *[g[t] for t in TECH_ORDER], colors=[TECH_COL[t] for t in TECH_ORDER],
                 labels=TECH_ORDER, edgecolor=SURF, linewidth=0.8)
    ax.set_xticks(range(12), mon); ax.set_title(title, fontsize=11); ax.set_ylabel("TWh per month")
h_, l_ = axs[1].get_legend_handles_labels()
axs[1].legend(h_[::-1], l_[::-1], loc="upper left", bbox_to_anchor=(1.0, 1.0), frameon=False, fontsize=8.5)
fig.suptitle("Under the 50% cap, a dry year is covered by gas, not coal", x=0.01, ha="left",
             fontsize=12, fontweight="bold", color=INK)
fig.tight_layout()
save(fig, "f7_dispatch_ndcc.png", "NDC-C pathway, 2035, capacity planned for reference hydrology.")

# F8: sensitivity tornado ------------------------------------------------------
sens_names = {"demand": ("Demand growth", "2.5%", "5.5%", "demand_low", "demand_high"),
              "rlng": ("RLNG price", "$8", "$15", "rlng_low", "rlng_high"),
              "wacc": ("Cost of capital", "8%", "15%", "wacc_08", "wacc_15"),
              "solar": ("Solar capex", "-20%", "+25%", "solar_low", "solar_high"),
              "battery": ("Battery capex", "-30%", "+40%", "battery_low", "battery_high"),
              "top": ("RLNG take-or-pay", "removed", "", "no_takeorpay", None)}
order = list(sens_names)[::-1]
fig, axs = plt.subplots(1, 2, figsize=(11, 3.9), sharey=True)
for ax, metric, ttl in [(axs[0], "co2", "2035 CO2 in the least-cost plan, Mt"),
                        (axs[1], "inv", "Investment needed for NDC-C, 2026-35, $bn")]:
    def val(s):
        if metric == "co2":
            return sel("LC", sens=s, year=2035).co2.iloc[0]
        return d[(d.pathway == "NDC-C") & (d.lens == "REF") & (d.sens == s)].invest_overnight.sum() / 1000
    b0 = val("base")
    for i, k in enumerate(order):
        lab, llo, lhi, lo, hi = sens_names[k]
        for s, l, col in [(lo, llo, "#2a78d6"), (hi, lhi, "#eb6834")]:
            if s is None:
                continue
            v = val(s)
            ax.barh(i, v - b0, left=b0, color=col, height=0.58)
            if abs(v - b0) > 0.3:
                ax.text(v + (0.4 if v > b0 else -0.4), i, f"{l}: {v:.0f}", va="center", fontsize=7.6,
                        ha="left" if v > b0 else "right", color=INK)
    ax.axvline(b0, color=INK2, lw=1)
    ax.text(b0, len(order) - 0.35, f"base {b0:.0f}", ha="center", fontsize=7.8, color=INK2)
    ax.set_title(ttl, fontsize=11); ax.grid(axis="y", visible=False)
    lo_x, hi_x = ax.get_xlim(); ax.set_xlim(lo_x - (hi_x - lo_x) * 0.12, hi_x + (hi_x - lo_x) * 0.12)
axs[0].set_yticks(range(len(order)), [sens_names[k][0] for k in order], fontsize=9)
axs[0].set_ylim(-0.6, len(order) - 0.1)
from matplotlib.patches import Patch
fig.legend([Patch(color="#2a78d6"), Patch(color="#eb6834")], ["Low case", "High case"],
           frameon=False, fontsize=8.5, loc="upper right", ncol=2, bbox_to_anchor=(0.995, 0.955))
fig.suptitle("Demand growth and solar costs swing emissions most; demand drives the investment bill",
             x=0.01, ha="left", fontsize=12, fontweight="bold", color=INK)
fig.tight_layout()
save(fig, "f8_sensitivity.png", "Each bar changes one input from the base case (planned, reference hydrology). NDC caps stay fixed in tonnes.")

# F9: abatement cost of the conditional target ----------------------------------
def disc_co2(q):
    q = q[q.year > 2025]
    return (q.co2 / (1 + 0.10) ** (q.year - 2025)).sum()
rows9 = []
for s in w:
    c, u = sel("NDC-C", sens=s), sel("NDC-U", sens=s)
    dc = c.npv_cost.iloc[0] - u.npv_cost.iloc[0]; de = disc_co2(u) - disc_co2(c)
    cum = u[u.year > 2025].co2.sum() - c[c.year > 2025].co2.sum()
    rows9.append((int(s[-2:]), dc, de, cum, dc / de if cum > 5 else float("nan")))
r9 = pd.DataFrame(rows9, columns=["rate", "dcost", "dco2_disc", "dco2_cum", "mac"])
r9.to_csv("out/abatement_cost.csv", index=False)
fig, axs = plt.subplots(1, 2, figsize=(10.5, 3.9), gridspec_kw=dict(width_ratios=[1.25, 1]))
ax = axs[0]
ax.axhspan(20, 25, color="#1baf7a", alpha=0.13, lw=0)
ax.text(3.7, 25.6, "First Article 6.2 transfers (Ghana, Senegal to\nSwitzerland, cookstove credits): $20-25/t", ha="left", va="bottom", fontsize=7.8, color="#0d7a52")
q9 = r9.dropna()
ax.plot(q9.rate, q9.mac, color="#eda100", lw=2.4, marker="o", ms=5)
for _, r in q9.iterrows():
    ax.annotate(f"${r.mac:.0f}/t", (r.rate, r.mac), xytext=(0, 8), textcoords="offset points", ha="center", fontsize=8.2, color=INK)
ax.text(3.7, 3.0, "At 4-6% the least-cost plan already\nmeets the cap: nothing extra to pay", fontsize=7.8, color=INK2)
ax.set_ylim(0, 32); ax.set_xlim(3.4, 18.6)
ax.set_xlabel("Cost of capital, % real"); ax.set_ylabel("$ per tonne CO2 avoided")
ax.set_title("Cost per tonne of NDC-C over NDC-U", fontsize=11)
ax = axs[1]
ax.bar(r9.rate, r9.dco2_cum, width=1.3, color="#2a78d6")
for _, r in r9.iterrows():
    ax.text(r.rate, r.dco2_cum + 1.5, f"{r.dco2_cum:.0f}", ha="center", fontsize=8.2, color=INK)
ax.set_xticks(r9.rate); ax.set_xlabel("Cost of capital, % real"); ax.grid(axis="x", visible=False)
ax.set_ylabel("Mt CO2, 2026-35"); ax.set_title("Extra tonnes the cap has to force out", fontsize=11)
fig.suptitle("The conditional half costs about $13 per tonne at a 12% cost of capital, below early Article 6 prices",
             x=0.01, ha="left", fontsize=12, fontweight="bold", color=INK)
fig.tight_layout()
save(fig, "f9_abatement_cost.png", "Levelised cost = extra NPV system cost / discounted extra CO2 avoided (both at 10%). Higher capital costs mean the cap must force out more tonnes, each dearer. ITMO prices: S&P Global, Sep 2023.")
print("figures done")
