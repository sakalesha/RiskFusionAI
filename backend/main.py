from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(
    title="RiskFusion AI API",
    description="Core Engine for Industrial Safety Intelligence",
    version="1.0.0"
)

# Configure CORS so the Next.js frontend can communicate with this API
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # For development only. Restrict this in production.
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

from simulator import simulator

@app.get("/")
def read_root():
    return {"message": "Welcome to RiskFusion AI Core Engine"}

@app.get("/health")
def health_check():
    return {"status": "healthy"}

@app.get("/state")
def get_state():
    """Returns the current simulated state of the industrial plant."""
    return simulator.get_current_state()

from agent import analyze_state_for_risks
from orchestrator import orchestrator
from fastapi import WebSocket, WebSocketDisconnect
import asyncio

@app.get("/analyze")
def analyze_current_state():
    """Analyzes the current state for compound risks using the AI agent."""
    state = simulator.get_current_state()
    analysis = analyze_state_for_risks(state)
    
    # Trigger orchestrator
    actions_triggered = orchestrator.handle_analysis(analysis, state)
    
    return {
        "state": state,
        "analysis": analysis,
        "actions_triggered": actions_triggered
    }

@app.get("/actions")
def get_action_log():
    """Returns the log of triggered emergency actions."""
    return orchestrator.get_action_log()

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    try:
        while True:
            # Get current state
            state = simulator.get_current_state()
            # Analyze
            analysis = analyze_state_for_risks(state)
            # Orchestrate
            actions = orchestrator.handle_analysis(analysis, state)
            
            # Send payload to client
            payload = {
                "state": state,
                "analysis": analysis,
                "recent_actions": actions
            }
            print(f"Pushing state to WebSocket... Risk Detected: {analysis.get('risk_detected')}")
            await websocket.send_json(payload)
            # Push updates every 2 seconds
            await asyncio.sleep(2)
    except WebSocketDisconnect:
        print("Client disconnected from WebSocket")


