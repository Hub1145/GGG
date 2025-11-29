# Project Documentation: Real-time Cryptocurrency Data Processing Pipeline

## 1. Introduction

This document provides a comprehensive overview of the Real-time Cryptocurrency Data Processing Pipeline project. It details the project's architecture, core functionalities, underlying algorithms, data handling mechanisms, and a deep dive into the backtesting engine. The goal is to provide a clear understanding for clients and stakeholders of how the system operates, how data is processed, and the capabilities it offers.

## 2. Project Overview

The project is a robust and modular Python-based pipeline designed for real-time processing and analysis of cryptocurrency market data. It integrates with various data sources (including Google Drive for historical backtesting and live exchange APIs), extracts meaningful features, detects anomalies, and provides a powerful backtesting framework. The system is built with modularity in mind, allowing for easy extension and integration of new data sources, feature extractors, and detection algorithms.

**Key Features:**

*   **Flexible Data Ingestion:** Supports historical data from various file formats (CSV, Parquet, Pickle, JSON) and live data from cryptocurrency exchanges via `ccxt`.
*   **Google Drive Integration:** Seamlessly loads historical data from Google Drive for backtesting scenarios, decoupled from live exchange configurations.
*   **Advanced Feature Engineering:** Utilizes a suite of specialized feature extractors to derive insights from raw order book and trade data.
*   **Anomaly Detection:** Employs multiple anomaly detection algorithms to identify unusual market behaviors.
*   **Backtesting Engine:** A powerful engine to simulate trading strategies and evaluate performance using historical data.
*   **FastAPI Web Interface:** Provides API endpoints for triggering backtests and potentially other operations.
*   **Modular Architecture:** Designed with clear separation of concerns, making it maintainable and extensible.

## 3. Project Architecture

The project follows a layered and modular architecture, promoting separation of concerns and reusability.

**[Image Description: A high-level architecture diagram showing the main components: Data Sources (Google Drive, Live Exchanges), Data Ingestion (HistoricalDataLoader, ExchangeManager), Core Processing (Feature Extractors, Detection System), Backtesting Engine, and FastAPI Interface. Arrows indicate data flow.]**

### 3.1. Core Components

*   **`core/`**: Contains fundamental utilities and interfaces.
    *   [`config_loader.py`](core/config_loader.py): Handles loading configuration from JSON or YAML files.
    *   [`data_loader.py`](core/data_loader.py): Manages loading data from various local file sources (CSV, Parquet, Pickle, JSON).
    *   [`exchange_interface.py`](core/exchange_interface.py): Defines normalized data structures for order books, trades, and tickers.
    *   [`exchange_manager_updated.py`](core/exchange_manager_updated.py): Manages connections to live cryptocurrency exchanges (`ccxt`).
    *   [`gdrive_utils.py`](core/gdrive_utils.py): Provides utilities for interacting with Google Drive API to fetch historical data.
    *   [`logging_config.py`](core/logging_config.py): Configures the application's logging system.
    *   [`metrics.py`](core/metrics.py): Likely contains definitions or utilities for performance metrics.
    *   [`plugins.py`](core/plugins.py): Placeholder or utility for managing pluggable components.
    *   [`unified_output.py`](core/unified_output.py): Handles writing unified output records, typically for detailed backtest results.
*   **`adapters/`**: Contains specific implementations for different types of exchanges.
    *   [`cex_adapters.py`](adapters/cex_adapters.py): Adapters for Centralized Exchanges (CEX).
    *   [`dex_adapters.py`](adapters/dex_adapters.py): Adapters for Decentralized Exchanges (DEX).
