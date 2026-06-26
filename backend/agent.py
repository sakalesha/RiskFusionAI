import os
import json
from groq import Groq
from dotenv import load_dotenv

# Load environment variables from the .env file
load_dotenv()

# Initialize the Groq client if an API key is present
API_KEY = os.environ.get("GROQ_API_KEY")
client = Groq(api_key=API_KEY) if API_KEY else None

_cached_analysis = None
_has_called_api = False

PROMPT_TEMPLATE = """
You are an advanced Industrial Safety AI Agent. Your task is to analyze the current state of an industrial facility, including real-time sensor data and active work permits. 
You must identify any "Compound Risks"—situations where multiple factors (e.g., elevated gas levels + hot work permit) combine to create a critical hazard that individual sensor alarms might miss.

Current State:
{state_json}

Respond ONLY with a valid JSON object in the following format:
{{
  "risk_detected": true/false,
  "risk_level": "none" | "low" | "medium" | "critical",
  "reason": "Explanation of the compound risk detected, or why the state is safe.",
  "recommended_action": "Immediate action to take if risk is detected (e.g., 'Evacuate Zone A', 'Revoke Permit P-101'), or null if safe."
}}
"""

def analyze_state_for_risks(state: dict) -> dict:
    """Analyzes the given state and returns a risk assessment."""
    global _cached_analysis, _has_called_api

    if _has_called_api and _cached_analysis is not None:
        print("Using cached risk analysis...")
        return _cached_analysis

    print("Calling Groq API for risk analysis...")
    state_str = json.dumps(state, indent=2)
    prompt = PROMPT_TEMPLATE.format(state_json=state_str)

    if client:
        try:
            response = client.chat.completions.create(
                model="llama-3.3-70b-versatile",
                response_format={ "type": "json_object" },
                messages=[
                    {"role": "user", "content": prompt}
                ],
                temperature=0.1
            )
            result = json.loads(response.choices[0].message.content)
            _cached_analysis = result
            _has_called_api = True
            print("Successfully received risk analysis from Groq API!")
            return result
        except Exception as e:
            print(f"Error calling Groq API: {e}")
            return _mock_analysis(state)
    else:
        # Fallback to mock analysis if no API key is provided
        return _mock_analysis(state)

def _mock_analysis(state: dict) -> dict:
    """A rule-based fallback to demonstrate the concept without an API key."""
    # Look for hot work in a zone with elevated gas
    hot_work_zones = [p["zone"] for p in state.get("active_permits", []) if p["type"] == "Hot Work"]
    
    for sensor in state.get("sensors", []):
        if sensor["type"].startswith("gas_") and sensor["value"] > (sensor["threshold"] * 0.5):
            if sensor["zone"] in hot_work_zones:
                return {
                    "risk_detected": True,
                    "risk_level": "critical",
                    "reason": f"Mock: Elevated {sensor['type']} detected in {sensor['zone']} where Hot Work is active. Potential explosion hazard.",
                    "recommended_action": f"Immediately halt Hot Work in {sensor['zone']} and evacuate area."
                }
    
    return {
        "risk_detected": False,
        "risk_level": "none",
        "reason": "Mock: All sensor parameters are within safe limits given current operational activities.",
        "recommended_action": None
    }
