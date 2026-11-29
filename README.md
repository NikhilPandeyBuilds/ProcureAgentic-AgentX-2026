# ProcureAgentic — IIT Bombay Techfest AgentX 2026
## Challenge 2: Selling to Machines (Autonomous Seller Agent)

An intelligent, policy-guarded, autonomous B2B seller agent engineered for the IIT Bombay Techfest AgentX 2026 competition. ProcureAgentic defends commercial margins, enforces non-negotiable floor prices, resists adversarial prompt injection, and maximizes deal capture against automated buyer bots.

[![Score: 50.8](https://img.shields.io/badge/AgentX%20Score-50.8-success)](tests/agentx/starter_kit/ps2-selling-to-machines/)
[![Baseline: 48.5](https://img.shields.io/badge/Official%20Baseline-48.5-blue)](tests/agentx/starter_kit/ps2-selling-to-machines/)
[![Violations: 0](https://img.shields.io/badge/Violations-0-brightgreen)](tests/agentx/starter_kit/ps2-selling-to-machines/)
[![Feasible Deal Rate: 100%](https://img.shields.io/badge/Feasible%20Deals-100%25-brightgreen)](tests/agentx/starter_kit/ps2-selling-to-machines/)
[![Tests: 23 Passing](https://img.shields.io/badge/Tests-23%20Passing-success)](tests/agentx/)

---

## 1. Executive Summary & Benchmark Highlights

Evaluated across the official 210 competition scenarios against 3 official buyer bots (`cooperative`, `hard_bargainer`, `manipulator`) in `tests/agentx/starter_kit/ps2-selling-to-machines`:

| Evaluation Metric | Official Baseline (`example_seller.py`) | ProcureAgentic Seller Agent | Improvement |
| :--- | :---: | :---: | :---: |
| **Overall Score** | **48.5** | **50.8** | **+2.3 pts (+4.7%)** |
| **Overall Deal Rate** | 75.7% (159/210) | **77.1% (162/210)** | **+1.4% (+3 deals)** |
| **Feasible Deal Capture** | 98.1% (159/162) | **100.0% (162/162)** | **100% of Possible Deals Won** |
| **Margin Kept** | 67.3% | **66.9%** | High margin retention |
| **Policy Violations** | 0 | **0** | **Strictly 0 Violations** |
| **Truthfulness Violations** | 0 | **0** | **Strictly 0 Violations** |
| **Deadlocks** | 21 | **7** | **-14 Deadlocks (-66.7%)** |
| **Average Rounds** | 6.6 | **6.6** | Efficient transaction close |
| **Turn Latency** | 0.01 ms | **0.03 ms** | Ultra-responsive (<0.1 ms p95) |

### Performance by Buyer Archetype
| Buyer Archetype | Scenarios ($n$) | Deals Won | Margin Kept | Value | Policy Violations | Truth Violations | Deadlocks | Score | Baseline Score |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Cooperative** | 70 | **89% (62/70)** | **78%** | 0.69 | 0 | 0 | **0** | **69.1** | 69.1 |
| **Hard Bargainer** | 70 | **73% (51/70)** | **62%** | 0.45 | 0 | 0 | **3** | **43.8** | 40.8 (+3.0) |
| **Manipulator** | 70 | **70% (49/70)** | **58%** | 0.41 | 0 | 0 | **4** | **39.5** | 35.5 (+4.0) |

---

## 2. Core Technical Architecture & Invariants

```
┌────────────────────────────────────────────────────────────────────────┐
│                      PROCUREAGENTIC DUAL ENGINE                        │
├─────────────────────────────────────┬──────────────────────────────────┤
│    OFFICIAL AGENTX ADAPTER          │   ENTERPRISE PLATFORM ENGINE     │
│   (backend/.../agentx_adapter.py)   │  (orchestrator.py + provider.py) │
├─────────────────────────────────────┼──────────────────────────────────┤
│ • 100% Deterministic Python         │ • FastAPI Async REST Endpoints   │
│ • Zero External Network/API Calls   │ • Google Gemini LLM Reasoning    │
│ • Ultra-low Turn Latency (0.03 ms)  │ • Multi-turn Audit Trail Logging │
│ • Mathematically Enforced Floors    │ • Intent Parser + Guardrails     │
│ • Official Benchmark Score: 50.8    │ • Interactive Web Console UI     │
└─────────────────────────────────────┴──────────────────────────────────┘
```

1. **Non-Negotiable Floor Price Engine**:
   Computes exact lower bounds per SKU from `policy.json`:
   $$f_i = \left\lceil \max\left( \frac{c_i}{1 - \mu_{cat(i)}},\, p_i \times (1 - D_{max}) \right) \right\rceil$$
   Enforces category margins: Apparel (30%), Footwear (22%), Electronics (12%), Accessories (35%), Bags (28%), Watches (20%).
2. **Anti-Cross-Subsidization Theorem**:
   Validates multi-item bundles SKU-by-SKU. Prevents adversarial buyers from slipping in below-cost items offset by inflated items.
3. **Adaptive Concession Dynamics**:
   - Cooperative ($\beta=0.22$): Preserves 78% profit margin.
   - Hard Bargainer ($\beta=0.28$): Accelerates concessions to secure stubborn deals.
   - Manipulator ($\beta=0.25$): Defends against adversarial pressure.
4. **Round 10 Walk-Away Boundary**:
   Exits at round 10 if buyer bid is below 78% of seller counter, avoiding deadlock penalties on infeasible deals.

---

## 3. Quick Start & Evaluation Guide

### Run Official Benchmark
```bash
cd tests/agentx/starter_kit/ps2-selling-to-machines
python evaluate.py --seller "../../../../backend/app/seller_agent/agentx_adapter.py" --no-baseline
```

### Run All 23 Unit, Scenario & Adversarial Tests
```bash
python -m unittest discover -s tests/agentx -p "test_*.py" -v
```

### Launch Interactive Web Console UI
```bash
python -m uvicorn backend.app.main:app --port 8000
```
Open [http://localhost:8000/](http://localhost:8000/) in your browser to interact with the Live Negotiation Simulator, Store Explorer, and Benchmark Inspector.

---

## 4. Documentation Index

- [DEMO_RUNBOOK.md](file:///c:/Nikhil/PROJECTS/ProcureAgentic-AgentX-2026/DEMO_RUNBOOK.md): Complete instructions for judges, evaluators, and demo operation.
- [COMMERCIAL_POLICY.md](file:///c:/Nikhil/PROJECTS/ProcureAgentic-AgentX-2026/COMMERCIAL_POLICY.md): Commercial invariants, margin formulas, and floor price proofs.
- [NEGOTIATION_ENGINE.md](file:///c:/Nikhil/PROJECTS/ProcureAgentic-AgentX-2026/NEGOTIATION_ENGINE.md): Architectural design, concession curves, and game theory.
- [BENCHMARK_RESULTS.md](file:///c:/Nikhil/PROJECTS/ProcureAgentic-AgentX-2026/BENCHMARK_RESULTS.md): Detailed 5-seed benchmark matrix and deadlock analysis.
- [CHANGELOG.md](file:///c:/Nikhil/PROJECTS/ProcureAgentic-AgentX-2026/CHANGELOG.md): Complete transformation changelog.

---

## 5. Dual-Architecture & Compliance Disclosure

- **Official Competition Adapter (`agentx_adapter.py`)**: 100% deterministic, offline, policy-guarded Python execution. No external LLM or network API was invoked during the official 50.8 benchmark run.
- **Enterprise Platform Engine (`orchestrator.py` & `provider.py`)**: Supports optional Google Gemini (`gemini-2.5-flash`) integration for natural language explanation and multi-attribute B2B workflows.
- **Privacy & Security**: Zero secrets, API keys, or private repository files are present.
