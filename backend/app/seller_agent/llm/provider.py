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
    Computes optimal mathematical concessions based on concession curves.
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
        target_margin = Decimal(str(policy_constraints.get("target_gross_margin_pct", 20))) / Decimal("100")
        target_price = round(cost_price / (Decimal("1") - target_margin), 2)
        current_round = int(buyer_offer.get("round_number", 1))

        # Check if buyer already meets target price
        if offered_price >= target_price:
            return {
                "action": "ACCEPT",
                "proposed_unit_price": float(offered_price),
                "proposed_quantity": buyer_offer.get("quantity"),
                "proposed_delivery_days": buyer_offer.get("target_delivery_days"),
                "proposed_payment_terms": buyer_offer.get("payment_terms"),
                "trade_offs_applied": ["Accepted buyer offer (Meets seller target profit margin)."],
                "rationale": f"Buyer offer of INR {offered_price} satisfies commercial target of INR {target_price}."
            }

        # Multi-round concession curve (supporting up to 10 rounds)
        # Early rounds (1-3): Minor concessions from list price
        # Mid rounds (4-7): Gradual concession towards target price
        # Late rounds (8-10): Approaching floor price
        if current_round <= 2:
            counter = max(floor_price, round(list_price * Decimal("0.96"), 2))
            trade_off = "Initial concession: 4% catalogue discount."
        elif current_round <= 6:
            gap = target_price - offered_price
            counter = max(floor_price, round(target_price - (gap * Decimal("0.35")), 2))
            trade_off = "Mid-stage concession: Trading price reduction for standard payment terms."
        else:
            counter = max(floor_price, round(offered_price + Decimal("5.0"), 2))
            trade_off = "Final rounds concession: Near-floor pricing with strict commitment."

        return {
            "action": "COUNTER",
            "proposed_unit_price": float(counter),
            "proposed_quantity": buyer_offer.get("quantity"),
            "proposed_delivery_days": max(item_details.get("standard_lead_time_days", 7), buyer_offer.get("target_delivery_days", 7)),
            "proposed_payment_terms": buyer_offer.get("payment_terms"),
            "trade_offs_applied": [trade_off],
            "rationale": f"Counter-offering INR {counter} per unit to preserve commercial gross margins."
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
