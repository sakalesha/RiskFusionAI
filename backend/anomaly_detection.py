import math
from typing import Dict, Any

def detect_anomalies(features: Dict[str, Any]) -> Dict[str, Any]:
    """
    Computes multivariate anomaly scores by calculating Z-scores per sensor 
    and combining them using a joint unusualness proxy (Mahalanobis-inspired).
    Returns a single score per zone if anomalous.
    """
    anomalies = {}
    
    # Group sensors by zone
    zones = {}
    for s_id, f in features.items():
        z = f.get("zone", "Unknown")
        if z not in zones:
            zones[z] = {}
        zones[z][s_id] = f

    for zone, zone_features in zones.items():
        z_scores = []
        for s_id, stats in zone_features.items():
            std_dev = stats.get("std_dev", 0.0)
            if std_dev < 0.01:
                # Prevent division by zero if values are perfectly constant
                std_dev = 0.01 
                
            z_score = abs(stats["current_value"] - stats["mean"]) / std_dev
            z_scores.append(z_score)

        if not z_scores:
            continue
            
        # Joint unusualness: Euclidean norm of z-scores divided by sqrt(N)
        # This flags if multiple sensors are simultaneously drifting, 
        # even if individually they aren't critical.
        norm = math.sqrt(sum(z ** 2 for z in z_scores))
        
        # Normalize to 0.0 - 1.0 (assuming a norm of ~6 is extremely anomalous)
        joint_score = min(1.0, norm / 6.0)

        # Only emit anomaly if score is somewhat meaningful
        if joint_score > 0.3:
            anomalies[f"ZoneAnomaly-{zone}"] = {
                "score": round(joint_score, 2),
                "reason": f"Multivariate drift detected across {len(z_scores)} sensors in {zone}.",
                "zone": zone
            }
            
    return anomalies
