# Frontend Design & Architecture

This document outlines the architecture, technology stack, and user experience design for the **RiskFusion AI** React frontend.

## 1. Technology Stack

The frontend is a modern Single Page Application (SPA) built for high performance and real-time data visualization.

*   **Core Framework:** React 19 with TypeScript, scaffolded using Vite (`@vitejs/plugin-react`).
*   **Styling:** TailwindCSS v4. We utilize a utility-first approach to create a highly responsive, custom dark-mode theme without relying on heavy UI component libraries.
*   **Icons:** `lucide-react` for clean, consistent SVG iconography (e.g., `AlertTriangle`, `CheckCircle`, `Activity`).
*   **Geospatial Visualization:** `leaflet` and `react-leaflet` to render the interactive industrial plant map, overlaying live sensor data and zones.

## 2. Real-Time Data Architecture

The frontend is completely decoupled from the backend logic, acting as a dumb terminal that visualizes the state computed by the Python backend.

### WebSocket Integration
The core data bridge is a native WebSocket connection established in `Dashboard.tsx`.
*   **Connection String:** `ws://localhost:8000/ws`
*   **Frequency:** The backend pushes a new JSON payload every 5 seconds (driven by the backend's internal loop).
*   **Payload Structure:** The frontend expects a unified JSON object containing three primary keys:
    ```json
    {
      "state": { "sensors": [...], "active_permits": [...] },
      "analysis": { "risk_detected": bool, "risk_level": "str", "reason": "str", "rule_trace": [...], "retrieved_precedents": [...] },
      "recent_actions": [...]
    }
    ```

## 3. UI / UX Design Philosophy

The interface is designed for Industrial Safety Operators. It prioritizes clarity, immediate visual hierarchy of threats, and an "audit trail" for AI decisions.

### Aesthetics
*   **Dark Mode Native:** Deep slate backgrounds (`bg-slate-950`) reduce eye strain in control room environments.
*   **Glassmorphism:** We use semi-transparent backgrounds with backdrop blurs (`backdrop-blur-sm`, `bg-slate-900/40`) to create a sense of depth and modernity.
*   **Dynamic Color Coding:** 
    *   *Nominal State:* Emerald greens (`text-emerald-400`, `bg-emerald-950/20`) indicate safety.
    *   *Risk State:* Pulsing rose and amber colors (`text-rose-500`, `shadow-[0_0_30px_rgba(225,29,72,0.15)]`) immediately draw attention during a hazard.

## 4. Core Layout & Components

The dashboard is structured in a responsive CSS Grid (`grid-cols-1 lg:grid-cols-3`).

### Left Column: The AI Intelligence Panel
1.  **AI Risk Analysis Banner:** Conditionally renders based on `analysis.risk_detected`. It transitions smoothly from a green "All Systems Nominal" state to a high-alert red state, displaying the `analysis.reason` and `analysis.recommended_action`.
2.  **Evidence & Trace Data (The Audit Trail):** A collapsable HTML `<details>` element that only appears when a risk is detected. It renders the `rule_trace` (which rules fired and what facts matched) and the `retrieved_precedents` (historical incident reports from the Vector DB). This is crucial for operator trust.
3.  **Live Sensor Telemetry:** A list rendering the raw incoming data from `state.sensors`, showing current values against thresholds.

### Right Column: Geospatial & Actions
1.  **MapComponent:** A Leaflet-powered interactive map (`h-[500px]`) showing the physical layout of the industrial zones (e.g., "Zone A: Furnace").
2.  **Active Work Permits Overlay:** An absolutely positioned floating panel over the map that lists current human activity (e.g., "Hot Work (3 workers)").
3.  **Orchestrator Action Log:** A scrolling list of actions (e.g., `HUMAN_REVIEW`, `ALARM`) emitted by the backend Orchestrator, complete with timestamps.

## 5. Development & Build

*   **Development Server:** Run `npm run dev` in the `frontend/` directory to start the Vite HMR server on port 5173.
*   **Production Build:** Run `npm run build` to compile the TypeScript (`tsc -b`) and bundle the assets via Vite.
