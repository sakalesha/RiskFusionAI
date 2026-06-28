# Architecture Migration Checklist

This checklist tracks the implementation of the changes proposed in `RiskFusion-AI-Architecture-Change-Proposal.md`.

## Phase 1: Foundation (Shadow Mode)
- [x] **Step 1: Extend `simulator.py`**
  - [x] Add rolling history buffer (deque storing last 30–60 readings per sensor).
  - [x] Update output payload to include snapshot + short rolling history.
- [x] **Step 2: Introduce Feature Engineering Layer**
  - [x] Create module to convert raw sensor readings + rolling history into derived signals (rate-of-change, sustained-direction flags).
  - [x] Run alongside the existing `agent.py` call (not wired into decisions yet).
- [x] **Step 3: Introduce Fact Assertion Layer & Knowledge Graph**
  - [x] Build static topology graph (zones, equipment, adjacency).
  - [x] Implement fact-conversion logic.
  - [x] Validate graph queries independently.
- [x] **Step 4: Introduce CEP & Anomaly Detection**
  - [x] Create CEP module to detect temporal patterns over live streams.
  - [x] Create Anomaly Detection module for statistical anomalies.
  - [x] Wire to consume Feature Engineering output.
- [x] **Step 5: Introduce Rule Engine**
  - [x] Author initial rule set for known compound-risk patterns.
  - [x] Run in shadow mode alongside live LLM path, logging both outputs for comparison.
- [x] **Step 6: Introduce Bayesian Network & Decision Engine**
  - [x] Wire rule-firing output and anomaly scores into Bayesian Network.
  - [x] Wire Bayesian Network into Decision Engine to produce structured decision object.
  - [x] Continue shadow-mode validation.

## Phase 2: Evidence & Context
- [x] **Step 7: Introduce Vector Database & Semantic Search**
  - [x] Index historical incidents, regulations, and SOPs.
  - [x] Wire retrieval to run in parallel with the symbolic branch.
  - [x] Feed retrieval results into the Decision Engine's `retrieved_precedents` field.

## Phase 3: Cutover & UI Updates
- [x] **Step 8: Cut over `main.py`**
  - [x] Ensure shadow-mode comparison is acceptable.
  - [x] Switch `main.py` call from `agent.py` to the new pipeline entry point.
  - [x] Repurpose or retire `agent.py`.
- [x] **Step 9: Update `orchestrator.py`**
  - [x] Extend to consume the richer `Decision` object.
  - [x] Implement confidence-based routing and rule trace logging.
- [x] **Step 10: Update the React Dashboard**
  - [x] Add optional UI elements (collapsible panel) to display rule trace, confidence, and retrieved precedents.

## Phase 4: Refinement & Unknown-Risk Coverage
- [x] **Step 11: Replace hardcoded rule conditionals with a declarative rule table**
  - [x] Define `Rule` structure and store rules as a list in `rule_engine.py`.
  - [x] Make the engine loop generic to evaluate each condition against facts.
  - [x] Write unit tests for rule conditions.
- [x] **Step 12: Revert or justify the polling interval**
  - [x] Pipeline execution is fast; user justified keeping polling interval at 5 seconds in `main.py`.
- [x] **Step 13: Implement real multivariate anomaly detection**
  - [x] Compute z-score per sensor against historical stats in `anomaly_detection.py`.
  - [x] Implement joint unusualness scoring (e.g., Mahalanobis distance proxy).
  - [x] Test with combinations of slightly unusual sensors.
- [x] **Step 14: Replace keyword-overlap retrieval with real embeddings**
  - [x] Add `sentence-transformers` embedding model to `vector_db.py`.
  - [x] Embed stored documents at initialization.
  - [x] Compute cosine similarity against query embeddings.
- [x] **Step 15: Add a feedback/rule-candidate loop**
  - [x] Create `feedback_loop.py` to log candidate rules.
  - [x] Log fact sets when Decision Engine fires on anomaly/retrieval alone and operator confirms.

