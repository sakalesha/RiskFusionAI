from typing import List, Dict, Any

class Fact:
    def __init__(self, entity: str, attribute: str, value: Any):
        self.entity = entity
        self.attribute = attribute
        self.value = value

    def __repr__(self):
        return f"Fact({repr(self.entity)}, {repr(self.attribute)}, {repr(self.value)})"

def assert_facts(state: Dict[str, Any], features: Dict[str, Any], events: List[Dict] = None, anomalies: Dict[str, Dict] = None) -> List[Fact]:
    """
    Converts simulator state, features, CEP events, and anomalies into logical facts.
    """
    facts = []
    events = events or []
    anomalies = anomalies or {}
    
    # Assert Permit Facts
    for permit in state.get("active_permits", []):
        if permit.get("status") == "active":
            facts.append(Fact(permit["zone"], "has_active_permit", permit["type"]))
        
    # Assert Sensor & Feature Facts
    for sensor in state.get("sensors", []):
        s_id = sensor["id"]
        zone = sensor["zone"]
        s_type = sensor["type"]
        
        # Basic state facts
        facts.append(Fact(zone, f"{s_type}_level", sensor["value"]))
        facts.append(Fact(zone, f"{s_type}_is_above_threshold", sensor["value"] > sensor["threshold"]))
        
        # Derived Feature facts
        if s_id in features:
            f = features[s_id]
            facts.append(Fact(zone, f"{s_type}_trend", f["sustained_direction"]))
            facts.append(Fact(zone, f"{s_type}_rate_of_change", f["rate_of_change"]))
            if f.get("time_to_breach") is not None:
                facts.append(Fact(zone, f"{s_type}_time_to_breach", f["time_to_breach"]))
                if f["time_to_breach"] <= 60:
                    facts.append(Fact(zone, f"{s_type}_impending_breach", True))
            
    # Anomaly facts
    for a_id, a_data in anomalies.items():
        if "zone" in a_data:
            facts.append(Fact(a_data["zone"], "anomaly_score", a_data["score"]))
            
    # CEP Event facts
    sensor_zone_map = {s["id"]: s["zone"] for s in state.get("sensors", [])}
    for evt in events:
        zone = sensor_zone_map.get(evt["sensor"], "Unknown Zone")
        facts.append(Fact(zone, "temporal_event", evt["type"]))
            
    return facts
