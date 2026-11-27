from pathlib import Path
import pandas as pd

RAW = Path("data/raw")

for csv in sorted(RAW.glob("*.csv")):
    df = pd.read_csv(csv)
    print(f"\n=== {csv.name} | {df.shape[0]:,} filas x {df.shape[1]} cols ===")
    print(df.dtypes.to_string())
    nulls = df.isna().sum()
    print("Nulos:\n", nulls[nulls > 0].to_string() or "ninguno")
    print("Duplicados exactos:", df.duplicated().sum())