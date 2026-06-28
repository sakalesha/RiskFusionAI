import json
import os
from datetime import datetime

LOG_FILE = "candidate_rules.jsonl"
REJECT_LOG_FILE = "rejected_risks.jsonl"

def log_candidate_rule(decision: dict, facts: list, operator_confirmed: bool = True):
    """
    Logs a scenario where the Decision Engine flagged a risk purely due to anomalies 
    or vector retrieval (no hardcoded rule fired), and an operator confirmed it.
    This creates an append-only log of candidate rules for domain experts to review.
    """
    # Only care about scenarios where a risk was flagged WITHOUT a specific rule
    if decision.get("risk_detected") and not decision.get("rule_trace"):
        
        serialized_facts = [str(f) for f in facts]
        
        record = {
            "timestamp": datetime.utcnow().isoformat(),
            "operator_confirmed": operator_confirmed,
            "decision": {
                "risk_level": decision.get("risk_level"),
                "confidence": decision.get("confidence"),
                "reason": decision.get("reason"),
                "retrieved_precedents": decision.get("retrieved_precedents", [])
            },
            "facts_present": serialized_facts
        }
        
        with open(LOG_FILE, "a") as f:
            f.write(json.dumps(record) + "\n")
            
        print(f"[Feedback Loop] Logged new candidate rule to {LOG_FILE}.")

def log_rejected_risk(decision: dict, facts: list):
    """
    Logs a scenario where an operator explicitly rejected a flagged risk (false positive).
    Valuable for tuning anomaly thresholds and refining existing rules.
    """
    serialized_facts = [str(f) for f in facts]
    
    record = {
        "timestamp": datetime.utcnow().isoformat(),
        "decision": {
            "risk_level": decision.get("risk_level"),
            "confidence": decision.get("confidence"),
            "reason": decision.get("reason"),
            "rule_trace": decision.get("rule_trace", []),
            "retrieved_precedents": decision.get("retrieved_precedents", [])
        },
        "facts_present": serialized_facts
    }
    
    with open(REJECT_LOG_FILE, "a") as f:
        f.write(json.dumps(record) + "\n")
        
    print(f"[Feedback Loop] Logged rejected risk to {REJECT_LOG_FILE}.")
