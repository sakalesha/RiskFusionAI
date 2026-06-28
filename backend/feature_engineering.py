import math
from typing import Dict, Any

# Global state for incremental Welford's algorithm
SENSOR_STATS = {}

def compute_features(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Takes the current simulator state (which includes history) and 
    computes derived signals: rate-of-change, sustained-direction, rolling averages.
    Now uses Welford's algorithm for incremental, all-time mean and variance.
    """
    history_data = state.get("history", {})
    sensors = state.get("sensors", [])
    
    features = {}
    
    for sensor in sensors:
        s_id = sensor["id"]
        val = sensor["value"]
        
        # Incremental Welford update
        if s_id not in SENSOR_STATS:
            SENSOR_STATS[s_id] = {"count": 0, "mean": 0.0, "M2": 0.0}
            
        stats = SENSOR_STATS[s_id]
        stats["count"] += 1
        delta = val - stats["mean"]
        stats["mean"] += delta / stats["count"]
        delta2 = val - stats["mean"]
        stats["M2"] += delta * delta2
        
        variance = stats["M2"] / stats["count"] if stats["count"] > 1 else 0.0
        std_dev = math.sqrt(variance)
        
        hist = history_data.get(s_id, [])
        if len(hist) < 2:
            features[s_id] = {
                "rate_of_change": 0.0,
                "sustained_direction": "FLAT",
                "rolling_average": val
            }
            continue
            
        # Extract values and timestamps
        values = [entry["value"] for entry in hist]
        timestamps = [entry["timestamp"] for entry in hist]
        
        # Rate of Change (per second)
        time_diff = timestamps[-1] - timestamps[0]
        if time_diff > 0:
            rate = (values[-1] - values[0]) / time_diff
        else:
            rate = 0.0
            
        # Predictive Lead Time
        threshold = sensor.get("threshold")
        time_to_breach = None
        if threshold is not None and rate > 0 and val < threshold:
            time_to_breach = (threshold - val) / rate
        
        # Sustained Direction
        check_len = min(5, len(values))
        recent_values = values[-check_len:]
        
        is_rising = all(recent_values[i] <= recent_values[i+1] for i in range(check_len - 1)) and (recent_values[0] < recent_values[-1])
        is_falling = all(recent_values[i] >= recent_values[i+1] for i in range(check_len - 1)) and (recent_values[0] > recent_values[-1])
        
        direction = "FLAT"
        if is_rising:
            direction = "RISING"
        elif is_falling:
            direction = "FALLING"
            
        features[s_id] = {
            "current_value": val,
            "mean": stats["mean"],
            "std_dev": std_dev,
            "rate_of_change": round(rate, 3),
            "time_to_breach": round(time_to_breach, 1) if time_to_breach is not None else None,
            "sustained_direction": direction,
            "rolling_average": round(sum(values) / len(values), 2),
            "zone": sensor["zone"]
        }
        
    return features
