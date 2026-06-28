import unittest
import sys
import os

# Add parent directory to path to import modules
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from rule_engine import RULES

class MockKnowledgeGraph:
    def get_zone_properties(self, zone):
        if zone == "Flammable Zone":
            return {"flammable_material": True}
        return {"flammable_material": False}

class TestRuleEngineConditions(unittest.TestCase):
    def setUp(self):
        self.mock_kg = MockKnowledgeGraph()

    def test_rule_001_fires_on_compound_risk(self):
        rule = next(r for r in RULES if r.id == "RULE-001")
        facts = {
            "has_active_permit": ["Hot Work"],
            "temporal_event": ["SustainedRise"]
        }
        fired, trace = rule.condition("Flammable Zone", facts, self.mock_kg)
        self.assertTrue(fired)
        self.assertEqual(len(trace), 3)

    def test_rule_001_fails_if_not_flammable(self):
        rule = next(r for r in RULES if r.id == "RULE-001")
        facts = {
            "has_active_permit": ["Hot Work"],
            "temporal_event": ["SustainedRise"]
        }
        fired, _ = rule.condition("Safe Zone", facts, self.mock_kg)
        self.assertFalse(fired)

    def test_rule_002_fires_on_gas_exceedance(self):
        rule = next(r for r in RULES if r.id == "RULE-002")
        facts = {
            "has_active_permit": ["Confined Space"],
            "gas_co_is_above_threshold": [True]
        }
        fired, _ = rule.condition("Test Zone", facts, self.mock_kg)
        self.assertTrue(fired)

if __name__ == '__main__':
    unittest.main()
