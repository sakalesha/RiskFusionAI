# RiskFusion AI: Reviewer-Friendly System Workflow

This document provides an exhaustive, architect-level deep dive into the RiskFusion AI backend. It is designed to walk reviewers, maintainers, and new engineers through the complete execution flow, focusing heavily on **why** each engineering decision was made.

## Architecture Overview

```mermaid
graph TD
    subgraph Data Generation
        SIM[simulator.py<br>Generates Raw State]
    end

    subgraph 1. Contextualization
        FE[feature_engineering.py<br>Welford & Rates & Lead Time]
        CEP[cep.py<br>Temporal Events]
        AD[anomaly_detection.py<br>Z-Scores & Mahalanobis]
    end

    subgraph 2. Fact Assertion
        FA[fact_assertion.py<br>Data Normalization]
    end

    subgraph 3. Parallel Zone Evaluation
        RE[rule_engine.py<br>Sub-conditions & Near Misses]
        KG[knowledge_graph.py<br>Topology Cache]
        VDB[vector_db.py<br>Gated Semantic Search]
    end

    subgraph 4. Probabilistic Scoring
        SC[supervised_classifier.py<br>Historical RandomForest]
        BN[bayesian_network.py<br>Heuristic Blending]
    end

    subgraph 5. Decision & Orchestration
        DE[decision_engine.py<br>Payload Shaping]
        ORC[orchestrator.py<br>State & Alert Generation]
    end

    subgraph 6. Human in the Loop
        FL[feedback_loop.py<br>Offline Tuning Logs]
        PM[pattern_miner.py<br>Offline Combinatorial Rule Suggestion]
        VR[verify_rules.py<br>Offline Formal Verification]
    end

    SIM --> FE
    FE --> CEP
    FE --> AD
    
    FE --> FA
    CEP --> FA
    AD --> FA
    SIM --> FA
    
    FA -->|Zone Grouped| RE
    KG -->|Pre-fetched| RE
    FA -->|Gate| VDB
    FA --> SC
    
    RE --> BN
    AD --> BN
    SC --> BN
    
    RE --> DE
    BN --> DE
    VDB --> DE
    
    DE --> ORC
    ORC --> FL
```

---

## Module 1: Feature Engineering

### Purpose
* **Why it exists:** Raw sensor telemetry (e.g., `H2S: 45`) provides no operational context. A value of 45 is meaningless without knowing if the historical average is 5 or 44.
* **What problem it solves:** It transforms stateless raw data into stateful statistical signals (mean, variance, rate of change, trend).
* **Which module calls it:** `main.py` (the core WebSocket loop).
* **Which module consumes its output:** `cep.py`, `anomaly_detection.py`, and `fact_assertion.py`.

### Input
* **Format & Schema:** A JSON dictionary representing the current state, explicitly containing the sensors and their rolling history buffers with timestamps.
* **Example:**
```json
{
  "sensors": [{"id": "S1", "value": 45.0, "zone": "Zone A"}],
  "history": {"S1": [{"timestamp": 1716382000, "value": 42.0}, {"timestamp": 1716382005, "value": 45.0}]}
}
```

### Internal Processing

#### Step 1 — Incremental Mean and Variance Update
* **What the implementation does:** Iterates over sensors and updates an all-time mean and sum of squares ($M_2$) inside a global `SENSOR_STATS` dictionary using Welford's Algorithm.
* **Why is this step required?** To detect anomalies later, we need standard deviation. Calculating standard deviation traditionally requires storing infinite arrays or suffering from catastrophic floating-point cancellation.
* **Technical implementation:** 
  For a new value $x$:
  `delta = x - stats["mean"]`
  `stats["mean"] += delta / stats["count"]`
  `stats["M2"] += delta * (x - stats["mean"])`
* **Example:** Given a historical mean of 40 and a new value of 50, the mean increments slightly based on the total count, rather than scanning a massive array.
* **Consequences if removed:** We would either run out of memory storing infinite historical arrays to recalculate variance, or lose long-term context by only looking at the last 30 ticks.

