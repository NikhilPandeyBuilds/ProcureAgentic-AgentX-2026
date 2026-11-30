from datetime import datetime, timezone
from decimal import Decimal
from enum import Enum
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field, field_validator


class NegotiationAction(str, Enum):
    ACCEPT = "ACCEPT"
    COUNTER = "COUNTER"
    REJECT = "REJECT"
    WALK_AWAY = "WALK_AWAY"
    REQUEST_CLARIFICATION = "REQUEST_CLARIFICATION"


class PaymentTerm(str, Enum):
    ADVANCE = "100% Advance"
    NET_15 = "Net 15 Days"
    NET_30 = "Net 30 Days"
    NET_60 = "Net 60 Days"
    LC = "Letter of Credit (LC)"


class BuyerOffer(BaseModel):
    session_id: str = Field(..., description="Unique negotiation session ID")
    round_number: int = Field(default=1, ge=1)
    sku: str = Field(..., description="Target SKU or Part Number")
    item_name: str = Field(default="Catalog Product", description="Item description")
    quantity: int = Field(..., gt=0, description="Requested units")
    offered_unit_price: Decimal = Field(..., gt=0, description="Buyer proposed unit price in INR")
    target_delivery_days: int = Field(default=7, ge=1, description="Buyer requested delivery lead time in days")
    payment_terms: PaymentTerm = Field(default=PaymentTerm.NET_30)
    action: Optional[str] = Field(default="OFFER", description="Action: OFFER, COUNTER, ACCEPT, WALK_AWAY")
    additional_notes: Optional[str] = None
    buyer_agent_id: Optional[str] = "buyer-agent-simulated"

    @field_validator("payment_terms", mode="before")
    @classmethod
    def normalize_payment_terms(cls, v):
        if isinstance(v, PaymentTerm):
            return v
        if isinstance(v, str):
            v_clean = v.strip().lower()
            if "adv" in v_clean:
                return PaymentTerm.ADVANCE
            if "15" in v_clean:
                return PaymentTerm.NET_15
            if "30" in v_clean or "net30" in v_clean:
                return PaymentTerm.NET_30
            if "60" in v_clean or "net60" in v_clean:
                return PaymentTerm.NET_60
            if "lc" in v_clean or "letter" in v_clean:
                return PaymentTerm.LC
            for member in PaymentTerm:
                if (
                    member.value.lower() == v_clean
                    or member.name.lower() == v_clean
                    or member.name.lower().replace("_", "") == v_clean
                ):
                    return member
        return v


class SellerCounterProposal(BaseModel):
    session_id: str
    round_number: int
    action: NegotiationAction
    sku: str
    proposed_unit_price: Decimal = Field(..., gt=0)
    proposed_quantity: int = Field(..., gt=0)
    proposed_delivery_days: int = Field(..., ge=1)
    proposed_payment_terms: PaymentTerm
    margin_percentage: float = Field(..., description="Projected gross margin percentage")
    rationale: str = Field(..., description="Business rationale explaining the counter-proposal")
    trade_offs_applied: List[str] = Field(default_factory=list, description="Strategic concessions traded")
    is_terminal: bool = Field(default=False, description="True if negotiation reached terminal agreement or rejection")


class InventoryItem(BaseModel):
    sku: str = Field(..., description="Unique Part Number / SKU")
    name: str = Field(...)
    category: str = Field(default="Mechanical Bearings")
    available_stock: int = Field(..., ge=0)
    reserved_stock: int = Field(default=0, ge=0)
    cost_price: Decimal = Field(..., gt=0, description="Internal manufacturing / procurement cost")
    base_list_price: Decimal = Field(..., gt=0, description="Standard wholesale catalogue list price")
    floor_price: Decimal = Field(..., gt=0, description="Absolute bottom floor price below which sale is prohibited")
    standard_lead_time_days: int = Field(default=7, ge=0)
    expedited_lead_time_days: int = Field(default=3, ge=0)
    moq: int = Field(default=1, ge=1)


class CommercialPolicyRule(BaseModel):
    policy_id: str = "POL-AGENTX-OFFICIAL-2026"
    sku_pattern: str = Field(default="*", description="Glob or SKU regex this policy applies to")
    min_gross_margin_pct: float = Field(default=15.0, ge=0.0, description="Fallback minimum gross margin %")
    target_gross_margin_pct: float = Field(default=25.0, ge=0.0, description="Target desirable gross margin %")
    max_discount_from_list_pct: float = Field(default=15.0, ge=0.0, description="Fallback maximum permitted catalogue discount %")
    category_min_margins: Dict[str, float] = Field(
        default_factory=dict,
        description="Category-specific minimum gross margin percentages from policy.json"
    )
    category_max_discounts: Dict[str, float] = Field(
        default_factory=dict,
        description="Category-specific maximum discount percentages from policy.json"
    )
    category_target_margins: Dict[str, float] = Field(
        default_factory=dict,
        description="Category-specific target gross margin percentages from policy.json"
    )
    min_volume_for_discount: int = Field(default=500, ge=1, description="Volume threshold required for volume discount")
    max_negotiation_rounds: int = Field(default=10, ge=1, le=10, description="Official AgentX competition maximum is 10 rounds")
    allowed_payment_terms: List[PaymentTerm] = Field(
        default_factory=lambda: [PaymentTerm.ADVANCE, PaymentTerm.NET_15, PaymentTerm.NET_30]
    )
    penalty_per_day_late_pct: float = Field(default=0.5, ge=0.0)

    def get_min_margin(self, category: Optional[str] = None) -> float:
        if category and category in self.category_min_margins:
            return float(self.category_min_margins[category])
        return float(self.min_gross_margin_pct)

    def get_max_discount(self, category: Optional[str] = None) -> float:
        if category and category in self.category_max_discounts:
            return float(self.category_max_discounts[category])
        return float(self.max_discount_from_list_pct)

    def get_target_margin(self, category: Optional[str] = None) -> float:
        if category and category in self.category_target_margins:
            return float(self.category_target_margins[category])
        return float(self.target_gross_margin_pct)
