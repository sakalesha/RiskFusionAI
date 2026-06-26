# Hackathon Project Proposal: RiskFusion AI

The problem statement requires us to build an **AI-powered Industrial Safety Intelligence platform** that aggregates siloed data (sensors, permits, CCTV, shift logs) to predict compound risks. Since this is a hackathon, we need a focused, high-impact prototype that demonstrates the core value proposition.

## Proposed Scope (The MVP)
To build a winning prototype, I recommend we focus on these three core pillars:

1. **The Compound Risk Detection Engine (Backend Agent)**
   - Simulates real-time IoT sensor data (e.g., gas levels, temperature, pressure) and work permit statuses.
   - An AI agent continuously monitors this stream to detect dangerous combinations (e.g., elevated gas levels + an active hot work permit nearby).
2. **Real-time Geospatial Safety Dashboard (Frontend)**
   - A dynamic web interface showing a 2D map/layout of the industrial facility.
   - Visualizes live sensor data, active permits, and worker zones.
   - Displays real-time alerts when the Risk Detection Engine flags a compound risk.
3. **Emergency Response Orchestrator**
   - Upon detecting a critical risk, the AI agent autonomously triggers an alert protocol, suggesting immediate actions (e.g., "Evacuate Zone 4", "Shut off valve B").

## Proposed Tech Stack

> [!IMPORTANT]
> Please review the tech stack and confirm if this aligns with your skills or preferences. We can adjust any of these choices before proceeding.

- **Frontend (Web Application)**
  - **Framework:** Next.js (React)
  - **Styling:** Vanilla CSS (for premium, custom design aesthetics)
  - **Mapping/Visuals:** Leaflet.js or generic HTML5 Canvas for the facility layout
- **Backend & AI Engine**
  - **Framework:** FastAPI (Python) - Perfect for real-time data streaming (WebSockets) and AI processing.
  - **AI/LLM:** Google Gemini API (or any preferred LLM) for the agentic decision-making.
  - **Data Simulation:** Python scripts generating mock SCADA and sensor telemetry to feed the dashboard.

## User Review Required

Before we begin generating the codebase, I need your input on the following:

1. **Does this scope sound right for your hackathon timeline?** We can add more features (like a RAG-based compliance auditor) if you want, but this MVP covers the core judging criteria (Innovation, Impact, Tech Excellence).
2. **Are you comfortable with the Next.js + FastAPI tech stack?** 
3. **Do you have a specific design aesthetic in mind?** I will aim for a sleek, dark-mode, high-tech industrial aesthetic.

## Next Steps

Once you approve this plan or provide your preferences, I will:
1. Initialize the Next.js frontend project.
2. Initialize the Python FastAPI backend project.
3. Create a unified `task.md` to track our development progress.
