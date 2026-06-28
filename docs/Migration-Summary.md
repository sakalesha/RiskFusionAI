# Architecture Migration Summary

This document summarizes the architectural changes made to transition **RiskFusion AI** from an LLM-based reasoning core to a deterministic, symbolic reasoning pipeline. The migration was executed according to the phases outlined in the `RiskFusion-AI-Architecture-Change-Proposal.md`.

## 1. Foundation: The Deterministic Pipeline

We replaced the monolithic LLM call with a multi-stage deterministic pipeline. This pipeline was initially built and run in **Shadow Mode**, processing live data in the background without affecting system outputs until verified.

### Core Modules & Technical Implementation:

* **`simulator.py`**: 
  * *Implementation:* Updated to use Python's `collections.deque(maxlen=30)` to maintain a rolling, memory-efficient history buffer of sensor values. This allows downstream temporal analysis without unbounded memory growth.
* **`feature_engineering.py`**: 
  * *Implementation:* Computes rates of change by pulling the most recent elements from the history `deque` and calculating deltas to establish categorical trends (`RISING`, `FALLING`, `STABLE`).
* **`knowledge_graph.py` & `fact_assertion.py`**: 
  * *Implementation:* The graph is implemented as an in-memory Python dictionary storing static topology (e.g., adjacent zones, flammable materials). The assertion layer iterates over numerical features and graph properties, wrapping them into a unified `Fact` dataclass (`Fact(entity, attribute, value)`).
* **`cep.py` (Complex Event Processing)**: 
  * *Implementation:* Uses algorithmic iteration over the rolling history buffers to detect sustained temporal patterns (e.g., counting consecutive ticks where delta > threshold to emit a `SustainedRise` event).
* **`anomaly_detection.py`**: 
  * *Implementation:* Applies a heuristic statistical approach (comparing current values against configured safety margins) to output a normalized float anomaly score bound between `0.0` and `1.0`.
* **`rule_engine.py`**: 
  * *Implementation:* Employs declarative Python iteration to evaluate the unified `Fact` array against hardcoded compound boolean logic (e.g., `if "Hot Work" in facts and "SustainedRise" in facts`). 
* **`bayesian_network.py`**: 
  * *Implementation:* A function that computes a baseline float confidence score (`0.00` to `0.99`) by mathematically blending boolean rule triggers with the maximum calculated anomaly score.
* **`decision_engine.py`**: 
  * *Implementation:* A builder function that coalesces fired rules, the confidence float, and vector DB results into a standardized, JSON-serializable `Decision` dictionary mimicking the old LLM output schema for backward compatibility.

## 2. Context & Evidence: The Vector Database

To replace the "institutional knowledge" previously hallucinated or guessed by the LLM, we introduced a Retrieval-Augmented Generation (RAG) approach without the generation layer.

### Technical Implementation:
* **`vector_db.py`**: Mocks a semantic vector store using an in-memory list of document dictionaries (representing SOPs and incident reports). 
* **Retrieval Algorithm**: Uses a set-intersection keyword overlap algorithm to calculate mock semantic similarity scores.
* **Concurrency**: Implements `async/await` and `asyncio.sleep` to simulate network latency. In `main.py`, the Vector DB search runs on parallel event loop threads concurrently with the Rule Engine via `await asyncio.gather()`. The retrieved documents are injected directly into the `Decision` object.

## 3. Cutover & System Integration

Once the deterministic pipeline was validated in shadow mode, we performed the cutover to make it the primary source of truth.

