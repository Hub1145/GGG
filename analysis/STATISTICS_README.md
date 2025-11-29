# Statistical Verification: Pump vs. Control Analysis

## 1. Objective
The goal of this module is to bridge the gap between **Raw Microstructure Data** (millisecond-level order book updates) and **Event-Level Statistics**. This allows for formal hypothesis testing to prove that "Pump" events exhibit statistically significant differences from "Control" (non-pump) events.

## 2. Methodology

### 2.1 The "Window" Approach
Raw data is too noisy for high-level statistical assertions. Instead of analyzing individual rows, we aggregate data into time windows relative to a specific event trigger (the start of a pump).

For every defined event (Symbol + Timestamp), we extract three windows:
1.  **Pre-Event Window:** `[-30 min, 0 min)` relative to trigger. Establishes the baseline.
2.  **Pump Window:** `[0 min, +15 min]` relative to trigger. Captures the active anomaly.
3.  **Post-Event Window:** `[+15 min, +60 min]` relative to trigger. Captures the cool-down.

### 2.2 Aggregation Metrics
Within each window, we compress the time-series data into scalar features:
*   **Mean:** Average value (e.g., average volume).
*   **Max:** Peak value (e.g., highest spike in bid depth).
*   **Std Dev:** Volatility measure.
*   **Anomaly Fraction:** Percentage of time the detector flagged an anomaly (`is_anomaly=True`).

### 2.3 Hypothesis Testing
Once the data is aggregated into the `events_df` (one row per window per event), we apply the **Mann-Whitney U Test**.
*   **Null Hypothesis ($H_0$):** The distribution of feature $X$ is the same for Pump and Control groups.
*   **Alternative Hypothesis ($H_1$):** The Pump group has statistically higher values for feature $X$.
*   **Target:** A p-value < 0.05 indicates strong evidence that our pipeline successfully separates pumps from noise.

## 3. Data Flow
1.  **Input:** `unified_output.jsonl` (The raw pipeline output).
2.  **Processing:** `generate_pump_stats.py` filters data by specific Event Timestamps.
3.  **Output:** `pump_control_event_stats.csv` (The file for the mathematician).

## 4. Key Metrics for Analysis
The mathematician should focus on these columns in the output CSV:
*   `features.cf_total_volume_1_max`: Peak volume at the top of the book.
*   `features.cf_bid_volume_5_mean`: Average depth of the first 5 bid levels.
*   `detectors.level_shift.score_raw_mean`: Average anomaly score during the window.
*   `detectors.composite.weighted_score_max`: The highest severity score reached.