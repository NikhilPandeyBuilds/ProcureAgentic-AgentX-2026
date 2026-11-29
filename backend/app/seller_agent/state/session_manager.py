import uuid
from datetime import datetime, timezone
from decimal import Decimal
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class NegotiationTurn(BaseModel):
    turn_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    round_number: int
    speaker: str  # "BUYER" or "SELLER"
    action: str
    price: Decimal
    quantity: int
    delivery_days: int
    payment_terms: str
    message_or_rationale: str
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class NegotiationSession(BaseModel):
    session_id: str
    sku: str
    item_name: str
    buyer_agent_id: str = "buyer-default"
    status: str = "ACTIVE"  # "ACTIVE", "AGREED", "REJECTED", "WALK_AWAY"
    initial_buyer_price: Decimal
    current_seller_price: Optional[Decimal] = None
    final_agreed_price: Optional[Decimal] = None
    turns: List[NegotiationTurn] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class SessionManager:
    """In-memory session registry with persistence adapter interface."""
    
    _sessions: Dict[str, NegotiationSession] = {}

    @classmethod
    def get_or_create(
        cls,
        session_id: str,
        sku: str,
        item_name: str,
        initial_price: Decimal,
        buyer_id: str = "buyer-sim"
    ) -> NegotiationSession:
        if session_id not in cls._sessions:
            cls._sessions[session_id] = NegotiationSession(
                session_id=session_id,
                sku=sku,
                item_name=item_name,
                initial_buyer_price=initial_price,
                buyer_agent_id=buyer_id
            )
        return cls._sessions[session_id]

    @classmethod
    def get_session(cls, session_id: str) -> Optional[NegotiationSession]:
        return cls._sessions.get(session_id)

    @classmethod
    def list_sessions(cls) -> List[NegotiationSession]:
        return list(cls._sessions.values())

    @classmethod
    def add_turn(cls, session_id: str, turn: NegotiationTurn) -> None:
        session = cls.get_session(session_id)
        if session:
            session.turns.append(turn)
            session.updated_at = datetime.now(timezone.utc)
            if turn.speaker == "SELLER":
                session.current_seller_price = turn.price
            if turn.action in ("ACCEPT", "AGREED"):
                session.status = "AGREED"
                session.final_agreed_price = turn.price
            elif turn.action in ("REJECT", "WALK_AWAY"):
                session.status = "REJECTED"