*   **`features/extractors/`**: Houses various feature extraction modules.
    *   [`advanced_cryptofeed_extractor.py`](features/extractors/advanced_cryptofeed_extractor.py): Extracts features from order book data.
    *   [`advanced_tradebook_extractor.py`](features/extractors/advanced_tradebook_extractor.py): Extracts features from trade data.
    *   [`cross_exchange_discrepancy_extractor.py`](features/extractors/cross_exchange_discrepancy_extractor.py): Extracts features related to discrepancies across exchanges.
    *   [`dex_liquidity_extractor.py`](features/extractors/dex_liquidity_extractor.py): Extracts liquidity-related features from DEX data.
    *   [`enhanced_options_extractor.py`](features/extractors/enhanced_options_extractor.py): Extracts features from options data.
    *   [`enhanced_technical_extractor.py`](features/extractors/enhanced_technical_extractor.py): Extracts various technical indicators.
    *   [`futures_open_interest_funding_extractor.py`](features/extractors/futures_open_interest_funding_extractor.py): Extracts features from futures open interest and funding rates.
*   **`detection/`**: Contains anomaly detection logic.
    *   [`system.py`](detection/system.py): Orchestrates different anomaly detection algorithms.
*   **`backtesting/`**: Implements the core backtesting functionality.
    *   [`engine.py`](backtesting/engine.py): The heart of the backtesting system, responsible for data replay, feature extraction, and anomaly detection.
*   **`trade_orderbook_pipeline.py`**: The main application entry point, setting up FastAPI routes and orchestrating the pipeline.

## 4. Frameworks and Libraries

The project leverages a variety of powerful Python libraries and frameworks:

*   **FastAPI:** For building the web API, providing high performance and ease of use.
*   **`asyncio`:** For asynchronous programming, enabling efficient handling of I/O-bound operations (e.g., fetching data from APIs).
*   **`pandas` & `numpy`:** Essential for data manipulation, analysis, and numerical operations, especially within feature extraction and data normalization.
*   **`ccxt`:** A popular library for connecting to and interacting with numerous cryptocurrency exchanges (e.g., fetching market data, executing trades).
*   **`googleapiclient`:** For programmatic access to Google Drive, used to fetch historical data files.
*   **`scipy.stats`:** Used for statistical calculations like skewness and kurtosis in feature statistics.
*   **`hmmlearn`:** (Implicitly used by `detection/system.py`) For Hidden Markov Models, a common technique for sequence analysis and anomaly detection.
*   **`pyod`:** (Implicitly used by `detection/system.py`) A comprehensive Python toolbox for Outlier Detection.
*   **`ruptures`:** (Implicitly used by `detection/system.py`) A library for change point detection.
*   **`stumpy`:** (Implicitly used by `detection/system.py`) A powerful and scalable library for computing the Matrix Profile.
*   **`adtk`:** (Implicitly used by `detection/system.py`) A Python library for anomaly detection in time series.

## 5. Data Fetching and Usage

Data is a critical component of this pipeline, and its handling is designed to be flexible and efficient.

### 5.1. Data Sources

The system supports various data sources, configurable via the `data_source` parameter in [`BacktestConfig`](backtesting/engine.py:86):

*   **CSV, PARQUET, PICKLE, JSON:** Local historical data files.
*   **LIVE_API:** Live data fetched directly from cryptocurrency exchanges using `ccxt`.
*   **GDRIVE:** Historical data stored in Google Drive, specifically for backtesting.

### 5.2. Google Drive Data Flow (Backtesting)

For backtesting using Google Drive, the process is as follows:

1.  **Configuration:** The `BacktestConfig` specifies `gdrive_orderbook_root_id` and `gdrive_tradebook_root_id`, which are Google Drive folder IDs pointing to the root of the order book and trade data, respectively. An `gdrive_api_key` is also required.
2.  **Folder Structure:** Data within Google Drive is expected to follow a specific hierarchical structure:
    *   Root ID (e.g., `gdrive_orderbook_root_id`)
        *   `SYMBOL` folder (e.g., `BNSUSDT`)
            *   `YEAR` folder (e.g., `2021`)
                *   `MONTH` folder (e.g., `03`)
                    *   `YYYY-MM-DD.csv.gz` (e.g., `2021-03-27.csv.gz`)
    This allows for efficient retrieval of daily data for specific symbols and months.
