#!/usr/bin/env python3
# scripts/hash_badges.py
import pandas as pd, json, hashlib, os

BADGES_CSV = "data/badges.csv"
OUT_PATH = "data/badge_hashes_for_chain.json"

df = pd.read_csv(BADGES_CSV)
records = []

for _, r in df.iterrows():
    rec = {
        "badge_id": r["badge_id"],
        "hash": r["badge_hash_sha256"],
        "owner": r["owner"],
        "asset_id": r["asset_id"],
        "badge_type": r["badge_type"],
    }
    records.append(rec)

json.dump(records, open(OUT_PATH, "w"), indent=2)
print(f"✅ 导出 {len(records)} 条徽章哈希 → {OUT_PATH}")