#### Step 2 — Rate of Change Calculation
* **What the implementation does:** Computes the slope of the sensor value over time.
* **Why is this step required?** Some safety hazards (like explosions) depend on how *fast* a gas is leaking, not just its absolute value.
* **Technical implementation:** Subtracts the oldest value in the `history` buffer from the newest, and divides by the *actual* elapsed Unix time (`timestamps[-1] - timestamps[0]`).
* **Consequences if removed:** We would lose the ability to detect sudden leaks, forcing rules to rely purely on static thresholds (which are often too late to prevent accidents).

#### Step 3 — Sustained Direction Detection
* **What the implementation does:** Checks the last 5 ticks to see if values are strictly monotonically increasing (`RISING`) or decreasing (`FALLING`).
* **Why is this step required?** Sensors have noise. A single tick moving up doesn't mean a leak.
* **Technical implementation:** Uses Python's `all()` on a sliced `values[-5:]` list.
* **Consequences if removed:** Downstream event processing would trigger false alarms on normal signal jitter.

#### Step 4 — Predictive Lead Time Forecasting
* **What the implementation does:** Computes the slope (rate of change) and extrapolates the time remaining until a hard safety threshold is breached.
* **Why is this step required?** To allow the Rule Engine to differentiate between a threshold that has *already* been breached, and one that *will* be breached in 60 seconds (giving operators early warning).
* **Technical implementation:** If rate of change is positive, `(threshold - current) / rate`. Flags `impending_breach`.

### Output
A dictionary mapping sensor IDs to enriched features.
```json
{
  "S1": {
    "current_value": 45.0,
    "mean": 41.2,
    "std_dev": 1.5,
    "rate_of_change": 0.6,
    "sustained_direction": "RISING"
  }
}
```

### Design Decisions
* **Why Welford instead of recalculating statistics?** Recalculating requires $O(N)$ time per tick where $N$ grows forever. Welford is strictly $O(1)$ time and $O(1)$ space.
* **Why actual timestamps instead of tick arrays?** In a distributed system, network latency causes jitter. If we just divided by array length, a lagged packet would falsely inflate the rate of change.

### Complexity
* **Time:** $O(S \times k)$ where $S$ is the number of sensors and $k$ is the history check window (5).
* **Space:** $O(S)$ for the `SENSOR_STATS` dictionary.

---

## Module 2: Complex Event Processing (CEP)

### Purpose
* **Why it exists:** To convert continuous numerical trends into discrete categorical events.
* **What problem it solves:** Rule engines struggle to parse floating-point math cleanly. CEP creates boolean flags.

### Input
The feature dictionary from `feature_engineering.py`.

### Internal Processing

#### Step 1 — Trend Thresholding
* **What the implementation does:** Checks if `sustained_direction` is `"RISING"` and if `rate_of_change` > empirical threshold.
* **Why is this step required?** A sustained rise of 0.0001 degrees per second is normal day/night cycle warming. A rise of 0.5 degrees per second is a fire. We must filter out benign trends.
* **Technical implementation:** Simple `if` conditions per sensor type.
* **Consequences if removed:** Massive false positive generation for normal environmental fluctuations.

### Output
List of event objects.
```json
[{"type": "temporal_event", "event": "SustainedRise", "zone": "Zone A"}]
```

### Design Decisions
* **Why CEP instead of putting math in the Rule Engine?** Separation of concerns. By keeping math in CEP, the Rule Engine can remain purely declarative and symbolic.

---

## Module 3: Anomaly Detection

### Purpose
* **Why it exists:** Hardcoded rules cannot predict every permutation of failure. We need a mathematical safety net.
* **What problem it solves:** Detects when the environment is statistically "weird", even if no specific safety threshold is breached.

### Internal Processing

