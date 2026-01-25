#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import streamlit as st
import pandas as pd
from pathlib import Path
import json
import plotly.express as px

st.set_page_config(
    page_title="DID Lookup - RWA Badge System",
    page_icon="👤",
    layout="wide"
)

st.title("👤 DID Lookup System")
st.markdown("### Search badges by Decentralized Identifier (DID) or Address")
st.markdown("---")

# Load data
PROJECT_ROOT = Path(__file__).parent.parent.parent
BATCH_DIR = PROJECT_ROOT / "data" / "onchain_input"

@st.cache_data
def load_all_data():
    all_data = {
        'owners': [],
        'types': [],
        'hashes': []
    }
    
    for batch_file in sorted(BATCH_DIR.glob("batch_*.json")):
        data = json.load(open(batch_file))
        all_data['owners'].extend(data['owners'])
        all_data['types'].extend(data['types'])
        all_data['hashes'].extend(data['hashes'])
    
    df = pd.DataFrame(all_data)
    df['owners'] = df['owners'].str.lower()
    return df

df = load_all_data()

# Search options
st.markdown("### 🔍 Search Options")

search_type = st.radio(
    "Search by:",
    ["Address", "DID"],
    horizontal=True
)

if search_type == "Address":
    search_input = st.text_input(
        "Enter Ethereum Address",
        placeholder="0x1844A2C7d435371D6D5F86127FF46F32A353F65f"
    )
else:
    search_input = st.text_input(
        "Enter DID",
        placeholder="did:rwa:sepolia:0x1844a2c7d435371d6d5f86127ff46f32a353f65f"
    )

search_btn = st.button("🔍 Search", type="primary", use_container_width=True)

if search_btn and search_input:
    # Parse input
    if search_type == "DID":
        # Extract address from DID
        if search_input.startswith("did:rwa:sepolia:"):
            address = search_input.replace("did:rwa:sepolia:", "").lower()
        else:
            st.error("Invalid DID format. Should be: did:rwa:sepolia:0x...")
            st.stop()
    else:
        address = search_input.lower()
    
    # Search for badges
    user_badges = df[df['owners'] == address]
    
    if len(user_badges) == 0:
        st.warning(f"❌ No badges found for this {'DID' if search_type == 'DID' else 'address'}")
    else:
        st.success(f"✅ Found {len(user_badges)} badge(s)")
        
        # Display DID info
        st.markdown("---")
        st.markdown("### 🆔 Identity Information")
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.metric("Total Badges", len(user_badges))
        
        with col2:
            st.metric("Badge Types", user_badges['types'].nunique())
        
        with col3:
            st.metric("Address", f"{address[:10]}...{address[-8:]}")
        
        # DID display
        st.markdown("**Decentralized Identifier (DID):**")
        did = f"did:rwa:sepolia:{address}"
        st.code(did, language="text")
        
        # Badge type breakdown
        st.markdown("---")
        st.markdown("### 🏷️ Badge Type Breakdown")
        
        type_counts = user_badges['types'].value_counts()
        
        col1, col2 = st.columns([1, 2])
        
        with col1:
            for badge_type, count in type_counts.items():
                st.metric(badge_type, count)
        
        with col2:
            fig = px.pie(
                values=type_counts.values,
                names=type_counts.index,
                title="Badge Distribution",
                hole=0.4
            )
            fig.update_layout(height=300)
            st.plotly_chart(fig, use_container_width=True)
        
        # Badge list
        st.markdown("---")
        st.markdown("### 📋 Badge Details")
        
        badge_df = pd.DataFrame({
            'Badge Hash': user_badges['hashes'].values,
            'Type': user_badges['types'].values,
            'Short Hash': [f"{h[:10]}...{h[-8:]}" for h in user_badges['hashes'].values]
        })
        
        st.dataframe(
            badge_df[['Short Hash', 'Type']],
            use_container_width=True,
            hide_index=True,
            column_config={
                "Short Hash": st.column_config.TextColumn("Badge Hash", width="medium"),
                "Type": st.column_config.TextColumn("Badge Type", width="large")
            }
        )
        
        # Full hashes in expander
        with st.expander("🔍 View Full Badge Hashes"):
            for i, (idx, row) in enumerate(badge_df.iterrows(), 1):
                st.markdown(f"**Badge {i}:**")
                st.code(row['Badge Hash'], language="text")
        
        # Etherscan link
        st.markdown("---")
        etherscan_url = f"https://sepolia.etherscan.io/address/{address}"
        st.markdown(f"[🔗 View on Etherscan]({etherscan_url})")

elif search_btn:
    st.warning("⚠️ Please enter a search term")

# Statistics
st.markdown("---")
st.markdown("### 📊 DID System Statistics")

col1, col2, col3, col4 = st.columns(4)

with col1:
    st.metric("Total DIDs", f"{df['owners'].nunique():,}")

with col2:
    st.metric("Total Badges", f"{len(df):,}")

with col3:
    avg_badges = len(df) / df['owners'].nunique()
    st.metric("Avg Badges/DID", f"{avg_badges:.2f}")

with col4:
    max_badges = df['owners'].value_counts().max()
    st.metric("Max Badges", int(max_badges))

# Top DIDs
st.markdown("---")
st.markdown("### 🏆 Top 10 DIDs by Badge Count")

top_10 = df['owners'].value_counts().head(10)

top_df = pd.DataFrame({
    'Rank': range(1, 11),
    'DID': [f"did:rwa:sepolia:{addr}" for addr in top_10.index],
    'Address': [f"{addr[:10]}...{addr[-8:]}" for addr in top_10.index],
    'Badge Count': top_10.values
})

st.dataframe(
    top_df,
    use_container_width=True,
    hide_index=True,
    column_config={
        "Rank": st.column_config.NumberColumn("Rank", width="small"),
        "DID": st.column_config.TextColumn("DID", width="large"),
        "Address": st.column_config.TextColumn("Address", width="medium"),
        "Badge Count": st.column_config.NumberColumn("Badges", format="%d")
    }
)

# Information
st.markdown("---")
st.markdown("### ℹ️ About DIDs")

st.info("""
**What is a DID?**

A Decentralized Identifier (DID) is a new type of identifier that enables verifiable, 
decentralized digital identity. In this system:

- **Format**: `did:rwa:sepolia:0x{address}`
- **Purpose**: Uniquely identify badge holders
- **Decentralized**: No central authority required
- **Verifiable**: Can be cryptographically verified
- **Privacy-preserving**: Owners control their identity

Each Ethereum address in our system has a corresponding DID, enabling 
seamless integration with Web3 identity systems.
""")

# Footer
st.markdown("---")
st.markdown("""
<div style='text-align: center; color: #666; padding: 20px;'>
    <p>🆔 DID system follows W3C standards</p>
    <p>🔐 Privacy-preserving by design</p>
</div>
""", unsafe_allow_html=True)