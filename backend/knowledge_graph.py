class KnowledgeGraph:
    def __init__(self):
        # Static topology: Zone -> List of adjacent zones
        self.adjacency = {
            "Zone A (Coke Oven)": ["Zone B (Furnace)"],
            "Zone B (Furnace)": ["Zone A (Coke Oven)", "Zone C (Storage)"],
            "Zone C (Storage)": ["Zone B (Furnace)", "Zone D (Processing)"],
            "Zone D (Processing)": ["Zone C (Storage)"]
        }
        
        # Equipment / Properties
        self.properties = {
            "Zone A (Coke Oven)": {"contains": "Coke Oven", "flammable_material": True, "high_temp": True},
            "Zone B (Furnace)": {"contains": "Furnace", "flammable_material": True, "high_temp": True},
            "Zone C (Storage)": {"contains": "Storage Tanks", "flammable_material": True, "high_temp": False},
            "Zone D (Processing)": {"contains": "Processing Unit", "flammable_material": False, "high_temp": False}
        }

    def get_adjacent_zones(self, zone: str) -> list:
        return self.adjacency.get(zone, [])

    def get_zone_properties(self, zone: str) -> dict:
        return self.properties.get(zone, {})

    def is_adjacent(self, zone1: str, zone2: str) -> bool:
        return zone2 in self.adjacency.get(zone1, [])

knowledge_graph = KnowledgeGraph()

if __name__ == "__main__":
    # Validate graph queries independently
    print("Testing Knowledge Graph...")
    adj = knowledge_graph.get_adjacent_zones("Zone A (Coke Oven)")
    print(f"Zones adjacent to Zone A: {adj}")
    print(f"Are Zone A and Zone B adjacent? {knowledge_graph.is_adjacent('Zone A (Coke Oven)', 'Zone B (Furnace)')}")
    print(f"Properties of Zone C: {knowledge_graph.get_zone_properties('Zone C (Storage)')}")
