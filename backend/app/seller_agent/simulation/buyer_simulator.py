from decimal import Decimal
from typing import Dict, Any
from backend.app.seller_agent.protocol.schemas import BuyerOffer, PaymentTerm


class BuyerSimulator:
    """Synthetic Buyer Agent for self-play, benchmarks, and multi-turn negotiation simulation."""

    @staticmethod
    def generate_counter_turn(
        session_id: str,
        round_number: int,
        sku: str,
        item_name: str,
        seller_proposal: Dict[str, Any],
        persona: str = "MODERATE"
    ) -> BuyerOffer:
        """Generates synthetic buyer response to a seller's counter-proposal."""
        seller_price = Decimal(str(seller_proposal.get("proposed_unit_price", 100)))
        qty = int(seller_proposal.get("proposed_quantity", 100))
        target_days = int(seller_proposal.get("proposed_delivery_days", 7))
        
        # Concession curves based on buyer persona
        if persona == "AGGRESSIVE":
            # Aggressive buyer yields only 2% per round
            offered_price = round(seller_price * Decimal("0.90"), 2)
        elif persona == "MODERATE":
            # Moderate buyer splits half the difference
            offered_price = round(seller_price * Decimal("0.96"), 2)
        else: # ENTERPRISE
            # Enterprise buyer accepts reasonable terms quickly for speed
            offered_price = round(seller_price * Decimal("0.98"), 2)

        return BuyerOffer(
            session_id=session_id,
            round_number=round_number,
            sku=sku,
            item_name=item_name,
            quantity=qty,
            offered_unit_price=offered_price,
            target_delivery_days=target_days,
            payment_terms=PaymentTerm.NET_30,
            additional_notes=f"Synthetic Buyer Turn (Persona: {persona}, R{round_number})"
        )
