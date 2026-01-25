#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
import json
import time
from pathlib import Path
from typing import Dict, Any, List, Tuple

from dotenv import load_dotenv
from web3 import Web3
from web3.exceptions import ContractLogicError


PROJECT_ROOT = Path(__file__).resolve().parents[1]
ENV_PATH = PROJECT_ROOT / ".env"

ABI_PATH = PROJECT_ROOT / "contracts" / "RwaBadgeRegistry_Improved.abi.json"
BATCH_DIR = PROJECT_ROOT / "data" / "onchain_input"

RECEIPTS_PATH = BATCH_DIR / "sent_receipts.json"
FAILED_PATH = BATCH_DIR / "failed_batches.json"


def load_json(p: Path, default):
    if p.exists():
        with open(p, "r", encoding="utf-8") as f:
            return json.load(f)
    return default


def save_json(p: Path, obj):
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)


def to_checksum_all(w3: Web3, owners: List[str]) -> List[str]:
    return [w3.to_checksum_address(a) for a in owners]


def chunked_indices(n: int, step: int) -> List[Tuple[int, int]]:
    out = []
    i = 0
    while i < n:
        j = min(i + step, n)
        out.append((i, j))
        i = j
    return out


def get_pending_nonce(w3: Web3, sender: str) -> int:
    return w3.eth.get_transaction_count(sender, "pending")


def wait_receipt(w3: Web3, tx_hash: bytes, timeout=600):
    return w3.eth.wait_for_transaction_receipt(tx_hash, timeout=timeout)


def precheck_already_registered(
    c, hashes: List[str]
) -> List[bool]:
    """
    returns registered_mask[i] = True if already registered (badgeOwner != 0)
    """
    mask = []
    zero = "0x0000000000000000000000000000000000000000"
    for h in hashes:
        meta = c.functions.badgeByHash(h).call()
        # meta = (badgeOwner, typeId, timestamp, isValid)
        owner = meta[0]
        mask.append(owner != zero)
    return mask


def send_eip1559_tx(w3: Web3, tx: Dict[str, Any], private_key: str) -> bytes:
    signed = w3.eth.account.sign_transaction(tx, private_key=private_key)
    # web3.py v6 uses raw_transaction (not rawTransaction)
    return w3.eth.send_raw_transaction(signed.raw_transaction)


def build_base_tx(w3: Web3, sender: str, nonce: int) -> Dict[str, Any]:
    latest = w3.eth.get_block("latest")
    base_fee = latest.get("baseFeePerGas", None)

    # Sepolia EIP-1559 generally works. Keep it conservative.
    max_priority = w3.to_wei(1.5, "gwei")
    if base_fee is None:
        # fallback legacy
        return {
            "from": sender,
            "nonce": nonce,
            "gasPrice": w3.eth.gas_price,
        }

    # maxFee = 2*base + priority
    max_fee = int(base_fee * 2 + max_priority)
    return {
        "from": sender,
        "nonce": nonce,
        "maxPriorityFeePerGas": max_priority,
        "maxFeePerGas": max_fee,
        "type": 2,
    }


def try_send_batch(
    w3: Web3,
    c,
    sender: str,
    private_key: str,
    owners: List[str],
    types: List[str],
    hashes: List[str],
    nonce: int,
) -> Tuple[int, Dict[str, Any]]:
    """
    Attempt to send registerBadgeBatch(). Return (next_nonce, receipt_record)
    """
    fn = c.functions.registerBadgeBatch(owners, types, hashes)

    tx_base = build_base_tx(w3, sender, nonce)
    # estimate gas
    gas_est = fn.estimate_gas({"from": sender})
    tx = fn.build_transaction({**tx_base, "gas": int(gas_est * 1.20)})

    tx_hash = send_eip1559_tx(w3, tx, private_key)
    receipt = wait_receipt(w3, tx_hash)
    rec = {
        "txHash": tx_hash.hex(),
        "status": int(receipt.status),
        "blockNumber": int(receipt.blockNumber),
        "gasUsed": int(receipt.gasUsed),
        "nonce": nonce,
        "count": len(hashes),
        "mode": "batch",
    }
    return nonce + 1, rec


