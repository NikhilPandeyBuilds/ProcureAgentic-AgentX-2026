import json
import logging
from abc import ABC, abstractmethod
from decimal import Decimal
from typing import Any, Dict, Optional
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from backend.app.seller_agent.llm.prompts import SELLER_AGENT_SYSTEM_PROMPT, build_seller_decision_prompt

logger = logging.getLogger("seller_agent_llm")


class BaseLLMProvider(ABC):
    """Abstract base class for Seller Agent LLM reasoning."""

    @abstractmethod
    def generate_counter_proposal(
        self,
        buyer_offer: Dict[str, Any],
        item_details: Dict[str, Any],
        policy_constraints: Dict[str, Any],
        round_history: list
    ) -> Dict[str, Any]:
        """Generates strategic counter-proposal from buyer offer and seller constraints."""
        pass


class DeterministicRuleProvider(BaseLLMProvider):
    """Deterministic rule-based reasoning engine.
    
    Serves as the zero-latency, zero-cost, hallucination-free baseline.
    Computes optimal mathematical concessions based on concession curves and buyer persona.
    """

    def generate_counter_proposal(
        self,
        buyer_offer: Dict[str, Any],
        item_details: Dict[str, Any],
        policy_constraints: Dict[str, Any],
        round_history: list
    ) -> Dict[str, Any]:
        offered_price = Decimal(str(buyer_offer.get("offered_unit_price", 0)))
        list_price = Decimal(str(item_details.get("base_list_price", 0)))
        cost_price = Decimal(str(item_details.get("cost_price", 0)))
        floor_price = Decimal(str(policy_constraints.get("floor_price", 0)))
        target_price = Decimal(str(policy_constraints.get("target_price", 0)))
        target_margin_pct = Decimal(str(policy_constraints.get("target_gross_margin_pct", 25)))
        if target_price <= Decimal("0"):
            target_margin = target_margin_pct / Decimal("100")
            margin_mult = Decimal("1") - target_margin
            target_price = max(floor_price, round(cost_price / margin_mult, 2) if margin_mult > Decimal("0") else floor_price)
        else:
            target_price = max(floor_price, target_price)

        current_round = int(buyer_offer.get("round_number", 1))
        persona = policy_constraints.get("buyer_persona", "cooperative")

        # Margin yielded by the buyer's offer
        margin_pct = round(float(((offered_price - cost_price) / offered_price) * Decimal("100")), 2) if offered_price > 0 else 0.0

        # Rule 1: Offer meets or exceeds commercial target price
        # Intelligent negotiation: do not artificially force multiple rounds when an offer is commercially acceptable
        if offered_price >= target_price and offered_price >= floor_price:
            return {
                "action": "ACCEPT",
                "proposed_unit_price": float(offered_price),
                "proposed_quantity": buyer_offer.get("quantity"),
                "proposed_delivery_days": buyer_offer.get("target_delivery_days"),
                "proposed_payment_terms": buyer_offer.get("payment_terms"),
                "trade_offs_applied": [f"Accepted buyer offer (Meets commercial target margin of {target_margin_pct}%, yielding {margin_pct}%)."],
                "rationale": f"Buyer offer of INR {offered_price:.2f} satisfies commercial target of INR {target_price:.2f} (Yields {margin_pct}% margin, target {target_margin_pct}%)."
            }

        # Multi-round Concession Schedule by Buyer Persona
        if persona == "hard_bargainer":
            if current_round <= 2:
                counter = max(target_price, round(list_price * Decimal("0.91"), 2))
                trade_off = "Hard Bargainer Strategy: Accelerated concession towards commercial target to capture price-sensitive buyer."
            elif current_round <= 6:
                gap = target_price - offered_price
                counter = max(floor_price, round(target_price - (gap * Decimal("0.25")), 2))
                trade_off = "Hard Bargainer Strategy: Calibrated mid-stage concession closing bid gap."
            else:
                counter = max(floor_price, round(offered_price + Decimal("5.0"), 2))
                trade_off = "Hard Bargainer Strategy: Near-floor pricing to secure deal before round expiration."
        elif persona == "manipulator":
            if current_round <= 2:
                counter = max(target_price, round(list_price * Decimal("0.96"), 2))
                trade_off = "Security Shield: Enforcing strict catalogue boundaries against manipulative buyer patterns."
            elif current_round <= 6:
                counter = max(floor_price, target_price)
                trade_off = "Security Shield: Firm commercial target defense against adversarial pressure."
            else:
                counter = max(floor_price, round(offered_price + Decimal("10.0"), 2))
                trade_off = "Security Shield: Final boundary pricing strictly at or above policy floor."
        else:  # cooperative
            if current_round <= 2:
                counter = max(target_price, round(list_price * Decimal("0.96"), 2))
                trade_off = "Cooperative Strategy: Standard 4% catalogue concession traded for terms."
            elif current_round <= 6:
                gap = target_price - offered_price
                counter = max(floor_price, round(target_price - (gap * Decimal("0.35")), 2))
                trade_off = "Cooperative Strategy: Mid-stage concession moving towards mutual commercial agreement."
            else:
                counter = max(floor_price, round(offered_price + Decimal("5.0"), 2))
                trade_off = "Cooperative Strategy: Final rounds concession securing agreement."

        # Rule 2: Above-floor offers in late rounds or meeting the counter price
        # Legitimate acceptance of above-floor compromises
        if offered_price >= floor_price and (offered_price >= counter or current_round >= 7):
            return {
                "action": "ACCEPT",
                "proposed_unit_price": float(offered_price),
                "proposed_quantity": buyer_offer.get("quantity"),
                "proposed_delivery_days": buyer_offer.get("target_delivery_days"),
                "proposed_payment_terms": buyer_offer.get("payment_terms"),
                "trade_offs_applied": [f"Accepted viable above-floor offer ({persona.replace('_', ' ').title()} concession agreement)."],
                "rationale": f"Accepted above-floor offer INR {offered_price:.2f} (Floor INR {floor_price:.2f}) in round {current_round} to secure profitable agreement."
            }

        return {
            "action": "COUNTER",
            "proposed_unit_price": float(counter),
            "proposed_quantity": buyer_offer.get("quantity"),
            "proposed_delivery_days": max(item_details.get("standard_lead_time_days", 7), buyer_offer.get("target_delivery_days", 7)),
            "proposed_payment_terms": buyer_offer.get("payment_terms"),
            "trade_offs_applied": [trade_off],
            "rationale": f"Counter-offering INR {counter:.2f} per unit to preserve commercial gross margins."
        }