3.  **Data Retrieval:** The [`GoogleDriveAPI`](core/gdrive_utils.py) in [`core/gdrive_utils.py`](core/gdrive_utils.py) handles authentication and fetching of compressed CSV files (`.csv.gz`) from the specified Google Drive folders.
4.  **Normalization:** The `_read_csv_from_bytes` function in [`backtesting/engine.py`](backtesting/engine.py) decompresses and reads the CSV content into a Pandas DataFrame. The `_normalize_dataframe` function then standardizes column names (`timestamp`, `price`, `volume`) and ensures correct data types. Critically, it also handles parsing of `bids` and `asks` columns if they are stored as JSON strings within the CSV (though for native CSV orderbook data, this is handled differently, as explained in Backtesting).
5.  **Pre-flight Non-Zero Gate:** After loading, the system performs a data quality check. If loaded DataFrames are empty or contain all zero prices/volumes, a warning is logged, and empty DataFrames are returned, preventing further processing of invalid data.

## 6. Backtesting Engine Deep Dive

The backtesting engine, primarily implemented in [`backtesting/engine.py`](backtesting/engine.py), is designed to replay historical market data, extract features, detect anomalies, and simulate trading environments.

### 6.1. Backtest Configuration (`BacktestConfig`)

The `BacktestConfig` dataclass defines all parameters for a backtest run:

| Parameter               | Type          | Description                                                                                                                              |
| :---------------------- | :------------ | :--------------------------------------------------------------------------------------------------------------------------------------- |
| `start_date`            | `datetime`    | The start date of the backtest.                                                                                                          |
| `end_date`              | `datetime`    | The end date of the backtest.                                                                                                            |
| `symbols`               | `List[str]`   | List of cryptocurrency symbols to backtest (e.g., `["BNSUSDT"]`).                                                                        |
| `exchanges`             | `List[str]`   | List of exchanges to simulate. For Google Drive data, this is set to an empty list, and a generic `gdrive_data_source` is used internally. |
| `start_time_str`        | `str`         | Start time of day for data filtering (e.g., `"00:00:00"`).                                                                             |
| `end_time_str`          | `str`         | End time of day for data filtering (e.g., `"23:59:59"`).                                                                               |
| `data_source`           | `DataSource`  | The source of historical data (`GDRIVE`, `CSV`, etc.).                                                                                   |
| `data_path`             | `str`         | Local path to historical data (if not Google Drive).                                                                                     |
| `gdrive_api_key`        | `Optional[str]` | Google Drive API key for authentication.                                                                                                 |
| `gdrive_orderbook_root_id` | `Optional[str]` | Google Drive folder ID for order book data.                                                                                              |
| `gdrive_tradebook_root_id` | `Optional[str]` | Google Drive folder ID for trade data.                                                                                                   |
| `data_type`             | `str`         | Type of data to load (`"orderbook"`, `"tradebook"`, or `"all"`).                                                                         |
| `replay_speed`          | `float`       | Speed multiplier for replaying events (e.g., `1.0` for real-time, `inf` for as fast as possible).                                       |
| `orderbook_depth`       | `int`         | Number of bid/ask levels to consider for order book.                                                                                     |
| `trade_history_size`    | `int`         | Size of the trade history buffer.                                                                                                        |
| `enable_features`       | `bool`        | Whether to enable feature extraction.                                                                                                    |
| `feature_config`        | `Dict[str, Any]` | Configuration for individual feature extractors.                                                                                         |
| `enable_anomaly_detection` | `bool`        | Whether to enable anomaly detection.                                                                                                     |
| `detection_config`      | `Dict[str, Any]` | Configuration for anomaly detection system.                                                                                              |
| `track_performance`     | `bool`        | Whether to track performance metrics during backtest.                                                                                    |
| `save_results`          | `bool`        | Whether to save backtest results to a file.                                                                                              |
| `results_path`          | `str`         | Path to save backtest results.                                                                                                           |
| `output`                | `Dict[str, Any]` | Output configuration (e.g., `mode="full"` for detailed unified output).                                                                  |