#### Step 1 — Z-Score Calculation
* **What the implementation does:** Calculates how many standard deviations the current value is from its historical mean.
* **Why is this step required?** A reading of "10" is meaningless. If historical std_dev is 0.1, "10" is massive. If std_dev is 50, "10" is nominal. Z-scores normalize all sensors to a common scale.
* **Technical implementation:** $Z = \frac{|x - \mu|}{\sigma}$

#### Step 2 — Multivariate Aggregation
* **What the implementation does:** Groups Z-scores by Zone, and calculates their Euclidean norm.
* **Why is this step required?** If H2S is slightly high, and Temperature is slightly high, individually they aren't critical. But together, the zone is drifting.
* **Technical implementation:** $\sqrt{\sum Z^2}$
* **Consequences if removed:** We would suffer from the "boiling frog" problem, failing to detect slow, compound system failures until they breach hard limits.

### Output
```json
{"ZoneAnomaly-Zone A": {"score": 0.85, "zone": "Zone A"}}
```

---

## Module 4: Fact Assertion

### Purpose
* **What problem it solves:** Translating nested, fragile JSON dictionaries into a flat, predictable schema.

### Internal Processing

#### Step 1 — Flattening
* **What the implementation does:** Converts all state data into a `Fact(Entity, Attribute, Value)` dataclass.
* **Why is this step required?** Nested JSON requires terrifying `if "gas" in dict and dict["gas"]["h2s"]...` chains in downstream engines.
* **Consequences if removed:** The Rule Engine would become deeply coupled to the JSON schema of the simulator, breaking every time a new sensor type is added.

---

## Module 5: Rule Engine

### Purpose
* **Why it exists:** To evaluate hard safety invariants.
* **What problem it solves:** While ML finds anomalies, we still need strict guarantees (e.g., "NEVER do Hot Work near a leak").

### Internal Processing

#### Step 1 — Zone Grouping
* **What the implementation does:** Groups the flat `Fact` array by `Entity` (Zone) into `zone_facts`.
* **Why is this step required?** A leak in Zone A should not trigger a rule violation for a permit in Zone C.

#### Step 2 — Knowledge Graph Caching
* **What the implementation does:** Fetches physical properties for the zone *once*.
* **Why is this step required?** Rules need to know if a zone is "flammable".
* **Technical implementation:** `zone_props = knowledge_graph.get_zone_properties(zone)`
* **Consequences if removed:** If there are 100 rules, the system would execute 100 redundant $O(1)$ dictionary lookups to the graph. Caching drops it to 1.

#### Step 3 — Sub-Condition Evaluation (Explainability)
* **What the implementation does:** Evaluates rules not as monolithic lambdas, but as arrays of independent `conditions`.
* **Why is this step required?** A monolithic boolean `AND` hides *why* a rule failed. Splitting conditions allows us to catch "near-misses".
* **Technical implementation:** Iterates over sub-conditions. If $\ge 50\%$ pass, the system logs a `near_miss` flag. If $100\%$ pass, it fires the rule.
* **Consequences if removed:** Near-miss intelligence is completely lost. Operator dashboards only see binary True/False alarms.

---

## Module 6: Vector Database

### Purpose
* **Why it exists:** To find historical incidents matching the current context.
* **What problem it solves:** Helps operators understand *why* a risk is dangerous by surfacing similar past accidents.

### Internal Processing

#### Step 1 — The Gate
* **What the implementation does:** Scans zone facts. If no rules fired, no high anomaly scores are present, and no events occurred, it skips the module.
* **Why is this step required?** Neural networks are CPU-intensive. Running a transformer model on a completely safe, nominal factory state is a huge waste of resources. The gate ensures that Vector Search runs either when a known rule triggers, OR when an anomaly score exceeds the threshold (to catch "unknown unknowns").
* **Consequences if removed:** The 5-second tick loop would block, destroying system throughput.

