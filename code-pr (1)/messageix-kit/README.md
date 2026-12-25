# MESSAGEix-Pakistan (NEST) cross-check

## Status (updated 25 December 2026)

This cross-check **was run on 7 December 2026** on a Windows PC, with some changes from the original plan below:

- **GAMS 54.7 under the free GAMS Personal Licence** (no model-size limit, open-source solvers only), not GAMS 40 with a commercial licence.
- **Solver: HiGHS** instead of CPLEX, which the published NEST study used.
- message_ix / ixmp 3.9.0 in a conda environment with OpenJDK 17.
- The scenarios were run from the NEST repository's own notebooks (current measures, NDC-U, NDC-C, Net Zero) with `jupyter nbconvert --execute`, plus Current Measures and NDC-C at a 12% interest rate instead of 5%.
- All runs solved to optimality (HiGHS, 3-8 seconds each).

Results and caveats: `../messageix-results/crosscheck_findings.md` and `nest_summary.csv`. In short, NEST agrees with our Tier 1 model in direction, but some of its scenario data lack build-rate and calibration limits (for example unconstrained hydro growth after 2030 and fuel-oil plants running at 85% capacity factor), so we compare directions only. The headline numbers in the term paper come from the Tier 1 model.

The original run plan below is kept for reference. Where it says the full GAMS licence or CPLEX is needed, the Personal Licence with HiGHS worked instead.

---

## Original run plan (Windows)

This runs the NEST MESSAGEix-Pakistan model in GAMS 40 for five scenarios and
writes one small CSV per scenario. Budget about 1 hour for setup and 1 to 2
hours of solving. Send the CSVs from `output\ccg\` back in the project chat.

## 1. Install (once)

1. **GAMS 40** with your licence. Install from https://www.gams.com/download/
   (choose version 40 under "older versions" if needed). During setup tick
   **"Add GAMS directory to PATH"**. Copy your licence text into the GAMS
   licence dialog (or `gamslice.txt` in the GAMS folder).
   The free demo licence is too small for this model; you need the full licence.
2. **Miniconda** (Python): https://docs.conda.io/en/latest/miniconda.html
3. Open **Anaconda Prompt** and run:

   ```
   conda create -n nest -c conda-forge python=3.12 message-ix=3.9 openpyxl pyyaml
   conda activate nest
   ```
   conda-forge brings Java (needed by ixmp) automatically.
4. Check it works:
   ```
   gams
   python -c "import message_ix; print(message_ix.__version__)"
   ```
   `gams` should print a version banner, the Python line should print 3.9.x.

## 2. Run

1. Unzip `NEST-Pakistan-main.zip` somewhere short, e.g. `C:\nest\`.
2. Copy `run_messageix.py` into `C:\nest\NEST-Pakistan-main\MESSAGEix-Pakistan\`.
3. In Anaconda Prompt:
   ```
   conda activate nest
   cd C:\nest\NEST-Pakistan-main\MESSAGEix-Pakistan
   python run_messageix.py cm
   ```
   If `cm` finishes and writes `output\ccg\messageix_cm.csv`, run the rest:
   ```
   python run_messageix.py ndc-u ndc-c cm-r12 ndc-c-r12
   ```
4. Send the five files in `output\ccg\` back in the project chat.

## If something fails

Copy the last 20 lines of the error into the chat. Common fixes:
- `GAMS not found`: reopen Anaconda Prompt after installing GAMS, or add
  `C:\GAMS\40` to PATH.
- `licence` errors: the model needs the full GAMS licence, not the demo.
- `JVM` or `Java` errors: run `conda install -c conda-forge openjdk=17` in the
  `nest` environment.

## What the runs mean

| Run | What it is | Why |
|---|---|---|
| cm | Current Measures, as published | baseline, cross-checks our Python model |
| ndc-u | NDC unconditional (-17% by 2035) | cross-check |
| ndc-c | NDC conditional (-50%) | cross-check |
| cm-r12 | Current Measures at a 12% interest rate | NEST assumes 5%; Pakistan's real cost of capital is far higher |
| ndc-c-r12 | NDC conditional at 12% | the "price of conditionality" in the whole-economy model |
