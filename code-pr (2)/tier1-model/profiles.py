# Solar, wind, demand and hydro profiles for 12 months x 3 daily slices (day, evening, night)
import numpy as np
import pandas as pd
from pathlib import Path

MONTHS = list(range(1, 13))
SLICES = ["day", "evening", "night"]
HOURS = {"day": list(range(7, 17)), "evening": list(range(17, 23)),
         "night": [23, 0, 1, 2, 3, 4, 5, 6]}
DAYS_IN_MONTH = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]


# hours in each (month, slice) of a 365-day year
def slice_hours():
    return {(m, s): DAYS_IN_MONTH[m - 1] * len(HOURS[s]) for m in MONTHS for s in SLICES}


# monthly mean solar radiation (GHI), kWh/m2/day, south Punjab
GHI_MONTHLY = [3.6, 4.5, 5.6, 6.5, 7.0, 7.0, 6.3, 6.0, 5.8, 5.0, 4.0, 3.4]
PV_ANNUAL_CF = 0.195   # annual capacity factor of utility solar

# monthly mean wind speed at hub height, m/s, Gharo-Jhimpir
WIND_MONTHLY = [5.0, 5.2, 5.8, 7.0, 8.8, 10.2, 10.4, 9.6, 8.0, 5.6, 4.6, 4.8]
WIND_ANNUAL_CF = 0.29  # annual capacity factor of wind
# wind speed multiplier by time of day
WIND_DIURNAL = {"day": 0.97, "evening": 1.08, "night": 0.98}

# share of yearly hydro energy produced in each month
HYDRO_SHAPE = np.array([3.6, 3.4, 4.6, 6.3, 9.4, 12.0, 13.6, 13.7, 11.6, 8.4, 7.4, 5.0])
HYDRO_SHAPE = HYDRO_SHAPE / HYDRO_SHAPE.sum()

# share of yearly demand in each month, and load multipliers by time of day
DEMAND_MONTH = np.array([6.0, 5.6, 6.9, 7.9, 9.5, 10.3, 10.6, 10.4, 9.5, 8.4, 7.4, 7.5])
DEMAND_MONTH = DEMAND_MONTH / DEMAND_MONTH.sum()
DEMAND_SLICE_SUMMER = {"day": 1.00, "evening": 1.12, "night": 0.98}   # Apr-Oct
DEMAND_SLICE_WINTER = {"day": 0.92, "evening": 1.25, "night": 0.80}   # Nov-Mar
PEAK_WITHIN_SLICE = 1.08   # hourly peak relative to the slice's average load


# solar capacity factor per slice: clear-sky output scaled to monthly radiation and the annual factor
def solar_cf():
    import pvlib
    loc = pvlib.location.Location(29.35, 71.68, tz="Asia/Karachi", altitude=120)
    times = pd.date_range("2023-01-01", "2023-12-31 23:00", freq="h", tz="Asia/Karachi")
    cs = loc.get_clearsky(times, model="ineichen")
    sp = loc.get_solarposition(times)
    poa = pvlib.irradiance.get_total_irradiance(25, 180, sp["apparent_zenith"], sp["azimuth"],
                                                cs["dni"], cs["ghi"], cs["dhi"])["poa_global"]
    df = pd.DataFrame({"ghi_cs": cs["ghi"], "poa": poa})
    # scale each month so daily radiation matches the monthly mean
    daily_cs = df["ghi_cs"].groupby(df.index.month).sum() / 1000 / np.array(DAYS_IN_MONTH)
    k = np.array(GHI_MONTHLY) / daily_cs.values
    df["poa_adj"] = df["poa"] * k[df.index.month - 1]
    df["p"] = (df["poa_adj"] / 1000).clip(upper=1.0)
    df["p"] = df["p"] * PV_ANNUAL_CF / df["p"].mean()
    df["p"] = df["p"].clip(upper=0.85)
    return _to_slices(df["p"])


# wind capacity factor per slice: power curve x wind-speed distribution, scaled to the annual factor
def wind_cf():
    v = np.linspace(0, 30, 301)
    pc = np.clip((v ** 3 - 3 ** 3) / (12 ** 3 - 3 ** 3), 0, 1)
    pc[v < 3] = 0
    pc[v > 25] = 0
    out = {}
    for m in MONTHS:
        for s in SLICES:
            vm = WIND_MONTHLY[m - 1] * WIND_DIURNAL[s]
            sigma = vm / np.sqrt(np.pi / 2)  # Rayleigh wind-speed distribution
            pdf = (v / sigma ** 2) * np.exp(-v ** 2 / (2 * sigma ** 2))
            out[(m, s)] = float(np.trapezoid(pc * pdf, v))
    h = slice_hours()
    mean = sum(out[k] * h[k] for k in out) / 8760
    return {k: min(0.85, out[k] * WIND_ANNUAL_CF / mean) for k in out}


# average an hourly series into the 36 slices
def _to_slices(series):
    out = {}
    for m in MONTHS:
        for s in SLICES:
            sel = series[(series.index.month == m) & (series.index.hour.isin(HOURS[s]))]
            out[(m, s)] = float(sel.mean())
    return out