### Phase 5: Frontend Refinements
- [x] **Step 16: Address Immediate UI Gaps (A1-A7)**
  - [x] A1: Add `confidence` meter/percentage to the AI Risk Analysis Banner.
  - [x] A2: Visually distinguish `HUMAN_REVIEW` actions in the Orchestrator Action Log.
  - [x] A3: Wire the "Confirm as Real Risk" button to `POST /confirm-risk`.
  - [x] A4: Explicitly branch UI state for rule-triggered vs purely anomaly-triggered risks.
  - [x] A5: Implement robust connection-loss handling (reconnect-with-backoff & staleness visual).
  - [x] A6: Add redundant `lucide-react` icons and text labels alongside color coding.
  - [x] A7: Render the aggregate multi-zone `reason` string clearly in the banner.
- [x] **Step 17: Anticipate Backend Performance Optimizations (B1-B3)**
  - [x] B1: Handle optional/absent `rule_trace` defensively using optional chaining.
  - [x] B2: Handle absent `retrieved_precedents` gracefully (e.g. "No related historical incidents found").
  - [x] B3: Add a low-priority backend latency/tick-timing footprint for validation.
- [x] **Step 18: Incident Resolution Workflow**
  - [x] Expose `POST /resolve-action` and update action status in Orchestrator.
  - [x] Add "Resolve" button to unacknowledged UI actions.

### Phase 6: Backend Performance & Architecture
- [x] **Step 19: Payload Optimization & Gating**
  - [x] Gate Vector DB search behind a cheap rules/anomalies/events pre-check.
  - [x] Omit `rule_trace` and `retrieved_precedents` on quiet ticks to reduce bandwidth.
- [x] **Step 20: Zone-Level Parallelism**
  - [x] Refactor `main.py` pipeline to evaluate rules and search Vector DB concurrently per zone.
- [x] **Step 21: Algorithmic Upgrades**
  - [x] Switch to Welford's algorithm for single-pass/incremental mean and variance in `feature_engineering.py`.
  - [x] Ensure rule short-circuiting and optimize `rule_engine.py` dictionary lookups.
  - [x] Cache Knowledge Graph queries per zone.
- [x] **Step 22: Feedback Loop Completeness & Instrumentation**
  - [x] Add `POST /reject-risk` endpoint to allow operators to dismiss false-positive risks.
  - [x] Instrument per-stage latency in `main.py` and log it to the payload.

### Phase 7: Future Scale & Maturation
- [x] **Step 23: Predictive Lead Time Forecasting (Priority)**
  - [x] Extend Feature Engineering to project current rate-of-change into the future (e.g., "will breach in 40s").
  - [x] Feed lead-time projections into the Decision Engine to differentiate immediate vs. impending risks.
- [x] **Step 24: Closed-Loop Supervised Learning (Priority)**
  - [x] Train a lightweight supervised classifier (e.g., gradient boosting) on the accumulated `confirm-risk` and `reject-risk` JSONL logs.
  - [x] Introduce this classifier as a secondary statistical signal alongside the Z-score detector to feed the Bayesian blend based on actual plant history.
- [x] **Step 25: Cross-Incident Pattern Mining**
  - [x] Implement offline periodic analysis jobs over `candidate_rules.jsonl`.
  - [x] Automatically spot systemic blind spots (e.g., recurring anomaly-only triggers sharing the same sensor pair) to draft and propose new compound rules for human review.
- [x] **Step 26: Explainability and Near-Miss Surfacing**
  - [x] Surface rules that *almost* fired (e.g., 3 of 4 conditions matched) from the Rule Engine's evaluation trace.
  - [x] Send near-misses as lower-tier informational signals to operator dashboards.
- [x] **Step 27: System Health & Capacity Dashboard**
  - [x] Aggregate the per-stage latency instrumentation into an internal health dashboard.
  - [x] Monitor embedding model throughput, pipeline tick budget overhead, and vector index scaling at the 10,000-sensor level.
- [x] **Step 28: Formal Rule Set Verification**
  - [x] Build offline symbolic tooling to formally verify the growing `rules` table.
  - [x] Automatically detect contradicting rules and combinatorial hazard coverage gaps.

### Phase 8: Stability & Telemetry Hardening
- [x] **Step 29: ML Contract Hardening**
  - [x] Convert feedback loop strings into structured JSON payloads for `feedback_loop.py`, `pattern_miner.py`, and `train_classifier.py`.
- [x] **Step 30: Frontend Error Boundaries**
  - [x] Wrap React UI in `<ErrorBoundary>` to catch malformed payload crashes.
- [x] **Step 31: Structured Telemetry Pipeline**
  - [x] Add backend `POST /api/telemetry` sink and frontend `logger.ts` for auditable interaction and crash logging.
