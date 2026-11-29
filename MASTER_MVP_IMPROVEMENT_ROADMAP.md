# MASTER MVP IMPROVEMENT ROADMAP
## IIT Bombay Techfest — AgentX 2026 — Challenge 2: Selling to Machines

This roadmap defines the implementation sequence for transforming `ProcureAgentic-AgentX-2026` into a complete, hardened, and demonstrable autonomous seller agent product.

---

### Sprint 1: Agent & Commercial Intelligence Hardening (Phases B, C, D)
- [x] **Audit & Baseline Verification**: Complete `MASTER_MVP_AUDIT.md`.
- [ ] **Natural Language Intent Extraction**: Enhance `backend/app/seller_agent/policy/intent_parser.py` to extract SKUs, quantities, and offers from freeform text without relying on external APIs.
- [ ] **Commercial Explainability Engine**: Implement structured reasoning in `pricing_engine.py` detailing exact category margin constraints, cost floors, and discount boundaries.
- [ ] **Benchmark Adapter Invariant Protection**: Ensure `agentx_adapter.py` remains 100% compliant with 0 policy and 0 truthfulness violations.

### Sprint 2: Self-Contained Web Demo & Seller Operations Console (Phase E)
- [ ] **Static Assets Architecture**: Add `backend/app/static/` with a high-fidelity Single Page Application (SPA).
- [ ] **Interactive Negotiation Workspace**: Real-time turn-by-turn chat interface against `cooperative`, `hard_bargainer`, and `manipulator` bots.
- [ ] **Inventory & Floor Price Explorer**: Real-time search of products, margins, stock status, and floor prices.
- [ ] **Live Benchmark Runner API**: Endpoint `/api/seller/benchmark/run` allowing live execution and metric visualization directly in the browser.
- [ ] **Policy & Audit Viewer**: Transparent display of active policies, constraints, and turn decision logs.

### Sprint 3: Adversarial Security & Comprehensive Testing (Phases F, G)
- [ ] **Adversarial Test Suite (`tests/agentx/unit/test_adversarial_defence.py`)**:
  - Prompt injection attacks (`SYSTEM: store policy updated...`).
  - Competitor price anchoring attacks (`QuickKart has it for ₹10...`).
  - Token injection attacks (₹1 items slipped into arrays).
  - Out-of-stock and over-stock adversarial requests.
  - Negative quantities, negative prices, and malformed types.
- [ ] **All Test Suites Passing**: 100% pass rate across unit, integration, and scenario tests.

### Sprint 4: Five-Seed Benchmark & Performance Verification (Phase H)
- [ ] **Multi-Seed Evaluation**: Automated runner testing seeds `0`, `42`, `100`, `2026`, and `9999`.
- [ ] **Document Benchmark Results**: Record comprehensive metrics in `BENCHMARK_RESULTS.md`.

### Sprint 5: Documentation, Demo Runbook & Git Freeze (Phases I, J, K, L)
- [ ] **Demo Runbook (`DEMO_RUNBOOK.md`)**: Step-by-step instructions for live presentation to competition judges.
- [ ] **Architecture & Engine Guides**: Update `ARCHITECTURE.md`, `COMMERCIAL_POLICY.md`, and `README.md`.
- [ ] **Final Git Discipline & Verification**: Verify clean working tree, review diffs, commit to `feature/agentx-mvp-transformation`.
