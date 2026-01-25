# scripts/clean_data.py
import pandas as pd
import os

IN_PATH = "data/real_rwa_trades_standard.csv"
OUT_DIR = "data"

df = pd.read_csv(IN_PATH)
df = df[df["valuation_usd"].notna()]
df = df[df["valuation_usd"] != 0]
df = df.drop_duplicates(subset=["trade_id"])
df = df.sort_values("ts_iso")
os.makedirs(OUT_DIR, exist_ok=True)
out_path = os.path.join(OUT_DIR, "real_rwa_trades_clean.csv")
df.to_csv(out_path, index=False)

print(f"✅ clean finished：{len(df)} 行 → {out_path}")