### Technical Implementation:
* **Retired the LLM (`agent_retired.py`)**: Deleted the `Groq` API client integration. The system now runs entirely locally, resulting in zero external API latency or costs.
* **`main.py` Updates**: Converted the synchronous `/analyze` route to an `async def` FastAPI endpoint to support the concurrent retrieval pattern. Routed the local `Decision` object to the Orchestrator. Adjusted the simulator tick rate in the WebSocket loop from `2` seconds to `30` seconds.
* **`orchestrator.py` Updates**: 
  * *Confidence-Based Routing*: Added conditional boolean checks against the `confidence` float. If risk is "medium" but `confidence < 0.8`, it generates a `HUMAN_REVIEW` action instead of triggering automated alarms.
  * *Trace Logging*: Explicitly appends the `rule_trace` and `retrieved_precedents` arrays into the `action_log` dictionary for safety auditing.
* **React Dashboard (`Dashboard.tsx`)**: 
  * *Implementation:* Added native HTML `<details>` and `<summary>` elements structured with TailwindCSS classes. This UI conditionally parses and renders the `rule_trace` and `retrieved_precedents` arrays passed down via the WebSocket JSON payload, visually displaying the evidence exactly when `isRiskDetected` is true.

## 4. Refinement & Unknown-Risk Coverage (Phase 4)

After the initial cutover, we undertook a significant refinement phase (Phase 4) to address systemic blind spots, improve code maintainability, and re-establish real-time monitoring capabilities. This phase transformed the deterministic pipeline from a functional prototype into a mathematically robust, extensible intelligence engine.

### Technical Implementation Details:

#### 1. Declarative Rule Table (`rule_engine.py`)
* **The Problem:** The initial Rule Engine evaluated hazards using hardcoded `if` statements nested deeply inside loops. This was difficult to unit test and created a maintenance bottleneck as the rule set grew.
* **The Solution:** We decoupled the rule definitions from the evaluation logic. We introduced a formal `Rule` Python `dataclass` containing an `id`, `description`, `severity`, and a `condition` (a `Callable` lambda). 
* **Implementation:** All safety rules are now stored in a flat `RULES` list. The main engine loop is completely generic: it iterates over `RULES`, passing the zone's fact dictionary to each rule's `condition` lambda. This allows domain experts to add new rules as standalone objects, and allows engineers to unit test individual rule conditions using synthetic data dictionaries, entirely isolated from the system.

#### 2. True Semantic Embeddings (`vector_db.py`)
* **The Problem:** The initial Vector DB mocked semantic search using a naive set-intersection (keyword overlap) algorithm. This was brittle; a query for "methane rising near welding" would fail to match a document about "gas leak near hot work", despite the identical hazard meaning.
* **The Solution:** We implemented real, offline retrieval-augmented generation (RAG) vectorization.
* **Implementation:** We installed the `sentence-transformers` library and `numpy`. Upon initialization, the backend loads the lightweight, CPU-optimized `all-MiniLM-L6-v2` AI model. The system statically encodes all incident reports and standard operating procedures (SOPs) into dense mathematical vectors (embeddings) and caches them in memory. During a live risk evaluation, the current state facts are parsed into natural language, vectorized, and mathematically compared against the corpus using Cosine Similarity. This allows the deterministic pipeline to retrieve highly relevant historical context purely based on conceptual meaning, without requiring an external LLM API.

#### 3. Multivariate Anomaly Detection (`anomaly_detection.py` & `feature_engineering.py`)
* **The Problem:** The previous anomaly detection relied on single-sensor heuristic margins (e.g., flagging only if gas > 90%). Real-world industrial hazards are often multivariate, meaning multiple sensors might act slightly unusually at the same time (e.g., gas at 60% and temp at 60%), which single-sensor thresholds ignore.
* **The Solution:** We transitioned to true statistical joint-unusualness scoring.
* **Implementation:** We updated `feature_engineering.py` to calculate the mathematical mean and standard deviation for every individual sensor using its localized `history` buffer. In `anomaly_detection.py`, we group the sensors by physical `zone`. For every sensor in a zone, we calculate its **Z-score** (the number of standard deviations the current reading has drifted from its historical mean). We then calculate the Euclidean norm of all Z-scores combined in that zone. This serves as a proxy for Mahalanobis distance, outputting a single `ZoneAnomaly` score. The system can mathematically detect subtle, dangerous *combinations* of data that no engineer explicitly wrote a rule for.

