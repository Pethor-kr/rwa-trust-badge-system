# RWA Trust Badge System

Issues trust badges to holders of a real-world-asset (RWA) token based on their on-chain trading behaviour, registers the badge hashes on Ethereum Sepolia, and lets anyone verify them through a Streamlit dashboard.

## Pipeline

```
Dune query ──> fetch_dune_data.py ──> clean_data.py ──> assign_badge.py ──> prepare_onchain_input.py ──> register_badges_onchain.py
 (trades)        raw / standard CSV     clean CSV        badges.csv          50-badge batches            RwaBadgeRegistry (Sepolia)
                                                         + SHA-256 hash                                        │
                                                                                     verify_onchain_data.py <──┘
                                                                                     streamlit_app/ (dashboard)
```

1. **Data**: 6,500 transfers of one RWA token (Jul–Nov 2025) pulled from a Dune query; 3,776 remain after cleaning.
2. **Badge rules** (`scripts/assign_badge.py`, thresholds are CLI flags):

   | Badge | Rule (default) |
   |---|---|
   | High-Value | trade valuation ≥ 600,000 USD |
   | Stable Holder | same owner holds the asset ≥ 30 days |
   | Active Market | asset trade count ≥ 60 |
   | Diversity Explorer | owner traded ≥ 6 distinct assets |
   | Compliant Asset | KYC passed and compliance flag ok (optional input files) |

   Each badge is serialized to JSON and hashed with SHA-256; only the hash goes on-chain.
3. **On-chain**: `RwaBadgeRegistry` stores `(owner, badgeType, hash, timestamp, valid)` and supports batch registration, verification and revocation (owner-only writes).
4. **DID mapping**: `generate_did_mapping.py` groups badges per address for the DID lookup page.

## Results

- 966 badges for 829 addresses: Active Market 829, Stable Holder 108, High-Value 29.
- Registered in 20 batches to the contract at [`0xF2c811b74DF60350812bb8e0Bc6E9531023D7afC`](https://sepolia.etherscan.io/address/0xF2c811b74DF60350812bb8e0Bc6E9531023D7afC) on Sepolia.

## Dashboard

| Page | Function |
|---|---|
| Home | contract status and system stats read from chain |
| Statistics | badge distribution charts |
| Verify | check an `(owner, hash)` pair against the contract |
| DID Lookup | all badges held by one address |

## Run

```bash
pip install -r requirements.txt
cp .env.example .env            # needed only for fetching data or writing to chain

streamlit run streamlit_app/dashboard.py

# rebuild the pipeline
python scripts/fetch_dune_data.py        # needs DUNE_API_KEY
python scripts/clean_data.py
python scripts/assign_badge.py
python scripts/prepare_onchain_input.py --in data/badges.csv --out data/onchain_input --batch-size 50
python scripts/register_badges_onchain.py   # needs PRIVATE_KEY, CONTRACT_ADDRESS
python scripts/verify_onchain_data.py
```

## Layout

```
contracts/       Solidity source and ABI
scripts/         data pipeline and chain scripts
streamlit_app/   dashboard
data/            trades, badges, on-chain batches, DID mapping
```

## Notes

- Sepolia testnet only.
- `contracts/RwaBadgeRegistry.sol` is the base contract; the deployed version adds type-ID functions (see the ABI).
- The dashboard uses a public Sepolia RPC by default; set `SEPOLIA_RPC` to use your own.
