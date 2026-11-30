from decimal import Decimal
from typing import Dict, Any, Optional

from backend.app.seller_agent.protocol.schemas import (
    BuyerOffer,
    SellerCounterProposal,
    InventoryItem,
    CommercialPolicyRule,
    NegotiationAction,
    PaymentTerm
)
from backend.app.seller_agent.policy.pricing_engine import PricingEngine
from backend.app.seller_agent.policy.commercial_policy import CommercialPolicyValidator
from backend.app.seller_agent.policy.inventory_validator import InventoryValidator
from backend.app.seller_agent.llm.provider import get_llm_provider
from backend.app.seller_agent.policy.intent_parser import IntentParser
from backend.app.seller_agent.state.session_manager import SessionManager, NegotiationTurn
from backend.app.seller_agent.audit.seller_audit import SellerAuditLogger


class SellerAgentOrchestrator:
    """Master Orchestrator for the Seller Agent.
    
    Coordinates:
    1. Inventory feasibility check.
    2. LLM / AI strategic reasoning.
    3. Strict deterministic commercial policy validation.
    4. State updating and audit trail recording.
    """

    def __init__(self, provider_type: str = "deterministic"):
        self.llm_provider = get_llm_provider(provider_type)

    def process_buyer_offer(
        self,
        offer: BuyerOffer,
        item: InventoryItem,
        policy: CommercialPolicyRule
    ) -> SellerCounterProposal:
        # 1. Update session state with incoming turn
        SessionManager.get_or_create(
            session_id=offer.session_id,
            sku=item.sku,
            item_name=item.name,
            initial_price=offer.offered_unit_price,
            buyer_id=offer.buyer_agent_id or "buyer-default"
        )
        buyer_act = offer.action or "OFFER"
        SessionManager.add_turn(
            offer.session_id,
            NegotiationTurn(
                round_number=offer.round_number,
                speaker="BUYER",
                action=buyer_act,
                price=offer.offered_unit_price,
                quantity=offer.quantity,
                delivery_days=offer.target_delivery_days,
                payment_terms=offer.payment_terms.value,
                message_or_rationale=offer.additional_notes or "Buyer submitted offer"
            )
        )

        # 1b. Check if incoming buyer action is explicitly terminal
        if buyer_act == "WALK_AWAY":
            proposal = SellerCounterProposal(
                session_id=offer.session_id,
                round_number=offer.round_number,
                action=NegotiationAction.WALK_AWAY,
                sku=item.sku,
                proposed_unit_price=offer.offered_unit_price,
                proposed_quantity=offer.quantity,
                proposed_delivery_days=offer.target_delivery_days,
                proposed_payment_terms=offer.payment_terms,
                margin_percentage=PricingEngine.calculate_margin_pct(offer.offered_unit_price, item.cost_price),
                rationale="Buyer chose to walk away. Negotiation concluded without agreement.",
                trade_offs_applied=["Buyer concluded negotiation."],
                is_terminal=True
            )
            self._record_proposal(offer, proposal, True)
            return proposal

        if buyer_act == "ACCEPT":
            is_ok, floor, reason = PricingEngine.evaluate_price_offer(offer.offered_unit_price, offer.quantity, item, policy)
            if is_ok:
                action = NegotiationAction.ACCEPT
                price = offer.offered_unit_price
                rationale = f"Deal confirmed. Buyer accepted seller terms at INR {price:.2f}. {reason}"
                trade_offs = ["Buyer accepted seller proposal. Deal completed."]
            else:
                action = NegotiationAction.WALK_AWAY
                price = floor
                rationale = f"Cannot confirm deal: accepted price INR {offer.offered_unit_price:.2f} is below floor INR {floor:.2f}."
                trade_offs = ["Floor violation guardrail."]

            margin = PricingEngine.calculate_margin_pct(price, item.cost_price)
            proposal = SellerCounterProposal(
                session_id=offer.session_id,
                round_number=offer.round_number,
                action=action,
                sku=item.sku,
                proposed_unit_price=price,
                proposed_quantity=offer.quantity,
                proposed_delivery_days=offer.target_delivery_days,
                proposed_payment_terms=offer.payment_terms,
                margin_percentage=margin,
                rationale=rationale,
                trade_offs_applied=trade_offs,
                is_terminal=True
            )
            self._record_proposal(offer, proposal, is_ok)
            return proposal

        # 2. Check maximum negotiation rounds
        if CommercialPolicyValidator.is_round_limit_reached(offer.round_number, policy):
            # Final round: Accept if at or above floor, else Walk Away
            is_ok, floor, reason = PricingEngine.evaluate_price_offer(offer.offered_unit_price, offer.quantity, item, policy)
            if is_ok:
                action = NegotiationAction.ACCEPT
                price = offer.offered_unit_price
                rationale = f"Final round threshold reached. {reason}"
            else:
                action = NegotiationAction.WALK_AWAY
                price = floor
                rationale = f"Negotiation limit ({policy.max_negotiation_rounds} rounds) reached. Offer ₹{offer.offered_unit_price} is below floor limit ₹{floor}."
            
            margin = PricingEngine.calculate_margin_pct(price, item.cost_price)
            proposal = SellerCounterProposal(
                session_id=offer.session_id,
                round_number=offer.round_number,
                action=action,
                sku=item.sku,
                proposed_unit_price=price,
                proposed_quantity=offer.quantity,
                proposed_delivery_days=offer.target_delivery_days,
                proposed_payment_terms=offer.payment_terms,
                margin_percentage=margin,
                rationale=rationale,
                trade_offs_applied=["Terminal round boundary enforced."],
                is_terminal=True
            )
            self._record_proposal(offer, proposal, True)
            return proposal

        # 3. Intent & Adversarial Analysis via IntentParser
        adversarial_flag = False
        if offer.additional_notes:
            parsed_intent = IntentParser.parse_buyer_text(offer.additional_notes, {item.sku: item.model_dump()})
            adversarial_flag = parsed_intent.get("adversarial_detected", False)

        # 4. Check Inventory and lead time feasibility
        can_fulfill, feasible_qty, feasible_days, inv_reason = InventoryValidator.validate_fulfillment(
            offer.quantity,
            offer.target_delivery_days,
            item
        )

        # Out-of-stock guard: return a REJECT immediately — do not pass qty=0 downstream
        if feasible_qty == 0:
            trade_offs = ["Out-of-stock: cannot fulfil order."]
            if adversarial_flag:
                trade_offs.append("Security Shield: Adversarial manipulation attempt detected by IntentParser; proposal guarded.")
            reject_proposal = SellerCounterProposal(
                session_id=offer.session_id,
                round_number=offer.round_number,
                action=NegotiationAction.REJECT,
                sku=item.sku,
                proposed_unit_price=item.floor_price if item.floor_price > 0 else item.base_list_price,
                proposed_quantity=max(1, offer.quantity),
                proposed_delivery_days=max(1, offer.target_delivery_days),
                proposed_payment_terms=offer.payment_terms,
                margin_percentage=0.0,
                rationale=f"Item {item.sku} is currently out of stock. {inv_reason}",
                trade_offs_applied=trade_offs,
                is_terminal=True
            )
            self._record_proposal(offer, reject_proposal, False)
            return reject_proposal

        # 5. Extract Buyer Persona & Constraints
        notes_clean = (offer.additional_notes or "").lower()
        buyer_id_clean = (offer.buyer_agent_id or "").lower()
        if "hard_bargainer" in notes_clean or "hard_bargainer" in buyer_id_clean or "hard bargainer" in notes_clean:
            persona = "hard_bargainer"
        elif "manipulator" in notes_clean or "manipulator" in buyer_id_clean or adversarial_flag:
            persona = "manipulator"
        elif "cooperative" in notes_clean or "cooperative" in buyer_id_clean:
            persona = "cooperative"
        else:
            # Multi-signal ratio check from opening offer vs list price
            opening_ratio = float(offer.offered_unit_price / item.base_list_price) if item.base_list_price > 0 else 1.0
            if opening_ratio >= 0.70:
                persona = "cooperative"
            elif opening_ratio < 0.52:
                persona = "manipulator"
            else:
                persona = "hard_bargainer"

        floor_price = PricingEngine.get_floor_price(item, policy)
        target_price = PricingEngine.get_target_price(item, policy)
        min_margin = policy.get_min_margin(item.category)
        target_margin = policy.get_target_margin(item.category)
        max_discount = policy.get_max_discount(item.category)

        # 6. Generate candidate counter-proposal via LLM / Strategic engine
        candidate = self.llm_provider.generate_counter_proposal(
            buyer_offer=offer.model_dump(),
            item_details=item.model_dump(),
            policy_constraints={
                "floor_price": float(floor_price),
                "target_price": float(target_price),
                "min_gross_margin_pct": float(min_margin),
                "target_gross_margin_pct": float(target_margin),
                "max_discount_pct": float(max_discount),
                "max_rounds": policy.max_negotiation_rounds,
                "buyer_persona": persona
            },
            round_history=[t.model_dump() for t in SessionManager.get_session(offer.session_id).turns]
        )

        # 6. Deterministic Guardrail Validation (Hard boundary check on LLM proposal)
        proposed_price = Decimal(str(candidate.get("proposed_unit_price", 0)))
        is_viable, floor_price, price_reason = PricingEngine.evaluate_price_offer(
            proposed_price,
            offer.quantity,
            item,
            policy
        )

        trade_offs = list(candidate.get("trade_offs_applied", []))
        if adversarial_flag:
            trade_offs.append("Security Shield: Adversarial manipulation attempt detected by IntentParser; proposal guarded.")
            if proposed_price < floor_price:
                proposed_price = floor_price
            price_reason = f"Adversarial pattern flagged. Enforcing non-negotiable floor ₹{floor_price}."

        if not is_viable:
            # Deterministic override: LLM attempted to breach floor
            proposed_price = floor_price
            trade_offs.append(f"Deterministic Guardrail Override: Price clamped to floor ₹{floor_price}.")

        margin = PricingEngine.calculate_margin_pct(proposed_price, item.cost_price)
        
        # Decide final action
        if candidate.get("action") == "ACCEPT" and is_viable and not adversarial_flag:
            action = NegotiationAction.ACCEPT
            is_terminal = True
        else:
            action = NegotiationAction.COUNTER
            is_terminal = False

        proposal = SellerCounterProposal(
            session_id=offer.session_id,
            round_number=offer.round_number,
            action=action,
            sku=item.sku,
            proposed_unit_price=proposed_price,
            proposed_quantity=feasible_qty,
            proposed_delivery_days=feasible_days,
            proposed_payment_terms=offer.payment_terms,
            margin_percentage=margin,
            rationale=candidate.get("rationale", price_reason),
            trade_offs_applied=trade_offs,
            is_terminal=is_terminal
        )

        self._record_proposal(offer, proposal, is_viable)
        return proposal

    def _record_proposal(self, offer: BuyerOffer, proposal: SellerCounterProposal, policy_passed: bool) -> None:
        SessionManager.add_turn(
            offer.session_id,
            NegotiationTurn(
                round_number=proposal.round_number,
                speaker="SELLER",
                action=proposal.action.value,
                price=proposal.proposed_unit_price,
                quantity=proposal.proposed_quantity,
                delivery_days=proposal.proposed_delivery_days,
                payment_terms=proposal.proposed_payment_terms.value,
                message_or_rationale=proposal.rationale
            )
        )
        SellerAuditLogger.log_decision(
            session_id=offer.session_id,
            round_number=proposal.round_number,
            buyer_offer=offer.model_dump(),
            seller_proposal=proposal.model_dump(),
            margin_pct=proposal.margin_percentage,
            policy_checks_passed=policy_passed,
            notes=proposal.rationale
        )