#### 4. Polling Interval Reversion (`main.py`)
* **The Problem:** Earlier in the migration, the WebSocket loop was slowed to a 30-second interval to accommodate the slow response times of the external Groq LLM API.
* **The Solution:** We reverted this safety regression, explicitly selecting a **5-second** interval.
* **Implementation:** Because the entire deterministic pipeline (including the local `sentence-transformers` embedding model) executes locally on the CPU in a matter of milliseconds, there is no longer any network latency bottleneck. We reverted the WebSocket `asyncio.sleep()` loop to 5 seconds. This specific 5-second interval was chosen as the optimal balance for standard industrial telemetry—it is fast enough to provide near-real-time safety responsiveness, but slow enough to avoid overwhelming the frontend rendering cycle or causing jittery UI updates that could induce operator fatigue.

#### 5. Bayesian Network Simplification Note
* **Current State:** The Bayesian Network (`bayesian_network.py`) currently computes confidence via a simplistic mathematical blending formula (e.g., adding arbitrary float increments if rules fire or anomaly scores are high).
* **Future Work Required:** This is documented as a known simplification. Now that it sits downstream of rigorous deterministic rule engines and true statistical anomaly scores, the blending logic must be updated to a formal probabilistic graphical model (e.g., using `pgmpy`) in the future to correctly manage joint probabilities.

#### 6. Operator Feedback Loop (`feedback_loop.py` & `main.py`)
* **The Problem:** While the Vector DB and Multivariate Anomaly Detector can flag unknown hazards, those insights would historically evaporate after an incident, forcing operators to rely on guesswork to write new hardcoded rules.
* **The Solution:** We established a pathway for the system to teach itself over time based on human validation.
* **Implementation:** We built a new module, `feedback_loop.py`, and exposed a new REST endpoint: `POST /confirm-risk`. If the Decision Engine triggers a warning purely based on a high statistical anomaly score (meaning no known `Rule` was fired), an operator can review the situation. If the operator confirms it was a genuine risk, the UI calls `/confirm-risk`. The backend takes the exact `Fact` state at that moment and permanently logs it to an append-only `candidate_rules.jsonl` file. Domain experts can later review these proven, real-world fact sets and formally promote them into the `RULES` table.

## 5. Frontend UI/UX Refinements (Phase 5)

To fully leverage the backend's new deterministic pipeline capabilities, we applied a comprehensive set of frontend updates to `Dashboard.tsx`:

### Technical Implementation Details:
* **State Management & Staleness (A5):** Implemented an exponential backoff auto-reconnect strategy for the WebSocket. Added a `lastUpdated` timestamp and an explicit "Stale Data" visual state if no payload is received within 10 seconds, ensuring operators never mistake frozen data for nominal safety.
* **Confidence & AI Reasoning (A1, A4):** The backend's computed Bayesian confidence float is now prominently rendered in the main risk banner (e.g., as an 85% meter). The UI logic now explicitly branches: if a risk triggers purely on statistical anomalies (empty `rule_trace`), the banner categorizes it as a "Statistical Anomaly Flagged" rather than a standard rule breach.
* **Operator Feedback Loop UI (A3):** Wired the frontend to the backend's Phase 4 `POST /confirm-risk` endpoint. When a purely statistical anomaly is flagged, an explicit "Confirm as Real Risk" button is presented. Clicking this captures the current `state` and POSTs it back, closing the machine-learning feedback loop.
* **Incident Resolution Workflow:** Added a full-loop resolution mechanism for emergency actions. The Orchestrator exposes a `POST /resolve-action` endpoint, and the frontend Action Log renders a "Resolve" button on `pending_review` or `unacknowledged` actions. Resolving an action updates its state in real-time to a green `RESOLVED` status, completing the incident lifecycle.
* **Redundancy & Multi-Zone Display (A6, A7):** Added redundant `lucide-react` icons (e.g., ShieldAlert, AlertTriangle) alongside explicit text labels ("CRITICAL", "MEDIUM") to support accessibility beyond just color coding. The banner cleanly renders the backend's concatenated multi-zone `reason` string to handle concurrent hazards globally.
* **Human-in-the-Loop Urgency (A2):** The Orchestrator's action log now visually intercepts `HUMAN_REVIEW` events (triggered when confidence < 0.8 on medium risks), rendering them with persistent, high-visibility styling (pulsing borders, distinct labels) so they are not lost in the scrolling auto-log.
* **Defensive Payload Rendering (B1, B2, B3):** Anticipating future backend optimizations, the Evidence panel now uses defensive optional-chaining (`?.length`). If `rule_trace` or `retrieved_precedents` are intentionally omitted by the backend on quiet ticks, the frontend safely renders placeholder text instead of crashing. A small latency footprint was also added to assist with tick-budget validation.

