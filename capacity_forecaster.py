"""
Inference Capacity & Reserved vs. Spot Commitment Forecaster
Models 90-day hourly H100 demand with organic growth and weekday/weekend seasonality,
then runs a grid search to find the cost-minimizing Reserved (Take-or-Pay) commitment.
"""

import numpy as np
import pandas as pd


def forecast_hourly_demand(days: int = 90, seed: int = 42) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    timestamps = pd.date_range("2027-01-01 00:00:00", periods=days * 24, freq="h")

    records = []
    for idx, ts in enumerate(timestamps):
        day_num = idx // 24
        hour = ts.hour
        is_weekend = ts.dayofweek >= 5

        # Base demand starts at 85 GPUs and grows ~20% over 90 days
        growth_factor = 1.0 + (0.20 * (day_num / days))
        base_gpus = 85.0 * growth_factor

        # Intraday enterprise traffic wave (peaks 9 AM - 6 PM)
        intraday_mult = 1.25 if 9 <= hour <= 18 else 0.80
        # Weekend traffic drops by ~35%
        weekend_mult = 0.65 if is_weekend else 1.00

        noise = rng.normal(0, 4.0)
        required_gpus = max(20, round(base_gpus * intraday_mult * weekend_mult + noise))

        records.append(
            {
                "timestamp": ts,
                "is_weekend": is_weekend,
                "required_gpus": required_gpus,
            }
        )

    return pd.DataFrame(records)


def optimize_commitment(
    demand_df: pd.DataFrame,
    reserved_rate_hr: float = 2.80,
    spot_rate_hr: float = 4.50,
) -> pd.DataFrame:
    total_hours = len(demand_df)
    results = []

    for reserved_gpus in range(0, 155, 5):
        # Take-or-pay: you pay for reserved_gpus every hour regardless of demand
        reserved_cost = reserved_gpus * reserved_rate_hr * total_hours

        # Spot burst: only pay when required_gpus > reserved_gpus
        spot_gpus_needed = np.maximum(0, demand_df["required_gpus"] - reserved_gpus)
        spot_cost = (spot_gpus_needed * spot_rate_hr).sum()

        # Unutilized reserved waste: paid reserved capacity sitting idle
        idle_reserved_gpus = np.maximum(0, reserved_gpus - demand_df["required_gpus"])
        idle_waste_cost = (idle_reserved_gpus * reserved_rate_hr).sum()

        total_cost = reserved_cost + spot_cost
        total_used_gpu_hrs = demand_df["required_gpus"].sum()
        effective_rate = total_cost / total_used_gpu_hrs

        # Normalize to 30-day monthly equivalent
        monthly_scale = 720.0 / total_hours
        results.append(
            {
                "Reserved_GPUs": reserved_gpus,
                "Monthly_Total_Cost_USD": round(total_cost * monthly_scale, 2),
                "Monthly_Idle_Waste_USD": round(idle_waste_cost * monthly_scale, 2),
                "Effective_Cost_Per_Used_Hr": round(effective_rate, 2),
            }
        )

    return pd.DataFrame(results)


if __name__ == "__main__":
    demand = forecast_hourly_demand(days=90)
    grid = optimize_commitment(demand)
    best_row = grid.loc[grid["Monthly_Total_Cost_USD"].idxmin()]

    print("=== 90-DAY INFERENCE DEMAND SUMMARY ===")
    print(f"Min GPUs: {demand['required_gpus'].min()} | Median (P50): {demand['required_gpus'].median():.0f} | P90: {np.percentile(demand['required_gpus'], 90):.0f} | Max: {demand['required_gpus'].max()}")
    print("\n=== OPTIMAL RESERVED VS. SPOT COMMITMENT ===")
    print(best_row.to_string())
