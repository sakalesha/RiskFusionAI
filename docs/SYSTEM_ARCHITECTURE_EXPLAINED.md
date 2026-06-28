# RiskFusion AI: System Architecture Explained

While the `SYSTEM_WORKFLOW.md` document explains **how** RiskFusion AI is implemented and **what** the code does, this document is dedicated entirely to **why** the system is designed this way. 

This document serves as an architectural companion, walking you through the engineering constraints, trade-offs, and design thinking that shaped the pipeline.

---

## 1. The Engineering Philosophy

Industrial safety is a domain where false negatives cost lives, and false positives cause alert fatigue. The architecture of RiskFusion AI was designed around several core tenets:

* **Why use deterministic rules alongside statistical models?** Machine Learning is incredible at finding hidden correlations (anomalies), but it is a black box. You cannot guarantee that an ML model will fire an alert when H2S crosses exactly 50 ppm. Deterministic rules provide 100% mathematical guarantees for known safety laws. By layering them, we get the best of both worlds: guaranteed compliance for known risks, and statistical nets for unknown risks.
* **Why group by Zone?** Factories are physically partitioned. A gas leak in the Storage Unit does not necessarily endanger a Hot Work permit in the Furnace. Grouping facts by zone creates strict topological boundaries, massively reducing the search space for the Rule Engine and allowing parallel execution (`asyncio`).
* **Why Vector Search?** When an incident occurs, operators don't just need an alert; they need precedent. Traditional SQL keyword searches fail when regulations use synonyms (e.g., "Combustible Gas" vs "Flammable Vapor"). Vector embeddings match on semantic *meaning*, bridging the gap between raw telemetry and historical context.
* **Why Human Feedback?** ML models suffer from concept drift as environments change. By creating explicit `/confirm-risk` and `/reject-risk` loops, the architecture embraces the reality that AI makes mistakes, using humans to continuously fine-tune the system offline.

---

## 2. Comparing Responsibilities

A common question during architecture reviews is: *"Why do we have so many small modules instead of one large analysis engine?"*

| Module | Responsibility | Does NOT Do |
| :--- | :--- | :--- |
| **Feature Engineering** | Adds historical context and rates of change. | Does not flag trends as dangerous. |
| **CEP Engine** | Detects temporal patterns (e.g., "Sustained Rise"). | Does not evaluate safety laws. |
| **Anomaly Detection** | Flags statistical drift from normal baselines. | Does not understand what the sensors physically represent. |
| **Fact Assertion** | Standardizes data into symbolic `(Entity, Attribute, Value)` tuples. | Does not make decisions or apply logic. |
| **Rule Engine** | Applies deterministic, Boolean safety policies. | Does not compute probabilities or fuzzy matches. |
| **Vector Database** | Retrieves semantically similar past incidents. | Does not decide if the current situation requires an alert. |
| **Bayesian Network** | Calculates a blended probability score (0.0 - 1.0). | Does not execute emergency actions. |

### Why not merge these modules?

