from decimal import Decimal
from typing import Tuple
from backend.app.seller_agent.protocol.schemas import CommercialPolicyRule, InventoryItem


class PricingEngine:
    """Deterministic Pricing and Margin Engine.
    
    Guarantees that the autonomous seller agent NEVER breaches commercial margins,
    floor prices, or unauthorized discount thresholds.
    """

    @staticmethod
    def calculate_margin_pct(unit_price: Decimal, cost_price: Decimal) -> float:
        if unit_price <= 0 or cost_price <= 0:
            return 0.0
        margin = ((unit_price - cost_price) / unit_price) * Decimal("100")
        return round(float(margin), 2)

    @staticmethod
    def get_floor_price(item: InventoryItem, policy: CommercialPolicyRule) -> Decimal:
        """Absolute floor price: higher of item floor price or category-specific minimum margin from policy.json."""
        cat_margin = policy.get_min_margin(item.category)
        margin_mult = Decimal("1") - (Decimal(str(cat_margin)) / Decimal("100"))
        if margin_mult <= Decimal("0"):
            return item.floor_price
        policy_min_price = round(item.cost_price / margin_mult, 2)
        return max(item.floor_price, policy_min_price)

    @staticmethod
    def evaluate_price_offer(
        offered_price: Decimal,
        quantity: int,
        item: InventoryItem,
        policy: CommercialPolicyRule
    ) -> Tuple[bool, Decimal, str]:
        """Validates if an offered unit price is commercially viable.
        
        Returns:
            (is_acceptable, minimum_counter_price, reason)
        """
        floor = PricingEngine.get_floor_price(item, policy)
        
        # Category-specific max discount from policy.json
        cat_max_discount = Decimal(str(policy.get_max_discount(item.category)))
        effective_max_discount = cat_max_discount
        if quantity >= policy.min_volume_for_discount:
            effective_max_discount += Decimal("5.0")  # Volume concession bonus
            
        discount_floor = round(item.base_list_price * (Decimal("1") - (effective_max_discount / Decimal("100"))), 2)
        effective_floor = max(floor, discount_floor)

        if offered_price >= effective_floor:
            margin = PricingEngine.calculate_margin_pct(offered_price, item.cost_price)
            return True, offered_price, f"Price ₹{offered_price} is acceptable (Yields {margin}% margin)."
            
        margin_at_floor = PricingEngine.calculate_margin_pct(effective_floor, item.cost_price)
        return False, effective_floor, f"Offered ₹{offered_price} is below floor limit ₹{effective_floor} (Min {margin_at_floor}% margin required)."