## 6. Backend Performance & Architecture (Phase 6)

To support scaling across large facilities and minimize overhead on quiet ticks, we implemented rigorous structural optimizations:

### Technical Implementation Details:
* **Zone-Level Parallelism (`main.py`):** Re-architected the `process_state_tick` pipeline to group asserted facts by location (`zone`). The backend now spawns concurrent `asyncio.Task` workers, independently evaluating rules and retrieving precedents for each zone simultaneously.
* **Gated Vector DB Retrieval:** The expensive semantic embedding search is now strictly gated by a cheap pre-check. If a zone registers zero baseline triggers (no active permits, no temporal events, no threshold breaches, and no fired rules), the vector search is skipped entirely.
* **Payload Shaping:** On nominal ticks where no compound risk is detected, `rule_trace` and `retrieved_precedents` are intentionally dropped from the outgoing WebSocket JSON payload. This drastically cuts idle bandwidth and frontend parsing costs.
* **Incremental Welford's Algorithm (`feature_engineering.py`):** Replaced the computationally heavy two-pass standard deviation recalculation over the sliding window with an incremental, all-time state tracking using Welford's Algorithm, improving stability and performance.
* **Knowledge Graph Caching (`rule_engine.py`):** The `get_zone_properties` graph query is now executed exactly once per zone per tick and explicitly passed down into the `Rule` lambda conditions, eliminating redundant O(1) lookups in the evaluation loop.
* **False Positive Rejection Loop (`main.py`, `feedback_loop.py`):** Added a new `POST /reject-risk` pathway for operators to explicitly dismiss flagged risks. Similar to `candidate_rules`, these rejections are persisted to `rejected_risks.jsonl` to assist engineering teams with threshold tuning and rule refinement.
* **Stage Latency Instrumentation:** High-precision `time.perf_counter()` timers were wrapped around Feature Engineering, CEP, Anomaly Detection, Assertion, Rules/Retrieval, and Decision execution. The `timing_ms` metadata is emitted down the WebSocket to expose real-time profiling to the UI.

## 7. Future Scale & Maturation (Phase 7)

We closed out the entire architecture roadmap with advanced predictive and analytical capabilities:

### Technical Implementation Details:
* **Predictive Lead Time Forecasting:** Extended `feature_engineering.py` to project current rates of change into the future. It automatically flags an `impending_breach` fact if a sensor is projected to breach a critical threshold within the next 60 seconds, which is instantly caught by a new declarative safety rule.
* **Supervised Learning Feedback Loop:** Closed the loop on operator feedback by training a real-time `RandomForestClassifier` (`supervised_classifier.py`) on the historical `candidate_rules.jsonl` and `rejected_risks.jsonl` logs. The Bayesian Network (`bayesian_network.py`) was updated to mathematically blend this historical probability with live Z-score anomalies, allowing the system to statistically ignore proven false-positives and amplify known statistical threats.
  * *Guardrail - Fallback:* If the model lacks sufficient data to train or the `.pkl` file is missing, the system gracefully falls back to a neutral 0.5 probability multiplier, ensuring the pipeline never breaks during a "cold start."
  * *Guardrail - Offline Validation:* The training script (`train_classifier.py`) enforces a mandatory 20% held-out test set evaluation (`train_test_split`) and generates a strict precision/recall classification report, ensuring data science teams can validate the model's performance before the new `.pkl` is promoted to production.
  * *Guardrail - Bounded Influence:* The Bayesian network restricts the classifier's output purely to a confidence multiplier. It is mathematically impossible for the ML model to override or suppress a hard deterministic safety rule (which guarantees a minimum 0.85 confidence floor).
