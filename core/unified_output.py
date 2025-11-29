import os, json
from datetime import datetime, timedelta, timezone
import pandas as pd
from scipy.stats import skew, kurtosis
from typing import Dict, Any, List, Optional
from collections import defaultdict, deque
import logging

from core.config_types import BacktestConfig # Import BacktestConfig

logger = logging.getLogger(__name__)

# Global storage for unified records and event definitions
_unified_records_buffer = defaultdict(list) # Stores records per symbol
_pump_events: List[Dict[str, Any]] = []
_control_events: List[Dict[str, Any]] = []
_feature_cols_for_stats: List[str] = []

def initialize_stat_output(backtest_config: BacktestConfig):
    """Initializes the global storage for STAT.jsonl generation."""
    global _pump_events, _control_events, _feature_cols_for_stats
    logger.debug("Entering initialize_stat_output.")

    # Use the event configurations directly from the BacktestConfig object
    _pump_events = backtest_config.pump_events_config
    _control_events = backtest_config.control_events_config
    
    logger.debug(f"Initialized _pump_events with: {_pump_events}")
    logger.debug(f"Initialized _control_events with: {_control_events}")

    # Feature columns will now use a hardcoded default as the analysis section is removed from config.
    _feature_cols_for_stats = [
        "features.cf_total_volume_1",
        "features.cf_bid_volume_1",
        "features.cf_ask_volume_1",
        "features.cf_bid_volume_5",
        "detectors.composite.weighted_score",
        "detectors.level_shift.score_raw"
    ]
    
    logger.info("STAT.jsonl output initialized with pump/control events and feature columns.")

def write_unified_record(
    config: BacktestConfig,
    exchange: str,
    symbol: str,
    symbol_group: str,
    features: Dict[str, Any],
    feature_stats: Dict[str, Any],
    detectors: Dict[str, Any],
    meta_stats: Dict[str, Any],
    composite: Dict[str, Any]
) -> Dict[str, Any]:
    """Write one unified JSONL row combining features and anomalies and buffer for STAT.jsonl."""
    # Access output attribute directly from the config object
    output_dir = config.output.get("output_directory", "./outputs")
    os.makedirs(output_dir, exist_ok=True)
    filename = os.path.join(output_dir, f"unified_{datetime.utcnow().date().isoformat()}.jsonl")
    
    record = {
        "timestamp": datetime.utcnow().replace(tzinfo=timezone.utc).isoformat(), # Ensure UTC and ISO format
        "exchange": exchange,
        "symbol": symbol,
        "symbol_group": symbol_group,
        "features": features,
        "feature_statistics": feature_stats,
        "detectors": detectors,
        "meta_statistics": meta_stats,
        "composite": composite,
    }
    
    with open(filename, "a") as f:
        f.write(json.dumps(record, default=str) + "\n")
    
    # Store record in buffer for STAT.jsonl generation
    _unified_records_buffer[symbol].append(record)

    return record

def process_and_write_stat_records(config: BacktestConfig):
    """
    Processes buffered unified records to generate event-level statistics
    and writes them to STAT.jsonl.
    """
    if not _pump_events and not _control_events:
        logger.warning("No pump or control events defined for STAT.jsonl generation. Skipping.")
        return

    output_dir = config.output.get("output_directory", "./outputs")
    os.makedirs(output_dir, exist_ok=True)
    stat_filename = os.path.join(output_dir, f"STAT_{datetime.utcnow().date().isoformat()}.jsonl")

    all_stat_records = []

    # Combine all events for processing
    all_events_config = []
    for event_cfg in _pump_events:
        # Ensure event_time is a timezone-aware pandas Timestamp for consistent comparisons
        event_time_ts = pd.to_datetime(event_cfg["timestamp"]).tz_convert(timezone.utc) # Convert to UTC
        all_events_config.append((event_cfg["symbol"], event_time_ts, "pump"))
    for event_cfg in _control_events:
        # Ensure event_time is a timezone-aware pandas Timestamp for consistent comparisons
        event_time_ts = pd.to_datetime(event_cfg["timestamp"]).tz_convert(timezone.utc) # Convert to UTC
        all_events_config.append((event_cfg["symbol"], event_time_ts, "control"))

    for symbol, event_time, event_label in all_events_config:
        symbol_lower = symbol.lower()
        if symbol_lower not in _unified_records_buffer:
            logger.warning(f"No unified records found for symbol {symbol_lower}. Skipping STAT generation for this event.")
            continue
        
        # Convert buffered records for this symbol to a DataFrame
        symbol_records = _unified_records_buffer[symbol_lower]
        if not symbol_records:
            continue
        
        df = pd.json_normalize(symbol_records)
        # Ensure 'timestamp' column is timezone-aware UTC for consistent comparison
        df['timestamp'] = pd.to_datetime(df['timestamp']).dt.tz_convert(timezone.utc) # Convert to UTC
        
        windows = [
            ("PRE", timedelta(minutes=-30), timedelta(minutes=0)),
            ("PUMP", timedelta(minutes=0), timedelta(minutes=15)),
            ("POST", timedelta(minutes=15), timedelta(minutes=60))
        ]

        for w_name, w_start_offset, w_end_offset in windows:
            # Ensure start_time and end_time are also timezone-aware pandas Timestamps
            start_time = event_time + w_start_offset
            end_time = event_time + w_end_offset
            
            sub_df = df[(df['symbol'].str.lower() == symbol_lower) &
                        (df['timestamp'] >= start_time) &
                        (df['timestamp'] < end_time)]
            
            if sub_df.empty:
                continue
            
            stat_record = {
                "symbol": symbol,
                "event_time": event_time.isoformat(),
                "event_label": event_label,
                "window": w_name,
                "window_start": start_time.isoformat(),
                "window_end": end_time.isoformat(),
                "row_count": len(sub_df)
            }
            
            for col in _feature_cols_for_stats:
                if col in sub_df.columns:
                    # Ensure numeric conversion for statistics
                    numeric_series = pd.to_numeric(sub_df[col], errors='coerce').dropna()
                    if not numeric_series.empty:
                        stat_record[f"{col}_mean"] = numeric_series.mean()
                        stat_record[f"{col}_max"] = numeric_series.max()
                        stat_record[f"{col}_std"] = numeric_series.std()
                        # Add skewness and kurtosis if requested
                        if len(numeric_series) > 2: # Skewness needs at least 3, kurtosis at least 4
                            stat_record[f"{col}_skew"] = skew(numeric_series)
                        if len(numeric_series) > 3:
                            stat_record[f"{col}_kurtosis"] = kurtosis(numeric_series)
                
                # Special handling for anomaly fraction
                if col == "detectors.composite.weighted_score" and "detectors.composite.is_anomaly" in sub_df.columns:
                    is_anomaly_series = sub_df["detectors.composite.is_anomaly"].apply(lambda x: x if isinstance(x, bool) else (x == True)).astype(int)
                    if not is_anomaly_series.empty:
                        stat_record["anomaly_fraction"] = is_anomaly_series.mean() # Mean of boolean is % True

            all_stat_records.append(stat_record)
    
    if all_stat_records:
        with open(stat_filename, "a") as f:
            for record in all_stat_records:
                f.write(json.dumps(record, default=str) + "\n")
        logger.info(f"Generated STAT.jsonl with {len(all_stat_records)} event-level records.")
    else:
        logger.warning("No event-level stat records generated.")

def clear_unified_records_buffer():
    """Clears the global buffer of unified records."""
    _unified_records_buffer.clear()
    logger.info("Unified records buffer cleared.")