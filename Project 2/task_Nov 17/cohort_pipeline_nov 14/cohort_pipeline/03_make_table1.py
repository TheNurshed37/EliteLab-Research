#!/usr/bin/env python3
"""Step 3 of 3: merge the per-database Table 1 CSVs into one Markdown table.
Usage: python3 03_make_table1.py <out_dir>"""
import sys
from pathlib import Path
import pandas as pd

out = Path(sys.argv[1])
parts = [pd.read_csv(p, dtype=str) for p in sorted(out.glob("table1_*.csv"))]
if not parts:
    sys.exit("no table1_*.csv found")
t = pd.concat(parts).pivot_table(index="metric", columns="source", values="value", aggfunc="first", sort=False)
order = pd.concat(parts).metric.drop_duplicates().tolist()
t = t.reindex(order).fillna("-")
t.to_csv(out / "table1.csv")
lines = ["| Metric | " + " | ".join(t.columns) + " |", "|---|" + "---|" * len(t.columns)]
lines += [f"| {m} | " + " | ".join(str(v) for v in r) + " |" for m, r in t.iterrows()]
(out / "table1.md").write_text("\n".join(lines) + "\n")
print("\n".join(lines))
