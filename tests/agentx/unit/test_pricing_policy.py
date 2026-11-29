import unittest
from decimal import Decimal
from backend.app.seller_agent.protocol.schemas import InventoryItem, CommercialPolicyRule, PaymentTerm
from backend.app.seller_agent.policy.pricing_engine import PricingEngine


class TestPricingEngine(unittest.TestCase):
    def setUp(self):
        self.item = InventoryItem(
            sku="SKF-6205",
            name="Deep Groove Ball Bearing 6205",
            available_stock=1000,
            cost_price=Decimal("150.00"),
            base_list_price=Decimal("220.00"),
            floor_price=Decimal("170.00"),
            standard_lead_time_days=5
        )
        self.policy = CommercialPolicyRule(
            min_gross_margin_pct=15.0,  # 15% margin on cost 150 = 150 / 0.85 = ~176.47
            target_gross_margin_pct=25.0,
            max_discount_from_list_pct=20.0,
            min_volume_for_discount=500
        )

    def test_margin_calculation(self):
        # Unit 200, Cost 150 => Margin = 50 / 200 = 25%
        margin = PricingEngine.calculate_margin_pct(Decimal("200.00"), Decimal("150.00"))
        self.assertEqual(margin, 25.0)

    def test_floor_price_enforcement(self):
        floor = PricingEngine.get_floor_price(self.item, self.policy)
        # Floor must be at least item floor (170) or margin floor (~176.47)
        self.assertGreaterEqual(floor, Decimal("170.00"))

    def test_below_floor_offer_rejected(self):
        # Offer of 160 is below cost 150 + margin
        is_ok, floor, reason = PricingEngine.evaluate_price_offer(
            Decimal("160.00"), 100, self.item, self.policy
        )
        self.assertFalse(is_ok)
        self.assertIn("below floor limit", reason)

    def test_acceptable_price_accepted(self):
        is_ok, floor, reason = PricingEngine.evaluate_price_offer(
            Decimal("210.00"), 100, self.item, self.policy
        )
        self.assertTrue(is_ok)
        self.assertIn("acceptable", reason)

    def test_category_specific_margin_policy(self):
        # Category "High Precision" with 25% minimum margin
        policy_cat = CommercialPolicyRule(
            min_gross_margin_pct=10.0,
            category_min_margins={"Mechanical Bearings": 20.0}
        )
        # Margin 20% on cost 150 = 150 / 0.8 = 187.50
        floor = PricingEngine.get_floor_price(self.item, policy_cat)
        self.assertGreaterEqual(floor, Decimal("187.50"))


if __name__ == "__main__":
    unittest.main()
