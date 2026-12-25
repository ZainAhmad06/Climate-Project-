#!/usr/bin/env bash
# Reproduce every result and figure in the term paper and slides (about 3 minutes).
set -euo pipefail
cd "$(dirname "$0")/tier1-model"
python run_all.py          # 120 model runs -> out/results_all.csv, out/dispatch2035_*.csv, out/assumptions.csv
python figures.py          # Figures 2-8 -> out/fig/ ; also out/abatement_cost.csv
python key_figure.py       # Key figure (Figure 1) and workflow (Figure 9) -> out/fig/
python revised_igcep.py    # April 2026 IGCEP sensitivity -> out/cp_revised_igcep.csv
python validate.py         # 2025 free-dispatch check against NEPRA
python check_reproduction.py
