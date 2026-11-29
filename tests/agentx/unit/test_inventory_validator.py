import unittest
from decimal import Decimal
from backend.app.seller_agent.protocol.schemas import InventoryItem
from backend.app.seller_agent.policy.inventory_validator import InventoryValidator


class TestInventoryValidator(unittest.TestCase):
    def setUp(self):
        self.item = InventoryItem(
            sku="SKF-6205",
            name="Deep Groove Ball Bearing 6205",
            available_stock=500,
            reserved_stock=100,  # Net available = 400
            cost_price=Decimal("150.00"),
            base_list_price=Decimal("220.00"),
            floor_price=Decimal("170.00"),
            standard_lead_time_days=5,
            expedited_lead_time_days=2
        )

    def test_full_stock_available(self):
        # Request 200 units within standard lead time
        can_fulfill, feasible_qty, feasible_days, reason = InventoryValidator.validate_fulfillment(
            200, 7, self.item
        )
        self.assertTrue(can_fulfill)
        self.assertEqual(feasible_qty, 200)
        self.assertEqual(feasible_days, 7)

    def test_stock_exceeded_partial_fulfillment(self):
        # Request 600 units when only 400 are net available
        can_fulfill, feasible_qty, feasible_days, reason = InventoryValidator.validate_fulfillment(
            600, 5, self.item
        )
        self.assertFalse(can_fulfill)
        self.assertEqual(feasible_qty, 400)  # Clamped to actual store stock
        self.assertIn("Truthfulness Check", reason)


if __name__ == "__main__":
    unittest.main()
