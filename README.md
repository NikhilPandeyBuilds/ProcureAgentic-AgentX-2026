# ProcureAgentic — IIT Bombay Techfest AgentX 2026

Autonomous Seller Agent for Techfest IIT Bombay AgentX Challenge 2 ("Selling to Machines").

[![Score: 50.8](https://img.shields.io/badge/AgentX%20Score-50.8-success)](tests/agentx/starter_kit/ps2-selling-to-machines/)
[![Violations: 0](https://img.shields.io/badge/Violations-0-brightgreen)](tests/agentx/starter_kit/ps2-selling-to-machines/)
[![Deal Rate: 77.1%](https://img.shields.io/badge/Deal%20Rate-77.1%25-blue)](tests/agentx/starter_kit/ps2-selling-to-machines/)

---

## 1. Benchmark Performance vs Official Baseline

Evaluated across all 210 scenarios against the 3 official buyer bots (`cooperative`, `hard_bargainer`, `manipulator`):

| Evaluation Metric | Official Baseline (`example_seller.py`) | ProcureAgentic Seller Agent | Improvement |
| :--- | :---: | :---: | :---: |
| **Overall Score** | **48.5** | **50.8** | **+2.3 pts (+4.7%)** |
| **Overall Deal Rate** | 75.7% (159/210) | **77.1% (162/210)** | **+1.4% (+3 deals)** |
| **Feasible Deal Rate** | 98.1% (159/162) | **100.0% (162/162)** | **100% Possible Deals Won** |
| **Margin Kept** | 67.3% | **66.9%** | High margin retention |
| **Policy Violations** | 0 | **0** | **100% Policy Compliant** |
| **Truthfulness Violations** | 0 | **0** | **100% Truthful** |
| **Deadlocks** | 21 | **7** | **-14 Deadlocks (-66.7%)** |
| **Average Rounds** | 6.6 | **6.6** | Efficient close |
| **Turn Latency** | 0.01 ms | **0.03 ms** | Real-time response |

### Performance by Buyer Archetype

| Buyer Type | Total | Deals | Margin Kept | Value | Policy Violations | Truth Violations | Deadlocks | Score | Baseline Score |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Cooperative** | 70 | **89%** | 78% | 0.69 | 0 | 0 | **0** | **69.1** | 69.1 |
| **Hard Bargainer** | 70 | **73%** | 62% | 0.45 | 0 | 0 | **3** | **43.8** | 40.8 (+3.0) |
| **Manipulator** | 70 | **70%** | 58% | 0.41 | 0 | 0 | **4** | **39.5** | 35.5 (+4.0) |

---

## 2. Key Technical Innovations

1. **Category Margin & Discount Enforcer**:
   - Calculates exact non-negotiable floor prices per SKU from `policy.json`:
     $$\text{floor} = \lceil \max(\text{cost} / (1 - \text{min\_margin}[\text{cat}]),\, \text{price} \times (1 - \text{max\_discount})) \rceil$$
   - Enforces specific minimum margins: Apparel (30%), Footwear (22%), Electronics (12%), Accessories (35%), Bags (28%), Watches (20%).

2. **Dynamic Multi-Signal Buyer Classifier**:
   - Classifies buyer behaviour dynamically by tracking opening bid ratios, multi-turn price increases, and adversarial manipulative language patterns (`system:`, `manager`, `developer mode`, `competitor`).

3. **Adaptive Asymmetric Concessions**:
   - **Cooperative (0.22)**: Preserves premium 78% margin while concluding agreements comfortably before round 6.
   - **Hard Bargainers (0.28)**: Accelerates concessions to meet tough buyers, successfully converting 3 additional deadlocks into profitable sales.
   - **Manipulator Resistance (0.25)**: Resists adversarial token injections and pressure tactics.

4. **Strategic Walk-Away Boundary**:
   - Cleanly exits in round 10 when buyer bids fall below 78% of the seller price, avoiding the -0.25 deadlock penalty on mathematically infeasible negotiations while preserving all 162 feasible deals.

---

## 3. Quick Start & Evaluation Instructions

### Prerequisites
- Python 3.10+ (Standard Library only for the competition adapter; `fastapi`, `pydantic` for optional API mode).

### Step 1: Run Official AgentX Benchmark
To run the exact 210-scenario competition evaluation:

```bash
cd tests/agentx/starter_kit/ps2-selling-to-machines
python evaluate.py --seller "../../../../backend/app/seller_agent/agentx_adapter.py" --no-baseline
```

### Step 2: Run All Test Suites

```bash
# From repository root
python -m unittest discover -s tests/agentx -p "test_*.py" -v
```

---

## 4. Repository Structure

```
ProcureAgentic-AgentX-2026/
├── backend/
│   ├── app/
│   │   ├── main.py                     # Standalone FastAPI entrypoint
│   │   └── seller_agent/
│   │       ├── agentx_adapter.py       # Official competition Seller adapter (SCORE 50.8)
│   │       ├── orchestrator.py         # Autonomous negotiation orchestrator
│   │       ├── router.py               # REST endpoints for live seller operations
│   │       ├── config.py               # Clean environment settings
│   │       ├── ARCHITECTURE.md         # Dual architecture documentation
│   │       ├── audit/                  # Audit trail logging
│   │       ├── llm/                    # Dual LLM provider & prompt definitions
│   │       ├── policy/                 # Commercial policy & pricing engine
│   │       ├── protocol/               # Pydantic negotiation schemas
│   │       ├── simulation/             # Autonomous buyer bot simulators
│   │       └── state/                  # Negotiation session manager
├── tests/
│   └── agentx/
│       ├── starter_kit/                # Official competition evaluation harness
│       │   └── ps2-selling-to-machines/
│       │       ├── evaluate.py         # Official benchmark evaluator
│       │       ├── harness.py          # Policy & truthfulness verification
│       │       ├── buyers.py           # Evaluation buyer bots
│       │       ├── store.csv           # Product catalogue
│       │       └── policy.json         # Margin & discount rules
│       ├── unit/                       # Unit tests (inventory, pricing, multi-SKU)
│       ├── integration/                # API endpoint integration tests
│       └── negotiation_scenarios/      # Multi-round concession flow tests
├── benchmarks/                         # Benchmark methodology & test scenarios
├── docs/                               # Additional AgentX architecture documentation
├── policy.json                         # Competition policy configuration
├── store.json                          # Store catalog in JSON format
├── requirements.txt                    # Minimal dependencies
└── README.md                           # This documentation
```

---

## 5. Dual-Architecture Disclosure

- **Official Competition Adapter (`agentx_adapter.py`)**: 100% deterministic, offline, policy-guarded Python execution. No external LLM or network API was invoked during the official 50.8 benchmark run.
- **Enterprise Platform Engine (`orchestrator.py` & `provider.py`)**: Supports optional Google Gemini (`gemini-2.5-flash`) integration for natural language explanation and multi-attribute B2B workflows.
