from dataclasses import dataclass
from typing import List, Dict, Any, Callable, Tuple
from knowledge_graph import knowledge_graph
from fact_assertion import Fact

@dataclass
class Rule:
    id: str
    description: str
    severity: str
    conditions: List[Callable[[str, Dict[str, List[Any]], Dict[str, Any]], Tuple[bool, str]]]

def check_gas_high(z_facts: Dict[str, List[Any]]) -> bool:
    """Helper to check if any gas exceeded threshold."""
    for attr, values in z_facts.items():
        if attr.startswith("gas_") and attr.endswith("_is_above_threshold"):
            if True in values:
                return True
    return False

def check_impending_breach(z_facts: Dict[str, List[Any]]) -> bool:
    """Helper to check if any sensor has an impending breach."""
    for attr, values in z_facts.items():
        if attr.endswith("_impending_breach"):
            if True in values:
                return True
    return False

RULES = [
    Rule(
        id="RULE-001",
        description="Hot Work combined with sustained gas rise in a flammable zone.",
        severity="critical",
        conditions=[
            lambda zone, z_facts, zone_props: (
                True, f"Fact({zone}, has_active_permit, Hot Work)"
            ) if "Hot Work" in z_facts.get("has_active_permit", []) else (False, ""),
            lambda zone, z_facts, zone_props: (
                True, f"Fact({zone}, temporal_event, SustainedRise)"
            ) if "SustainedRise" in z_facts.get("temporal_event", []) else (False, ""),
            lambda zone, z_facts, zone_props: (
                True, f"GraphProperty({zone}, flammable_material, True)"
            ) if zone_props.get("flammable_material", False) else (False, "")
        ]
    ),
    Rule(
        id="RULE-002",
        description="Confined space permit active while gas threshold is exceeded.",
        severity="critical",
        conditions=[
            lambda zone, z_facts, zone_props: (
                True, f"Fact({zone}, has_active_permit, Confined Space)"
            ) if "Confined Space" in z_facts.get("has_active_permit", []) else (False, ""),
            lambda zone, z_facts, zone_props: (
                True, f"Fact({zone}, [gas]_is_above_threshold, True)"
            ) if check_gas_high(z_facts) else (False, "")
        ]
    ),
    Rule(
        id="RULE-003",
        description="Predictive Lead Time: Sensor is projected to breach threshold within 60 seconds.",
        severity="medium",
        conditions=[
            lambda zone, z_facts, zone_props: (
                True, f"Fact({zone}, [sensor]_impending_breach, True)"
            ) if check_impending_breach(z_facts) else (False, "")
        ]
    )
]

class RuleEngine:
    def __init__(self):
        self.rules = RULES

    def evaluate(self, facts: List[Fact]) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
        """
        Evaluates discrete facts against the declarative rules list.
        Returns a tuple of (fired_rules, near_misses).
        """
        fired_rules = []
        near_misses = []
        
        zone_facts = {}
        for fact in facts:
            if fact.entity not in zone_facts:
                zone_facts[fact.entity] = {}
            if fact.attribute not in zone_facts[fact.entity]:
                zone_facts[fact.entity][fact.attribute] = []
            zone_facts[fact.entity][fact.attribute].append(fact.value)

        for zone, z_facts in zone_facts.items():
            zone_props = knowledge_graph.get_zone_properties(zone)
            
            for rule in self.rules:
                passed = 0
                match_trace = []
                total = len(rule.conditions)
                
                for cond in rule.conditions:
                    fired, trace = cond(zone, z_facts, zone_props)
                    if fired:
                        passed += 1
                        if trace:
                            match_trace.append(trace)
                            
                if passed == total and total > 0:
                    fired_rules.append({
                        "rule_id": rule.id,
                        "description": rule.description,
                        "severity": rule.severity,
                        "zone": zone,
                        "facts_matched": match_trace
                    })
                elif passed > 0 and (passed / total) >= 0.5: # 0.5 to catch 1 of 2 or 2 of 3
                    near_misses.append({
                        "rule_id": rule.id,
                        "description": rule.description,
                        "zone": zone,
                        "matched_conditions": passed,
                        "total_conditions": total,
                        "facts_matched": match_trace
                    })
                    
        return fired_rules, near_misses

rule_engine = RuleEngine()
