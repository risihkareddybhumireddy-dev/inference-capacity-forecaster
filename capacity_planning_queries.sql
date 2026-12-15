-- Inference Capacity Planning & Reserved vs. Spot Sizing Queries

-- 1. Weekday vs. Weekend GPU Demand Distribution (P50, P90, Peak)
SELECT
    CASE WHEN EXTRACT(DOW FROM timestamp) IN (0, 6) THEN 'Weekend' ELSE 'Weekday' END AS day_type,
    COUNT(*) AS total_hours,
    ROUND(AVG(required_gpus), 1) AS avg_gpus_required,
    PERCENTILE_CONT(0.50) WITHIN GROUP (ORDER BY required_gpus) AS p50_median_gpus,
    PERCENTILE_CONT(0.90) WITHIN GROUP (ORDER BY required_gpus) AS p90_base_sizing_gpus,
    MAX(required_gpus) AS peak_gpus_required
FROM inference_hourly_demand
GROUP BY 1
ORDER BY avg_gpus_required DESC;

-- 2. Monthly Demand Growth Trend & Peak-to-Trough Ratio
SELECT
    DATE_TRUNC('month', timestamp) AS forecast_month,
    ROUND(AVG(required_gpus), 1) AS avg_hourly_gpus,
    MIN(required_gpus) AS min_gpus,
    MAX(required_gpus) AS max_gpus,
    ROUND(MAX(required_gpus) * 1.0 / NULLIF(MIN(required_gpus), 0), 2) AS peak_to_trough_ratio
FROM inference_hourly_demand
GROUP BY 1
ORDER BY 1;

-- 3. Evaluate Candidate Reserved Commitment (e.g., 85 Reserved GPUs @ $2.80/hr vs. $4.50/hr Spot)
WITH commitment_eval AS (
    SELECT
        timestamp,
        required_gpus,
        85 AS reserved_gpus,
        85 * 2.80 AS reserved_cost_usd,
        GREATEST(0, required_gpus - 85) * 4.50 AS spot_burst_cost_usd,
        GREATEST(0, 85 - required_gpus) * 2.80 AS unutilized_reserved_waste_usd
    FROM inference_hourly_demand
)
SELECT
    COUNT(*) AS total_hours,
    ROUND(SUM(reserved_cost_usd), 2) AS total_reserved_spend_usd,
    ROUND(SUM(spot_burst_cost_usd), 2) AS total_spot_spend_usd,
    ROUND(SUM(reserved_cost_usd + spot_burst_cost_usd), 2) AS total_hybrid_spend_usd,
    ROUND(SUM(unutilized_reserved_waste_usd), 2) AS total_idle_reserved_waste_usd,
    ROUND(SUM(reserved_cost_usd + spot_burst_cost_usd) / SUM(required_gpus), 2) AS realized_cost_per_gpu_hr
FROM commitment_eval;
