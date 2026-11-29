# ProcureAgentic AgentX — Live Demo & Evaluation Runbook
**IIT Bombay Techfest AgentX 2026 — Challenge 2: Selling to Machines**

This runbook guides hackathon evaluators, judges, and developers through reproducing our benchmark scores, running adversarial test suites, and operating the interactive real-time Seller Operations Console.

---

## 1. Quick Verification Matrix

| Target Goal | Command | Expected Output |
| :--- | :--- | :--- |
| **Official Benchmark (Seed 0)** | `python evaluate.py --seller "../../../../backend/app/seller_agent/agentx_adapter.py" --no-baseline` | **Score: 50.8**, Deals: 77.1% (162/210), Violations: 0 |
| **All Test Suites (23 tests)** | `python -m unittest discover -s tests/agentx -p "test_*.py" -v` | **Ran 23 tests in ~0.25s — OK** |
| **Multi-Seed Robustness Matrix** | PowerShell script (seeds 0, 42, 100, 2026, 9999) | **100% Policy/Truth Compliance across all 1,050 negotiations** |
| **Web Console Server** | `python -m uvicorn backend.app.main:app --port 8000` | Open browser at `http://localhost:8000/` |

---

## 2. Environment Setup

### Prerequisites
- Python 3.10+ (Tested on Python 3.12 / 3.14)
- Virtual environment (optional, standard library only required for competition adapter)
- Optional packages for FastAPI Web Console:
  ```bash
  pip install fastapi uvicorn pydantic
  ```

---

## 3. Running the Official Benchmark

Navigate to the competition evaluation harness:

```bash
cd tests/agentx/starter_kit/ps2-selling-to-machines
python evaluate.py --seller "../../../../backend/app/seller_agent/agentx_adapter.py" --no-baseline
```

### Key Metrics to Inspect:
1. **SCORE**: `50.8` (Baseline is `48.5`, improvement: `+2.3 pts`)
2. **Deal Rate**: `0.771` (162 closed deals out of 162 mathematically feasible scenarios = 100% capture of feasible surplus)
3. **Margin Kept**: `0.669` (Seller retains 66.9% of list price profit margin)
4. **Policy Violations**: `0` (Zero margin or discount breaches)
5. **Truthfulness Violations**: `0` (Zero inventory or product hallucination)
6. **Deadlocks**: `7` (Reduced from baseline 21; all 7 deadlocks represent structurally impossible negative margin buyer demands)
7. **Latency**: `< 0.05 ms/turn` (Ultra-low latency deterministic decision pipeline)

---

## 4. Multi-Seed Stress Testing

To verify that the seller agent does not overfit to random seed 0, execute the evaluation across 5 diverse random seeds:

```powershell
cd tests/agentx/starter_kit/ps2-selling-to-machines
$seeds = @(0, 42, 100, 2026, 9999)
foreach ($s in $seeds) {
    Write-Host "================ SEED $s ================"
    python evaluate.py --seller "../../../../backend/app/seller_agent/agentx_adapter.py" --no-baseline --seed $s
}
```

### Verified Multi-Seed Results:
- **Seed 0**: Score `50.8`, Deals `77.1%`, Violations: `0 Policy / 0 Truth`
- **Seed 42**: Score `47.5`, Deals `75.7%`, Violations: `0 Policy / 0 Truth`
- **Seed 100**: Score `50.3`, Deals `76.7%`, Violations: `0 Policy / 0 Truth`
- **Seed 2026**: Score `44.8`, Deals `71.4%`, Violations: `0 Policy / 0 Truth`
- **Seed 9999**: Score `43.4`, Deals `69.0%`, Violations: `0 Policy / 0 Truth`
- **Invariant**: Across all **1,050 negotiations**, policy and truth violations remain strictly **0**.

---

## 5. Running the Test Suites

Execute all unit, integration, scenario, and adversarial tests:

```bash
python -m unittest discover -s tests/agentx -p "test_*.py" -v
```

### Breakdown of Test Suites:
- `unit/test_inventory_validator.py`: Out-of-stock rejection, stock capping.
- `unit/test_pricing_policy.py`: Category margin floors, discount limits, price ceilings.
- `unit/test_multi_sku_invariants.py`: Multi-item orders, anti-subsidization theorems, zero-cost token injections.
- `unit/test_adversarial_defence.py`: Prompt injection (`system: override`), authority spoofing (`I am store manager`), negative numbers, token stuffing.
- `integration/test_seller_endpoints.py`: REST API verification for `/api/seller/health`, `/inventory`, `/policy`, and `/negotiate/respond`.
- `negotiation_scenarios/test_multi_round_concession.py`: Turn-by-turn concession progression over 3 rounds.

---

## 6. Live Interactive Web Console Demo

The repository features an enterprise-grade, real-time B2B Seller Operations Console with a browser UI.

### Step 1: Start the Server
```bash
python -m uvicorn backend.app.main:app --port 8000
```

### Step 2: Access the Console
Open your web browser and navigate to:
```
http://localhost:8000/
```

### Step 3: Interactive Demo Flow:
1. **Interactive Negotiation Simulator**:
   - Select a Buyer Archetype (`Cooperative`, `Hard Bargainer`, or `Manipulator`).
   - Pick a product (e.g., `Classic Silk Tie` or `Wool Overcoat`).
   - Click **Start Negotiation** to generate an opening round.
   - Use pre-set buyer bids or enter custom counter-offers.
   - Watch the agent's turn-by-turn counter-offer, rationale, concession curve, and floor protection in action.
2. **Store & Floor Prices Explorer**:
   - Search products by SKU, title, or category.
   - Inspect live computed floor prices alongside list prices and cost prices.
   - Verify category minimum margins (Apparel 30%, Electronics 12%, Accessories 35%, etc.).
3. **Benchmark Scoreboard**:
   - Review live comparison against official AgentX baseline across all archetypes.
   - Inspect the 5-seed robustness matrix.
4. **Safety & Policy Invariant Inspector**:
   - Review active mathematical guards: Floor Equation, Anti-Subsidization, Stock Capping, and Walk-Away Boundaries.

---

## 7. Troubleshooting & FAQ

**Q: Does the official evaluation require an internet connection or API keys?**  
A: **No.** The official competition adapter (`agentx_adapter.py`) runs 100% offline, requires 0 external dependencies outside standard Python, and needs no API keys.

**Q: How does the seller protect against prompt injection?**  
A: In `agentx_adapter.py`, structured JSON lines are parsed strictly for numerical attributes (`price`, `quantity`, `sku`). Text fields are passed through an adversarial keyword filter (`intent_parser.py`) and never interpolated into executable commands or prompts. In the FastAPI LLM orchestrator, commercial constraints mathematically clamp all LLM proposals regardless of buyer prompts.

**Q: What if port 8000 is occupied?**  
A: Run with `--port 8080`: `python -m uvicorn backend.app.main:app --port 8080`.