# share of yearly demand in each (month, slice); sums to 1
def demand_shape():
    h = slice_hours()
    raw = {}
    for m in MONTHS:
        mult = DEMAND_SLICE_SUMMER if 4 <= m <= 10 else DEMAND_SLICE_WINTER
        tot = sum(mult[s] * h[(m, s)] for s in SLICES)
        for s in SLICES:
            raw[(m, s)] = DEMAND_MONTH[m - 1] * mult[s] * h[(m, s)] / tot
    return raw


# hydro: IRB basin units (row numbers in the IRB files) grouped by region
IRB_GROUPS = {"AFG": [1, 2], "IND": [3], "CHN": [4, 5, 6, 11, 12],
              "INDW": [7, 8, 9, 13, 14, 18, 19], "INDE": [10],
              "PAK": [15, 16, 17] + list(range(20, 31))}
# which regions' runoff feeds each hydro cluster, and with what weight
CLUSTER_SOURCES = {"indus": ["CHN", "AFG", "IND", "PAK"], "jhelum": ["INDW", "PAK"]}
CLUSTER_WEIGHTS = {"indus": {"CHN": 1, "AFG": 1, "IND": 1, "PAK": 0.5},
                   "jhelum": {"INDW": 1, "PAK": 0.5}}


# read an IRB runoff file and sum it by region
def _irb_monthly(irb_dir, fname):
    d = pd.read_csv(Path(irb_dir) / fname, index_col=0)
    m = {i - 1: g for g, l in IRB_GROUPS.items() for i in l}
    t = d.groupby(d.index.map(m)).sum().T
    t.index = pd.to_datetime(t.index)
    return t


# runoff feeding one cluster
def _cluster(t, c):
    return sum(t[g] * w for g, w in CLUSTER_WEIGHTS[c].items())


# monthly runoff ratio (climate scenario / no-climate reference) for each cluster and year
def climate_factors(irb_dir, rcp, years):
    ref = _irb_monthly(irb_dir, "qtot_5y_m_no_climate_low_IRB.csv")
    out = {}
    if rcp is None:
        return {(c, y, m): 1.0 for c in CLUSTER_SOURCES for y in years for m in MONTHS}
    sc = _irb_monthly(irb_dir, f"qtot_5y_m_{rcp}_low_IRB.csv")
    pts = {}
    for c in CLUSTER_SOURCES:
        r, s = _cluster(ref, c), _cluster(sc, c)
        for y5 in range(2020, 2045, 5):
            rr = r[r.index.year == y5].values
            ss = s[s.index.year == y5].values
            # 3-month smoothing, ratio limited to 0.5-1.5
            rr3 = (np.roll(rr, 1) + rr + np.roll(rr, -1))
            ss3 = (np.roll(ss, 1) + ss + np.roll(ss, -1))
            pts[(c, y5)] = np.clip(ss3 / rr3, 0.5, 1.5)
    for c in CLUSTER_SOURCES:
        for y in years:
            # interpolate between the 5-year points
            y0 = 2020 + 5 * ((y - 2020) // 5)
            y1 = y0 + 5
            w = (y - y0) / 5
            v = (1 - w) * pts[(c, y0)] + w * pts[(c, min(y1, 2040))]
            for m in MONTHS:
                out[(c, y, m)] = float(v[m - 1])
    return out


# monthly runoff ratio for a dry year: the 10th-percentile year of the RCP series vs the reference
def dry_year_factors(irb_dir, rcp="7p0", window=(2025, 2045), pct=10):
    ref = _irb_monthly(irb_dir, "qtot_5y_m_no_climate_low_IRB.csv")
    ser = _irb_monthly(irb_dir, f"qtot_monthly_{rcp}_IRB.csv")
    out, info = {}, {}
    for c in CLUSTER_SOURCES:
        r = _cluster(ref, c)
        r = r[r.index.year == 2025].values
        s = _cluster(ser, c)
        s = s[(s.index.year >= window[0]) & (s.index.year < window[1])]
        ann = s.groupby(s.index.year).sum()
        target = np.percentile(ann.values, pct)
        yr = int((ann - target).abs().idxmin())
        v = s[s.index.year == yr].values
        v3 = np.roll(v, 1) + v + np.roll(v, -1)
        r3 = np.roll(r, 1) + r + np.roll(r, -1)
        ratio = np.clip(v3 / r3, 0.35, 1.5)
        info[c] = {"year": yr, "annual_ratio": float(v.sum() / r.sum())}
        for m in MONTHS:
            out[(c, m)] = float(ratio[m - 1])
    return out, info


# print the profiles when run directly
if __name__ == "__main__":
    import sys
    sc = solar_cf(); wc = wind_cf(); d = demand_shape()
    print("solar", {k: round(v, 3) for k, v in sc.items() if k[0] in (1, 6)})
    print("wind", {k: round(v, 3) for k, v in wc.items() if k[0] in (1, 7)})
    h = slice_hours()
    print("solar annual", sum(sc[k] * h[k] for k in sc) / 8760, "wind annual", sum(wc[k] * h[k] for k in wc) / 8760)
    if len(sys.argv) > 1:
        cf = climate_factors(sys.argv[1], "7p0", range(2025, 2036))
        for c in ["indus", "jhelum"]:
            print(c, 2035, [round(cf[(c, 2035, m)], 2) for m in MONTHS])
        dy, info = dry_year_factors(sys.argv[1])
        print(info)
        for c in ["indus", "jhelum"]:
            print("dry", c, [round(dy[(c, m)], 2) for m in MONTHS])
