"""Compare freshly generated results in out/ with the reference results shipped in results_reference/.

Run after run_all.py, figures.py and revised_igcep.py. Prints the largest absolute
difference per file and exits with status 1 if any numeric value differs by more than 1e-6.
"""
import sys
from pathlib import Path
import pandas as pd

ref_dir, new_dir = Path("results_reference"), Path("out")
worst = 0.0
for ref in sorted(ref_dir.glob("*.csv")):
    new = new_dir / ref.name
    if not new.exists():
        print(f"MISSING  {ref.name}"); worst = float("inf"); continue
    a, b = pd.read_csv(ref), pd.read_csv(new)
    if a.shape != b.shape:
        print(f"SHAPE    {ref.name}: {a.shape} vs {b.shape}"); worst = float("inf"); continue
    num = a.select_dtypes("number").columns
    diff = (a[num] - b[num]).abs().max().max() if len(num) else 0.0
    worst = max(worst, diff)
    print(f"{'OK' if diff <= 1e-6 else 'DIFF':8} {ref.name}: max abs difference {diff:.2e}")
print("Reproduced exactly." if worst <= 1e-6 else "Differences found.")
sys.exit(0 if worst <= 1e-6 else 1)
