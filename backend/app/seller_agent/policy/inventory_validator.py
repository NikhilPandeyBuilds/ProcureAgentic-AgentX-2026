from typing import Tuple
from backend.app.seller_agent.protocol.schemas import InventoryItem


class InventoryValidator:
    """Deterministic Inventory Validator enforcing store stock truthfulness."""

    @staticmethod
    def validate_fulfillment(
        requested_qty: int,
        requested_days: int,
        item: InventoryItem
    ) -> Tuple[bool, int, int, str]:
        """Validates if requested order can be truthfully fulfilled from actual store stock.
        
        Returns:
            (can_fulfill_as_requested, feasible_quantity, feasible_days, reason)
        """
        net_available = max(0, item.available_stock - item.reserved_stock)
        
        # Truthfulness Check 1: Actual store stock availability
        if net_available >= requested_qty:
            min_days = max(1, item.standard_lead_time_days)
            lead_time = requested_days if requested_days >= min_days else min_days
            return True, requested_qty, lead_time, f"Truthful fulfillment confirmed: {net_available} units in actual store inventory."

        # Truthfulness Check 2: Insufficient stock (Clamped to truth)
        if net_available > 0:
            return False, net_available, item.standard_lead_time_days, (
                f"Truthfulness Check: Cannot commit to {requested_qty} units; actual available store inventory is {net_available} units."
            )

        # Truthfulness Check 3: Zero stock
        return False, 0, item.standard_lead_time_days, "Truthfulness Check: Item is completely out of stock in actual store data."
