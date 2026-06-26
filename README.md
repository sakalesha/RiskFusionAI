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