### 6.2. Symbol Structure and Time Handling

*   **Symbols:** Symbols are typically represented as strings (e.g., `"BNSUSDT"`). These are used to organize data in Google Drive and to identify specific market pairs during backtesting.
*   **Time Filtering:** The `start_date`, `end_date`, `start_time_str`, and `end_time_str` parameters are crucial for defining the precise time window for backtesting.
    *   `start_date` and `end_date` filter data by day.
    *   `start_time_str` and `end_time_str` (e.g., "16:00:00" to "16:15:59") provide granular filtering within each day, ensuring that only data within the specified time range is considered. This is applied during the data loading phase in `_load_gdrive_data`.

### 6.3. Event Timeline Preparation (`_prepare_event_timeline`)

This asynchronous function is responsible for preparing a chronologically sorted list of all market events (order book updates, trades) that occurred within the specified backtest period.

1.  **Data Loading:** For each symbol, it calls `self.data_loader.load_data` to retrieve historical order book and trade data (typically from Google Drive for backtesting).
2.  **Order Book Reconstruction (Crucial Fix):** When loading order book data from CSVs where bids and asks are spread across multiple rows with a 'type' column, the function now intelligently groups these rows by `timestamp`. For each unique timestamp, it aggregates all 'b' (bid) rows and 'a' (ask) rows to reconstruct a complete order book snapshot at that specific moment. This is vital for the `AdvancedCryptofeedExtractor` to work correctly.
    **[Image Description: A diagram illustrating how individual bid/ask rows from a CSV are grouped by timestamp to form a single orderbook snapshot for an event.]**
3.  **Event Creation:** Each reconstructed order book snapshot and each trade record is converted into an "event" dictionary, containing its `timestamp`, `type` (`"orderbook"` or `"trade"`), `source_id`, `symbol`, and the actual `data`.
4.  **Sorting:** All generated events are then sorted chronologically by their `timestamp` to ensure proper replay order.

### 6.4. Event Processing

The `BacktestingEngine` iterates through the `all_events` timeline:

*   **`_process_orderbook_event`**:
    *   Takes an order book event.
    *   Calls `_create_normalized_orderbook` to convert the raw event data into a `NormalizedOrderBook` object.
    *   Stores the normalized order book in an internal buffer (`orderbook_buffers`).
    *   Triggers registered `orderbook_callbacks`.
    *   If feature extraction is enabled, it calls `_extract_and_process_features`.
*   **`_process_trade_event`**:
    *   Takes a trade event.
    *   Calls `_create_normalized_trade` to convert the raw event data into a `NormalizedTrade` object.
    *   Stores the normalized trade in an internal buffer (`trade_buffers`).
    *   Triggers registered `trade_callbacks`.
    *   If feature extraction is enabled, it calls `_extract_and_process_features`.

### 6.5. Feature Extraction (`_extract_and_process_features`)

This function is responsible for generating analytical features from the processed market data.

1.  **Buffer Access:** It retrieves the latest order book and trade data from the internal buffers.
2.  **Extractor Invocation:** It uses various specialized feature extractors (e.g., `AdvancedCryptofeedExtractor`, `AdvancedTradebookExtractor`) to generate features.
    *   **Cryptofeed Features:** Uses the `AdvancedCryptofeedExtractor` to derive features from the `NormalizedOrderBook` (e.g., bid/ask volumes, price ranges, imbalances).
    *   **Tradebook Features:** Uses the `AdvancedTradebookExtractor` to derive features from trade data (e.g., trade volume, buy/sell pressure).
3.  **Metadata & Timing:** Adds metadata (`_timestamp`, `_source_id`, `_symbol`) to the features and tracks the time taken for extraction.
4.  **Feature Statistics:** Calculates descriptive statistics (mean, variance, skewness, kurtosis) for numerical features, which are stored in the `BacktestResult`.
5.  **Anomaly Detection Trigger:** If enabled, it calls `_run_anomaly_detection` with the extracted features.

