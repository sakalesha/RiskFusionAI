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
from feature_engineering import compute_features
from cep import cep_engine
from anomaly_detection import detect_anomalies
from fact_assertion import assert_facts
from rule_engine import rule_engine
from bayesian_network import calculate_confidence
from decision_engine import build_decision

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

from orchestrator import orchestrator
from fastapi import WebSocket, WebSocketDisconnect
import asyncio

import time
from vector_db import vector_db
from collections import deque
import statistics

# Global metrics store
latency_history = {
    "feature_engineering_ms": deque(maxlen=100),
    "cep_ms": deque(maxlen=100),
    "anomaly_detection_ms": deque(maxlen=100),
    "fact_assertion_ms": deque(maxlen=100),
    "parallel_rules_and_retrieval_ms": deque(maxlen=100),
    "decision_engine_ms": deque(maxlen=100),
    "total_tick_ms": deque(maxlen=100)
}

async def process_state_tick(state):
    timing = {}
    
    t0 = time.perf_counter()
    features = compute_features(state)
    timing["feature_engineering_ms"] = round((time.perf_counter() - t0) * 1000, 2)
    
    t0 = time.perf_counter()
    events = cep_engine.process(features)
    timing["cep_ms"] = round((time.perf_counter() - t0) * 1000, 2)
    
    t0 = time.perf_counter()
    anomalies = detect_anomalies(features)
    timing["anomaly_detection_ms"] = round((time.perf_counter() - t0) * 1000, 2)
    
    t0 = time.perf_counter()
    facts = assert_facts(state, features, events, anomalies)
    timing["fact_assertion_ms"] = round((time.perf_counter() - t0) * 1000, 2)
    
    t0 = time.perf_counter()
    
    # Group facts by zone for zone-level parallelism
    zone_facts = {}
    for f in facts:
        if f.entity not in zone_facts:
            zone_facts[f.entity] = []
        zone_facts[f.entity].append(f)
        
    async def process_zone(zone, z_facts):
        rules, near_misses = rule_engine.evaluate(z_facts)
        
        # Cheap pre-check for vector DB gating
        has_trigger = bool(rules)
        for fact in z_facts:
            if fact.attribute in ["has_active_permit", "temporal_event", "anomaly_score"]:
                has_trigger = True
                break
            if fact.attribute.endswith("_is_above_threshold") and fact.value is True:
                has_trigger = True
                break
                
        if has_trigger:
            precedents = await vector_db.search(z_facts)
        else:
            precedents = None
            
        return rules, near_misses, precedents

    tasks = [process_zone(z, zf) for z, zf in zone_facts.items()]
    results = await asyncio.gather(*tasks) if tasks else []
    
    all_fired_rules = []
    all_near_misses = []
    all_precedents = []
    skipped_retrieval = True
    
    for r, nm, p in results:
        all_fired_rules.extend(r)
        all_near_misses.extend(nm)
        if p is not None:
            all_precedents.extend(p)
            skipped_retrieval = False

    timing["parallel_rules_and_retrieval_ms"] = round((time.perf_counter() - t0) * 1000, 2)
    
    t0 = time.perf_counter()
    confidence = calculate_confidence(all_fired_rules, anomalies, facts)
    decision = build_decision(all_fired_rules, confidence, all_precedents, anomalies)
    if all_near_misses:
        decision["near_misses"] = all_near_misses
    
    # Payload Shape Changes
    if not decision.get("risk_detected"):
        decision.pop("rule_trace", None)
        decision.pop("retrieved_precedents", None)
    else:
        if skipped_retrieval:
            decision.pop("retrieved_precedents", None)
            
    timing["decision_engine_ms"] = round((time.perf_counter() - t0) * 1000, 2)
    
    # Calculate total
    timing["total_tick_ms"] = round(sum(timing.values()), 2)
    
    # Store metrics
    for k, v in timing.items():
        if k in latency_history:
            latency_history[k].append(v)
    
    analysis = decision
    actions = orchestrator.handle_analysis(analysis, state)
    
    return analysis, actions, timing

@app.get("/metrics")
def get_metrics():
    """Returns average latency metrics for the health dashboard."""
    metrics = {}
    for k, v in latency_history.items():
        if v:
            metrics[k] = round(statistics.mean(v), 2)
        else:
            metrics[k] = 0.0
    return {"latency": metrics, "throughput": len(latency_history["total_tick_ms"])}

