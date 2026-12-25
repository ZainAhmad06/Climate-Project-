"""Key figure (term paper) and methods workflow figure.

Reads out/results_all.csv and out/abatement_cost.csv (made by run_all.py and figures.py)
and writes out/fig/f0_key_figure.png and out/fig/m1_workflow.png.
"""
import pandas as pd, numpy as np, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
from pathlib import Path

OUT = Path("out/fig"); OUT.mkdir(parents=True, exist_ok=True)
d = pd.read_csv("out/results_all.csv")
mac = pd.read_csv("out/abatement_cost.csv")
SURF, INK, INK2, GRID = "#fcfcfb", "#0b0b0b", "#52514e", "#e4e3df"
PW = ["CP", "LC", "NDC-U", "NDC-C", "HighRE"]
PW_COL = dict(zip(PW, ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4"]))
PW_SHORT = {"CP": "Current Policy\n(IGCEP-style)", "LC": "Least-cost", "NDC-U": "NDC-U (-17%)",
            "NDC-C": "NDC-C (-50%)", "HighRE": "High RE (60%)"}
plt.rcParams.update({"text.parse_math": False, "font.family": "DejaVu Sans", "font.size": 10,
                     "axes.edgecolor": GRID, "axes.labelcolor": INK2, "xtick.color": INK2,
                     "ytick.color": INK2, "axes.facecolor": SURF, "figure.facecolor": SURF,
                     "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6,
                     "axes.spines.top": False, "axes.spines.right": False,
                     "axes.titlelocation": "left", "axes.titlesize": 11, "axes.titleweight": "bold",
                     "axes.titlecolor": INK})


def sel(pw, lens="REF", mode="planned", sens="base"):
    return d[(d.pathway == pw) & (d.lens == lens) & (d["mode"] == mode) & (d.sens == sens)]


# ---------------- F0: key figure, three panels = three findings ----------------
fig, axs = plt.subplots(1, 3, figsize=(15, 4.6), gridspec_kw=dict(width_ratios=[1.15, 1, 1]))

# (a) cost vs cumulative emissions: the official plan is dearest and dirtiest
ax = axs[0]
for pw in PW:
    q = sel(pw)
    x = q[q.year > 2025].co2.sum(); y = q.npv_cost.iloc[0] / 1000
    ax.scatter(x, y, s=130, color=PW_COL[pw], zorder=3, edgecolor="white", lw=1.2)
    off = {"CP": (-10, -4), "LC": (14, 30), "NDC-U": (10, -30), "NDC-C": (10, 12), "HighRE": (-50, -32)}[pw]
    ax.annotate(PW_SHORT[pw].replace("\n", " ") if pw != "CP" else PW_SHORT[pw], (x, y), xytext=off,
                textcoords="offset points", fontsize=8.5, ha="right" if pw == "CP" else "left", va="center",
                color=INK, arrowprops=None if pw in ("CP", "NDC-C") else dict(arrowstyle="-", color=INK2, lw=0.7))
ax.set_xlim(340, 530); ax.set_ylim(37.4, 40.0)
ax.set_xlabel("Cumulative CO2, 2026-35 (Mt)"); ax.set_ylabel("System cost, NPV 2025-35 ($bn)")
ax.set_title("a. The official plan is the dearest and dirtiest")

# (b) price of conditionality vs cost of capital
ax = axs[1]
ax.bar(mac.rate, mac.dcost / 1000, width=1.4, color="#eda100")
for _, r in mac.iterrows():
    lab = f"${r.dcost/1000:.2f}bn" + (f"\n${r.mac:.0f}/t" if not np.isnan(r.mac) else "")
    ax.text(r.rate, r.dcost / 1000 + 0.03, lab, ha="center", va="bottom", fontsize=7.8, color=INK)
ax.set_xticks(mac.rate); ax.set_ylim(0, 1.45); ax.grid(axis="x", visible=False)
ax.set_xlabel("Real cost of capital (%)"); ax.set_ylabel("Extra NPV of -50% over -17% ($bn)")
ax.set_title("b. The conditional half is a finance problem")

# (c) dry year vs treaty stress, 2035 system cost
ax = axs[2]
lenses = [("CLIM", "RCP7.0 dry year"), ("TREATY", "Treaty stress test"), ("COMPOUND", "Both")]
pws = ["CP", "LC", "NDC-C"]; w = 0.26
for i, pw in enumerate(pws):
    ref = sel(pw).query("year == 2035").cost_total.iloc[0]
    vals = [sel(pw, l, "unprepared").query("year == 2035").cost_total.iloc[0] - ref for l, _ in lenses]
    xs = np.arange(len(lenses)) + (i - 1) * w
    ax.bar(xs, np.array(vals) / 1000, width=w, color=PW_COL[pw], label=PW_SHORT[pw].replace("\n", " "))
ax.set_xticks(range(len(lenses)), [l for _, l in lenses]); ax.grid(axis="x", visible=False)
ax.set_ylabel("Extra 2035 system cost ($bn)"); ax.set_ylim(0, 0.95)
ax.legend(frameon=False, fontsize=8, loc="upper left")
ax.set_title("c. In a dry 2035, climate costs 4.5-6x the treaty test")

fig.suptitle("Pakistan's power-sector NDC: the unconditional target is free, the conditional half is a "
             "cost-of-capital problem, and in a dry year climate-shifted Indus flows cost far more than the treaty test",
             x=0.01, ha="left", fontsize=12, fontweight="bold", color=INK)
fig.tight_layout()
fig.text(0.01, -0.03, "Tier 1 linear program (Pyomo + HiGHS), 2025-35, one national node. NPV at 10%; capital at 12% real "
         "except panel b. Panel c: capacity planned for normal water, then operated under stress (unprepared).",
         fontsize=8, color=INK2)
fig.savefig(OUT / "f0_key_figure.png", dpi=200, bbox_inches="tight"); plt.close(fig)

# ---------------- M1: methods workflow ----------------
fig, ax = plt.subplots(figsize=(14, 4.4)); ax.set_axis_off(); ax.set_xlim(0, 14); ax.set_ylim(0, 4.4)
fig.patch.set_facecolor(SURF)


def box(x, y, w, h, title, body, col):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.08",
                                fc="white", ec=col, lw=1.8))
    ax.add_patch(FancyBboxPatch((x, y + h - 0.12), w, 0.12, boxstyle="square,pad=0", fc=col, ec=col))
    ax.text(x + 0.12, y + h - 0.32, title, fontsize=10, fontweight="bold", color=INK, va="top")
    ax.text(x + 0.12, y + h - 0.72, body, fontsize=8.3, color=INK2, va="top", linespacing=1.35)


