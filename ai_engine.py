"""
ai_engine.py — Explainable AI Engine for ResQNet AI.
Implements:
  1. Spatial-Temporal DBSCAN Clustering (using Haversine distance for GPS accuracy)
  2. Trust-Weighted, Time-Decayed, Anti-Spam Priority Scoring (0-100)
  3. Human-Readable Explainable AI Reason Tags
"""

import math
from datetime import datetime
import numpy as np
import pandas as pd
from sklearn.cluster import DBSCAN

# Earth radius in km for Haversine DBSCAN
EARTH_RADIUS_KM = 6371.0

# Tiered Source Trust Weights (prevents unverified crowd panic from hijacking dispatch)
SOURCE_TRUST_WEIGHTS = {
    "responder": 1.00,
    "thermal_drone": 0.85,
    "radar": 0.85,
    "acoustic": 0.80,
    "satellite": 0.75,
    "offline_sms": 0.50,
    "community": 0.45,
}

# Human-friendly source labels
SOURCE_LABELS = {
    "responder": "Authorized Responder",
    "thermal_drone": "Thermal Drone",
    "radar": "Ground Radar",
    "acoustic": "Acoustic Sensor",
    "satellite": "Satellite SAR",
    "offline_sms": "Offline SMS Gateway",
    "community": "Community Geo-Report",
}


def compute_time_decay(timestamp_str: str, half_life_hours: float = 2.0) -> float:
    """
    Exponential time decay: recent reports score near 1.0; older reports decay smoothly.
    half_life_hours=2.0 means a 2-hour-old report retains 50% recency weight.
    """
    try:
        dt = datetime.strptime(timestamp_str, "%Y-%m-%d %H:%M:%S")
    except ValueError:
        return 0.5
    hours_ago = max(0.0, (datetime.now() - dt).total_seconds() / 3600.0)
    lam = math.log(2) / half_life_hours
    return math.exp(-lam * hours_ago)


def run_dbscan_clustering(df: pd.DataFrame, eps_km: float = 0.55, min_samples: int = 2) -> pd.DataFrame:
    """
    Clusters geo-tagged observations using DBSCAN with Haversine distance.
    - Discovers arbitrary-shaped disaster zones without pre-setting K.
    - Isolated stray reports are labeled as cluster_id = -1 (Noise).
    """
    result = df.copy()
    if result.empty:
        result["cluster_id"] = []
        return result

    coords_rad = np.radians(result[["latitude", "longitude"]].values)
    eps_rad = eps_km / EARTH_RADIUS_KM

    db = DBSCAN(eps=eps_rad, min_samples=min_samples, metric="haversine")
    result["cluster_id"] = db.fit_predict(coords_rad)
    return result


def score_clusters(clustered_df: pd.DataFrame) -> pd.DataFrame:
    """
    Computes an explainable 0-100 priority score for each DBSCAN cluster.
    Formula:
      Raw = Sum(Source_Weight * Confidence * Time_Decay * Dedup_Factor) + Diversity_Bonus
      Normalized to 0-100 scale.
    Rejected observations are excluded from boosting priority.
    """
    if clustered_df.empty:
        return pd.DataFrame()

    zone_summaries = []

    for cid, group in clustered_df.groupby("cluster_id"):
        if cid == -1:
            continue  # Skip isolated noise points for zone priority ranking

        active = group[group["verification_status"] != "Rejected"].copy()
        if active.empty:
            continue

        # Anti-spam deduplication: repeated community/SMS reports have diminishing weight
        source_counts = {}
        weighted_sum = 0.0
        recency_values = []

        for _, row in active.iterrows():
            src = row["source"]
            source_counts[src] = source_counts.get(src, 0) + 1

            trust = SOURCE_TRUST_WEIGHTS.get(src, 0.45)
            conf = float(row["confidence"])
            decay = compute_time_decay(row["timestamp"])
            recency_values.append(decay)

            # Diminishing return factor for duplicate community/SMS reports (1 / sqrt(n))
            dedup_factor = 1.0
            if src in ("community", "offline_sms") and source_counts[src] > 1:
                dedup_factor = 1.0 / math.sqrt(source_counts[src])

            # Slight boost if already field-verified
            verify_mult = 1.15 if row["verification_status"] == "Verified" else 1.0

            weighted_sum += trust * conf * decay * dedup_factor * verify_mult

        unique_sources = sorted(active["source"].unique().tolist())
        num_unique_sources = len(unique_sources)

        # Sensor diversity bonus: rewards independent corroboration across different channels
        diversity_bonus = 0.45 * max(0, num_unique_sources - 1)

        raw_score = weighted_sum + diversity_bonus

        # Smooth saturation curve to map raw_score -> 0..100 cleanly
        priority_score = round(min(100.0, 100.0 * (1.0 - math.exp(-0.52 * raw_score))), 1)

        if priority_score >= 70:
            priority_level = "High"
        elif priority_score >= 40:
            priority_level = "Medium"
        else:
            priority_level = "Low"

        # Generate Explainable AI Reason Tags
        reasons = []
        if num_unique_sources >= 3:
            reasons.append(f"High sensor diversity ({num_unique_sources} independent sources)")
        elif num_unique_sources == 2:
            reasons.append("Dual-source corroboration")
        else:
            reasons.append("Single-source signal (needs secondary verification)")

        if max(recency_values) >= 0.85:
            reasons.append("Recent observation (<30 min)")
        elif max(recency_values) < 0.45:
            reasons.append("Older reports (time-decayed)")

        if "responder" in unique_sources:
            reasons.append("Confirmed by authorized responder")
        if "thermal_drone" in unique_sources:
            reasons.append("Active thermal drone anomaly")
        if "acoustic" in unique_sources or "radar" in unique_sources:
            reasons.append("Ground acoustic/radar alert")
        if "offline_sms" in unique_sources:
            reasons.append("Includes offline SMS report")

        comm_count = source_counts.get("community", 0) + source_counts.get("offline_sms", 0)
        if comm_count >= 2:
            reasons.append(f"{comm_count} community reports (deduplicated)")

        # Determine dominant zone label
        zone_name = active["zone"].mode().iloc[0] if not active["zone"].mode().empty else f"Cluster {cid}"

        verified_cnt = int((active["verification_status"] == "Verified").sum())
        pending_cnt = int((active["verification_status"] == "Pending").sum())

        zone_summaries.append({
            "cluster_id": int(cid),
            "zone": zone_name,
            "priority_score": priority_score,
            "priority_level": priority_level,
            "center_lat": float(active["latitude"].mean()),
            "center_lon": float(active["longitude"].mean()),
            "report_count": int(len(active)),
            "unique_sources": num_unique_sources,
            "sources_list": ", ".join(SOURCE_LABELS.get(s, s) for s in unique_sources),
            "verified_count": verified_cnt,
            "pending_count": pending_cnt,
            "explainable_reasons": " | ".join(reasons),
            "obs_ids": active["obs_id"].tolist(),
        })

    if not zone_summaries:
        return pd.DataFrame()

    summary_df = pd.DataFrame(zone_summaries).sort_values("priority_score", ascending=False).reset_index(drop=True)
    return summary_df
