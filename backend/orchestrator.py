from typing import Dict, Any, List
import time

class EmergencyOrchestrator:
    def __init__(self):
        self.action_log: List[Dict[str, Any]] = []

    def handle_analysis(self, analysis: Dict[str, Any], state: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Receives the AI risk analysis and the current state.
        If a risk is detected, it generates emergency actions.
        """
        actions = []
        if analysis.get("risk_detected"):
            risk_level = analysis.get("risk_level", "low")
            
            # Basic orchestration logic
            if risk_level in ["medium", "critical"]:
                # Generate system-level actions based on recommended_action
                rec_action = analysis.get("recommended_action")
                
                # We log the triggered actions
                action = {
                    "id": f"ACT-{int(time.time())}",
                    "timestamp": time.time(),
                    "type": "EVACUATION" if "evacuate" in str(rec_action).lower() else "ALERT",
                    "description": rec_action,
                    "status": "triggered"
                }
                actions.append(action)
                self.action_log.append(action)
                
                # Also generate an alert for safety officers
                alert = {
                    "id": f"ALT-{int(time.time())}",
                    "timestamp": time.time(),
                    "type": "CRITICAL_RISK",
                    "message": analysis.get("reason"),
                    "status": "unacknowledged"
                }
                actions.append(alert)
                self.action_log.append(alert)

        return actions

    def get_action_log(self):
        return self.action_log

orchestrator = EmergencyOrchestrator()
