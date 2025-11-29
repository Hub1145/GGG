import pandas as pd
import json
import numpy as np
from scipy.stats import mannwhitneyu
from datetime import timedelta
import glob
import os
import logging

# Configure logging
logging.basicConfig(level=logging.DEBUG, format='%(asctime)s - %(levelname)s - %(message)s')

# ==========================================
# CONFIGURATION
# ==========================================

# Features to Analyze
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
    """Loads and preprocesses data from a JSONL or CSV file."""
    logging.info(f"Loading data from {path}...")
    if not os.path.exists(path):
        logging.error(f"File not found: {path}")
        return pd.DataFrame()

    data = []
    try:
        if path.endswith('.jsonl'):
            with open(path, 'r') as f:
                for line in f:
                    try:
                        data.append(json.loads(line))
                    except json.JSONDecodeError:
                        logging.warning(f"Skipping invalid JSON line in {path}")
                        continue
            df = pd.json_normalize(data)
        else:
            df = pd.read_csv(path)

        if 'timestamp' not in df.columns or 'symbol' not in df.columns:
            logging.error("Data must contain 'timestamp' and 'symbol' columns.")
            return pd.DataFrame()

        df['timestamp'] = pd.to_datetime(df['timestamp'])
        df['symbol'] = df['symbol'].str.lower()
        logging.info(f"Loaded {len(df)} rows.")
        return df
    except Exception as e:
        logging.error(f"Error loading data from {path}: {e}")
        return pd.DataFrame()

def summarize_window(df, symbol, event_time, label, window_name, start_offset, end_offset):
    """Aggregates data within a specific time window into a single summary row."""
    start_time = event_time + start_offset
    end_time = event_time + end_offset

    mask = (df['symbol'] == symbol.lower()) & (df['timestamp'] >= start_time) & (df['timestamp'] < end_time)
    sub_df = df.loc[mask]

    if sub_df.empty:
        logging.debug(f"No data found for symbol '{symbol}' in window '{window_name}' ({start_time} to {end_time})")
        return None

    stats = {
        "symbol": symbol,
        "event_time": event_time,
        "label": label,
        "window": window_name,
        "row_count": len(sub_df)
    }

    for col in FEATURE_COLS:
        if col in sub_df.columns:
            stats[f"{col}_mean"] = sub_df[col].mean()
            stats[f"{col}_max"] = sub_df[col].max()
            stats[f"{col}_std"] = sub_df[col].std()

    anomaly_col = "detectors.composite.is_anomaly"
    if anomaly_col in sub_df.columns:
        stats["anomaly_fraction"] = sub_df[anomaly_col].mean()

    return stats

def generate_stats(pump_events, control_events, data_path):
    """
    Main function to generate pump and control event statistics.
    Accepts pump and control events as arguments.
    """
    logging.info("Starting statistics generation.")

    if not pump_events and not control_events:
        logging.error("No pump or control events provided. Aborting.")
        return

    df = load_data(data_path)
    if df.empty:
        return

    all_summaries = []
    windows = [
        ("PRE", timedelta(minutes=-30), timedelta(minutes=0)),
        ("PUMP", timedelta(minutes=0), timedelta(minutes=15)),
        ("POST", timedelta(minutes=15), timedelta(minutes=60))
    ]

    logging.info(f"Processing {len(pump_events)} pump events.")
    for sym, time_str in pump_events:
        event_time = pd.to_datetime(time_str)
        for w_name, w_start, w_end in windows:
            summary = summarize_window(df, sym, event_time, "pump", w_name, w_start, w_end)
            if summary:
                all_summaries.append(summary)

    logging.info(f"Processing {len(control_events)} control events.")
    for sym, time_str in control_events:
        event_time = pd.to_datetime(time_str)
        for w_name, w_start, w_end in windows:
            summary = summarize_window(df, sym, event_time, "control", w_name, w_start, w_end)
            if summary:
                all_summaries.append(summary)

    if not all_summaries:
        logging.warning("No event windows matched any data. Check timestamps and symbols.")
        return

    events_df = pd.DataFrame(all_summaries)
    output_file = "./outputs/pump_control_event_stats.csv"
    events_df.to_csv(output_file, index=False)
    logging.info(f"Saved Event-Level Statistics to {output_file}")

    # Statistical Sanity Check
    logging.info("=== Statistical Sanity Check (PUMP Window) ===")
    pump_window = events_df[events_df['window'] == "PUMP"]
    metric = "features.cf_total_volume_1_max"

    if metric in pump_window.columns:
        x = pump_window[pump_window['label'] == 'pump'][metric].dropna()
        y = pump_window[pump_window['label'] == 'control'][metric].dropna()

        if not x.empty and not y.empty:
            logging.info(f"Metric: {metric}")
            logging.info(f"Pump Mean:    {x.mean():.4f}")
            logging.info(f"Control Mean: {y.mean():.4f}")

            if len(x) > 1 and len(y) > 1:
                stat, p = mannwhitneyu(x, y, alternative='greater')
                logging.info(f"P-Value:      {p:.5f}")
                if p < 0.05:
                    logging.info("RESULT: PASS (Statistically Significant Separation)")
                else:
                    logging.warning("RESULT: FAIL (Indistinguishable)")
            else:
                logging.warning("Not enough data points for statistical test.")
        else:
            logging.warning(f"Not enough data for metric '{metric}' to perform sanity check.")
    else:
        logging.warning(f"Metric '{metric}' not found in the results.")

def main():
    """Standalone execution for testing."""
    logging.info("Running in standalone mode for testing.")

    # Dummy data for testing
    PUMP_EVENTS_TEST = [("BNSUSDT", "2025-11-29T01:34:02.329Z")]
    CONTROL_EVENTS_TEST = [("BNSUSDT", "2025-11-29T02:34:02.329Z")]

    # In standalone mode, we need a default data_path
    data_path_test = "./outputs/unified_output.jsonl"

    generate_stats(PUMP_EVENTS_TEST, CONTROL_EVENTS_TEST, data_path_test)

if __name__ == "__main__":
    main()
