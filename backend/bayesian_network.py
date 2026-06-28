from supervised_classifier import supervised_classifier

def calculate_confidence(fired_rules: list, anomalies: dict, facts: list = None) -> float:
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
        
    # Query Historical Classifier
    historical_prob = 0.5
    if facts is not None:
        prob = supervised_classifier.predict_risk_probability(facts)
        if prob is not None:
            historical_prob = prob
        
    # If both a rule fired and anomalies are high, we are very confident
    if fired_rules and max_anomaly > 0.4:
        base_confidence = min(0.99, base_confidence + (max_anomaly * 0.15))
        # If classifier strongly agrees, boost further
        if historical_prob > 0.8:
            base_confidence = min(0.99, base_confidence + 0.05)
            
    # If no rule fired but anomaly is extremely high, we have moderate confidence
    elif not fired_rules and max_anomaly > 0.7:
        base_confidence = 0.60 + (max_anomaly * 0.2)
        # Blend in historical classifier to significantly influence anomaly-only events
        base_confidence = (base_confidence + historical_prob) / 2
        
    return round(base_confidence, 2)
