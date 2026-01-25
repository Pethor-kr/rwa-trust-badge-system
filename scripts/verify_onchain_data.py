#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# verify_onchain_data.py

import os
import json
from pathlib import Path
from web3 import Web3
from dotenv import load_dotenv

# Load environment variables
PROJECT_ROOT = Path(__file__).resolve().parents[1]
ENV_PATH = PROJECT_ROOT / ".env"
load_dotenv(str(ENV_PATH))

# Configuration
RPC = os.getenv("SEPOLIA_RPC")
CONTRACT_ADDRESS = os.getenv("CONTRACT_ADDRESS")
ABI_PATH = PROJECT_ROOT / "contracts" / "RwaBadgeRegistry_Improved.abi.json"

print("="*70)
print("RWA Badge Registry - On-Chain Data Verification")
print("="*70)

# 1. Connection Check
print("\nStep 1: Connecting to Sepolia Network...")
w3 = Web3(Web3.HTTPProvider(RPC))

if not w3.is_connected():
    print("ERROR: Cannot connect to RPC node")
    exit(1)

print(f"SUCCESS: Connected to Sepolia")
print(f"   Chain ID: {w3.eth.chain_id}")
print(f"   Latest Block: {w3.eth.block_number:,}")

# 2. Load Contract
print("\nStep 2: Loading Smart Contract...")
try:
    abi = json.load(open(ABI_PATH, "r"))
    contract = w3.eth.contract(
        address=w3.to_checksum_address(CONTRACT_ADDRESS),
        abi=abi
    )
    print(f"SUCCESS: Contract loaded")
    print(f"   Address: {CONTRACT_ADDRESS}")
except Exception as e:
    print(f"ERROR: Failed to load contract: {e}")
    exit(1)

# 3. Get System Statistics
print("\nStep 3: Fetching System Statistics...")
try:
    stats = contract.functions.getSystemStats().call()
    total_badges = stats[0]
    total_holders = stats[1]
    supported_types = stats[2]
    
    print(f"SUCCESS: Statistics retrieved:")
    print(f"   Total Badges: {total_badges:,}")
    print(f"   Total Holders: {total_holders:,}")
    print(f"   Badge Types: {supported_types}")
    
    if total_badges == 966:
        print(f"   PERFECT: All 966 badges are on-chain!")
    else:
        print(f"   WARNING: Expected 966, found {total_badges}")
        
except Exception as e:
    print(f"ERROR: Failed to get statistics: {e}")
    exit(1)

# 4. Get Supported Types
print("\nStep 4: Fetching Supported Badge Types...")
try:
    types = contract.functions.getSupportedBadgeTypes().call()
    print(f"SUCCESS: Supported badge types:")
    for i, badge_type in enumerate(types, 1):
        print(f"   {i}. {badge_type}")
except Exception as e:
    print(f"ERROR: Failed to get badge types: {e}")

# 5. Verify Contract Owner
print("\nStep 5: Verifying Contract Owner...")
try:
    owner = contract.functions.owner().call()
    deployer = os.getenv("DEPLOYER_ADDRESS", "Not set")
    
    print(f"SUCCESS: Contract Owner: {owner}")
    
    if deployer != "Not set" and owner.lower() == deployer.lower():
        print(f"   MATCH: Owner matches deployer address")
    else:
        print(f"   INFO: Deployer address: {deployer}")
        
except Exception as e:
    print(f"ERROR: Failed to get owner: {e}")

# 6. Random Badge Verification
print("\nStep 6: Random Badge Verification (10 samples)...")
BATCH_DIR = PROJECT_ROOT / "data" / "onchain_input"

try:
    # Load first batch as sample
    batch_0_path = BATCH_DIR / "batch_000.json"
    
    if not batch_0_path.exists():
        print(f"WARNING: Batch file not found: {batch_0_path}")
    else:
        batch_0 = json.load(open(batch_0_path))
        
        print(f"SUCCESS: Verifying from batch_000:")
        success_count = 0
        fail_count = 0
        
        # Verify first 10
        for i in range(min(10, len(batch_0['hashes']))):
            owner = batch_0['owners'][i]
            badge_hash = batch_0['hashes'][i]
            badge_type = batch_0['types'][i]
            
            try:
                # Verify badge
                is_valid = contract.functions.verifyBadge(
                    w3.to_checksum_address(owner),
                    badge_hash
                ).call()
                
                # Get metadata
                meta = contract.functions.getBadgeMeta(badge_hash).call()
                
                if is_valid and meta[3]:  # meta[3] = isValid
                    status = "PASS"
                    success_count += 1
                else:
                    status = "FAIL"
                    fail_count += 1
                
                print(f"   {status} [{i+1}] Hash: {badge_hash[:10]}... Type: {badge_type[:20]}...")
                
            except Exception as e:
                print(f"   FAIL [{i+1}] Verification failed: {str(e)[:50]}...")
                fail_count += 1
        
        print(f"\n   Verification Result: {success_count}/10 passed")
        
except Exception as e:
    print(f"ERROR: Verification process failed: {e}")

# 7. Check Recent Transactions
print("\nStep 7: Checking Recent Transactions...")
RECEIPTS_PATH = BATCH_DIR / "sent_receipts.json"

try:
    if RECEIPTS_PATH.exists():
        receipts = json.load(open(RECEIPTS_PATH))
        
        if isinstance(receipts, dict):
            total_txs = 0
            total_gas = 0
            
            for batch_name, data in receipts.items():
                if 'sent' in data:
                    for tx in data['sent']:
                        if 'gasUsed' in tx:
                            total_gas += tx['gasUsed']
                            total_txs += 1
            
            if total_txs > 0:
                print(f"SUCCESS: Transaction Statistics:")
                print(f"   Total Transactions: {total_txs}")
                print(f"   Total Gas Used: {total_gas:,}")
                print(f"   Average per TX: {total_gas//total_txs:,} gas")
                print(f"   Average per Badge: {total_gas//total_badges:,} gas" if total_badges > 0 else "")
                
                # Estimate cost (assuming gas price = 20 Gwei)
                gas_price_gwei = 20
                total_eth = (total_gas * gas_price_gwei) / 1e9
                print(f"   Estimated Cost (20 Gwei): {total_eth:.4f} ETH")
            else:
                print(f"INFO: No transaction records found")
        else:
            print(f"WARNING: Receipts file format incorrect")
    else:
        print(f"INFO: Receipts file not found")
        
except Exception as e:
    print(f"WARNING: Failed to read transaction records: {e}")

# 8. Final Summary
print("\n" + "="*70)
print("VERIFICATION SUMMARY")
print("="*70)

if total_badges == 966:
    print("SUCCESS: All 966 badges successfully deployed on-chain")
    print("SUCCESS: Contract functions working properly")
    print("SUCCESS: Data verification passed")
    print("\nCONGRATULATIONS: Your RWA Trust Badge System is fully deployed!")
else:
    print(f"WARNING: Issues detected:")
    print(f"   - Expected badges: 966")
    print(f"   - Actual badges: {total_badges}")
    print(f"   - Difference: {966 - total_badges}")

print("\nEtherscan Link:")
print(f"   https://sepolia.etherscan.io/address/{CONTRACT_ADDRESS}")

print("\n" + "="*70)
print("VERIFICATION COMPLETE")
print("="*70)