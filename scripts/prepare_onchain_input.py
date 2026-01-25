#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
prepare_onchain_input.py

Reads badges.csv and produces batch JSON + Remix-friendly text files for calling:
  registerBadgeBatch(address[] badgeOwners, string[] badgeTypes, bytes32[] badgeHashes)

Usage:
  python prepare_onchain_input.py --in data/badges.csv --out data/onchain_input --batch-size 50

Input CSV expected columns:
  - owner (0x + 40 hex)
  - badge_type (string; must match supported types in your contract)
  - badge_hash_sha256 (64 hex chars; sha256 digest hex)

Outputs:
  - index.json
  - batch_000.json, batch_001.json, ...
  - batch_000_remix.txt, ... (paste directly into Remix)
"""
import argparse, os, json, re, math
import pandas as pd

ADDR_RE = re.compile(r"^0x[a-fA-F0-9]{40}$")
HEX64_RE = re.compile(r"^[a-fA-F0-9]{64}$")

def norm_addr(a: str) -> str:
    s = str(a).strip()
    if not ADDR_RE.match(s):
        raise ValueError(f"owner must be 0x + 40 hex, got: {a}")
    return s

def to_bytes32_hex(hex64: str) -> str:
    s = str(hex64).strip()
    if s.startswith(("0x","0X")):
        s = s[2:]
    if not HEX64_RE.match(s):
        raise ValueError(f"badge_hash_sha256 must be 64 hex chars, got: {hex64}")
    return "0x" + s.lower()

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="inp", required=True, help="Path to badges.csv")
    ap.add_argument("--out", dest="out", required=True, help="Output directory")
    ap.add_argument("--batch-size", dest="batch_size", type=int, default=50)
    ap.add_argument("--dedup", action="store_true", help="Drop duplicate hashes (recommended)")
    args = ap.parse_args()

    os.makedirs(args.out, exist_ok=True)
    df = pd.read_csv(args.inp)

    required = ["owner", "badge_type", "badge_hash_sha256"]
    missing = [c for c in required if c not in df.columns]
    if missing:
        raise RuntimeError(f"Missing columns in CSV: {missing}")

    df["owner"] = df["owner"].map(norm_addr)
    df["badge_type"] = df["badge_type"].astype(str).str.strip()
    df["badge_hash_bytes32"] = df["badge_hash_sha256"].map(to_bytes32_hex)

    before = len(df)
    if args.dedup:
        df = df.drop_duplicates(subset=["badge_hash_bytes32"], keep="first").reset_index(drop=True)
    after = len(df)

    B = args.batch_size
    n_batches = math.ceil(len(df)/B)

    batches = []
    for b in range(n_batches):
        chunk = df.iloc[b*B:(b+1)*B]
        payload = {
            "batch": b,
            "count": int(len(chunk)),
            "owners": chunk["owner"].tolist(),
            "types": chunk["badge_type"].tolist(),
            "hashes": chunk["badge_hash_bytes32"].tolist(),
        }
        fn = f"batch_{b:03d}.json"
        with open(os.path.join(args.out, fn), "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)

        # Remix-friendly paste file
        owners = json.dumps(payload["owners"], ensure_ascii=False)
        types  = json.dumps(payload["types"], ensure_ascii=False)
        hashes = json.dumps(payload["hashes"], ensure_ascii=False)
        with open(os.path.join(args.out, f"batch_{b:03d}_remix.txt"), "w", encoding="utf-8") as f:
            f.write("// Paste into Remix registerBadgeBatch(badgeOwners, badgeTypes, badgeHashes)\n")
            f.write(owners + "\n\n" + types + "\n\n" + hashes + "\n")

        batches.append({"batch": b, "count": int(len(chunk)), "file": fn})

    with open(os.path.join(args.out, "index.json"), "w", encoding="utf-8") as f:
        json.dump({
            "source": os.path.basename(args.inp),
            "total_rows_in_source": before,
            "total_unique_badges": after,
            "batch_size": B,
            "num_batches": n_batches,
            "batches": batches,
            "function": "registerBadgeBatch(address[],string[],bytes32[])",
            "notes": [
                "hashes are bytes32 derived from sha256 hex in badge_hash_sha256",
                "types must exist in your contract (supported badge types)",
            ]
        }, f, ensure_ascii=False, indent=2)

    print(f"OK: wrote {n_batches} batches to {args.out}")
    print(f"Rows: {before} -> {after} (after dedup={args.dedup})")

if __name__ == "__main__":
    main()
