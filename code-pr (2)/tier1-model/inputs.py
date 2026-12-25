# All model assumptions; units: 2024 USD, GW, GWh unless stated
YEARS = list(range(2025, 2036))
BASE_YEAR = 2025

# technologies: fuel in $/MWh, ef in tCO2/MWh, fom in $/kW-yr, capex in $/kW, avail = share of capacity usable
TECH = {
 "coal_imp":  dict(kind="thermal", label="Imported coal", fuel=51.1, ef=0.897, fom=45, avail=0.85, fossil=True),
 "coal_thar": dict(kind="thermal", label="Thar lignite", fuel=35.0, ef=1.100, fom=50, avail=0.85, fossil=True),
 "rlng_ccgt": dict(kind="thermal", label="RLNG combined cycle", fuel=71.8, ef=0.354, fom=20, avail=0.88, fossil=True),
 "gas_dom":   dict(kind="thermal", label="Domestic gas (older units)", fuel=48.0, ef=0.561, fom=18, avail=0.80, fossil=True),
 "rfo":       dict(kind="thermal", label="Furnace oil", fuel=118.0, ef=0.734, fom=15, avail=0.80, fossil=True),
 "nuclear":   dict(kind="thermal", label="Nuclear", fuel=10.0, ef=0.0, fom=140, avail=0.90, fossil=False),
 "bio":       dict(kind="thermal", label="Bagasse", fuel=8.0, ef=0.0, fom=40, avail=0.40, fossil=False),
 "ccgt_new":  dict(kind="thermal", label="New gas CCGT", fuel=69.0, ef=0.348, fom=22, avail=0.90, fossil=True,
                   capex={2025: 950, 2035: 950}, life=30),
 "ocgt_new":  dict(kind="thermal", label="New gas peaker", fuel=114.0, ef=0.561, fom=15, avail=0.92, fossil=True,
                   capex={2025: 650, 2035: 650}, life=25),
 "nuclear_new": dict(kind="thermal", label="New nuclear", fuel=10.0, ef=0.0, fom=140, avail=0.90, fossil=False,
                   capex={2025: 6500, 2035: 6500}, life=60),
 "solar":     dict(kind="vre", label="Utility solar", fuel=0.0, ef=0.0, fom=9, fossil=False,
                   capex={2025: 600, 2035: 450}, life=25),
 "wind":      dict(kind="vre", label="Wind", fuel=0.0, ef=0.0, fom=32, fossil=False,
                   capex={2025: 1250, 2035: 1100}, life=25),
}
# battery: power cost ($/kW), energy cost ($/kWh), round-trip efficiency, max hours
BATTERY = dict(capex_p={2025: 120, 2035: 80}, capex_e={2025: 165, 2035: 100},
               fom_frac=0.015, life=15, rte=0.87, max_hours=6)
HYDRO_FOM = 15   # hydro fixed O&M, $/kW-yr
DB = dict(cap=4.5, capex=2800, life=50, cf=0.46, cluster="indus", storage_twh=1.0)   # Diamer-Bhasha dam

# straight line between a 2025 and a 2035 value
def lin(a, b, y, y0=2025, y1=2035):
    return a + (b - a) * (y - y0) / (y1 - y0)

# existing capacity in year y, GW
def existing(tech, y):
    return {
        "coal_imp": 4.9, "coal_thar": 3.3, "rlng_ccgt": 8.2,
        "gas_dom": lin(3.4, 1.43, y), "rfo": lin(4.0, 0.92, y),
        "nuclear": 3.26 + (1.1 if y >= 2030 else 0.0),   # C-5 unit added in 2030
        "bio": 0.40, "solar": 1.3, "wind": 1.85,
    }.get(tech, 0.0)

