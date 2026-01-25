#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import streamlit as st
from web3 import Web3
import json
import os
from pathlib import Path
import sys
from datetime import datetime

# Add parent directory to path
sys.path.append(str(Path(__file__).parent.parent))

st.set_page_config(
    page_title="RWA Trust Badge System",
    page_icon="🏆",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Configuration
PROJECT_ROOT = Path(__file__).parent.parent
CONTRACT_ADDRESS = "0xF2c811b74DF60350812bb8e0Bc6E9531023D7afC"
RPC_URL = os.getenv("SEPOLIA_RPC", "https://ethereum-sepolia-rpc.publicnode.com")

# Load contract ABI
@st.cache_resource
def load_contract():
    abi_path = PROJECT_ROOT / "contracts" / "RwaBadgeRegistry_Improved.abi.json"
    
    if not abi_path.exists():
        st.error(f"ABI file not found: {abi_path}")
        return None, None
    
    w3 = Web3(Web3.HTTPProvider(RPC_URL))
    
    if not w3.is_connected():
        st.error("Cannot connect to Sepolia network")
        return None, None
    
    abi = json.load(open(abi_path))
    contract = w3.eth.contract(address=CONTRACT_ADDRESS, abi=abi)
    return w3, contract

# Sidebar
with st.sidebar:
    st.markdown("### 🏆 RWA Trust Badge System")
    st.markdown("---")
    st.markdown("**Network:** Sepolia Testnet")
    st.code(CONTRACT_ADDRESS[:10] + "..." + CONTRACT_ADDRESS[-8:])
    st.markdown("---")
    st.markdown("**Navigation**")
    st.page_link("dashboard.py", label="🏠 Home", icon="🏠")
    st.page_link("pages/1_Statistics.py", label="📊 Statistics", icon="📊")
    st.page_link("pages/2_Verify.py", label="🔍 Verify Badge", icon="🔍")
    st.page_link("pages/3_DID_Lookup.py", label="👤 DID Lookup", icon="👤")
    st.markdown("---")
    st.markdown("**Quick Links**")
    etherscan_url = f"https://sepolia.etherscan.io/address/{CONTRACT_ADDRESS}"
    st.markdown(f"[View on Etherscan]({etherscan_url})")

# Main content
st.title("🏆 RWA Trust Badge System")
st.markdown("### Blockchain-Based Trust Verification for Real World Assets")
st.markdown("---")

# Load contract
result = load_contract()

if result[0] is None:
    st.error("Failed to load smart contract. Please check your connection.")
    st.stop()

w3, contract = result

# Display statistics
col1, col2, col3, col4 = st.columns(4)

try:
    stats = contract.functions.getSystemStats().call()
    total_badges = stats[0]
    total_holders = stats[1]
    supported_types = stats[2]
    
    with col1:
        st.metric(
            label="📊 Total Badges",
            value=f"{total_badges:,}",
            delta="On-chain"
        )
    
    with col2:
        st.metric(
            label="👥 Badge Holders",
            value=f"{total_holders:,}",
            delta="Unique"
        )
    
    with col3:
        st.metric(
            label="🏷️ Badge Types",
            value=supported_types,
            delta="Supported"
        )
    
    with col4:
        avg = total_badges / total_holders if total_holders > 0 else 0
        st.metric(
            label="📈 Avg per Holder",
            value=f"{avg:.2f}",
            delta="badges"
        )

except Exception as e:
    st.error(f"Error loading statistics: {e}")

# Features section
st.markdown("---")
st.markdown("### ✨ Key Features")

col1, col2, col3 = st.columns(3)

with col1:
    st.markdown("#### 🔒 Blockchain Security")
    st.markdown("""
    - Immutable record storage
    - Transparent verification
    - Sepolia testnet deployment
    - Gas-optimized contracts
    """)

with col2:
    st.markdown("#### 🆔 DID Integration")
    st.markdown("""
    - Decentralized identifiers
    - Privacy-preserving design
    - Standard-compliant format
    - 829 unique identities
    """)

with col3:
    st.markdown("#### 📊 Real-time Analytics")
    st.markdown("""
    - Badge distribution stats
    - Holder activity tracking
    - Type-based analysis
    - Interactive dashboards
    """)

# Quick verification
st.markdown("---")
st.markdown("### 🔍 Quick Badge Verification")

col1, col2 = st.columns([3, 1])

with col1:
    badge_hash = st.text_input(
        "Enter Badge Hash",
        placeholder="0x1234567890abcdef...",
        help="Enter the 66-character badge hash (0x + 64 hex characters)"
    )

with col2:
    st.markdown("<br>", unsafe_allow_html=True)
    verify_btn = st.button("🔍 Verify", type="primary", use_container_width=True)

if verify_btn and badge_hash:
    try:
        # Get badge metadata
        meta = contract.functions.getBadgeMeta(badge_hash).call()
        
        if meta[0] == "0x0000000000000000000000000000000000000000":
            st.error("❌ Badge not found on blockchain")
        else:
            st.success("✅ Badge found and verified!")
            
            # Get badge info
            badge_info = contract.functions.getBadgeInfo(badge_hash).call()
            
            col1, col2 = st.columns(2)
            
            with col1:
                st.markdown("**Owner Address:**")
                st.code(badge_info[0])
                st.markdown("**Badge Type:**")
                st.info(f"🏷️ {badge_info[1]}")
            
            with col2:
                st.markdown("**Timestamp:**")
                dt = datetime.fromtimestamp(badge_info[2])
                st.write(f"📅 {dt.strftime('%Y-%m-%d %H:%M:%S UTC')}")
                st.markdown("**Status:**")
                status = "✅ Active" if badge_info[3] else "❌ Revoked"
                st.write(status)
            
            # DID
            st.markdown("**Decentralized Identifier (DID):**")
            did = f"did:rwa:sepolia:{badge_info[0].lower()}"
            st.code(did)
            
            # Etherscan link
            tx_url = f"https://sepolia.etherscan.io/address/{badge_info[0]}"
            st.markdown(f"[View owner on Etherscan]({tx_url})")
            
    except Exception as e:
        st.error(f"Error: {str(e)}")

elif verify_btn:
    st.warning("⚠️ Please enter a badge hash")

# Architecture diagram
st.markdown("---")
st.markdown("### 🏗️ System Architecture")

col1, col2, col3 = st.columns(3)

with col1:
    st.markdown("**Layer 1: Blockchain**")
    st.code("""
Smart Contract
├─ Badge Registry
├─ Verification Logic
└─ Access Control
    """, language="text")

with col2:
    st.markdown("**Layer 2: Identity**")
    st.code("""
DID System
├─ 829 Identities
├─ Address Mapping
└─ Privacy Layer
    """, language="text")

with col3:
    st.markdown("**Layer 3: Application**")
    st.code("""
Dashboard
├─ Real-time Stats
├─ Verification
└─ Analytics
    """, language="text")

# Footer
st.markdown("---")
st.markdown("""
<div style='text-align: center; color: #666;'>
    <p>🎓 Built by Korea University Blockchain Lab</p>
    <p>Final Presentation: December 26, 2025</p>
    <p>📧 Contact: Blockchain Research Team</p>
</div>
""", unsafe_allow_html=True)