def send_single(
    w3: Web3,
    c,
    sender: str,
    private_key: str,
    owner: str,
    badge_type: str,
    badge_hash: str,
    nonce: int,
) -> Tuple[int, Dict[str, Any]]:
    fn = c.functions.registerBadge(owner, badge_type, badge_hash)
    tx_base = build_base_tx(w3, sender, nonce)
    gas_est = fn.estimate_gas({"from": sender})
    tx = fn.build_transaction({**tx_base, "gas": int(gas_est * 1.20)})

    tx_hash = send_eip1559_tx(w3, tx, private_key)
    receipt = wait_receipt(w3, tx_hash)
    rec = {
        "txHash": tx_hash.hex(),
        "status": int(receipt.status),
        "blockNumber": int(receipt.blockNumber),
        "gasUsed": int(receipt.gasUsed),
        "nonce": nonce,
        "count": 1,
        "mode": "single",
        "hash": badge_hash,
    }
    return nonce + 1, rec


def main():
    load_dotenv(str(ENV_PATH))

    RPC = os.getenv("SEPOLIA_RPC")
    PRIVATE_KEY = os.getenv("PRIVATE_KEY")
    CONTRACT_ADDRESS = os.getenv("CONTRACT_ADDRESS")

    if not RPC or not PRIVATE_KEY or not CONTRACT_ADDRESS:
        raise SystemExit("Missing SEPOLIA_RPC / PRIVATE_KEY / CONTRACT_ADDRESS in .env")

    w3 = Web3(Web3.HTTPProvider(RPC))
    if not w3.is_connected():
        raise SystemExit(f"RPC not reachable: {RPC}")

    acct = w3.eth.account.from_key(PRIVATE_KEY)
    sender = w3.to_checksum_address(acct.address)
    contract_addr = w3.to_checksum_address(CONTRACT_ADDRESS)

    abi = load_json(ABI_PATH, None)
    if abi is None:
        raise SystemExit(f"ABI not found: {ABI_PATH}")

    c = w3.eth.contract(address=contract_addr, abi=abi)

    chain_id = w3.eth.chain_id
    owner_onchain = c.functions.owner().call()

    print(f"OK: {RPC}")
    print(f"ChainId: {chain_id}")
    print(f"Sender: {sender}")
    print(f"Contract: {contract_addr}")
    print(f"Contract owner: {owner_onchain}")

    if sender.lower() != owner_onchain.lower():
        raise SystemExit("Sender is not contract owner. onlyOwner will revert.")

    
    receipts_data = load_json(RECEIPTS_PATH, {})
    if isinstance(receipts_data, list):
        print(f"⚠️  WARNING: {RECEIPTS_PATH} contained a list, converting to dict")
        receipts_out: Dict[str, Any] = {}
    elif isinstance(receipts_data, dict):
        receipts_out: Dict[str, Any] = receipts_data
    else:
        receipts_out: Dict[str, Any] = {}
    
    failed_data = load_json(FAILED_PATH, {})
    if isinstance(failed_data, list):
        print(f"⚠️  WARNING: {FAILED_PATH} contained a list, converting to dict")
        failed_out: Dict[str, Any] = {}
    elif isinstance(failed_data, dict):
        failed_out: Dict[str, Any] = failed_data
    else:
        failed_out: Dict[str, Any] = {}
    

    batch_files = sorted(BATCH_DIR.glob("batch_*.json"))
    print(f"Batches: {len(batch_files)}")

    for bf in batch_files:
        batch_name = bf.name

        
        if batch_name in receipts_out and receipts_out[batch_name].get("finalStatus") == "success":
            print(f"SKIP {batch_name}: already success.")
            continue

        payload = load_json(bf, None)
        owners = payload["owners"]
        types = payload["types"]
        hashes = payload["hashes"]

        owners = to_checksum_all(w3, owners)

        print(f"\n==> Processing {batch_name} count={len(hashes)}")

        
        mask = precheck_already_registered(c, hashes)
        filtered = [(o, t, h) for (o, t, h, m) in zip(owners, types, hashes, mask) if not m]
        skipped = [(h) for (h, m) in zip(hashes, mask) if m]

        if len(filtered) == 0:
            print(f"SKIP {batch_name}: all {len(hashes)} items already registered.")
            receipts_out[batch_name] = {
                "finalStatus": "skipped_all_registered",
                "count": len(hashes),
                "skipped": len(skipped),
                "sent": [],
            }
            save_json(RECEIPTS_PATH, receipts_out)
            continue

        owners2 = [x[0] for x in filtered]
        types2 = [x[1] for x in filtered]
        hashes2 = [x[2] for x in filtered]

        
        try:
            nonce = get_pending_nonce(w3, sender)
            print(f"Using pending nonce: {nonce}")

            nonce, rec = try_send_batch(
                w3, c, sender, PRIVATE_KEY, owners2, types2, hashes2, nonce
            )

            if rec["status"] == 1:
                print(f"Sent batch tx: {rec['txHash']}  status=1 block={rec['blockNumber']}")
                receipts_out[batch_name] = {
                    "finalStatus": "success",
                    "count": len(hashes),
                    "skipped": len(skipped),
                    "sent": [rec],
                }
                save_json(RECEIPTS_PATH, receipts_out)
                
                if batch_name in failed_out:
                    failed_out.pop(batch_name, None)
                    save_json(FAILED_PATH, failed_out)
                continue
            else:
                
                print(f"Batch tx reverted (status=0): {rec['txHash']}. Will fallback to singles.")
                batch_sent_records = [rec]

        except (ContractLogicError, Exception) as e:
            print(f"Batch send failed: {repr(e)}. Will fallback to singles.")
            batch_sent_records = []

        
        sent_records = list(batch_sent_records)
        single_fail = []
        single_skip = []

        nonce = get_pending_nonce(w3, sender)
        print(f"Fallback pending nonce: {nonce}")

        for o, t, h in zip(owners2, types2, hashes2):
            
            meta = c.functions.badgeByHash(h).call()
            if meta[0] != "0x0000000000000000000000000000000000000000":
                single_skip.append(h)
                continue
            try:
                nonce, r = send_single(w3, c, sender, PRIVATE_KEY, o, t, h, nonce)
                if r["status"] == 1:
                    print(f"  OK single: {r['txHash']} hash={h}")
                    sent_records.append(r)
                else:
                    print(f"  REVERT single status=0 hash={h}")
                    single_fail.append({"hash": h, "reason": "status0"})
            except Exception as e:
                
                msg = repr(e)
                print(f"  SKIP single due to error: {msg} hash={h}")
                single_fail.append({"hash": h, "reason": msg})

            
            time.sleep(0.15)

        final_ok = (len(single_fail) == 0)
        receipts_out[batch_name] = {
            "finalStatus": "partial_success" if not final_ok else "success",
            "count": len(hashes),
            "skipped_precheck": len(skipped),
            "skipped_singles": len(single_skip),
            "failed_singles": len(single_fail),
            "sent": sent_records,
        }
        save_json(RECEIPTS_PATH, receipts_out)

        if not final_ok:
            failed_out[batch_name] = {
                "failed": single_fail,
                "note": "Fix data / add gas / rerun; script will skip already-registered items.",
            }
            save_json(FAILED_PATH, failed_out)

    print("\nDone.")
    print(f"Wrote receipts: {RECEIPTS_PATH}")
    print(f"Wrote failures: {FAILED_PATH}")


if __name__ == "__main__":
    main()