#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# generate_did_mapping.py

import json
import pandas as pd
from pathlib import Path
from collections import defaultdict

print("="*70)
print("RWA Badge Registry - DID Mapping Generator")
print("="*70)

# Project paths
PROJECT_ROOT = Path(__file__).resolve().parents[1]
BATCH_DIR = PROJECT_ROOT / "data" / "onchain_input"
OUTPUT_DIR = PROJECT_ROOT / "data"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# Output files
DID_MAPPING_JSON = OUTPUT_DIR / "did_mapping.json"
DID_MAPPING_CSV = OUTPUT_DIR / "did_mapping.csv"
OWNER_STATS_CSV = OUTPUT_DIR / "owner_statistics.csv"

# Step 1: Collect all unique owners and their badges
print("\nStep 1: Collecting unique owners from all batches...")

owner_badges = defaultdict(list)  # owner -> list of badges
owner_types = defaultdict(list)   # owner -> list of badge types
all_owners = set()

batch_files = sorted(BATCH_DIR.glob("batch_*.json"))
total_badges = 0

for batch_file in batch_files:
    data = json.load(open(batch_file))
    
    for owner, badge_type, badge_hash in zip(data['owners'], data['types'], data['hashes']):
        owner_lower = owner.lower()
        all_owners.add(owner_lower)
        owner_badges[owner_lower].append(badge_hash)
        owner_types[owner_lower].append(badge_type)
        total_badges += 1

print(f"SUCCESS: Data collection complete")
print(f"   Total badges processed: {total_badges:,}")
print(f"   Unique addresses found: {len(all_owners):,}")

# Step 2: Generate DIDs
print("\nStep 2: Generating DIDs for each address...")

did_mapping = {}
owner_statistics = []

for i, owner_lower in enumerate(sorted(all_owners), 1):
    # Generate DID using format: did:rwa:sepolia:{address}
    did = f"did:rwa:sepolia:{owner_lower}"
    
    # Count badges by type
    badges = owner_badges[owner_lower]
    types = owner_types[owner_lower]
    
    type_counts = {}
    for t in set(types):
        type_counts[t] = types.count(t)
    
    # Store mapping
    did_mapping[owner_lower] = {
        "did": did,
        "address": owner_lower,
        "id": i,
        "total_badges": len(badges),
        "badge_types": type_counts,
        "badge_hashes": badges
    }
    
    # Prepare statistics
    owner_statistics.append({
        "rank": i,
        "address": owner_lower,
        "did": did,
        "total_badges": len(badges),
        "high_value_badges": type_counts.get("High-Value Badge", 0),
        "stable_holder_badges": type_counts.get("Stable Holder Badge", 0),
        "active_market_badges": type_counts.get("Active Market Badge", 0)
    })
    
    if i % 100 == 0:
        print(f"   Processed {i}/{len(all_owners)} addresses...")

print(f"SUCCESS: Generated {len(did_mapping)} DIDs")

# Step 3: Save JSON mapping
print("\nStep 3: Saving DID mapping (JSON)...")
with open(DID_MAPPING_JSON, "w") as f:
    json.dump(did_mapping, f, indent=2)

print(f"SUCCESS: Saved to {DID_MAPPING_JSON}")

# Step 4: Save CSV mapping (simplified)
print("\nStep 4: Saving DID mapping (CSV)...")

csv_data = []
for owner, info in did_mapping.items():
    csv_data.append({
        "id": info["id"],
        "address": info["address"],
        "did": info["did"],
        "total_badges": info["total_badges"]
    })

df_mapping = pd.DataFrame(csv_data)
df_mapping = df_mapping.sort_values("id")
df_mapping.to_csv(DID_MAPPING_CSV, index=False)

print(f"SUCCESS: Saved to {DID_MAPPING_CSV}")

# Step 5: Save owner statistics
print("\nStep 5: Saving owner statistics...")

df_stats = pd.DataFrame(owner_statistics)
df_stats = df_stats.sort_values("total_badges", ascending=False)
df_stats.to_csv(OWNER_STATS_CSV, index=False)

print(f"SUCCESS: Saved to {OWNER_STATS_CSV}")

# Step 6: Generate summary statistics
print("\n" + "="*70)
print("SUMMARY STATISTICS")
print("="*70)

total_holders = len(all_owners)
avg_badges_per_holder = total_badges / total_holders

print(f"\nHolder Statistics:")
print(f"   Total Unique Holders: {total_holders:,}")
print(f"   Total Badges: {total_badges:,}")
print(f"   Average Badges per Holder: {avg_badges_per_holder:.2f}")

# Top holders
print(f"\nTop 10 Badge Holders:")
top_10 = df_stats.head(10)
for idx, row in top_10.iterrows():
    print(f"   {row['rank']}. {row['address'][:10]}...{row['address'][-8:]}: {row['total_badges']} badges")

# Badge type distribution
print(f"\nBadge Type Distribution:")
total_high_value = df_stats['high_value_badges'].sum()
total_stable = df_stats['stable_holder_badges'].sum()
total_active = df_stats['active_market_badges'].sum()

print(f"   High-Value Badge: {total_high_value:,} ({total_high_value/total_badges*100:.1f}%)")
print(f"   Stable Holder Badge: {total_stable:,} ({total_stable/total_badges*100:.1f}%)")
print(f"   Active Market Badge: {total_active:,} ({total_active/total_badges*100:.1f}%)")

# Sample DIDs
print(f"\nSample DIDs (first 5):")
for i, (owner, info) in enumerate(list(did_mapping.items())[:5], 1):
    print(f"   {i}. {info['did']}")

# Files generated
print("\n" + "="*70)
print("FILES GENERATED")
print("="*70)
print(f"   1. {DID_MAPPING_JSON.name} - Full DID mapping with badge details")
print(f"   2. {DID_MAPPING_CSV.name} - Simplified CSV for quick reference")
print(f"   3. {OWNER_STATS_CSV.name} - Owner statistics sorted by badge count")

print("\n" + "="*70)
print("DID MAPPING GENERATION COMPLETE")
print("="*70)