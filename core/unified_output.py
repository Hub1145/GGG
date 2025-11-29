import os
import json
from datetime import datetime, timezone
from typing import Dict, Any
import logging

from core.config_types import BacktestConfig

logger = logging.getLogger(__name__)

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
    """Write one unified JSONL row combining features and anomalies."""
    output_dir = config.output.get("output_directory", "./outputs")
    os.makedirs(output_dir, exist_ok=True)
    filename = os.path.join(output_dir, f"unified_{config.run_id}.jsonl")

    record = {
        "timestamp": datetime.utcnow().replace(tzinfo=timezone.utc).isoformat(),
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

    return record
