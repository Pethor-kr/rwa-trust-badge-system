#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
assign_badge.py (English Version)
Issue badges from real RWA trading data and generate JSON + SHA256 hash (for on-chain registration)

⭐ Main changes: Fixed default parameter values

Input (default):
  data/real_rwa_trades_clean.csv
    Required columns: trade_id, asset_id, owner, valuation_usd, ts_iso

Optional input:
  data/kyc.csv            Columns: owner, kyc_passed [true/false/1/0/yes/no]
  data/compliance.csv     Columns: asset_id, compliance_flag ['ok'/'bad'/...]

Output:
  data/badges.csv
  data/badges/badge_000001.json, ...

Usage example:
  python scripts/assign_badge.py
  # Or with custom thresholds/files:
  python scripts/assign_badge.py --trades data/real_rwa_trades_clean.csv \
                                 --min_high_value 600000 \
                                 --stable_days 30 \
                                 --active_threshold 60 \
                                 --diversity_threshold 6
"""

import os
import json
import argparse
import hashlib
from collections import defaultdict
import pandas as pd


# ---------------------------
# Helper Functions
# ---------------------------

def _boolify(x):
    if pd.isna(x):
        return False
    s = str(x).strip().lower()
    return s in ("true", "1", "yes", "y", "t")

def sha256_hex(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()

def normalize_addr(x: str) -> str:
    if pd.isna(x):
        return ""
    s = str(x).strip()
    if s.startswith("0X"):
        s = "0x" + s[2:]
    if not s.startswith("0x"):
        s = "0x" + s
    s = s.lower()
    # Clean duplicate 0x
    while s.startswith("0x0x"):
        s = "0x" + s[4:]
    hexp = s[2:]
    if len(hexp) != 40 or any(c not in "0123456789abcdef" for c in hexp):
        return ""
    return s


# ---------------------------
# Main Process
# ---------------------------

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--trades", default="data/real_rwa_trades_clean.csv",
                    help="Trading data CSV (trade_id, asset_id, owner, valuation_usd, ts_iso)")
    ap.add_argument("--kyc", default=None, help="Optional KYC CSV (owner, kyc_passed)")
    ap.add_argument("--comp", default=None, help="Optional compliance CSV (asset_id, compliance_flag)")

    ap.add_argument("--min_high_value", type=float, default=600_000,  
                    help="High-Value badge valuation threshold (default 600,000 USD)")
    ap.add_argument("--stable_days", type=int, default=30, 
                    help="Stable Holder consecutive holding days threshold (default 30 days)")
    ap.add_argument("--active_threshold", type=int, default=60,  
                    help="Active Market trading count threshold (default 60 times, per asset)")
    ap.add_argument("--diversity_threshold", type=int, default=6, 
                    help="Diversity Explorer distinct assets threshold (default 6, per owner)")

    ap.add_argument("--out_dir", default="data", help="Output directory (default data/)")

    args = ap.parse_args()

    os.makedirs(args.out_dir, exist_ok=True)
    badge_json_dir = os.path.join(args.out_dir, "badges")
    os.makedirs(badge_json_dir, exist_ok=True)

    # 1) Read trading data
    if not os.path.exists(args.trades):
        raise FileNotFoundError(f"Trading data file not found: {args.trades}")

    trades = pd.read_csv(args.trades)
    need = ["trade_id", "asset_id", "owner", "valuation_usd", "ts_iso"]
    missing = [c for c in need if c not in trades.columns]
    if missing:
        raise ValueError(f"Trading data missing fields: {missing}")

    trades["ts_iso"] = pd.to_datetime(trades["ts_iso"], utc=True, errors="coerce")
    trades = trades.dropna(subset=["ts_iso"])
    trades["asset_id"] = trades["asset_id"].apply(normalize_addr)
    trades["owner"] = trades["owner"].apply(normalize_addr)
    trades = trades[(trades["asset_id"] != "") & (trades["owner"] != "")]
    trades = trades.sort_values("ts_iso").reset_index(drop=True)

    # 2) Optional: Read KYC & compliance
    kyc = None
    if args.kyc and os.path.exists(args.kyc):
        kyc = pd.read_csv(args.kyc)
        if "kyc_passed" not in kyc.columns or "owner" not in kyc.columns:
            raise ValueError("KYC file must contain columns: owner, kyc_passed")
        kyc["owner"] = kyc["owner"].apply(normalize_addr)
        kyc["kyc_passed"] = kyc["kyc_passed"].apply(_boolify)

    comp = None
    if args.comp and os.path.exists(args.comp):
        comp = pd.read_csv(args.comp)
        if "asset_id" not in comp.columns or "compliance_flag" not in comp.columns:
            raise ValueError("Compliance file must contain columns: asset_id, compliance_flag")
        comp["asset_id"] = comp["asset_id"].apply(normalize_addr)
        comp["compliance_flag"] = comp["compliance_flag"].astype(str).str.lower()

    # 3) Activity (trading count per asset)
    asset_counts = trades.groupby("asset_id")["trade_id"].nunique().rename("trade_count").reset_index()

    # 4) Stable holding ((asset, owner) observation period span >= stable_days)
    span = (trades.groupby(["asset_id", "owner"])["ts_iso"]
                  .agg(["min", "max"])
                  .reset_index())
    span["span_days"] = (span["max"] - span["min"]).dt.days + 1
    span["stable_days_ok"] = span["span_days"] >= args.stable_days
    stable_pairs = span.loc[span["stable_days_ok"], ["asset_id", "owner"]].copy()

    # 5) High value (single trade valuation reaches threshold)
    trades["high_value_ok"] = trades["valuation_usd"] >= args.min_high_value

    # 6) Aggregate features (merge activity & stable holding)
    feat = trades.merge(asset_counts, on="asset_id", how="left")
    feat = feat.merge(stable_pairs.assign(stable_days_ok=True),
                      on=["asset_id", "owner"], how="left")
    feat["stable_days_ok"] = feat["stable_days_ok"].fillna(False)
    feat["active_ok"] = feat["trade_count"].fillna(0).astype(int) >= args.active_threshold

    if kyc is not None:
        feat = feat.merge(kyc, on="owner", how="left")
    else:
        feat["kyc_passed"] = False  # Can be changed to True as needed

    if comp is not None:
        feat = feat.merge(comp, on="asset_id", how="left")
    else:
        feat["compliance_flag"] = "unknown"

    # For "diversity" badge: accumulate distinct assets per owner in chronological order
    feat = feat.sort_values("ts_iso").reset_index(drop=True)
    owner_assets_seen = defaultdict(set)
    diversity_awarded_owners = set()  # Ensure each owner gets Diversity badge only once

    # 7) Calculate badges hit by each transaction (iterate in chronological order)
    awarded_records = []
    seen = set()  # (asset_id, owner, badge_type) — for deduplication (except Diversity)

    for _, row in feat.iterrows():
        asset_id = row["asset_id"]
        owner = row["owner"]

        # Accumulate distinct assets seen by owner
        owner_assets_seen[owner].add(asset_id)
        diversity_ok_now = (len(owner_assets_seen[owner]) >= args.diversity_threshold) and (owner not in diversity_awarded_owners)

        # Check badges hit for each transaction
        cand = []

        # A. Compliance badge (if KYC/compliance is integrated)
        if bool(row.get("kyc_passed", False)) and str(row.get("compliance_flag", "")).lower() == "ok":
            cand.append(("Compliant Asset Badge", "kyc_passed & compliance_flag==ok"))

        # B. High value
        if bool(row.get("high_value_ok", False)):
            cand.append(("High-Value Badge", f"valuation_usd >= {args.min_high_value:,.0f}"))

        # C. Stable holding
        if bool(row.get("stable_days_ok", False)):
            cand.append(("Stable Holder Badge", f"same owner holds ≥ {args.stable_days} days"))

        # D. Active market (trading count by asset dimension)
        if bool(row.get("active_ok", False)):
            cand.append(("Active Market Badge", f"asset trade_count ≥ {args.active_threshold}"))

        # E. Diversity (distinct asset count by owner dimension)
        if diversity_ok_now:
            cand.append(("Diversity Explorer Badge", f"owner traded ≥ {args.diversity_threshold} distinct assets"))
            diversity_awarded_owners.add(owner)  # Issue only once

        # Write (avoid duplicate issuance)
        for btype, reason in cand:
            if btype == "Diversity Explorer Badge":
                # Diversity is unique by owner, not repeated per asset
                key = ("*", owner, btype)
            else:
                key = (asset_id, owner, btype)

            if key in seen:
                continue
            seen.add(key)

            awarded_records.append({
                "badge_type": btype,
                "reason": reason,
                "asset_id": asset_id,
                "owner": owner,
                "first_ts": pd.to_datetime(row["ts_iso"]).isoformat(),
                "sample_trade_id": row["trade_id"],
                "valuation_usd_at_award": float(row["valuation_usd"]),
            })

    badges = pd.DataFrame(awarded_records)
    out_csv = os.path.join(args.out_dir, "badges.csv")

    if badges.empty:
        badges.to_csv(out_csv, index=False)
        print("⚠️ No badges generated. Try lowering thresholds or adding more data.")
        print(f"Empty CSV output: {out_csv}")
        return

    # 9) Generate JSON + calculate SHA256
    badge_json_paths, badge_hashes, badge_ids = [], [], []
    for i, r in badges.iterrows():
        badge_id = f"{r['asset_id'][:10]}-{r['owner'][:10]}-{r['badge_type'].replace(' ','_')}"
        doc = {
            "badge_id": badge_id,
            "badge_type": r["badge_type"],
            "reason": r["reason"],
            "asset_id": r["asset_id"],
            "owner": r["owner"],
            "first_ts": r["first_ts"],
            "sample_trade_id": r["sample_trade_id"],
            "valuation_usd_at_award": r["valuation_usd_at_award"],
            "schema_version": "1.0.0",
            "issuer": "RWA-Onchain MVP"
        }
        p = os.path.join(badge_json_dir, f"badge_{i:06d}.json")
        with open(p, "w", encoding="utf-8") as f:
            json.dump(doc, f, ensure_ascii=False, indent=2)
        h = sha256_hex(json.dumps(doc, ensure_ascii=False, sort_keys=True))
        badge_ids.append(badge_id)
        badge_json_paths.append(p)
        badge_hashes.append(h)

    badges["badge_id"] = badge_ids
    badges["badge_json"] = badge_json_paths
    badges["badge_hash_sha256"] = badge_hashes

    badges = badges[
        ["badge_id","badge_type","reason","asset_id","owner",
         "first_ts","sample_trade_id","valuation_usd_at_award",
         "badge_json","badge_hash_sha256"]
    ]
    badges.to_csv(out_csv, index=False)

    print(f"✅ Badge issuance completed: {len(badges)} badges")
    print(f"📁 CSV: {out_csv}")
    print(f"📁 JSON directory: {badge_json_dir}")
    
    # ⭐ Additional statistics output
    print("\n📊 Badge type statistics:")
    for badge_type, count in badges["badge_type"].value_counts().items():
        pct = count / len(badges) * 100
        print(f"  - {badge_type}: {count} badges ({pct:.1f}%)")
    
    print(f"\n👥 Badge holders: {badges['owner'].nunique()} unique addresses")


if __name__ == "__main__":
    main()