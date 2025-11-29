from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import List, Dict, Any, Optional

class DataSource(Enum):
    """Supported data sources for backtesting"""
    CSV = "csv"
    PARQUET = "parquet"
    PICKLE = "pickle"
    JSON = "json"
    DATABASE = "database"
    LIVE_RECORDING = "live_recording"
    LIVE_API = "live_api"
    GDRIVE = "gdrive"

@dataclass
class BacktestConfig:
    """Configuration for backtesting"""
    start_date: datetime
    end_date: datetime
    symbols: List[str]
    exchanges: List[str] # Moved to before default arguments
    pump_events_config: List[Dict[str, str]] = field(default_factory=list) # NEW: Stores list of {"symbol": "...", "timestamp": "..."}
    control_events_config: List[Dict[str, str]] = field(default_factory=list) # NEW: Stores list of {"symbol": "...", "timestamp": "..."}
    start_time_str: str = "00:00:00"
    end_time_str: str = "23:59:59"
    data_source: DataSource = DataSource.GDRIVE
    data_path: str = "./historical_data"
    gdrive_api_key: Optional[str] = None
    gdrive_orderbook_root_id: Optional[str] = None
    gdrive_orderbook_binance_root_id: Optional[str] = None
    gdrive_tradebook_root_id: Optional[str] = None
    data_type: str = "all"
    
    # Replay settings
    replay_speed: float = 1.0
    orderbook_depth: int = 50
    trade_history_size: int = 1000
    
    # Feature extraction settings
    enable_features: bool = True
    feature_config: Dict[str, Any] = field(default_factory=dict)
    
    # Anomaly detection settings
    enable_anomaly_detection: bool = True
    detection_config: Dict[str, Any] = field(default_factory=dict)
    
    # Performance tracking
    track_performance: bool = True
    save_results: bool = True
    results_path: str = "./backtest_results"
    output: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """Converts the BacktestConfig dataclass instance to a dictionary."""
        # This uses the asdict function from the dataclasses module
        # to convert the dataclass to a dictionary.
        # It handles nested dataclasses as well.
        from dataclasses import asdict
        return asdict(self)