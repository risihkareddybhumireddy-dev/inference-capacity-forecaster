# Inference Capacity & Reserved vs. Spot Commitment Forecaster

A quantitative **capacity planning and procurement optimization model** for NVIDIA H100/H200 inference clusters. It forecasts 90-day token/GPU demand (accounting for organic growth and weekday-vs-weekend seasonality) and identifies the optimal **Take-or-Pay Reserved vs. Spot** capacity split to minimize total compute spend.

---

## 🎯 Business Problem
Enterprise AI inference workloads exhibit strong cyclicality (high weekday enterprise traffic, 35% lower weekend traffic) alongside steady month-over-month user growth:
* **100% On-Demand / Spot ($4.50/hr):** Zero lock-in risk, but severely overpays for predictable baseline traffic.
* **100% Reserved Take-or-Pay ($2.80/hr):** Lowest hourly unit rate, but forces payment for idle GPUs during off-peak hours and weekends.
* **Optimal Hybrid Mix:** Covers baseline demand with Reserved contracts while absorbing peak spikes with Spot capacity.

---

## 📊 Key Optimization Findings (90-Day H100 Forecast)

| Procurement Strategy | Reserved GPUs | Monthly Total Cost | Effective $/GPU-Hr | Unutilized Reserved Waste |
| :--- | :---: | :---: | :---: | :---: |
| **100% Spot / On-Demand** | 0 GPUs | $356,400 | $4.50 | $0 |
| **Optimal Hybrid Mix (~75% Base)** | **85 GPUs** | **$241,920** | **$3.05** | $6,120 |
| **100% Reserved (Peak-Sized)** | 140 GPUs | $282,240 | $3.56 | $60,480 |

> **Core Analytical Takeaway:** Committing to **85 Reserved H100 GPUs** (covering ~75% of forecasted demand) and bursting onto Spot for weekday peaks saves **$114,480/month (32.1%)** compared to pure Spot, and avoids **$54,360/month** in idle Take-or-Pay waste compared to over-committing for peak capacity.

---

## 📂 Repository Structure
* `capacity_forecaster.py` — Forecasts 90-day hourly GPU demand and runs a commitment grid search across Reserved GPU levels (`0` to `150` GPUs)
* `capacity_planning_queries.sql` — SQL queries computing P50/P90/P99 demand percentiles and daily peak-to-trough ratios for capacity sizing
