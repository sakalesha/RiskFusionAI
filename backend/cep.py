class CEPEngine:
    def __init__(self):
        # Track how many cycles a trend has been sustained
        # e.g., {"S1": {"direction": "RISING", "count": 2}}
        self.trend_duration = {}

    def process(self, features: dict) -> list:
        """
        Detects temporal patterns (like sustained rising trends over multiple cycles)
        from the engineered features.
        """
        events = []
        for s_id, f in features.items():
            direction = f.get("sustained_direction", "FLAT")
            
            if s_id not in self.trend_duration:
                self.trend_duration[s_id] = {"direction": direction, "count": 1}
            else:
                if self.trend_duration[s_id]["direction"] == direction:
                    self.trend_duration[s_id]["count"] += 1
                else:
                    self.trend_duration[s_id] = {"direction": direction, "count": 1}
                
            count = self.trend_duration[s_id]["count"]
            
            # If a trend has been sustained for 3 or more cycles, emit an event
            if direction == "RISING" and count >= 3:
                events.append({"type": "SustainedRise", "sensor": s_id, "duration": count})
            elif direction == "FALLING" and count >= 3:
                events.append({"type": "SustainedFall", "sensor": s_id, "duration": count})
                
        return events

cep_engine = CEPEngine()