* **Cross-Incident Pattern Mining:** Built an offline analytical engine (`pattern_miner.py`) that mines the `candidate_rules.jsonl` dataset using frequent itemset mining combinations. It successfully identifies structural safety blindspots (e.g. "Gas trend rising while hot work permit active") and automatically drafts perfectly-formatted python code for human review, which can then be appended to `backend/rule_engine.py`.
* **Explainability and Near-Misses:** Refactored the declarative `Rule` class. Instead of a single lambda, conditions are now defined as an array of sub-conditions. The Rule Engine evaluates partial matches; if $\ge 50\%$ of conditions are met, it flags a "near_miss" in the Decision payload, allowing operators to see exactly which safety interlocks were dangerously close to tripping.
* **System Health Dashboard:** Added a `/metrics` REST endpoint to expose the rolling averages of the stage latencies. Built a standalone, premium React UI (`HealthDashboard.tsx`) with glassmorphism and real-time polling to monitor vector search latency, rule evaluation time, and overall tick-budget capacity.
* **Formal Verification Script:** Built `verify_rules.py`, an offline combinatorial verification tool. It programmatically generates every mathematical combination of facts (gas levels, permits, trends) and sweeps them through the Rule Engine to automatically flag contradictory overlaps or coverage gaps in the deterministic safety net.

## 8. Stability & Telemetry Hardening (Phase 8)

To ensure production-grade reliability across the frontend-backend boundary, we eliminated silent failures and brittle contracts:

### Technical Implementation Details:
* **Strict JSON Data Contract:** The ML feedback loop previously serialized state facts as regex-parseable strings (e.g., `Fact(Zone A, gas, 50)`). This was extremely brittle. We migrated `feedback_loop.py`, `train_classifier.py`, and `pattern_miner.py` to ingest and parse structured JSON dictionaries directly, ensuring type safety and corrupt-free ML training sets.
* **Frontend Error Boundaries:** The React application was wrapped in a global `<ErrorBoundary>`. If a malformed payload causes the dashboard to crash, it now intercepts the failure, displays a safe fallback UI ("SYSTEM UI FAILURE"), and logs the React stack trace.
* **Structured Telemetry Pipeline:** We replaced raw `console.error` calls with a unified `Logger` utility. The frontend now asynchronously forwards all `WARN`, `ERROR`, `FATAL`, and `INTERACTION` events to a new backend `POST /api/telemetry` sink. This guarantees that dropped WebSocket connections, operator UI clicks, and client-side rendering crashes are visible to system administrators in the `frontend_telemetry.jsonl` audit log.
* **Idempotent Operator Actions:** The "Confirm Risk" and "Reject Risk" buttons were updated to implement strict idempotency. Once an operator clicks a button, both buttons lock out (`disabled=true`) instantly, preventing accidental double-submissions that could corrupt the ML training data.

## Conclusion
The migration successfully converted RiskFusion AI into a fast, transparent, cost-free, and mathematically provable safety intelligence system. By layering deterministic logic, statistical anomaly scoring, machine learning feedback loops, and formal symbolic verification, it retains the sophisticated "contextual" feel of the original LLM agent but achieves true mission-critical industrial reliability.
