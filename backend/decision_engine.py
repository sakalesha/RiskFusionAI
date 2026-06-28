def build_decision(fired_rules: list, confidence: float, retrieved_precedents: list = None, anomalies: dict = None) -> dict:
    """
    Constructs the final structured Decision object combining all pipeline outputs.
    """
    if anomalies is None:
        anomalies = {}
        
    affected_zones = set()
    for rule in fired_rules:
        if "zone" in rule:
            affected_zones.add(rule["zone"])
            
    for key, anomaly in anomalies.items():
        if "zone" in anomaly:
            affected_zones.add(anomaly["zone"])

    decision = {
        "risk_detected": False,
        "risk_level": "none",
        "reason": "All sensor parameters are within safe limits given current operational activities.",
        "confidence": confidence,
        "rule_trace": fired_rules,
        "retrieved_precedents": retrieved_precedents or [],
        "affected_zones": list(affected_zones),
        "recommended_action": None
    }
    
    if fired_rules:
        decision["risk_detected"] = True
        
        # Determine maximum severity from fired rules
        severities = [rule.get("severity", "low") for rule in fired_rules]
        descriptions = [rule.get("description", "") for rule in fired_rules]
        decision["reason"] = " | ".join(descriptions)
        
        if "critical" in severities:
            decision["risk_level"] = "critical"
            decision["recommended_action"] = "IMMEDIATE RESPONSE REQUIRED. Check rule trace for details."
        elif "medium" in severities:
            decision["risk_level"] = "medium"
            decision["recommended_action"] = "Dispatch safety inspector to investigate rules triggered."
            
    # Fallback for high-confidence anomalies that didn't match a hard rule
    elif confidence >= 0.75:
        decision["risk_detected"] = True
        decision["risk_level"] = "medium"
        decision["reason"] = "High-confidence statistical anomaly detected."
        decision["recommended_action"] = "Investigate high-confidence statistical anomalies."

    return decision
