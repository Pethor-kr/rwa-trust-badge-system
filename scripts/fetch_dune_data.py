# -*- coding: utf-8 -*-
"""
fetch Dune_data.py
"""

import os
import sys
import argparse
import pandas as pd
import requests 

try:
    from dune_client.client import DuneClient
    from dune_client.query import DuneQuery
except Exception as e:
    print("❌ 缺少依赖 dune-client，请先安装: pip install dune-client")
    raise

# ---------- 参数与环境 ----------
def parse_args():
    ap = argparse.ArgumentParser()
    ap.add_argument("--query", type=int, default=6135870, help="Dune Query ID")
    ap.add_argument("--out_dir", type=str, default="data", help="输出目录")
    ap.add_argument("--mode", choices=["latest", "execute"], default="latest",
                    help="latest=取最近一次执行结果；execute=重新执行SQL后取结果")
    return ap.parse_args()

def require_api_key():
    api_key = os.getenv("DUNE_API_KEY")
    if not api_key:
        print("⚠️ 未检测到环境变量 DUNE_API_KEY。请在终端执行（macOS zsh）：")
        print('   echo \'export DUNE_API_KEY="你的_API_Key"\' >> ~/.zshrc && source ~/.zshrc')
        sys.exit(1)
    return api_key

# ---------- fetch data----------
def fetch_dataframe(client: DuneClient, query_id: int, mode: str) -> pd.DataFrame:
    try:
        if mode == "latest":
            res = client.get_latest_result(query_id)
            rows = res.result.rows if res and res.result else []
            return pd.DataFrame(rows)  # 添加返回值
        else:
            dq = DuneQuery(query_id=query_id, params=[])
            exec_id = client.execute_query(dq)
            
            
    except requests.exceptions.HTTPError as e:
        if e.response.status_code == 402:
            print("API❌ ")
        return pd.DataFrame()  

def main():
    args = parse_args()
    api_key = require_api_key()
    dune = DuneClient(api_key)

    print(f"🔗 Fetching Dune Query ID: {args.query}  (mode={args.mode})")
    df = fetch_dataframe(dune, args.query, args.mode)
    
    if df is None or df.empty:  # 增加 None 检查
        print("⚠️ 查询结果为空。可能是：SQL 无输出 / 权限问题 / 参数不符。")
        sys.exit(0)
    
    

# ---------- 标准化输出 ----------
STANDARD_COLS = {
    "trade_id": "trade_id",          # 你 SQL 里应为 tx_hash AS trade_id
    "asset_id": "asset_id",          # 你 SQL 里 concat('0x', to_hex(contract_address)) AS asset_id
    "owner": "owner",                # 规则：burn->sender，否则->receiver（你在 SQL 里已实现）
    "valuation_usd": "valuation_usd",
    "ts_iso": "ts_iso",
}

def save_outputs(df: pd.DataFrame, out_dir: str):
    os.makedirs(out_dir, exist_ok=True)
    raw_path = os.path.join(out_dir, "real_rwa_trades_raw.csv")
    std_path = os.path.join(out_dir, "real_rwa_trades_standard.csv")

    # 1) 保存原始
    df.to_csv(raw_path, index=False)
    print(f"📁 已保存原始数据：{raw_path}  （{len(df)} rows）")

    # 2) 保存标准化（仅当列存在）
    missing = [c for c in STANDARD_COLS if c not in df.columns]
    if missing:
        print(f"⚠️ 标准字段缺失，未生成 standard.csv：缺 {missing}")
        print("   请检查你在 Dune 的最终 SELECT 是否输出了这些列。")
    else:
        std_df = df[list(STANDARD_COLS.keys())].rename(columns=STANDARD_COLS)
        std_df.to_csv(std_path, index=False)
        print(f"✅ 已保存标准输入数据：{std_path}  （{len(std_df)} rows）")

def main():
    args = parse_args()
    api_key = require_api_key()
    dune = DuneClient(api_key)

    print(f"🔗 Fetching Dune Query ID: {args.query}  (mode={args.mode})")
    df = fetch_dataframe(dune, args.query, args.mode)

    if df.empty:
        print("⚠️ 查询结果为空。可能是：SQL 无输出 / 权限问题 / 参数不符。")
        sys.exit(0)

    
    with pd.option_context("display.max_columns", None, "display.width", 120):
        print("=== 预览 ===")
        print(df.head())

    save_outputs(df, args.out_dir)

if __name__ == "__main__":
    main()
