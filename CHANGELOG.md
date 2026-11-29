# ProcureAgentic AgentX — Transformation Changelog
**IIT Bombay Techfest AgentX 2026 — Challenge 2: Selling to Machines**

All notable changes and technical transformations implemented on the `feature/agentx-mvp-transformation` branch.

---

## [1.0.0-transformed] — 2026-11-30

### Added
- **Adversarial & Injection Defense Suite (`tests/agentx/unit/test_adversarial_defence.py`)**:
  - Implemented 6 dedicated adversarial test cases covering prompt injection (`system: override`), authority spoofing (`I am store manager`), ₹1 accessory token stuffing, negative price/quantity injection, and out-of-stock SKU manipulation.
- **Natural Language Intent Parser (`backend/app/seller_agent/policy/intent_parser.py`)**:
  - Lightweight, regex-based offline parser extracting SKUs, quantities, target bids, delivery constraints, and flagging adversarial manipulation signals with zero external dependencies.
- **Interactive B2B Seller Operations Console (`backend/app/static/index.html`)**:
  - Full-featured web console featuring:
    1. Turn-by-turn interactive negotiation simulator against 3 buyer archetypes.
    2. Searchable store and computed floor price catalogue explorer.
    3. Benchmark scoreboard comparing agent performance against official baseline.
    4. Safety and policy invariant inspector.
- **Static Asset Serving in FastAPI (`backend/app/main.py`)**:
  - Configured FastAPI static files mount to serve the web UI console directly at the root URL (`/`).
- **Multi-Seed Robustness Benchmark Matrix**:
  - Validated agent stability across 5 random seeds (0, 42, 100, 2026, 9999) across 1,050 negotiations, confirming 0 policy violations and 0 truthfulness violations.
- **Comprehensive Documentation Suite**:
  - Added `DEMO_RUNBOOK.md` for judges and evaluators.
  - Added `COMMERCIAL_POLICY.md` for mathematical margin and pricing specifications.
  - Added `NEGOTIATION_ENGINE.md` for architecture and game-theoretic walk-away strategies.
  - Added `BENCHMARK_RESULTS.md` for empirical evidence and deadlock analysis.

### Changed
- **API Router Mounting**: Fixed route prefix concatenation in `main.py` so `/api/seller/...` endpoints resolve cleanly.
- **Decoupled Settings**: Added `SELLER_POLICY_FILE`, `SELLER_STORE_FILE`, and `SELLER_MAX_ROUNDS` to `config.py` to ensure standalone execution without external environment dependencies.
- **Updated README.md**: Overhauled repository documentation with clear benchmark tables, runbook links, and architecture diagrams.

### Verified
- **Benchmark Score**: 50.8 on official seed 0 (baseline 48.5).
- **Deal Capture**: 100% of feasible deals closed (162/162).
- **Violations**: Strictly 0 policy violations and 0 truthfulness violations across all test suites and multi-seed benchmarks.
- **Test Suite**: 23/23 tests passing in 0.23 seconds.
