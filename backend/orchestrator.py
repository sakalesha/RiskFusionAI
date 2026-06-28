from typing import Dict, Any, List
import time

class EmergencyOrchestrator:
    def __init__(self):
        self.action_log: List[Dict[str, Any]] = []

    def handle_analysis(self, analysis: Dict[str, Any], state: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Receives the AI risk analysis and the current state.
        If a risk is detected, it generates emergency actions based on risk level and confidence.
        """
        actions = []
        if analysis.get("risk_detected"):
            risk_level = analysis.get("risk_level", "low")
            confidence = analysis.get("confidence", 1.0)
            
            # Confidence-based routing
            if risk_level == "medium" and confidence < 0.8:
                action = {
                    "id": f"REV-{int(time.time())}",
                    "timestamp": time.time(),
                    "type": "HUMAN_REVIEW",
                    "description": "Medium risk with low confidence. Sent for manual review.",
                    "status": "pending_review",
                    "rule_trace": analysis.get("rule_trace", []),
                    "retrieved_precedents": analysis.get("retrieved_precedents", [])
                }
                actions.append(action)
                self.action_log.append(action)
                
            elif risk_level in ["medium", "critical"]:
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
                    "type": "CRITICAL_RISK" if risk_level == "critical" else "MEDIUM_RISK",
                    "message": analysis.get("reason"),
                    "status": "unacknowledged",
                    "rule_trace": analysis.get("rule_trace", []),
                    "retrieved_precedents": analysis.get("retrieved_precedents", [])
                }
                actions.append(alert)
                self.action_log.append(alert)

                # NEW FEATURE: Warn adjacent zones
                from knowledge_graph import knowledge_graph
                affected_zones = analysis.get("affected_zones", [])
                warned_adjacent = set()
                adjacent_warnings = []
                
                for zone in affected_zones:
                    adjacent_zones = knowledge_graph.get_adjacent_zones(zone)
                    for adj in adjacent_zones:
                        if adj not in affected_zones and adj not in warned_adjacent:
                            warned_adjacent.add(adj)
                            adjacent_warnings.append({"zone": adj, "level": "precautionary"})
                            adj_action = {
                                "id": f"PRE-{int(time.time() * 1000)}", # ensure unique ID
                                "timestamp": time.time(),
                                "type": "PRECAUTIONARY_ALERT",
                                "message": f"Precautionary Warning: {risk_level.upper()} risk detected in adjacent {zone}.",
                                "status": "triggered"
                            }
                            actions.append(adj_action)
                            self.action_log.append(adj_action)
                            
                if adjacent_warnings:
                    analysis["adjacent_warnings"] = adjacent_warnings

        return actions

    def get_action_log(self):
        return self.action_log

    def resolve_action(self, action_id: str) -> bool:
        """Marks a pending action or alert as resolved by an operator."""
        for action in reversed(self.action_log):
            if action["id"] == action_id:
                action["status"] = "resolved"
                action["resolved_at"] = time.time()
                return True
        return False

orchestrator = EmergencyOrchestrator()