#### Step 2 — Embedding & Cosine Similarity
* **What the implementation does:** Converts facts to a string, encodes it via `sentence-transformers`, and computes similarity against historical incident vectors.
* **Why is this step required?** SQL text search fails on synonyms (e.g., "Rising Gas" vs "Escalating Fumes"). Embeddings match on *semantic meaning*.
* **Technical implementation:** Standard Numpy matrix dot product, normalized by magnitudes: $\frac{A \cdot B}{||A|| ||B||}$.
* **Consequences if removed:** We would lose contextual intelligence, returning only exact keyword matches.

---

## Module 7: Probabilistic Blending (Bayesian & Supervised)

### Purpose
* **What problem it solves:** Combining binary True/False rules with 0.0-1.0 anomalies, and checking against historical correctness using Machine Learning.

### Internal Processing
* **Supervised Classifier Inference (`supervised_classifier.py`):** Loads a scikit-learn `RandomForestClassifier` trained on historical operator feedback logs. Parses real-time `facts` into numeric arrays and predicts the historical probability that this pattern is a genuine risk (0.0 to 1.0).
* **Technical blending implementation:** The engine uses a strong prior formula. If a rule fires, it establishes a base confidence of `0.85`. The historical classifier probability is then mathematically blended with the anomaly score to provide a boosting multiplier. 
  * **Edge Case Policy:** If a rule fires but the anomaly/classifier scores are extremely low (e.g., $0.1$), the confidence is intentionally **not discounted** below $0.85$. Deterministic safety invariants (rules) provide 100% mathematical guarantees for known safety laws; statistical silence cannot override a known physical violation.
* **Payload Shaping (Decision Engine):** If no risk is detected, deletes `rule_trace` and `retrieved_precedents` from the final JSON payload.
* **Why is this required?** Saves massive amounts of network bandwidth and prevents the frontend browser from choking on empty arrays during fast WebSocket polling.

---

## Module 8: Orchestrator & Feedback Loop

### Purpose
* **What problem it solves:** Turns decisions into UI alerts, and allows humans to correct the AI.

### Internal Processing

#### Step 1 — Precautionary Adjacency Warnings
* **What the implementation does:** Reads `affected_zones`. Queries the Knowledge Graph for `adjacent_zones`. Emits secondary warnings to those nearby zones.
* **Why is this required?** Fire spreads. If Zone A is exploding, workers in Zone B must be warned immediately.
* **Policy & Limitations:** 
  * **Reach:** Propagation is strictly limited to 1 hop (directly adjacent zones). It does not cascade infinitely. *Why 1-hop?* A 2-hop or infinite cascade creates an exponentially growing blast radius of alerts. 1-hop strikes the optimal balance between catching immediate adjacent danger (fire/gas spread) and preventing alert fatigue across the entire plant.
  * **Alert Level Decay:** Confidence/severity does not decay proportionally; instead, the risk is hard-downgraded from whatever triggered it (e.g., `CRITICAL_RISK`) to a fixed `PRECAUTIONARY_ALERT` status for the adjacent zones.
* **Technical implementation:** Set intersection loop over the graph topology.

#### Step 2 — Feedback Logging
* **What the implementation does:** Exposes `POST /reject-risk` and `POST /confirm-risk`. Dumps the exact `Fact` array at that microsecond to a JSONL file.
* **Why is this required?** Z-score thresholds are hard to tune. By saving false positives and confirmed risks, Data Science teams can run offline offline hyperparameter tuning.
* **Consequences if removed:** The AI would never improve.

#### Step 3 — System Telemetry Sink
* **What the implementation does:** Exposes `POST /api/telemetry` which acts as a flat-file sink (`frontend_telemetry.jsonl`) for client-side React UI logs.
* **Why is this required?** It provides a complete audit trail of when the operator received a WebSocket payload, clicked a button, or when the React interface crashed (via `ErrorBoundary`).
* **Consequences if removed:** If the operator's dashboard silently crashes due to a malformed backend payload, administrators would have zero visibility into the failure.

---

## Explain Every Algorithm

