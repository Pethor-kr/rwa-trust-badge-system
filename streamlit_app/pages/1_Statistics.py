#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from pathlib import Path
import json

st.set_page_config(
    page_title="Statistics - RWA Badge System",
    page_icon="📊",
    layout="wide"
)

st.title("📊 Badge Statistics Dashboard")
st.markdown("### Comprehensive analytics of on-chain badge distribution")
st.markdown("---")

# Load data
PROJECT_ROOT = Path(__file__).parent.parent.parent
BATCH_DIR = PROJECT_ROOT / "data" / "onchain_input"

@st.cache_data
def load_all_batches():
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
    
    return pd.DataFrame(all_data)

df = load_all_batches()

# Convert addresses to lowercase for consistency
df['owners'] = df['owners'].str.lower()

# Summary metrics
col1, col2, col3, col4 = st.columns(4)

with col1:
    st.metric("Total Badges", f"{len(df):,}")

with col2:
    st.metric("Unique Holders", f"{df['owners'].nunique():,}")

with col3:
    st.metric("Badge Types", f"{df['types'].nunique()}")

with col4:
    avg = len(df) / df['owners'].nunique()
    st.metric("Avg per Holder", f"{avg:.2f}")

st.markdown("---")

# Badge Type Distribution
col1, col2 = st.columns(2)

with col1:
    st.subheader("🏷️ Badge Type Distribution")
    
    type_counts = df['types'].value_counts()
    
    fig = px.pie(
        values=type_counts.values,
        names=type_counts.index,
        title="Badge Types",
        hole=0.4,
        color_discrete_sequence=px.colors.qualitative.Set3
    )
    
    fig.update_traces(textposition='inside', textinfo='percent+label')
    fig.update_layout(height=400)
    st.plotly_chart(fig, use_container_width=True)

with col2:
    st.subheader("📊 Type Breakdown")
    
    type_df = pd.DataFrame({
        'Type': type_counts.index,
        'Count': type_counts.values,
        'Percentage': (type_counts.values / len(df) * 100).round(2)
    })
    
    st.dataframe(
        type_df,
        use_container_width=True,
        hide_index=True,
        column_config={
            "Type": st.column_config.TextColumn("Badge Type", width="large"),
            "Count": st.column_config.NumberColumn("Count", format="%d"),
            "Percentage": st.column_config.NumberColumn("Percentage", format="%.2f%%")
        }
    )
    
    st.metric("Most Common Type", type_counts.index[0])
    st.metric("Total Types", len(type_counts))

# Top Holders
st.markdown("---")
st.subheader("👑 Top Badge Holders")

holder_counts = df['owners'].value_counts().head(20)

fig = px.bar(
    x=[f"{addr[:6]}...{addr[-4:]}" for addr in holder_counts.index],
    y=holder_counts.values,
    labels={'x': 'Address', 'y': 'Badge Count'},
    title="Top 20 Badge Holders",
    color=holder_counts.values,
    color_continuous_scale='Viridis'
)

fig.update_layout(showlegend=False, xaxis_tickangle=-45, height=400)
st.plotly_chart(fig, use_container_width=True)

# Detailed Table
with st.expander("📋 View Top 50 Holders Details"):
    top_50 = df['owners'].value_counts().head(50)
    
    holder_df = pd.DataFrame({
        'Rank': range(1, len(top_50) + 1),
        'Address': top_50.index,
        'DID': [f"did:rwa:sepolia:{addr}" for addr in top_50.index],
        'Badge Count': top_50.values
    })
    
    st.dataframe(
        holder_df,
        use_container_width=True,
        hide_index=True,
        column_config={
            "Rank": st.column_config.NumberColumn("Rank", width="small"),
            "Address": st.column_config.TextColumn("Address", width="large"),
            "DID": st.column_config.TextColumn("DID", width="large"),
            "Badge Count": st.column_config.NumberColumn("Badges", format="%d")
        }
    )

# Badge distribution histogram
st.markdown("---")
st.subheader("📈 Badge Distribution Analysis")

col1, col2 = st.columns([2, 1])

with col1:
    holder_badge_counts = df['owners'].value_counts()
    
    fig = go.Figure()
    fig.add_trace(go.Histogram(
        x=holder_badge_counts.values,
        nbinsx=20,
        name='Holders',
        marker_color='rgb(55, 83, 109)'
    ))
    
    fig.update_layout(
        title="Distribution of Badges per Holder",
        xaxis_title="Number of Badges",
        yaxis_title="Number of Holders",
        showlegend=False,
        height=400
    )
    
    st.plotly_chart(fig, use_container_width=True)

with col2:
    st.markdown("#### 📉 Statistical Summary")
    
    st.metric("Min Badges", int(holder_badge_counts.min()))
    st.metric("Max Badges", int(holder_badge_counts.max()))
    st.metric("Mean", f"{holder_badge_counts.mean():.2f}")
    st.metric("Median", f"{holder_badge_counts.median():.0f}")
    st.metric("Std Dev", f"{holder_badge_counts.std():.2f}")
    
    single_badge = (holder_badge_counts == 1).sum()
    st.metric("Single Badge Holders", f"{single_badge:,}")

# DID Statistics
st.markdown("---")
st.subheader("🆔 DID System Overview")

col1, col2, col3 = st.columns(3)

with col1:
    st.metric(
        "Total DIDs Generated",
        f"{df['owners'].nunique():,}",
        help="Each unique address has a DID"
    )

with col2:
    st.metric(
        "DID Format",
        "did:rwa:sepolia:0x...",
        help="Standard format for Sepolia testnet"
    )

with col3:
    st.metric(
        "Badge-DID Ratio",
        f"{len(df) / df['owners'].nunique():.2f}:1",
        help="Average badges per DID"
    )

# Sample DIDs
with st.expander("🔍 Sample DID Mappings"):
    sample_addresses = df['owners'].unique()[:10]
    
    sample_df = pd.DataFrame({
        'Address': sample_addresses,
        'DID': [f"did:rwa:sepolia:{addr}" for addr in sample_addresses],
        'Badge Count': [len(df[df['owners'] == addr]) for addr in sample_addresses]
    })
    
    st.dataframe(sample_df, use_container_width=True, hide_index=True)

# Footer
st.markdown("---")
st.markdown("""
<div style='text-align: center; color: #666; padding: 20px;'>
    <p>📊 All data is loaded directly from blockchain records</p>
    <p>🔄 Statistics update in real-time</p>
</div>
""", unsafe_allow_html=True)