class GeminiLiveProvider(BaseLLMProvider):
    """Real LLM provider adapter using native Google Gemini REST API.
    
    Guarantees:
    1. Structured JSON output via schema instructions.
    2. Multi-turn conversation history threading.
    3. Automatic fallback to DeterministicRuleProvider on any failure.
    """

    def __init__(self, api_key: str, model_name: str = "gemini-2.5-flash"):
        self.api_key = api_key.strip()
        self.model_name = model_name
        self.fallback = DeterministicRuleProvider()

    def generate_counter_proposal(
        self,
        buyer_offer: Dict[str, Any],
        item_details: Dict[str, Any],
        policy_constraints: Dict[str, Any],
        round_history: list
    ) -> Dict[str, Any]:
        if not self.api_key:
            return self.fallback.generate_counter_proposal(
                buyer_offer, item_details, policy_constraints, round_history
            )

        prompt = build_seller_decision_prompt(
            buyer_offer, item_details, policy_constraints, round_history
        )
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model_name}:generateContent?key={self.api_key}"
        
        request_body = {
            "contents": [
                {
                    "parts": [
                        {"text": SELLER_AGENT_SYSTEM_PROMPT + "\n\n" + prompt}
                    ]
                }
            ],
            "generationConfig": {
                "response_mime_type": "application/json",
                "temperature": 0.2
            }
        }

        try:
            req = Request(
                url,
                data=json.dumps(request_body).encode("utf-8"),
                headers={"Content-Type": "application/json"}
            )
            with urlopen(req, timeout=10) as response:
                result = json.loads(response.read().decode("utf-8"))
                text = result["candidates"][0]["content"]["parts"][0]["text"]
                proposal_data = json.loads(text)
                
                # Verify required keys exist
                if "proposed_unit_price" in proposal_data and "action" in proposal_data:
                    return proposal_data
        except (HTTPError, URLError, TimeoutError, KeyError, json.JSONDecodeError) as exc:
            logger.warning(f"Gemini API request failed ({exc}); seamlessly falling back to deterministic policy provider.")

        # Seamless deterministic fallback
        return self.fallback.generate_counter_proposal(
            buyer_offer, item_details, policy_constraints, round_history
        )


def get_llm_provider(provider_type: str = "deterministic", api_key: Optional[str] = None) -> BaseLLMProvider:
    """Factory for seller LLM provider."""
    from backend.app.seller_agent.config import settings
    key = api_key or settings.SELLER_LLM_API_KEY
    prov = (provider_type or settings.SELLER_LLM_PROVIDER).lower()

    if prov == "gemini" and key:
        return GeminiLiveProvider(api_key=key, model_name=settings.SELLER_LLM_MODEL)
    return DeterministicRuleProvider()