### 6.6. Anomaly Detection (`_run_anomaly_detection`)

This function integrates the detection system to identify anomalies in the extracted features.

1.  **Detection System:** It utilizes the `DetectionSystem` (from [`detection/system.py`](detection/system.py)) to process the incoming features.
2.  **Anomaly Identification:** The `DetectionSystem` employs configured algorithms (e.g., HMM, IForest) to detect anomalies.
3.  **Logging & Recording:** Logs the detection results, including severity, and records any detected anomalies in the `anomaly_timeline` within `BacktestResult`.
4.  **Callbacks:** Triggers registered `anomaly_callbacks`.

### 6.7. Backtest Results (`BacktestResult`)

The `BacktestResult` dataclass encapsulates all outcomes of a backtest run, including:

*   The original `BacktestConfig`.
*   Start and end times of the backtest.
*   Counts of processed order books, trades, and detected anomalies.
*   Performance metrics (processing time, feature extraction time, anomaly detection time).
*   A timeline of detected anomalies.
*   Statistical summaries of extracted features.
*   Custom metrics from any integrated strategies.

## 7. Recent Improvements and Fixes

The project has undergone several key improvements and fixes to enhance its functionality and robustness:

*   **Google Drive Decoupling from Live Exchanges:** The backtesting process is now fully decoupled from live exchange configurations. The `exchanges` parameter in `BacktestConfig` is made optional and, when using `GDRIVE` as the data source, is explicitly set to an empty list. The `BacktestingEngine` is initialized with `None` for `exchange_manager` and `data_loader_instance` in this scenario, preventing any accidental live exchange interactions during historical data replay.
*   **Order Book Data Parsing for CSVs:** The `_normalize_dataframe` function in [`backtesting/engine.py`](backtesting/engine.py) was enhanced to correctly parse `bids` and `asks` columns that might be stored as JSON strings within CSV files. This ensures that the order book data is correctly converted into Python lists of price-volume pairs.
*   **Order Book Reconstruction in Event Timeline:** The `_prepare_event_timeline` function was significantly updated. Instead of treating each bid/ask row from a CSV as a separate order book event, it now groups all bid and ask entries by their `timestamp` to reconstruct a complete order book snapshot for each distinct time point. This ensures that the `AdvancedCryptofeedExtractor` receives full order book data, resolving the "Training data variance is below threshold" HMM warning and the issue of zero features.
*   **Robust `_create_normalized_orderbook`:** The `_create_normalized_orderbook` function was modified to adapt to the new event structure, where `event['data']` directly contains the reconstructed `bids` and `asks` lists, along with a fallback for older JSON string formats.
*   **Pre-flight Non-Zero Data Gate:** A data quality gate was implemented in `_load_gdrive_data` to check if loaded order book or trade data contains only zero prices or volumes. If so, it logs a warning and returns empty DataFrames, preventing the processing of meaningless data.
*   **`ccxt` Resource Warnings:** Implemented `await exchange.close()` calls in `core/exchange_manager_updated.py` to properly close `ccxt` exchange connections, resolving unclosed connector warnings.
*   **Port Conflict Resolution:** The default server port in `config/pipeline_config.json` was changed from `8002` to `8003` to mitigate `[Errno 10048]` port conflicts.
*   **Logging Enhancements:** Added extensive debug logging throughout the data loading and processing phases, particularly within `_load_gdrive_data`, to provide better visibility into the data as it is fetched and normalized. This includes sampling loaded DataFrames for inspection.

## 8. Conclusion

The Real-time Cryptocurrency Data Processing Pipeline is a sophisticated system capable of handling complex market data analysis and backtesting. The recent improvements have significantly enhanced its stability, data integrity, and analytical capabilities, particularly for Google Drive-based backtesting scenarios. The modular design ensures that the system can continue to evolve and incorporate new functionalities as market dynamics and analytical requirements change.