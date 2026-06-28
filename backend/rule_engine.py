from dataclasses import dataclass
from typing import List, Dict, Any, Callable, Tuple
from knowledge_graph import knowledge_graph
from fact_assertion import Fact

@dataclass
class Rule:
    id: str
    description: str
    severity: str
    # condition takes (zone_name, zone_facts_dict, zone_properties_dict)
    # returns (True/False if fired, list of matched fact strings for the trace)
    condition: Callable[[str, Dict[str, List[Any]], Dict[str, Any]], Tuple[bool, List[str]]]

def check_gas_high(z_facts: Dict[str, List[Any]]) -> bool:
    """Helper to check if any gas exceeded threshold."""
    for attr, values in z_facts.items():
        if attr.startswith("gas_") and attr.endswith("_is_above_threshold"):
            if True in values:
                return True
    return False

RULES = [
    Rule(
        id="RULE-001",
        description="Hot Work combined with sustained gas rise in a flammable zone.",
        severity="critical",
        condition=lambda zone, z_facts, zone_props: (
            True, [f"Fact({zone}, has_active_permit, Hot Work)", f"Fact({zone}, temporal_event, SustainedRise)", f"GraphProperty({zone}, flammable_material, True)"]
        ) if (
            "Hot Work" in z_facts.get("has_active_permit", [])
            and "SustainedRise" in z_facts.get("temporal_event", [])
            and zone_props.get("flammable_material", False)
        ) else (False, [])
    ),
    Rule(
        id="RULE-002",
        description="Confined space permit active while gas threshold is exceeded.",
        severity="critical",
        condition=lambda zone, z_facts, zone_props: (
            True, [f"Fact({zone}, has_active_permit, Confined Space)", f"Fact({zone}, [gas]_is_above_threshold, True)"]
        ) if (
            "Confined Space" in z_facts.get("has_active_permit", [])
            and check_gas_high(z_facts)
        ) else (False, [])
    )
]

class RuleEngine:
    def __init__(self):
        self.rules = RULES

    def evaluate(self, facts: List[Fact]) -> List[Dict[str, Any]]:
        """
        Evaluates discrete facts against the declarative rules list.
        """
        fired_rules = []
        
        # Organize facts by zone for easier evaluation
        zone_facts = {}
        for fact in facts:
            if fact.entity not in zone_facts:
                zone_facts[fact.entity] = {}
            if fact.attribute not in zone_facts[fact.entity]:
                zone_facts[fact.entity][fact.attribute] = []
            zone_facts[fact.entity][fact.attribute].append(fact.value)

        # Generic Rule Evaluation Loop
        for zone, z_facts in zone_facts.items():
            # Cache the knowledge graph query for this zone to avoid repetitive lookups
            zone_props = knowledge_graph.get_zone_properties(zone)
            
            for rule in self.rules:
                fired, match_trace = rule.condition(zone, z_facts, zone_props)
                if fired:
                    fired_rules.append({
                        "rule_id": rule.id,
                        "description": rule.description,
                        "severity": rule.severity,
                        "zone": zone,
                        "facts_matched": match_trace
                    })
                    
        return fired_rules

rule_engine = RuleEngine()
