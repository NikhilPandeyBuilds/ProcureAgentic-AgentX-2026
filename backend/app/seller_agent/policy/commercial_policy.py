from typing import List, Tuple
from backend.app.seller_agent.protocol.schemas import CommercialPolicyRule, PaymentTerm


class CommercialPolicyValidator:
    """Enforces commercial boundaries: payment terms, round limits, and SLA penalties."""

    @staticmethod
    def validate_payment_terms(term: PaymentTerm, policy: CommercialPolicyRule) -> Tuple[bool, str]:
        if term in policy.allowed_payment_terms:
            return True, f"Payment term '{term.value}' is compliant with commercial policy."
        allowed_str = ", ".join(t.value for t in policy.allowed_payment_terms)
        return False, f"Payment term '{term.value}' rejected. Allowed terms: {allowed_str}."

    @staticmethod
    def is_round_limit_reached(current_round: int, policy: CommercialPolicyRule) -> bool:
        return current_round >= policy.max_negotiation_rounds
