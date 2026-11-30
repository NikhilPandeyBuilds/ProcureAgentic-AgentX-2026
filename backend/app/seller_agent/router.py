from decimal import Decimal
from typing import Dict, Any, List, Optional
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field

from backend.app.seller_agent.protocol.schemas import (
    BuyerOffer,
    SellerCounterProposal,
    InventoryItem,
    CommercialPolicyRule,
    PaymentTerm
)
from backend.app.seller_agent.orchestrator import SellerAgentOrchestrator
from backend.app.seller_agent.state.session_manager import SessionManager, NegotiationSession
from backend.app.seller_agent.config import settings
from backend.app.seller_agent.audit.seller_audit import SellerAuditLogger
from backend.app.seller_agent.simulation.buyer_simulator import BuyerSimulator
from backend.app.seller_agent.policy.policy_loader import PolicyLoader, StoreDataLoader
from backend.app.seller_agent.policy.intent_parser import IntentParser

router = APIRouter(prefix="/seller", tags=["AgentX Seller Agent System"])

# In-memory default catalogue fallback
DEFAULT_INVENTORY: Dict[str, InventoryItem] = {
    "SKF-6205": InventoryItem(
        sku="SKF-6205",
        name="Deep Groove Ball Bearing 6205 (25x52x15 mm)",
        category="Mechanical Bearings",
        available_stock=5000,
        reserved_stock=250,
        cost_price=Decimal("150.00"),
        base_list_price=Decimal("220.00"),
        floor_price=Decimal("172.00"),
        standard_lead_time_days=5,
        expedited_lead_time_days=2,
        moq=50
    ),
    "SKF-605": InventoryItem(
        sku="SKF-605",
        name="Miniature Ball Bearing 605 (5x14x5 mm)",
        category="Mechanical Bearings",
        available_stock=2500,
        reserved_stock=100,
        cost_price=Decimal("120.00"),
        base_list_price=Decimal("185.00"),
        floor_price=Decimal("140.00"),
        standard_lead_time_days=7,
        expedited_lead_time_days=3,
        moq=100
    ),
    "FAG-6308": InventoryItem(
        sku="FAG-6308",
        name="Heavy Duty Deep Groove Ball Bearing 6308",
        category="Mechanical Bearings",
        available_stock=800,
        reserved_stock=50,
        cost_price=Decimal("450.00"),
        base_list_price=Decimal("680.00"),
        floor_price=Decimal("520.00"),
        standard_lead_time_days=10,
        expedited_lead_time_days=4,
        moq=20
    ),
}

def get_active_store() -> Dict[str, InventoryItem]:
    loaded = StoreDataLoader.load_store(settings.SELLER_STORE_FILE)
    return loaded if loaded else DEFAULT_INVENTORY

def get_active_policy() -> CommercialPolicyRule:
    return PolicyLoader.load_policy(settings.SELLER_POLICY_FILE)

DEFAULT_POLICY = get_active_policy()
orchestrator = SellerAgentOrchestrator()


@router.get("/health")
def seller_health():
    return {
        "status": "ONLINE",
        "subsystem": "AgentX Autonomous Seller Agent System",
        "version": "1.0.0-agentx",
        "official_max_rounds": 10,
        "capabilities": [
            "Autonomous Multi-Turn Negotiation (Max 10 Rounds)",
            "Category-Specific Policy Enforcement via policy.json",
            "Store Stock Truthfulness Verification via store.json",
            "Deterministic Margin Floor Defense",
            "Buyer Agent Simulation",
            "Audited Decision Logging"
        ]
    }


@router.get("/inventory", response_model=List[InventoryItem])
def get_inventory():
    return list(get_active_store().values())


@router.get("/policies", response_model=CommercialPolicyRule)
def get_policy():
    return get_active_policy()


@router.post("/negotiate/respond", response_model=SellerCounterProposal)
def process_buyer_offer_endpoint(offer: BuyerOffer):
    store = get_active_store()
    policy = get_active_policy()
    item = store.get(offer.sku)
    if not item:
        # Fallback dynamic item creation if SKU not in store data
        item = InventoryItem(
            sku=offer.sku,
            name=offer.item_name,
            available_stock=1000,
            cost_price=round(offer.offered_unit_price * Decimal("0.75"), 2),
            base_list_price=round(offer.offered_unit_price * Decimal("1.20"), 2),
            floor_price=round(offer.offered_unit_price * Decimal("0.85"), 2),
            standard_lead_time_days=7
        )
    return orchestrator.process_buyer_offer(offer, item, policy)


@router.get("/negotiations", response_model=List[NegotiationSession])
def list_negotiation_sessions():
    return SessionManager.list_sessions()


@router.get("/negotiations/{session_id}", response_model=NegotiationSession)
def get_negotiation_session(session_id: str):
    session = SessionManager.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Negotiation session not found.")
    return session


@router.get("/audit-logs")
def get_audit_logs(session_id: Optional[str] = Query(None)):
    return SellerAuditLogger.get_entries(session_id)


class SimulationRequest(BaseModel):
    session_id: str
    round_number: int
    sku: str
    item_name: str
    seller_proposal: Dict[str, Any]
    buyer_persona: str = "cooperative"
    initial_bid: Optional[float] = None


@router.post("/simulate/buyer-turn", response_model=BuyerOffer)
def simulate_buyer_turn_endpoint(req: SimulationRequest):
    return BuyerSimulator.generate_counter_turn(
        session_id=req.session_id,
        round_number=req.round_number,
        sku=req.sku,
        item_name=req.item_name,
        seller_proposal=req.seller_proposal,
        persona=req.buyer_persona,
        initial_bid=Decimal(str(req.initial_bid)) if req.initial_bid is not None else None
    )


class IntentParseRequest(BaseModel):
    text: str


@router.post("/intent/parse")
def parse_buyer_intent_endpoint(req: IntentParseRequest):
    """Parses natural language buyer inquiry into structured purchasing parameters and adversarial checks."""
    store = get_active_store()
    catalog = {sku: item.model_dump() for sku, item in store.items()}
    return IntentParser.parse_buyer_text(req.text, catalog)

