import random
import time
from typing import List, Dict, Any
from collections import deque

ZONES = ["Zone A (Coke Oven)", "Zone B (Furnace)", "Zone C (Storage)", "Zone D (Processing)"]

class DataSimulator:
    def __init__(self, history_len: int = 30):
        self.history_len = history_len
        self.is_paused = False
        self.last_real_time = time.time()
        self.last_sim_time = time.time()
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

        # Initialize history for each sensor
        self.history: Dict[str, deque] = {
            s["id"]: deque(maxlen=self.history_len) for s in self.sensors
        }
        
    def pause(self):
        self.is_paused = True
        
    def resume(self):
        self.is_paused = False
        
    def reset_to_nominal(self):
        # Reset to safe baselines
        for s in self.sensors:
            if s["id"] == "S1": s["value"] = 0.0
            elif s["id"] == "S2": s["value"] = 5.0
            elif s["id"] == "S3": s["value"] = 45.0
            elif s["id"] == "S4": s["value"] = 1.0
            
        self.active_permits = [
            {"id": "P-101", "type": "Hot Work", "zone": "Zone A (Coke Oven)", "status": "active", "workers": 3},
            {"id": "P-102", "type": "Confined Space", "zone": "Zone C (Storage)", "status": "active", "workers": 2},
        ]
        
    def inject_gas_leak(self):
        # Spike H2S in Zone A
        for s in self.sensors:
            if s["id"] == "S1":
                s["value"] += 25.0
                break
                
    def inject_permit_violation(self):
        # Spawn Hot Work in Zone C
        self.active_permits.append({
            "id": "P-999", 
            "type": "Hot Work", 
            "zone": "Zone C (Storage)", 
            "status": "active", 
            "workers": 1
        })

    def get_current_state(self) -> Dict[str, Any]:
        """Returns the current state of all sensors and permits, including rolling history."""
        now = time.time()
        if not self.is_paused:
            self.last_sim_time += (now - self.last_real_time)
        self.last_real_time = now
        current_time = self.last_sim_time
        
        print(f"[{time.strftime('%H:%M:%S', time.localtime(current_time))}] Generating new simulator state... Paused: {self.is_paused}")
        
        if not self.is_paused:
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
                
                # Record in history
                self.history[sensor["id"]].append({
                    "timestamp": current_time,
                    "value": sensor["value"]
                })
                
        print(f"   -> History buffer size for {self.sensors[0]['id']}: {len(self.history[self.sensors[0]['id']])}/{self.history_len}")

        return {
            "timestamp": current_time,
            "is_paused": self.is_paused,
            "sensors": self.sensors,
            "active_permits": self.active_permits,
            "history": {s_id: list(dq) for s_id, dq in self.history.items()}
        }

simulator = DataSimulator()
