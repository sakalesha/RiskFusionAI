import json
import random
from datetime import datetime, timedelta

def generate_mock_data():
    candidate_rules = []
    rejected_risks = []
    
    zones = ["Zone A", "Zone B", "Zone C"]
    
    now = datetime.utcnow()
    
    # Generate 150 confirmed risks (Class 1)
    for i in range(150):
        zone = random.choice(zones)
        
        # Confirmed risks typically have high gas levels, RISING trend, or high anomaly
        gas_level = round(random.uniform(7.0, 9.9), 1)
        anomaly_score = round(random.uniform(0.65, 0.95), 2)
        rate = round(random.uniform(0.05, 0.5), 2)
        
        facts = [
            f"Fact('{zone}', 'gas_h2s_level', {gas_level})",
            f"Fact('{zone}', 'gas_h2s_trend', 'RISING')",
            f"Fact('{zone}', 'gas_h2s_rate_of_change', {rate})",
            f"Fact('{zone}', 'anomaly_score', {anomaly_score})"
        ]
        
        # Occasionally add permit
        if random.random() > 0.5:
            facts.append(f"Fact('{zone}', 'has_active_permit', 'Hot Work')")
            
        record = {
            "timestamp": (now - timedelta(days=random.randint(1, 30))).isoformat(),
            "operator_confirmed": True,
            "decision": {
                "risk_level": "medium",
                "confidence": round(0.6 + (anomaly_score * 0.2), 2),
                "reason": "High-confidence statistical anomaly detected."
            },
            "facts_present": facts
        }
        candidate_rules.append(record)

    # Generate 150 rejected risks (Class 0)
    for i in range(150):
        zone = random.choice(zones)
        
        # Rejected risks typically triggered the anomaly detector but were safe
        # (e.g. moderate gas, flat/falling trend, moderate anomaly)
        gas_level = round(random.uniform(4.0, 7.5), 1)
        anomaly_score = round(random.uniform(0.4, 0.75), 2)
        rate = round(random.uniform(-0.1, 0.05), 2)
        trend = random.choice(["FLAT", "FALLING", "RISING"])
        if trend == "RISING" and rate <= 0:
            rate = 0.01
            
        facts = [
            f"Fact('{zone}', 'gas_h2s_level', {gas_level})",
            f"Fact('{zone}', 'gas_h2s_trend', '{trend}')",
            f"Fact('{zone}', 'gas_h2s_rate_of_change', {rate})",
            f"Fact('{zone}', 'anomaly_score', {anomaly_score})"
        ]
        
        record = {
            "timestamp": (now - timedelta(days=random.randint(1, 30))).isoformat(),
            "decision": {
                "risk_level": "medium",
                "confidence": round(0.6 + (anomaly_score * 0.2), 2),
                "reason": "High-confidence statistical anomaly detected."
            },
            "facts_present": facts
        }
        rejected_risks.append(record)

    with open("candidate_rules.jsonl", "w") as f:
        for r in candidate_rules:
            f.write(json.dumps(r) + "\n")
            
    with open("rejected_risks.jsonl", "w") as f:
        for r in rejected_risks:
            f.write(json.dumps(r) + "\n")
            
    print("Mock data generated successfully: candidate_rules.jsonl and rejected_risks.jsonl")

if __name__ == "__main__":
    generate_mock_data()