@app.get("/analyze")
async def analyze_current_state():
    """Analyzes the current state for compound risks using the AI agent."""
    state = simulator.get_current_state()
    analysis, actions_triggered, timing = await process_state_tick(state)
    
    if analysis.get("risk_detected"):
        print(f"(HTTP) >>> RISK DETECTED: Risk={analysis['risk_level']}, Confidence={analysis['confidence']}")
        
    return {
        "state": state,
        "analysis": analysis,
        "actions_triggered": actions_triggered,
        "timing_ms": timing
    }

@app.get("/actions")
def get_action_log():
    """Returns the log of triggered emergency actions."""
    return orchestrator.get_action_log()

from pydantic import BaseModel
from feedback_loop import log_candidate_rule, log_rejected_risk

class FeedbackRequest(BaseModel):
    decision: dict
    facts: list
    confirmed: bool

@app.post("/confirm-risk")
async def confirm_risk(req: FeedbackRequest):
    """
    Operator feedback loop. If a statistical anomaly is confirmed as a real risk,
    log the facts as a candidate rule for domain experts to review.
    """
    log_candidate_rule(req.decision, req.facts, req.confirmed)
    return {"status": "Candidate rule logged successfully"}

@app.post("/reject-risk")
async def reject_risk(req: FeedbackRequest):
    """
    Operator feedback loop for false positives. Logs the decision and facts
    when an operator explicitly rejects a flagged risk.
    """
    log_rejected_risk(req.decision, req.facts)
    return {"status": "Rejected risk logged successfully"}

class ResolveActionRequest(BaseModel):
    action_id: str

@app.post("/resolve-action")
async def resolve_action(req: ResolveActionRequest):
    """Marks a pending orchestrator action as resolved by an operator."""
    success = orchestrator.resolve_action(req.action_id)
    if success:
        return {"status": "Action resolved"}
    return {"status": "Action not found or already resolved"}, 404

@app.post("/api/simulation/pause")
async def pause_simulation():
    simulator.pause()
    return {"status": "paused"}

@app.post("/api/simulation/resume")
async def resume_simulation():
    simulator.resume()
    return {"status": "resumed"}

@app.post("/api/simulation/reset")
async def reset_simulation():
    simulator.reset_to_nominal()
    return {"status": "reset_to_nominal"}

@app.post("/api/simulation/inject/leak")
async def inject_leak():
    simulator.inject_gas_leak()
    return {"status": "leak_injected"}

@app.post("/api/simulation/inject/permit")
async def inject_permit():
    simulator.inject_permit_violation()
    return {"status": "permit_injected"}

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    last_analysis = None
    last_actions = []
    last_timing = {}
    try:
        while True:
            # Get current state
            state = simulator.get_current_state()
            
            # Process tick only if not paused
            if not state.get("is_paused") or last_analysis is None:
                analysis, actions, timing = await process_state_tick(state)
                last_analysis, last_actions, last_timing = analysis, actions, timing
            else:
                analysis, actions, timing = last_analysis, last_actions, last_timing
            
            if analysis.get("risk_detected") and not state.get("is_paused"):
                print(f"(WS) >>> RISK DETECTED: Risk={analysis['risk_level']}, Confidence={analysis['confidence']}")
            
            # Send payload to client
            payload = {
                "state": state,
                "analysis": analysis,
                "recent_actions": actions,
                "timing_ms": timing
            }
            if not state.get("is_paused"):
                print(f"Pushing state to WebSocket... Risk Detected: {analysis.get('risk_detected')}")
            await websocket.send_json(payload)
            # Push updates every 5 seconds
            await asyncio.sleep(5)
    except WebSocketDisconnect:
        print("Client disconnected from WebSocket")

# Phase 1: Telemetry Sink
class TelemetryPayload(BaseModel):
    level: str
    message: str
    timestamp: str
    context: dict | None = None
    stack_trace: str | None = None

import json

@app.post("/api/telemetry")
async def log_telemetry(payload: TelemetryPayload):
    """
    Sink for frontend telemetry, capturing UI crashes, latency, and interaction events.
    """
    telemetry_file = "frontend_telemetry.jsonl"
    record = payload.model_dump()
    
    with open(telemetry_file, "a") as f:
        f.write(json.dumps(record) + "\n")
        
    # Also log to standard output for visibility in terminal
    if payload.level in ["ERROR", "FATAL"]:
        print(f"(TELEMETRY ERROR) {payload.message} - {payload.context or ''}")
        if payload.stack_trace:
            print(f"Stack Trace:\n{payload.stack_trace}")
    else:
        print(f"(TELEMETRY {payload.level}) {payload.message} - {payload.context or ''}")
        
    return {"status": "logged"}


