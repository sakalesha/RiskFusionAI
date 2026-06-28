import json
import re
from collections import defaultdict
from itertools import combinations
import os

MIN_SUPPORT = 5
INPUT_FILE = "candidate_rules.jsonl"
OUTPUT_FILE = "suggested_rules.txt"

def parse_facts(facts):
    """
    Normalizes facts into zone-agnostic strings.
    E.g. Fact('Zone A', 'gas_h2s_trend', 'RISING') -> 'gas_h2s_trend == RISING'
    """
    agnostic_facts = set()
    for fact in facts:
        if isinstance(fact, dict):
            attr = fact.get("attribute")
            val_str = str(fact.get("value")).strip("'\"")
            
            # Skip anomalies since they aren't physical rules
            if attr == "anomaly_score":
                continue
                
            # Bin continuous variables
            if attr == "gas_h2s_level":
                try:
                    level = float(val_str)
                    if level >= 8.0:
                        agnostic_facts.add("gas_h2s_level >= 8.0")
                    elif level >= 5.0:
                        agnostic_facts.add("gas_h2s_level >= 5.0")
                except ValueError:
                    pass
            elif attr == "gas_h2s_rate_of_change":
                try:
                    rate = float(val_str)
                    if rate > 0.1:
                        agnostic_facts.add("gas_h2s_rate_of_change > 0.1")
                except ValueError:
                    pass
            else:
                # Categorical
                agnostic_facts.add(f"{attr} == {val_str}")
                
    return agnostic_facts

def generate_rule_snippet(rule_id, pattern_tuple, support):
    """Generates a Python code snippet for the suggested rule."""
    
    # Construct a human readable description
    desc_parts = []
    condition_checks = []
    fact_matches = []
    
    for item in pattern_tuple:
        desc_parts.append(item.replace("_", " "))
        
        if "==" in item:
            attr, val = item.split(" == ")
            # For has_active_permit
            if attr == "has_active_permit":
                condition_checks.append(f'"{val}" in z_facts.get("{attr}", [])')
                fact_matches.append(f'f"Fact({{zone}}, {attr}, {val})"')
            else:
                # Need to check values list
                condition_checks.append(f'"{val}" in z_facts.get("{attr}", [])')
                fact_matches.append(f'f"Fact({{zone}}, {attr}, {val})"')
        elif ">=" in item:
            attr, val = item.split(" >= ")
            # we need a lambda or comprehension to check if any value >= val
            condition_checks.append(f'any(v >= {val} for v in z_facts.get("{attr}", []))')
            fact_matches.append(f'f"Fact({{zone}}, {attr}, >={val})"')
        elif ">" in item:
            attr, val = item.split(" > ")
            condition_checks.append(f'any(v > {val} for v in z_facts.get("{attr}", []))')
            fact_matches.append(f'f"Fact({{zone}}, {attr}, >{val})"')
            
    description = " AND ".join(desc_parts) + f" (Auto-mined, support={support})"
    
    condition_str = " and\n            ".join(condition_checks)
    fact_match_str = ", ".join(fact_matches)
    
    snippet = f'''    Rule(
        id="{rule_id}",
        description="{description}",
        severity="medium",
        condition=lambda zone, z_facts, zone_props: (
            True, [{fact_match_str}]
        ) if (
            {condition_str}
        ) else (False, [])
    )'''
    return snippet

def mine_patterns():
    if not os.path.exists(INPUT_FILE):
        print(f"Error: {INPUT_FILE} not found.")
        return
        
    pattern_counts = defaultdict(int)
    total_records = 0
    
    with open(INPUT_FILE, "r") as f:
        for line in f:
            record = json.loads(line)
            facts = record.get("facts_present", [])
            agnostic_facts = parse_facts(facts)
            
            # Count combinations of size 2 and 3
            for r in [2, 3]:
                for combo in combinations(sorted(list(agnostic_facts)), r):
                    pattern_counts[combo] += 1
            total_records += 1
            
    # Filter by support
    frequent_patterns = {k: v for k, v in pattern_counts.items() if v >= MIN_SUPPORT}
    sorted_patterns = sorted(frequent_patterns.items(), key=lambda x: x[1], reverse=True)
    
    if not sorted_patterns:
        print(f"No frequent patterns found with support >= {MIN_SUPPORT}.")
        return
        
    # Write to suggested_rules.txt
    with open(OUTPUT_FILE, "w") as f:
        f.write("# AUTO-GENERATED RULES MINED FROM CANDIDATE_RULES.JSONL\n")
        f.write(f"# Mined from {total_records} confirmed anomalies.\n")
        f.write("# Copy/paste these into backend/rule_engine.py\n\n")
        
        for i, (pattern_tuple, support) in enumerate(sorted_patterns):
            rule_id = f"AUTO-GEN-{i+1:03d}"
            snippet = generate_rule_snippet(rule_id, pattern_tuple, support)
            f.write(f"# Pattern: {pattern_tuple} (Support: {support})\n")
            f.write(snippet)
            f.write(",\n\n")
            
    print(f"Successfully mined {len(sorted_patterns)} patterns. Wrote suggestions to {OUTPUT_FILE}.")

if __name__ == "__main__":
    mine_patterns()
