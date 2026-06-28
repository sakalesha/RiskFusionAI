# RiskFusion AI 🏭

## The Problem Statement
In large-scale industrial facilities (such as oil refineries, chemical plants, and heavy manufacturing), traditional safety systems rely on isolated, single-variable alarms. A gas sensor might detect a "Low" level of flammable gas, which alone isn't enough to trigger a facility-wide evacuation. Simultaneously, a maintenance crew might have an active "Hot Work" permit (welding) in the exact same zone. 

Because these systems (IoT sensors and digital permits) do not communicate, facility managers are blind to **Compound Risks**—situations where two seemingly minor, independent events combine to create a catastrophic hazard (e.g., a welding spark + low-level gas = explosion).

## The Solution
**RiskFusion AI** acts as a centralized safety intelligence layer. It ingests real-time data from disparate facility silos—including live IoT sensor readings and active digital work permits—and continuously feeds this unified state into an advanced Large Language Model (LLM). 

Instead of relying on rigid, hardcoded thresholds, the AI agent evaluates the holistic state of the facility to detect complex, non-linear compound risks. When a critical hazard is detected, the system's Orchestrator automatically triggers precise emergency protocols, such as revoking specific permits or triggering targeted evacuations.

---

## How We Implement the Solution

Our system architecture is split into a real-time Backend Engine and a live Dashboard Frontend, communicating via WebSockets.

### Tech Stack
* **Backend**: FastAPI (Python), WebSockets, Groq API (Llama-3.3-70b-versatile)
* **Frontend**: React (Vite), TypeScript, CSS
* **AI Agent**: Groq's blazing-fast inference allows us to perform complex LLM analysis on continuous, real-time data streams without latency bottlenecks.

### Architecture Workflow
1. **State Simulation**: A background simulator generates live facility data, including gas levels, temperature sensors, pressure readings, and active work permits across different zones.
2. **AI Analysis**: The state is formatted into a structured JSON prompt and sent to the LLM. The AI is specifically instructed to look for compound risks.
3. **Orchestrator**: If the AI detects a risk, the Orchestrator intercepts the analysis and immediately triggers automated emergency actions (e.g., "Halt Hot Work in Zone A").
4. **Real-time Streaming**: A WebSocket connection pushes the latest plant state, the AI's real-time risk assessment, and the Orchestrator's action log directly to the React dashboard.

---

## Technical Implementation Details

### 1. AI Agent (`backend/agent.py`)
The AI engine connects to the **Groq API** using the `llama-3.3-70b-versatile` model. We use structured prompt engineering to enforce a strict JSON response format.
- **Input**: The current facility state (sensors and permits) is serialized to JSON and injected into the prompt context.
- **Output**: The LLM reliably outputs a schema containing `risk_detected` (boolean), `risk_level`, `reason`, and `recommended_action`.
- **Optimization**: To prevent API rate limit exhaustion from the continuous WebSocket loop, the agent includes an intelligent caching mechanism to reuse recent analysis results during rapid polling.

### 2. Facility Simulator (`backend/simulator.py`)
A continuous background simulator mocks a live industrial IoT environment.
- It dynamically generates fluctuating sensor data: **Gas** (ppm), **Temperature** (°C), and **Pressure** (PSI) across various facility zones (e.g., Zone A, Zone B).
- It maintains a registry of active worker permits, randomly simulating high-risk activities like "Hot Work" (welding).

### 3. Safety Orchestrator (`backend/orchestrator.py`)
The Orchestrator acts as the physical "hands" of the system. 
- When the AI returns a `risk_level` of `medium` or `critical`, the Orchestrator parses the response and executes automated fallback logic.
- It logs emergency events and is designed to theoretically interface with real-world ICS/SCADA systems (e.g., shutting down pipelines, sounding alarms, or digitally revoking permits).

### 4. Asynchronous WebSocket Engine (`backend/main.py`)
FastAPI handles the high-throughput communication bridge.
- An asynchronous `while True` loop continually polls the simulator, requests AI analysis, and processes orchestrator actions.
- The aggregated payload is pushed to all connected clients via a WebSocket (`/ws`) every 2 seconds, enabling ultra-low latency frontend updates.

### 5. Live React Dashboard (`frontend/src/`)
A responsive Single Page Application built with React, TypeScript, and Vite.
- Connects to the FastAPI WebSocket on component mount.
- Utilizes React state management to instantly reflect changes in facility sensor readings, display the AI's real-time thought process, and show the log of triggered emergency actions.

---

## Running Locally

**1. Clone the repository**
```bash
git clone https://github.com/sakalesha/RiskFusionAI.git
cd RiskFusionAI
```

**2. Backend Setup**
```bash
cd backend
python -m venv venv
venv\Scripts\activate   # On Windows
pip install -r requirements.txt
```
*Create a `.env` file in the `backend` directory and add your Groq API key:*
```env
GROQ_API_KEY=gsk_your_api_key_here
```
*Run the FastAPI server:*
```bash
uvicorn main:app --reload
```

**3. Frontend Setup**
```bash
cd frontend
npm install
npm run dev
```