1. **Welford Algorithm**
   - *Problem:* Calculating running variance without infinite arrays.
   - *Chosen Because:* Provides $O(1)$ updates and avoids floating-point precision loss.
   - *Implementation:* `feature_engineering.py`. Updates $Mean$ and $M_2$ incrementally.
2. **Multivariate Z-Score (Euclidean Norm)**
   - *Problem:* Detecting when multiple sensors drift slightly.
   - *Chosen Because:* It is a cheap, mathematically sound proxy for Mahalanobis distance assuming independent variables.
   - *Implementation:* `anomaly_detection.py`. $\sqrt{\sum Z^2}$
3. **Cosine Similarity**
   - *Problem:* Finding related documents in high-dimensional space.
   - *Chosen Because:* It measures angle rather than magnitude, which is perfect for semantic text matching.
   - *Implementation:* `vector_db.py`. Uses bare Numpy matrix multiplication rather than FAISS because the corpus size (3 docs) makes FAISS index overhead unnecessary.

---

## Important Data Structures

### `Fact` (Dataclass)
- **What it stores:** A normalized tuple `(Entity, Attribute, Value)`.
- **Why it was chosen:** Prevents the Rule Engine from relying on deeply nested JSON schemas. Provides strict typing via Python Dataclasses.

### `SENSOR_STATS` (Global Dictionary)
- **What it stores:** $Count$, $Mean$, and $M_2$ for Welford's Algorithm.
- **Why it was chosen:** Needs to persist state across asynchronous WebSocket ticks. A fast memory dictionary is perfect for this.

### `adjacency` (Graph Dictionary)
- **What it stores:** Factory topology `{"Zone A": ["Zone B"]}`.
- **Why it was chosen:** A simple adjacency list is the most space and time-efficient way to map a sparse graph (factory floor topology).

---

## Practical Walkthrough: End-to-End Execution

**1. Raw Input (Tick N)**
```json
{"id": "S1", "value": 50, "zone": "Zone A"}
{"id": "P1", "type": "Hot Work", "zone": "Zone A"}
```
*Why this transformation:* Simulator yields physical state.
↓
**2. Feature Engineering**
S1 has been 40 for hours. Delta is large. Rate is computed based on timestamp.
*Why this transformation:* Contextualizes the raw number into a trajectory.
*Output:* `{"rate_of_change": 2.5, "sustained_direction": "RISING"}`
↓
**3. CEP Engine**
Sees rate > 0.1 and direction RISING.
*Why this transformation:* Creates a binary flag that rules can easily check.
*Output:* `Event("SustainedRise")`
↓
**4. Anomaly Detection**
Z-score is 4.0.
*Why this transformation:* Identifies mathematical unusualness.
*Output:* `ZoneAnomaly("score": 0.6)`
↓
**5. Fact Assertion**
Flattens everything into `Fact` objects.
*Why this transformation:* Rules need a uniform data structure.
*Output:* `[Fact(Zone A, gas_h2s, 50), Fact(Zone A, event, SustainedRise), Fact(Zone A, permit, Hot Work)]`
↓
**6. Rule Engine (Parallel Task)**
Short-circuits evaluate `SustainedRise in zone_facts`. Fetches Zone A topology. 
*Why this transformation:* Applies hardcoded safety invariants.
*Output:* `Rule-001 (Critical)`
↓
**7. Vector DB (Parallel Task)**
Gate opens because Rule fired. Matches "SustainedRise" to INC-2021-04 vector.
*Why this transformation:* Retrieves semantic historical context.
*Output:* `Precedent match 0.85`
↓
**8. Bayesian Network**
Rule fired (0.85) + High Anomaly (0.6 * 0.15).
*Why this transformation:* Blends deterministic logic with probabilistic anomalies.
*Output:* `Confidence: 0.94`
↓
**9. Decision Engine & Orchestrator**
Constructs final JSON. Drops empty fields to save bandwidth. Emits `CRITICAL_RISK` for Zone A. Queries graph, finds Zone B is adjacent. Emits `PRECAUTIONARY_ALERT` for Zone B.
