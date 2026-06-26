import random
import time
from typing import List, Dict, Any

ZONES = ["Zone A (Coke Oven)", "Zone B (Furnace)", "Zone C (Storage)", "Zone D (Processing)"]

class DataSimulator:
    def __init__(self):
        # Initial state
        self.sensors = [
            {"id": "S1", "type": "gas_h2s", "zone": "Zone A (Coke Oven)", "value": 0.0, "unit": "ppm", "threshold": 10.0},
            {"id": "S2", "type": "gas_co", "zone": "Zone B (Furnace)", "value": 5.0, "unit": "ppm", "threshold": 50.0},
            {"id": "S3", "type": "temperature", "zone": "Zone A (Coke Oven)", "value": 45.0, "unit": "C", "threshold": 60.0},
            {"id": "S4", "type": "gas_ch4", "zone": "Zone C (Storage)", "value": 1.0, "unit": "%LEL", "threshold": 5.0},
        ]
        
        self.active_permits = [
            {"id": "P-101", "type": "Hot Work", "zone": "Zone A (Coke Oven)", "status": "active", "workers": 3},
            {"id": "P-102", "type": "Confined Space", "zone": "Zone C (Storage)", "status": "active", "workers": 2},
        ]

    def get_current_state(self) -> Dict[str, Any]:
        """Returns the current state of all sensors and permits."""
        # Add some random fluctuations to sensor values
        for sensor in self.sensors:
            if sensor["type"].startswith("gas"):
                fluctuation = random.uniform(-0.5, 0.5)
                # Introduce a rare spike
                if random.random() > 0.95:
                    fluctuation += random.uniform(5.0, 15.0)
                sensor["value"] = max(0.0, round(sensor["value"] + fluctuation, 2))
            elif sensor["type"] == "temperature":
                fluctuation = random.uniform(-1.0, 1.0)
                sensor["value"] = max(20.0, round(sensor["value"] + fluctuation, 1))

        return {
            "timestamp": time.time(),
            "sensors": self.sensors,
            "active_permits": self.active_permits
        }

simulator = DataSimulator()
