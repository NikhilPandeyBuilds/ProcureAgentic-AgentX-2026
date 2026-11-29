# AgentX Autonomous Seller Agent — Architecture & Design

## 1. Executive Overview

The AgentX Seller Agent is an autonomous B2B wholesale negotiation system designed for Techfest IIT Bombay's AgentX 2026.
It empowers industrial suppliers and manufacturers to negotiate inbound buyer RFQs and procurement inquiries 24/7 with zero human latency.

## 2. Core Architectural Principle

```
┌────────────────────────────────────────────────────────┐
│               INCOMING BUYER OFFER                     │
└──────────────────────────┬─────────────────────────────┘
                           │
                           ▼
┌────────────────────────────────────────────────────────┐
│   STRATEGIC REASONING LAYER (LLM / Concession Curves)  │
│   • Evaluates trade-offs (price vs volume vs terms)    │
│   • Proposes strategic counter-offers                  │
└──────────────────────────┬─────────────────────────────┘
                           │
                           ▼
┌────────────────────────────────────────────────────────┐
│     HARD DETERMINISTIC POLICY GUARDRAIL (Zero LLM)     │
│   • Enforces Floor Price & Minimum Gross Margin        │
│   • Enforces Inventory Stock & Manufacturing Lead-Times│
│   • Enforces Maximum Negotiation Rounds                │
│   • Clamps or Rejects any non-compliant LLM proposal  │
└──────────────────────────┬─────────────────────────────┘
                           │
                           ▼
┌────────────────────────────────────────────────────────┐
│              BINDING COUNTER-PROPOSAL                  │
└────────────────────────────────────────────────────────┘
```

**Cardinal Rule**: *"The AI reasoning engine decides what could be proposed; deterministic software strictly validates what may be sent to the buyer."*

## 3. Directory Layout

```
backend/app/seller_agent/
├── protocol/       # Pydantic data schemas (BuyerOffer, SellerCounterProposal, etc.)
├── policy/         # Deterministic commercial rules, pricing floor, inventory checks
├── llm/            # LLM provider abstractions, prompts, structured output parsers
├── state/          # Multi-turn session manager and turn history
├── audit/          # Tamper-evident audit logging for autonomous decisions
├── simulation/     # Synthetic buyer agent for automated self-play testing
├── orchestrator.py # Master decision loop tying components together
└── router.py       # REST API endpoints (/api/seller/*)
```

## 4. API Endpoints

- `GET  /api/seller/health` — Status and engine capabilities.
- `GET  /api/seller/inventory` — Live warehouse catalogue and stock counts.
- `GET  /api/seller/policies` — Active commercial rules, floor margins, allowed terms.
- `POST /api/seller/negotiate/respond` — Evaluates inbound buyer offer and returns counter-proposal.
- `GET  /api/seller/negotiations` — Lists active and historical negotiation sessions.
- `GET  /api/seller/negotiations/{id}` — Full turn-by-turn history of a specific session.
- `GET  /api/seller/audit-logs` — Audited rationale and policy compliance records.
- `POST /api/seller/simulate/buyer-turn` — Generates synthetic buyer counter for benchmarking.