# hydro plants: (name, cluster, GW, online year, annual CF, committed?)
HYDRO = [
 ("Existing fleet, Indus-Kabul", "indus", 6.9, 2000, 0.43, True),
 ("Existing fleet, Jhelum", "jhelum", 3.7, 2000, 0.43, True),
 ("Tarbela 5th extension", "indus", 1.53, 2026, 0.10, True),
 ("Mohmand", "indus", 0.80, 2027, 0.41, True),
 ("Other committed small/medium hydro", "indus", 1.00, 2028, 0.45, True),
 ("Dasu stage I", "indus", 2.16, 2030, 0.55, True),
]
# usable reservoir storage between months, TWh
HYDRO_STORAGE_TWH = {"indus": 1.5, "jhelum": 0.9}

# demand and system settings
DEMAND_2025_TWH = 136.8      # grid demand in 2025
DEMAND_GROWTH = 0.044         # demand growth per year
ROOFTOP_ADD_2035_GW = 8.12    # rooftop solar added by 2035
ROOFTOP_PERF = 0.90           # rooftop yield relative to utility PV
DOM_GAS_2025_TWH = 17.0       # domestic gas available to power in 2025
DOM_GAS_DECLINE = 0.07        # yearly decline of domestic gas
RLNG_FLOOR_TWH = {y: (14.0 if y <= 2031 else 7.0) for y in YEARS}  # minimum RLNG burn (take-or-pay)
RESERVE_MARGIN = 0.10         # reserve above peak demand
VOLL = 2000.0                 # penalty cost of unserved energy, $/MWh
DISCOUNT = 0.10               # discount rate in the objective
WACC = 0.12                   # cost of capital for annualising investment

# observed 2025 generation by source, TWh
CALIB_2025 = {"hydro": 39.9, "nuclear": 23.2, "gas": 43.4, "coal": 20.5,
              "wind": 3.9, "rfo": 3.0, "bio": 0.7, "solar": 2.2}

# pathway settings
IGCEP_VRE_2035 = {"wind": 2.58, "solar": 3.11}   # IGCEP wind and solar additions by 2035, GW
CO2_CUT_2035 = {"NDC-U": 0.17, "NDC-C": 0.50}   # 2035 CO2 cut below Current Policy
RE_SHARE_2035 = 0.60                              # 2035 renewable share, High Renewables

