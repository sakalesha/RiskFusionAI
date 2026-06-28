import itertools
from rule_engine import rule_engine
from fact_assertion import Fact

def generate_combinations():
    # Define the domain of possible facts
    domains = {
        "gas_h2s_is_above_threshold": [True, False],
        "gas_h2s_impending_breach": [True, False],
        "has_active_permit": [None, "Hot Work", "Confined Space"],
        "temporal_event": [None, "SustainedRise"]
    }
    
    keys = list(domains.keys())
    values = list(domains.values())
    
    combinations = list(itertools.product(*values))
    
    fact_sets = []
    for combo in combinations:
        facts = []
        for i, key in enumerate(keys):
            val = combo[i]
            if val is not None:
                facts.append(Fact("Zone A", key, val))
        fact_sets.append((combo, facts))
        
    return keys, fact_sets

def verify():
    keys, fact_sets = generate_combinations()
    print(f"Generated {len(fact_sets)} state combinations.")
    
    overlaps = []
    gaps = []
    
    for combo, facts in fact_sets:
        fired_rules, near_misses = rule_engine.evaluate(facts)
        
        # Check overlaps
        if len(fired_rules) > 1:
            overlaps.append({
                "combo": dict(zip(keys, combo)),
                "rules": [r["rule_id"] for r in fired_rules]
            })
            
        # Check gaps (define a dangerous state heuristically)
        # E.g., Gas is above threshold AND rising, but no rule fired
        combo_dict = dict(zip(keys, combo))
        is_dangerous = combo_dict.get("gas_h2s_is_above_threshold") is True
        
        if is_dangerous and len(fired_rules) == 0:
            gaps.append({
                "combo": combo_dict
            })
            
    print("\n--- OVERLAPS DETECTED ---")
    if not overlaps:
        print("None. Rule conditions are mutually exclusive.")
    else:
        for o in overlaps:
            print(f"Rules {o['rules']} both fired for state: {o['combo']}")
            
    print("\n--- HAZARD COVERAGE GAPS ---")
    if not gaps:
        print("None. All dangerous states are covered.")
    else:
        for g in gaps:
            print(f"DANGEROUS STATE with NO RULE: {g['combo']}")
            
if __name__ == "__main__":
    verify()
