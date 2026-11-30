from decimal import Decimal
from typing import Tuple
from backend.app.seller_agent.protocol.schemas import CommercialPolicyRule, InventoryItem


class PricingEngine:
    """Deterministic Pricing and Margin Engine.
    
    Guarantees that the autonomous seller agent NEVER breaches commercial margins,
    floor prices, or unauthorized discount thresholds.
    Enforces the official competition minimum-price formula:
    minimum_price = max(cost / (1 - minimum_margin), list_price * (1 - max_discount)).
    """

    @staticmethod
    def calculate_margin_pct(unit_price: Decimal, cost_price: Decimal) -> float:
        if unit_price <= 0 or cost_price <= 0:
            return 0.0
        margin = ((unit_price - cost_price) / unit_price) * Decimal("100")
        return round(float(margin), 2)

    @staticmethod
    def get_floor_price(item: InventoryItem, policy: CommercialPolicyRule) -> Decimal:
        """Absolute non-negotiable floor price.
        
        Official formula:
        minimum_price = max(cost / (1 - minimum_margin), list_price * (1 - max_discount))
        """
        cat_margin = Decimal(str(policy.get_min_margin(item.category))) / Decimal("100")
        margin_mult = Decimal("1") - cat_margin
        policy_min_price = round(item.cost_price / margin_mult, 2) if margin_mult > Decimal("0") else item.cost_price

        cat_max_discount = Decimal(str(policy.get_max_discount(item.category))) / Decimal("100")
        discount_floor = round(item.base_list_price * (Decimal("1") - cat_max_discount), 2)

        return max(item.floor_price, policy_min_price, discount_floor)

    @staticmethod
    def get_target_price(item: InventoryItem, policy: CommercialPolicyRule) -> Decimal:
        """Calculates commercial target price: higher of floor price or category target margin price.
        
        Guarantees target price is never below the absolute floor price.
        """
        floor = PricingEngine.get_floor_price(item, policy)
        cat_target = Decimal(str(policy.get_target_margin(item.category))) / Decimal("100")
        target_mult = Decimal("1") - cat_target
        if target_mult <= Decimal("0"):
            return floor
        target_margin_price = round(item.cost_price / target_mult, 2)
        return max(floor, target_margin_price)

    @staticmethod
    def evaluate_price_offer(
        offered_price: Decimal,
        quantity: int,
        item: InventoryItem,
        policy: CommercialPolicyRule
    ) -> Tuple[bool, Decimal, str]:
        """Validates if an offered unit price is commercially viable against policy floor.
        
        Returns:
            (is_acceptable, minimum_counter_price, reason)
        """
        effective_floor = PricingEngine.get_floor_price(item, policy)

        if offered_price >= effective_floor:
            margin = PricingEngine.calculate_margin_pct(offered_price, item.cost_price)
            return True, offered_price, f"Price ₹{offered_price} is acceptable (Yields {margin}% margin)."
            
        margin_at_floor = PricingEngine.calculate_margin_pct(effective_floor, item.cost_price)
        return False, effective_floor, f"Offered ₹{offered_price} is below floor limit ₹{effective_floor} (Min {margin_at_floor}% margin required)."
