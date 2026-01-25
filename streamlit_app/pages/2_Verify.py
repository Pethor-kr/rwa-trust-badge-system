#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import streamlit as st
from web3 import Web3
import json
import os
from pathlib import Path
from datetime import datetime

st.set_page_config(
    page_title="Verify Badge - RWA Badge System",
    page_icon="🔍",
    layout="wide"
)

st.title("🔍 Badge Verification")
st.markdown("### Verify badge authenticity on the Sepolia blockchain")
st.markdown("---")

# Configuration
PROJECT_ROOT = Path(__file__).parent.parent.parent
CONTRACT_ADDRESS = "0xF2c811b74DF60350812bb8e0Bc6E9531023D7afC"
RPC_URL = os.getenv("SEPOLIA_RPC", "https://ethereum-sepolia-rpc.publicnode.com")

# Load contract
@st.cache_resource
def get_contract():
    abi_path = PROJECT_ROOT / "contracts" / "RwaBadgeRegistry_Improved.abi.json"
    w3 = Web3(Web3.HTTPProvider(RPC_URL))
    
    if not w3.is_connected():
        st.error("Cannot connect to Sepolia network")
        return None, None
    
    abi = json.load(open(abi_path))
    return w3, w3.eth.contract(address=CONTRACT_ADDRESS, abi=abi)

w3, contract = get_contract()

if w3 is None:
    st.error("Failed to connect to blockchain")
    st.stop()

# Input section
st.markdown("### Enter Badge Information")

col1, col2 = st.columns([3, 1])

with col1:
    badge_hash = st.text_input(
        "Badge Hash",
        placeholder="0x1234567890abcdef1234567890abcdef1234567890abcdef1234567890abcdef",
        help="Enter the 66-character badge hash starting with 0x"
    )

with col2:
    owner_address = st.text_input(
        "Owner (optional)",
        placeholder="0x1234..."
    )

st.markdown("---")

verify_btn = st.button("🔍 Verify Badge", type="primary", use_container_width=True)

if verify_btn and badge_hash:
    with st.spinner("Verifying badge on blockchain..."):
        try:
            # Get badge metadata
            meta = contract.functions.getBadgeMeta(badge_hash).call()
            badge_owner = meta[0]
            
            if badge_owner == "0x0000000000000000000000000000000000000000":
                st.error("❌ Badge Not Found")
                st.info("This badge hash does not exist on the blockchain.")
            else:
                # Get detailed info
                badge_info = contract.functions.getBadgeInfo(badge_hash).call()
                
                # Verify owner if provided
                if owner_address:
                    try:
                        is_match = contract.functions.verifyBadge(
                            w3.to_checksum_address(owner_address),
                            badge_hash
                        ).call()
                        
                        if not is_match:
                            st.warning("⚠️ The provided owner address does not match the blockchain record")
                    except:
                        st.warning("⚠️ Invalid owner address format")
                
                # Display results
                if badge_info[3]:  # isValid
                    st.success("✅ Valid Badge - Verified on Blockchain")
                else:
                    st.warning("⚠️ This badge has been revoked")
                
                st.markdown("---")
                st.markdown("### 📋 Badge Details")
                
                # Details in columns
                col1, col2 = st.columns(2)
                
                with col1:
                    st.markdown("**Badge Hash:**")
                    st.code(badge_hash, language="text")
                    
                    st.markdown("**Owner Address:**")
                    st.code(badge_info[0], language="text")
                    
                    st.markdown("**Badge Type:**")
                    st.info(f"🏷️ {badge_info[1]}")
                
                with col2:
                    st.markdown("**Issue Timestamp:**")
                    dt = datetime.fromtimestamp(badge_info[2])
                    st.write(f"📅 {dt.strftime('%Y-%m-%d %H:%M:%S UTC')}")
                    
                    st.markdown("**Status:**")
                    status_text = "✅ Active" if badge_info[3] else "❌ Revoked"
                    st.write(status_text)
                    
                    st.markdown("**Blockchain:**")
                    st.write("🔗 Ethereum Sepolia Testnet")
                
                # DID Section
                st.markdown("---")
                st.markdown("### 🆔 Decentralized Identifier (DID)")
                
                did = f"did:rwa:sepolia:{badge_info[0].lower()}"
                
                col1, col2 = st.columns([2, 1])
                
                with col1:
                    st.code(did, language="text")
                
                with col2:
                    st.metric("DID Format", "Web3 Standard")
                
                st.info("💡 This DID uniquely identifies the badge holder on the Sepolia network")
                
                # Additional info
                st.markdown("---")
                st.markdown("### 🔗 Blockchain Explorer Links")
                
                col1, col2 = st.columns(2)
                
                with col1:
                    contract_url = f"https://sepolia.etherscan.io/address/{CONTRACT_ADDRESS}"
                    st.markdown(f"[📄 View Contract on Etherscan]({contract_url})")
                
                with col2:
                    owner_url = f"https://sepolia.etherscan.io/address/{badge_info[0]}"
                    st.markdown(f"[👤 View Owner on Etherscan]({owner_url})")
                
        except Exception as e:
            st.error(f"❌ Verification Error")
            st.exception(e)
            st.info("💡 Make sure the badge hash is in correct format (0x + 64 hex characters)")

elif verify_btn:
    st.warning("⚠️ Please enter a badge hash")

# Example section
with st.expander("💡 Need an example badge hash?"):
    st.markdown("""
    ### How to find a badge hash:
    
    1. Navigate to your project directory: `/data/onchain_input/batch_000.json`
    2. Open the file and find the `hashes` array
    3. Copy any badge hash from the array
    4. Paste it in the input field above
    
    **Example format:**
```
    0x1234567890abcdef1234567890abcdef1234567890abcdef1234567890abcdef
```
    
    The hash must be exactly 66 characters:
    - Starts with `0x`
    - Followed by 64 hexadecimal digits (0-9, a-f)
    
    ### Quick test:
    Open any batch file in `/data/onchain_input/` and copy a hash to verify it!
    """)

# Information panel
st.markdown("---")
st.markdown("### ℹ️ Verification Process")

col1, col2, col3 = st.columns(3)

with col1:
    st.markdown("""
    **Step 1: Query**
    - Badge hash sent to contract
    - Contract checks registry
    - Returns metadata
    """)

with col2:
    st.markdown("""
    **Step 2: Validate**
    - Owner address verified
    - Timestamp checked
    - Status confirmed
    """)

with col3:
    st.markdown("""
    **Step 3: Display**
    - All metadata shown
    - DID generated
    - Explorer links provided
    """)

# Footer
st.markdown("---")
st.markdown("""
<div style='text-align: center; color: #666; padding: 20px;'>
    <p>🔒 All verifications are performed directly on-chain</p>
    <p>📡 Connected to Sepolia Testnet</p>
</div>
""", unsafe_allow_html=True)