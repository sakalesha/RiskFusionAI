def calculate_confidence(fired_rules: list, anomalies: dict) -> float:
    """
    Computes a mock probability/confidence score based on rules and anomalies.
    In a real system, this would use a probabilistic graphical model (like pgmpy).
    """
    base_confidence = 0.0
    
    # If a rule fired, we are highly confident there is a risk
    if fired_rules:
        base_confidence = 0.85
        
    # Factor in anomaly scores to boost or reduce confidence
    max_anomaly = 0.0
    if anomalies:
        max_anomaly = max(anomaly["score"] for anomaly in anomalies.values())
        
    # If both a rule fired and anomalies are high, we are very confident
    if fired_rules and max_anomaly > 0.4:
        base_confidence = min(0.99, base_confidence + (max_anomaly * 0.15))
    # If no rule fired but anomaly is extremely high, we have moderate confidence
    elif not fired_rules and max_anomaly > 0.7:
        base_confidence = 0.60 + (max_anomaly * 0.2)
        
    return round(base_confidence, 2)