* **Why not combine Feature Engineering + CEP?**
  Feature Engineering is pure math (Welford's algorithm, slopes). CEP is domain logic (determining what slope qualifies as a "Sustained Rise"). If we merged them, tweaking the mathematical smoothing formula might accidentally break the safety threshold logic.
* **Why not combine CEP + Rule Engine?**
  The Rule Engine operates on state (e.g., "Is permit active?"). CEP operates on time (e.g., "Has gas risen for 5 ticks?"). By forcing CEP to output a discrete event (`SustainedRise`), the Rule Engine doesn't have to know anything about time. It just checks if the event exists right now.
* **Why not combine Decision Engine + Orchestrator?**
  The Decision Engine is purely analytical—it concludes "There is a critical risk." The Orchestrator is operational—it says "Because there is a critical risk, I will sound the siren and warn adjacent zones." Keeping them separate means we can swap out the alarm systems without touching the AI logic.

---

## 3. Discussing Trade-offs

* **Deterministic Rules vs. Pure LLM Approach**
  * *Strengths:* LLMs are incredibly flexible and can reason about novel situations. 
  * *Limitations:* LLMs hallucinate, are slow, and cost money per token. 
  * *Trade-off Made:* We abandoned the LLM for core decision-making. We use fast, local, deterministic Python lambdas to guarantee 5-second response times, and local embedding models (`sentence-transformers`) to handle the "fuzzy" semantic matching.
* **Anomaly Detection vs. Hard Thresholds**
  * *Strengths:* Hard thresholds (e.g., H2S > 10) are easy to audit.
  * *Limitations:* If a sensor slowly drifts from 1 to 9 over a week, a hard threshold ignores it until it's too late. Anomaly detection catches the drift early.
  * *Trade-off Made:* We use both. The Rule Engine handles the hard thresholds, while the Anomaly detector flags the silent drifts.

---

## 4. The Architectural Journey (Module by Module)

### Stage 1: Feature Engineering
* **The Problem:** The simulator outputs raw numbers: `H2S = 45`. The system cannot determine if 45 is a normal baseline or a sudden spike.
* **Why This Module Exists:** To provide historical context without storing infinite arrays.
* **What New Information Does It Add:** It transforms `H2S = 45` into `H2S = 45, Mean = 20, StdDev = 5, Rate = +2.5`. The system now understands the sensor's trajectory.
* **Why Isn't the Previous Stage Enough?** Raw JSON dictionaries have no memory of the past.
* **Why Is the Next Stage Needed?** Knowing the rate of change is just math. We still don't know if that rate is considered an "Event."

### Stage 2: Complex Event Processing (CEP)
* **The Problem:** Feature Engineering outputs continuous floating-point slopes. Rule engines cannot easily parse floats without complex, messy logic.
* **Why This Module Exists:** To debounce the data and convert continuous trends into discrete Boolean flags.
* **What New Information Does It Add:** It adds temporal events, e.g., `Event = SustainedRise`.
* **Why Isn't the Previous Stage Enough?** A slope of `+0.01` and `+5.0` are both "rising," but only one is an emergency. CEP applies the empirical thresholds.
* **Why Is the Next Stage Needed?** An event alone does not violate a safety protocol. We need to check if that event is happening near a specific machine or permit.

### Stage 3: Anomaly Detection
* **The Problem:** We only have predefined events. What if a combination of sensors begins to behave weirdly in a way no human engineer ever anticipated?
* **Why This Module Exists:** To provide a statistical safety net for unknown unknowns.
* **What New Information Does It Add:** A multivariate Z-score (e.g., `ZoneAnomaly Score = 0.85`).
* **Why Isn't the Previous Stage Enough?** CEP only looks for specific patterns we told it to look for.
* **Why Is the Next Stage Needed?** We have a lot of disparate data types now (raw sensors, permits, events, anomalies). They are too messy to evaluate directly.

### Stage 4: Fact Assertion
* **The Problem:** The data exists in deeply nested, heterogeneous JSON dictionaries. Writing safety rules to parse this JSON is fragile and error-prone.
* **Why This Module Exists:** To flatten all data into a uniform ontology.
* **What New Information Does It Add:** No new data is generated; existing data is structurally transformed into `Fact(Entity, Attribute, Value)`.
* **Why Isn't the Previous Stage Enough?** The previous stages output dictionaries. If the JSON schema changes, downstream modules break.
* **Why Is the Next Stage Needed?** Facts are just statements of truth. We need a system to judge those truths.

### Stage 5: Rule Engine
* **The Problem:** We have a list of Facts, but no judgement on whether they are safe or dangerous.
* **Why This Module Exists:** To apply strict, non-negotiable safety laws.
* **What New Information Does It Add:** It flags safety violations (e.g., `Rule-001 (Critical): Hot work near flammable leak`).
* **Why Isn't the Previous Stage Enough?** Facts describe the world; rules enforce the law.
* **Why Is the Next Stage Needed?** Knowing a rule is broken is good, but operators need to know *why* it matters and if it has happened before.

### Stage 6: Vector Database
* **The Problem:** Operators receive an alert but have no historical context on how to respond.
* **Why This Module Exists:** To provide semantic intelligence by matching current facts to historical incident reports.
* **What New Information Does It Add:** Retrieved precedents (e.g., `INC-2021-04: Minor explosion due to hot work`).
* **Why Isn't the Previous Stage Enough?** The Rule Engine is rigidly logical; it has no memory of the real world.
* **Why Is the Next Stage Needed?** We now have rules and precedents, but we need to quantify how confident we are in this risk.

### Stage 7: Probabilistic Scoring (Bayesian Network)
* **The Problem:** We have binary rules (True/False) and continuous anomalies (0.0 - 1.0). We need a single metric to convey urgency.
* **Why This Module Exists:** To blend deterministic rules and fuzzy statistics into a unified probability.
* **What New Information Does It Add:** A final `Confidence Score` (e.g., `0.94`).
* **Why Isn't the Previous Stage Enough?** A rule firing is bad, but a rule firing *while* anomalies are spiking is catastrophic. We need a system to weigh them together.
* **Why Is the Next Stage Needed?** We have all the analytics, but no action has been taken.

### Stage 8: Decision Engine & Orchestrator
* **The Problem:** We have analytics, but the factory sirens aren't ringing.
* **Why This Module Exists:** To translate mathematical decisions into physical operational alerts.
* **What New Information Does It Add:** Generates system `Actions` (e.g., `ALERT`, `PRECAUTIONARY_EVACUATION`).
* **Why Isn't the Previous Stage Enough?** The Bayesian Network is just math. The Orchestrator interacts with the real world.

---

## 5. End-to-End Narrative

Let's follow a single sensor reading through the entire pipeline to watch how information accumulates.

**1. Raw Input**
* *Data:* `H2S: 50` in Zone A.
* *What it knows:* The current value.
* *What it doesn't know:* If 50 is normal or dangerous.
* *Why move on:* We need historical context.

**2. Feature Engineering**
* *Transformation:* Calculates slope based on UNIX timestamps.
* *What it knows now:* The gas is `RISING` at a rate of 2.5 ppm/sec.
* *What it doesn't know:* If this slope constitutes a dangerous event.
* *Why move on:* We must threshold this slope to filter out noise.

**3. CEP Engine**
* *Transformation:* Checks the slope against the H2S threshold.
* *What it knows now:* The rise is severe enough to be classified as a `SustainedRise` event.
* *What it doesn't know:* If anyone is working in that zone.
* *Why move on:* An event in an empty room is different than an event next to a welder.

**4. Fact Assertion**
* *Transformation:* Flattens the event and the permit data.
* *What it knows now:* Uniform tuples: `Fact(Zone A, permit, Hot Work)` and `Fact(Zone A, event, SustainedRise)`.
* *What it doesn't know:* If these two facts violate a safety law when combined.
* *Why move on:* We need to evaluate the law.

**5. Rule Engine**
* *Transformation:* Caches the Knowledge Graph. Evaluates the facts using short-circuit lambdas. 
* *What it knows now:* A critical safety invariant has been breached (`Rule-001`).
* *What it doesn't know:* If this has happened before in the company's history.
* *Why move on:* We need historical precedent for the operators.

**6. Vector Database**
* *Transformation:* The rule firing opens the "Gate". The facts are embedded and cross-referenced.
* *What it knows now:* This exact scenario caused a minor deflagration in 2021.
* *What it doesn't know:* How to rank the overall urgency of this specific instance.
* *Why move on:* We need a final probability score.

**7. Probabilistic Scoring**
* *Transformation:* Blends the Rule (0.85) with the Anomaly Score (0.6).
* *What it knows now:* The AI is 94% confident this is a critical emergency.
* *What it doesn't know:* Who to alert and how.
* *Why move on:* We must orchestrate a response.

**8. Decision Engine & Orchestrator**
* *Transformation:* Bundles the payload, drops empty arrays, emits a `CRITICAL_RISK` alert for Zone A, and checks topology to emit a `PRECAUTIONARY_ALERT` for Zone B.
* *What it knows now:* The incident has been dispatched to human safety officers.

**9. Human Feedback**
* *Transformation:* A human clicks `Confirm Risk` or `Reject Risk`.
* *What it knows now:* The AI learns whether its inference was correct, logging the facts to `.jsonl` files for future hyperparameter tuning.

*(End of Pipeline)*