def arrow(x0, y0, x1, y1):
    ax.annotate("", (x1, y1), (x0, y0), arrowprops=dict(arrowstyle="-|>", color=INK2, lw=1.4))


box(0.1, 2.35, 2.9, 1.95, "Indus hydrology", "IRB runoff (message-ix-models-IRB)\n30 basin units -> Indus-Kabul\nand Jhelum clusters\nREF and RCP7.0 trajectories", "#2a78d6")
box(0.1, 0.1, 2.9, 1.95, "Power-sector data", "NEPRA 2025 generation (validation)\nIGCEP 2025-35 capacity and demand\nIRENA, NREL ATB, BNEF costs\nRLNG contracts, rooftop solar", "#52514e")
box(3.5, 2.35, 2.9, 1.95, "Water lenses", "Delta-change: scenario/reference\nrunoff x observed hydro shape\nREF, CLIM (dry 2035),\nTREATY (hypothetical), COMPOUND", "#2a78d6")
box(3.5, 0.1, 2.9, 1.95, "Five pathways", "CP (IGCEP build list), LC,\nNDC-U -17%, NDC-C -50% caps,\nHigh RE 60% share\n+17 one-at-a-time sensitivities", "#eda100")
box(6.9, 0.9, 3.0, 2.6, "Tier 1 LP (Pyomo + HiGHS)", "Min. discounted cost 2025-35\n12 months x 3 daily slices\nInvestment + dispatch, storage,\nreserve margin, gas supply,\ntake-or-pay floor, CO2 caps\n2025 fixed to observed output\n120 runs, ~2 min", "#1baf7a")
box(10.4, 2.35, 3.5, 1.95, "Results", "Mix, CO2, NPV, investment\nPrice of conditionality, $/t\nPlanned vs unprepared stress\nFigures 1-9, explorer", "#e87ba4")
box(10.4, 0.1, 3.5, 1.95, "Governance analysis", "Who holds each lever (Ostrom,\npolycentric governance)\nParis Art. 6 and 9, NDC\nconditionality, climate justice", "#6250d6")
arrow(3.0, 3.3, 3.5, 3.3); arrow(6.4, 3.3, 6.9, 2.9); arrow(6.4, 1.1, 6.9, 1.5)
arrow(3.0, 1.1, 3.5, 1.1); arrow(9.9, 2.6, 10.4, 3.1); arrow(12.15, 2.35, 12.15, 2.05)
fig.savefig(OUT / "m1_workflow.png", dpi=200, bbox_inches="tight"); plt.close(fig)
print("key figure and workflow done")
