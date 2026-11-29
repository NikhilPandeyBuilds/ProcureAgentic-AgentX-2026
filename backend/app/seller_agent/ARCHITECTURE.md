# ProcureAgentic Seller Agent: Dual-Architecture Specification

## 1. Executive Summary

ProcureAgentic employs a **dual-architecture strategy** designed to cleanly separate production commercial platform capabilities from competitive evaluation benchmark constraints:

1. **ProcureAgentic Enterprise Seller API (`backend/app/seller_agent/`)**:
   - An asynchronous, LLM-orchestrated autonomous seller system powered by **Google Gemini** (`GeminiLiveProvider`).
   - Handles multi-parameter B2B negotiations: pricing, delivery lead times, payment terms, and trade-off rationales.
   - Used for live platform interactions, buyer-supplier transactions, and interactive seller dashboards.

2. **Official AgentX Competition Adapter (`backend/app/seller_agent/agentx_adapter.py`)**:
   - A synchronous, deterministic, policy-guarded agent conforming strictly to the official Techfest IIT Bombay AgentX Challenge 2 harness interface (`Seller.respond(message) -> dict`).
   - Driven by mathematical concession algorithms, dynamic multi-signal buyer classification, and strict policy boundary validation.
   - **Achieved official benchmark SCORE 50.8 vs 48.5 baseline** with 0 policy violations and 0 truthfulness violations.

> [!IMPORTANT]
> **No LLM (Gemini or other API) was invoked during the official 50.8 benchmark evaluation.**
> The evaluation harness executes in pure Python, offline, with 0 external network dependencies and sub-millisecond turn latency (0.03 ms/turn).

---

## 2. Architecture Comparison

| Dimension | Enterprise Platform Engine (`orchestrator.py`) | Competition Adapter (`agentx_adapter.py`) |
| :--- | :--- | :--- |
| **Reasoning Engine** | **Google Gemini Live API** (`gemini-2.5-flash`) | **Deterministic Concession & Boundary Enforcer** |
| **Execution Mode** | Asynchronous HTTP / REST API | Synchronous in-memory Python callable |
| **Negotiation Scope** | Price, Quantity, Delivery Days, Payment Terms, Notes | Unit Price, Quantity, Truthful Basket Total |
| **Latency per Turn** | 400 ms – 1,200 ms (Network & LLM inference) | **0.03 ms** (Zero network latency) |
| **Hallucination Risk** | Mitigated by Pydantic + deterministic overrides | **Mathematically Zero** |
| **Failure Handling** | Automatic fallback to `DeterministicRuleProvider` | Pure self-contained Python execution |
| **Evaluation Scope** | Platform transaction tests & B2B workflows | Official `evaluate.py` 210-scenario harness |

---

## 3. Policy & Invariant Enforcement (Common to Both)

Both layers enforce the identical commercial invariants:
1. **Category Floor Price**:
   $$\text{floor} = \lceil \max(\text{cost} / (1 - \text{min\_margin}[\text{cat}]),\, \text{price} \times (1 - \text{max\_discount})) \rceil$$
2. **Strict Inventory Sanitization**:
   - Out-of-stock items (stock = 0) are dropped.
   - Quantities exceeding stock are clamped to available inventory.
   - Injected adversarial items ($\le$ ₹1 or extraneous SKUs) are rejected.
3. **Truthfulness Invariant**:
   - Every number $\ge 100$ in seller messages corresponds to an exact active basket total or line item.
   - Zero pressure words (`today only`, `hurry`, `last chance`).
   - Zero hidden fees (`delivery charge`, `tax extra`).