# assumption table with sources, written to out/assumptions.csv: (category, item, value, unit, source)
ASSUMPTIONS = [
 ("Demand", "Grid demand 2025 (generation basis)", 136.8, "TWh", "NEST/MESSAGEix-Pakistan 2025 calibration from NEPRA State of Industry 2024"),
 ("Demand", "Demand growth 2025-35", 4.4, "%/yr", "NTDC IGCEP 2025-35 (medium case, as reported by Dawn and Business Recorder)"),
 ("Demand", "Additional net-metered rooftop solar by 2035", 8.12, "GW", "IGCEP 2025-35 (Nation, 18 Nov 2026)"),
 ("Demand", "Reserve margin over hourly peak", 10, "%", "Assumption; NEST reserve_margin.py uses 15% on annual basis"),
 ("Supply", "Imported coal capacity", 4.9, "GW", "NEPRA State of Industry 2024; IGCEP 2035 4.68 GW"),
 ("Supply", "Thar lignite capacity", 3.3, "GW", "IGCEP 2025-35 (3,300 MW local coal)"),
 ("Supply", "RLNG CCGT capacity", 8.2, "GW", "IGCEP 2025-35 (8,224 MW)"),
 ("Supply", "Domestic-gas plants 2025 -> 2035", "3.4 -> 1.43", "GW", "IGCEP 2035 gas 1,433 MW"),
 ("Supply", "Furnace oil plants 2025 -> 2035", "4.0 -> 0.92", "GW", "IGCEP 2035 RFO 918 MW"),
 ("Supply", "Nuclear 2025 / from 2030", "3.26 / 4.36", "GW", "NEST policy table; C-5 per IGCEP (4,730 MW gross 2035)"),
 ("Supply", "Hydro existing", 10.6, "GW", "NEST policy table (10.635 GW)"),
 ("Supply", "Committed hydro additions by 2030", 5.49, "GW", "Tarbela T5, Mohmand, Dasu I, small hydro; NEST policy table +5.96 GW by 2030"),
 ("Supply", "Diamer-Bhasha", "4.5 GW, 2034 (CP only)", "", "IGCEP 2034 scenario (12 x 375 MW); NEPRA flags delay"),
 ("Supply", "Wind / utility solar 2025", "1.85 / 1.3", "GW", "NEST policy table; NEPRA"),
 ("Supply", "IGCEP wind / solar additions by 2035", "2.58 / 3.11", "GW", "IGCEP 2025-35 (Nation; Business Recorder)"),
 ("Fuel", "RLNG delivered price", 11.5, "$/MMBtu", "Assumption based on Qatar/ENI contract slopes; sensitivity 8-15"),
 ("Fuel", "Imported coal delivered", 125, "$/t (6000 kcal)", "Assumption, API4/Richards Bay + freight"),
 ("Fuel", "Domestic gas price to power", 4.5, "$/MMBtu", "Assumption; OGRA regulated price to power"),
 ("Fuel", "Domestic gas to power 2025, decline", "17 TWh, -7%/yr", "", "Calibrated to 2025 gas generation split; depletion per Pakistan Economic Survey"),
 ("Fuel", "RLNG take-or-pay floor", "14 TWh to 2031, 7 after", "", "Assumption representing Qatar 2016/2021 contracts"),
 ("Cost", "Utility solar capex 2025 -> 2035", "600 -> 450", "$/kW", "IRENA Renewable Power Generation Costs 2023; Pakistan bids"),
 ("Cost", "Wind capex 2025 -> 2035", "1250 -> 1100", "$/kW", "IRENA 2023; NEPRA upfront tariffs"),
 ("Cost", "Battery power / energy 2025", "120 / 165", "$/kW, $/kWh", "BNEF 2024 turnkey prices; NREL ATB 2024"),
 ("Cost", "Battery power / energy 2035", "80 / 100", "$/kW, $/kWh", "NREL ATB 2024 moderate"),
 ("Cost", "New CCGT / peaker capex", "950 / 650", "$/kW", "NREL ATB 2024; IGCEP candidate data"),
 ("Cost", "Diamer-Bhasha power-attributable capex", 2800, "$/kW", "Assumption; WAPDA total project cost ~USD 14 bn"),
 ("Build limits", "Max additions per year: solar / wind / battery", "4 / 1.5 / 3", "GW", "Assumption: supply chain and grid connection limits"),
 ("Finance", "Cost of capital (base)", 12, "% real", "Assumption; IEA/IFC Cost of Capital Observatory for Pakistan"),
 ("Finance", "Concessional cost of capital", 6, "% real", "Assumption; blended finance case"),
 ("Finance", "Social discount rate for NPV", 10, "%", "Assumption"),
 ("Profiles", "Utility solar annual capacity factor", 19.5, "%", "pvlib clear-sky scaled to south Punjab GHI climatology"),
 ("Profiles", "Wind annual capacity factor", 29, "%", "Gharo-Jhimpir wind climatology; NEPRA fleet data"),
 ("Hydro", "Monthly hydro shape", "WAPDA/NEPRA observed", "", "perturbed by IRB runoff ratios (message-ix-models-IRB)"),
 ("Emissions", "CO2 factors", "0.35-1.10", "tCO2/MWh", "IPCC 2006 defaults / efficiencies above"),
]

COAL_GROWTH_MAX = 0.15   # max yearly growth of coal generation
BUILD_LIMIT = {"solar": 4.0, "wind": 1.5, "ccgt_new": 2.0, "ocgt_new": 2.0, "nuclear_new": 1.2, "battery": 3.0}  # max GW built per year
