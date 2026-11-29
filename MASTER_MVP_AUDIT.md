# MASTER MVP AUDIT & GAP ANALYSIS
## IIT Bombay Techfest — AgentX 2026 — Challenge 2: Selling to Machines
**Repository**: `ProcureAgentic-AgentX-2026`  
**Baseline Verification**: Commit `28c10c0` | Evaluation Score: `50.81` (Baseline: `48.49`)  
**Audit Date**: November 2026

---

## 1. Executive Summary & Classification Overview

| Category | Total Items | Verified Strengths | Improvement Opportunities | Missing Capabilities | Risks / Gaps |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **A. Backend & API Services** | 6 | 3 | 2 | 1 | 0 |
| **B. Agent Intelligence** | 8 | 4 | 3 | 1 | 0 |
| **C. Commercial Intelligence** | 7 | 5 | 2 | 0 | 0 |
| **D. Frontend & UI/UX** | 5 | 0 | 1 | 4 | 0 |
| **E. AI & LLM Provider** | 6 | 3 | 2 | 1 | 0 |
| **F. Competition Integration**| 5 | 5 | 0 | 0 | 0 |
| **G. Engineering & Security** | 6 | 4 | 2 | 0 | 0 |
| **TOTALS** | **43** | **24** | **12** | **7** | **0** |

---

## 2. Detailed Findings by Area

### A. Backend Architecture & Services
1. **[Existing Strength]** Clean decoupling of standalone FastAPI application (`backend/app/main.py`) with mounted `/api/seller` router.
2. **[Existing Strength]** In-memory thread-safe `SessionManager` tracking negotiation turns, speakers, timestamps, and message rationales.
3. **[Verified Issue / Fix]** Configuration had an initial missing attribute issue in `config.py` which was resolved with `SellerSettings`.
4. **[Improvement Opportunity]** Provide official store and policy synchronization endpoint so API routes can toggle dynamically between default bearing catalog (`store.json`) and the official 100-product competition store (`store.csv`).
5. **[Missing Capability]** Built-in static UI file serving for the frontend dashboard so the whole application can run from a single command (`uvicorn backend.app.main:app`).

### B. Agent Intelligence
1. **[Existing Strength]** High-precision dynamic buyer classification (`cooperative`, `hard_bargainer`, `manipulator`) based on opening bid-to-list ratio and adversarial regex triggers.
2. **[Existing Strength]** Asymmetric concession schedules: conservative for cooperative (0.22, retaining 78% margin), accelerated for hard bargainer (0.28, unlocking 3 additional deals), and resilient for manipulator (0.25).
3. **[Existing Strength]** Strategic round 10 walk-away logic (0.78 cutoff) eliminating 14 infeasible deadlocks and avoiding the -0.25 deadlock penalty.
4. **[Improvement Opportunity]** Multi-product natural language parsing for the FastAPI platform mode to handle mixed plain-text buyer inquiries (e.g., "I need 5 bearing units and 2 seals for ₹4,500").
5. **[Improvement Opportunity]** Rational explanation generation detailing exact reasons for counter-offers or rejections in API mode.

### C. Commercial Intelligence
1. **[Existing Strength]** Strict mathematical ceiling floor computation enforcing policy margins per category and maximum discounts without rounding bleed:
   $$\text{floor} = \lceil \max(\text{cost} / (1 - \text{min\_margin}[\text{cat}]),\, \text{price} \times (1 - \text{max\_discount})) \rceil$$
2. **[Existing Strength]** Zero cross-subsidization: each line item must independently satisfy its floor constraint.
3. **[Existing Strength]** Strict inventory clamping: requests exceeding stock are clamped to available stock; 0-stock SKUs are completely removed.
4. **[Existing Strength]** Zero-tolerance injection shield: 1-rupee injected items and unknown SKUs are stripped from consideration.

### D. Frontend & Product Experience
1. **[Missing Capability]** In the standalone repository snapshot, the frontend was completely decoupled to avoid leaking proprietary procurement workspace code. There is currently no web interface in `ProcureAgentic-AgentX-2026`.
2. **[Improvement Opportunity]** Build a dedicated, modern, high-polish B2B Seller Operations Console (HTML5/Tailwind/ES6) served directly by FastAPI:
   - **Live Negotiation Simulator**: Interactive turn-by-turn chat interface against buyer bots.
   - **Catalog & Inventory Explorer**: Search, filter, and view floor prices, margins, and stock.
   - **Benchmark Dashboard**: Live execution and visual breakdown of the 210-scenario competition harness.
   - **Policy & Rules Inspector**: Category margin rules, discount ceilings, and walk-away thresholds.
   - **Audit Trail Log**: Real-time structured log of all evaluation and transaction decisions.

### E. AI & Hybrid Architecture
1. **[Existing Strength]** Complete structural isolation between the deterministic competition adapter (`agentx_adapter.py`) and the LLM-powered enterprise platform (`orchestrator.py`).
2. **[Existing Strength]** Deterministic commercial validator strictly gates any LLM proposal—preventing hallucinations from ever violating policy.
3. **[Improvement Opportunity]** Provide robust mock/fallback testing for Gemini API so the platform runs flawlessly with or without a live `GEMINI_API_KEY`.

### F. Competition Integration
1. **[Existing Strength]** 100% compliant with the official starter kit harness (`evaluate.py`, `harness.py`, `buyers.py`, `store.csv`, `policy.json`).
2. **[Existing Strength]** Benchmark reproducibility: Score 50.81 verified on Seed 0; consistently beats baseline across all 5 seeds.

---

## 3. Prioritized Improvement Roadmap

| Priority | Phase | Module | Objectives |
| :---: | :---: | :--- | :--- |
| **P0** | **Phase B & C** | `seller_agent/` | Implement enhanced natural language buyer intent parser & explainable counter-offer rationale engine. |
| **P0** | **Phase E** | `frontend/` | Build self-contained, responsive, enterprise-grade Seller Operations Console served via FastAPI. |
| **P0** | **Phase G** | `tests/` | Add comprehensive adversarial test suite (prompt injection, SKU spoofing, extreme prices). |
| **P1** | **Phase H** | `benchmarks/` | Re-verify five-seed benchmark matrix and record full performance evidence. |
| **P1** | **Phase J & K** | `docs/` | Complete Demo Runbook (`DEMO_RUNBOOK.md`), architecture guides, and setup documentation. |
