import pandas as pd
import json
import numpy as np
from scipy.stats import mannwhitneyu
from datetime import timedelta
import glob
import os

# ==========================================
# CONFIGURATION
# ==========================================

# 1. Path to your unified output (JSONL or CSV)
DATA_PATH = "./outputs/unified_output.jsonl"

# 2. Define the Events (Symbol, Timestamp)
# These will be loaded from config/pipeline_config.json
PUMP_EVENTS = []
CONTROL_EVENTS = []

# Load pump and control events from pipeline_config.json
try:
    with open("config/pipeline_config.json", 'r') as f:
        pipeline_config = json.load(f)
        PUMP_EVENTS = [(e["symbol"], e["timestamp"]) for e in pipeline_config.get("analysis", {}).get("pump_events", [])]
        CONTROL_EVENTS = [(e["symbol"], e["timestamp"]) for e in pipeline_config.get("analysis", {}).get("control_events", [])]
except FileNotFoundError:
    print("Error: config/pipeline_config.json not found. Make sure to define pump_events and control_events there.")
except json.JSONDecodeError:
    print("Error: Could not decode config/pipeline_config.json. Check for valid JSON format.")

# 3. Features to Analyze (The "Advanced Math" inputs)
FEATURE_COLS = [
    "features.cf_total_volume_1",
    "features.cf_bid_volume_1",
    "features.cf_ask_volume_1",
    "features.cf_bid_volume_5",
    "detectors.composite.weighted_score",
    "detectors.level_shift.score_raw"
]

# ==========================================
# PROCESSING LOGIC
# ==========================================

def load_data(path):
    print(f"Loading data from {path}...")
    data = []
    
    # Handle JSONL
    if path.endswith('.jsonl'):
        with open(path, 'r') as f:
            for line in f:
                try:
                    data.append(json.loads(line))
                except:
                    continue
        df = pd.json_normalize(data)
    # Handle CSV
    else:
        df = pd.read_csv(path)
        
    df['timestamp'] = pd.to_datetime(df['timestamp'])
    df['symbol'] = df['symbol'].str.lower()
    print(f"Loaded {len(df)} rows.")
    return df

def summarize_window(df, symbol, event_time, label, window_name, start_offset, end_offset):
    """
    Aggregates thousands of rows into a single statistical summary row.
    """
    start_time = event_time + start_offset
    end_time = event_time + end_offset
    
    # Filter specific symbol and specific time window
    mask = (df['symbol'] == symbol) & \
           (df['timestamp'] >= start_time) & \
           (df['timestamp'] < end_time)
    
    sub_df = df.loc[mask]
    
    if sub_df.empty:
        return None
    
    stats = {
        "symbol": symbol,
        "event_time": event_time,
        "label": label, # Pump or Control
        "window": window_name,
        "row_count": len(sub_df)
    }
    
    # Calculate stats for each feature
    for col in FEATURE_COLS:
        if col in sub_df.columns:
            stats[f"{col}_mean"] = sub_df[col].mean()
            stats[f"{col}_max"] = sub_df[col].max()
            stats[f"{col}_std"] = sub_df[col].std()
            
    # Calculate Anomaly Fraction (Special case)
    anomaly_col = "detectors.composite.is_anomaly"
    if anomaly_col in sub_df.columns:
        stats["anomaly_fraction"] = sub_df[anomaly_col].mean() # Mean of boolean is % True
        
    return stats

def main():
    # 1. Load Data
    if not os.path.exists(DATA_PATH):
        print(f"Error: File {DATA_PATH} not found.")
        return
    
    df = load_data(DATA_PATH)
    
    # 2. Build Event Timeline
    all_summaries = []
    
    # Define Windows
    windows = [
        ("PRE", timedelta(minutes=-30), timedelta(minutes=0)),
        ("PUMP", timedelta(minutes=0), timedelta(minutes=15)),
        ("POST", timedelta(minutes=15), timedelta(minutes=60))
    ]
    
    # Process Pumps
    for sym, time_str in PUMP_EVENTS:
        event_time = pd.to_datetime(time_str)
        for w_name, w_start, w_end in windows:
            summary = summarize_window(df, sym, event_time, "pump", w_name, w_start, w_end)
            if summary: all_summaries.append(summary)
            
    # Process Controls
    for sym, time_str in CONTROL_EVENTS:
        event_time = pd.to_datetime(time_str)
        for w_name, w_start, w_end in windows:
            summary = summarize_window(df, sym, event_time, "control", w_name, w_start, w_end)
            if summary: all_summaries.append(summary)

    # 3. Create Event-Level DataFrame
    events_df = pd.DataFrame(all_summaries)
    
    if events_df.empty:
        print("No events matched. Check timestamps in JSONL vs Script.")
        return

    # 4. Export for Mathematician
    output_file = "pump_control_event_stats.csv"
    events_df.to_csv(output_file, index=False)
    print(f"\nSaved Event-Level Statistics to {output_file}")
    
    # 5. Run "Mann-Whitney U" Sanity Check (The client's request)
    print("\n=== Statistical Sanity Check (PUMP Window) ===")
    
    pump_window = events_df[events_df['window'] == "PUMP"]
    
    # Check specific metric: Total Volume Max
    metric = "features.cf_total_volume_1_max"
    
    if metric in pump_window.columns:
        x = pump_window[pump_window['label'] == 'pump'][metric].dropna()
        y = pump_window[pump_window['label'] == 'control'][metric].dropna()
        
        print(f"\nMetric: {metric}")
        print(f"Pump Mean:    {x.mean():.4f}")
        print(f"Control Mean: {y.mean():.4f}")
        
        if len(x) > 1 and len(y) > 1:
            stat, p = mannwhitneyu(x, y, alternative='greater')
            print(f"P-Value:      {p:.5f}")
            if p < 0.05:
                print("RESULT: PASS (Statistically Significant Separation)")
            else:
                print("RESULT: FAIL (Indistinguishable)")
        else:
            print("Not enough data points for statistical test.")

if __name__ == "__main__":
    main()