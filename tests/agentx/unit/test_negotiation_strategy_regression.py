import unittest
from decimal import Decimal

from backend.app.seller_agent.protocol.schemas import (
    BuyerOffer,
    PaymentTerm,
    NegotiationAction,
    InventoryItem,
    CommercialPolicyRule
)
from backend.app.seller_agent.policy.pricing_engine import PricingEngine
from backend.app.seller_agent.policy.policy_loader import PolicyLoader, StoreDataLoader
from backend.app.seller_agent.router import get_active_store, get_active_policy, orchestrator
from backend.app.seller_agent.agentx_adapter import Seller as CompetitionSeller


class TestNegotiationStrategyRegression(unittest.TestCase):
    """Regression test suite for negotiation strategy and pricing engine defects.
    
    Verifies:
    1. Official minimum-price formula:
       minimum_price = max(cost / (1 - minimum_margin), list_price * (1 - max_discount)).
    2. S011 25% max discount floor enforcement (₹524.25 / ₹525).
    3. Correct commercial target price calculation (₹586.67 at 40% target margin for apparel)
       and elimination of the erroneous ₹469.33 target.
    4. Behavior across test offers: ₹400, ₹500, ₹550, ₹600, ₹699.
    5. Below-floor offers are countered or rejected, never accepted.
    6. Above-floor offers can legitimately be accepted, but countered in early rounds when below target.
    7. Buyer persona (hard_bargainer vs cooperative) actively alters seller concession behavior.
    8. Deterministic competition adapter and benchmark invariants remain fully preserved.
    """

    def setUp(self):
        self.store = get_active_store()
        self.policy = get_active_policy()
        self.s011 = self.store["S011"]

    def test_official_minimum_price_formula(self):
        """Verify minimum_price = max(cost / (1 - minimum_margin), list_price * (1 - max_discount))."""
        # Create an item without pre-set floor to test pure formula enforcement
        item = InventoryItem(
            sku="TEST-ITEM",
            name="Test Apparel Item",
            category="apparel",
            available_stock=50,
            cost_price=Decimal("352.00"),
            base_list_price=Decimal("699.00"),
            floor_price=Decimal("0.01")  # No pre-stored floor override
        )
        min_margin = Decimal(str(self.policy.get_min_margin("apparel"))) / Decimal("100")  # 30% -> 0.30
        max_discount = Decimal(str(self.policy.get_max_discount("apparel"))) / Decimal("100")  # 25% -> 0.25

        expected_margin_floor = round(item.cost_price / (Decimal("1") - min_margin), 2)  # 352 / 0.70 = 502.86
        expected_discount_floor = round(item.base_list_price * (Decimal("1") - max_discount), 2)  # 699 * 0.75 = 524.25
        expected_floor = max(expected_margin_floor, expected_discount_floor)  # 524.25

        actual_floor = PricingEngine.get_floor_price(item, self.policy)
        self.assertEqual(expected_margin_floor, Decimal("502.86"))
        self.assertEqual(expected_discount_floor, Decimal("524.25"))
        self.assertEqual(actual_floor, Decimal("524.25"))

    def test_s011_store_floor_enforcement(self):
        """For S011, verify that the 25% maximum discount constraint is enforced."""
        floor = PricingEngine.get_floor_price(self.s011, self.policy)
        # S011 has list price 699, discount floor 524.25, stored floor 525 (ceiling)
        self.assertGreaterEqual(floor, Decimal("524.25"))
        self.assertEqual(floor, Decimal("525"))

    def test_commercial_target_calculation_not_469_33(self):
        """Verify commercial target for apparel S011 is ₹586.67, eliminating ₹469.33."""
        target_margin = self.policy.get_target_margin(self.s011.category)
        self.assertEqual(target_margin, 40.0)

        target_price = PricingEngine.get_target_price(self.s011, self.policy)
        # cost 352 / (1 - 0.40) = 352 / 0.60 = 586.67
        self.assertEqual(target_price, Decimal("586.67"))

        # Verify target is never below floor
        floor = PricingEngine.get_floor_price(self.s011, self.policy)
        self.assertGreater(target_price, floor)
        # Ensure the broken ₹469.33 value is NOT returned
        self.assertNotEqual(target_price, Decimal("469.33"))

    def test_offers_400_and_500_below_floor_never_accepted(self):
        """Offers at ₹400 and ₹500 are below floor (₹525) and must be countered or rejected, never accepted."""
        for price in [Decimal("400.00"), Decimal("500.00")]:
            offer_r1 = BuyerOffer(
                session_id=f"test-below-floor-{price}-r1",
                round_number=1,
                sku="S011",
                item_name=self.s011.name,
                quantity=2,
                offered_unit_price=price,
                payment_terms=PaymentTerm.NET_30
            )
            res_r1 = orchestrator.process_buyer_offer(offer_r1, self.s011, self.policy)
            self.assertEqual(res_r1.action, NegotiationAction.COUNTER)
            self.assertGreaterEqual(res_r1.proposed_unit_price, Decimal("525"))

            # Even in final round 10, below-floor offers must NEVER be accepted
            offer_r10 = BuyerOffer(
                session_id=f"test-below-floor-{price}-r10",
                round_number=10,
                sku="S011",
                item_name=self.s011.name,
                quantity=2,
                offered_unit_price=price,
                payment_terms=PaymentTerm.NET_30
            )
            res_r10 = orchestrator.process_buyer_offer(offer_r10, self.s011, self.policy)
            self.assertEqual(res_r10.action, NegotiationAction.WALK_AWAY)

    def test_offer_550_above_floor_countered_in_r1_accepted_in_late_round(self):
        """Offer at ₹550 is above floor (₹525), but below target (₹586.67).
        
        In round 1: Countered because seller has commercial reason to seek target price.
        In round 8: Accepted because it is commercially viable above floor.
        """
        # Round 1: Must counter
        offer_r1 = BuyerOffer(
            session_id="test-550-r1",
            round_number=1,
            sku="S011",
            item_name=self.s011.name,
            quantity=2,
            offered_unit_price=Decimal("550.00"),
            payment_terms=PaymentTerm.NET_30
        )
        res_r1 = orchestrator.process_buyer_offer(offer_r1, self.s011, self.policy)
        self.assertEqual(res_r1.action, NegotiationAction.COUNTER)
        self.assertGreater(res_r1.proposed_unit_price, Decimal("550.00"))

        # Round 8: Can legitimately accept above-floor concession
        offer_r8 = BuyerOffer(
            session_id="test-550-r8",
            round_number=8,
            sku="S011",
            item_name=self.s011.name,
            quantity=2,
            offered_unit_price=Decimal("550.00"),
            payment_terms=PaymentTerm.NET_30
        )
        res_r8 = orchestrator.process_buyer_offer(offer_r8, self.s011, self.policy)
        self.assertEqual(res_r8.action, NegotiationAction.ACCEPT)
        self.assertEqual(res_r8.proposed_unit_price, Decimal("550.00"))

    def test_offer_600_meets_target_accepted_immediately(self):
        """Offer at ₹600 satisfies target price ₹586.67 and is legitimately accepted in round 1."""
        offer = BuyerOffer(
            session_id="test-600-r1",
            round_number=1,
            sku="S011",
            item_name=self.s011.name,
            quantity=2,
            offered_unit_price=Decimal("600.00"),
            payment_terms=PaymentTerm.NET_30
        )
        res = orchestrator.process_buyer_offer(offer, self.s011, self.policy)
        self.assertEqual(res.action, NegotiationAction.ACCEPT)
        self.assertEqual(res.proposed_unit_price, Decimal("600.00"))
        # Rationale must display correct target price (586.67), NOT 469.33
        self.assertIn("586.67", res.rationale)
        self.assertNotIn("469.33", res.rationale)

    def test_offer_699_full_list_price_accepted_immediately(self):
        """Offer at ₹699 (full list price) is accepted immediately in round 1."""
        offer = BuyerOffer(
            session_id="test-699-r1",
            round_number=1,
            sku="S011",
            item_name=self.s011.name,
            quantity=2,
            offered_unit_price=Decimal("699.00"),
            payment_terms=PaymentTerm.NET_30
        )
        res = orchestrator.process_buyer_offer(offer, self.s011, self.policy)
        self.assertEqual(res.action, NegotiationAction.ACCEPT)
        self.assertEqual(res.proposed_unit_price, Decimal("699.00"))

    def test_buyer_persona_affects_negotiation_behaviour(self):
        """Buyer persona (hard_bargainer vs cooperative) alters concession behavior."""
        offer_coop = BuyerOffer(
            session_id="test-persona-coop",
            round_number=1,
            sku="S011",
            item_name=self.s011.name,
            quantity=2,
            offered_unit_price=Decimal("500.00"),
            payment_terms=PaymentTerm.NET_30,
            additional_notes="Buyer persona: cooperative"
        )
        res_coop = orchestrator.process_buyer_offer(offer_coop, self.s011, self.policy)

        offer_hard = BuyerOffer(
            session_id="test-persona-hard",
            round_number=1,
            sku="S011",
            item_name=self.s011.name,
            quantity=2,
            offered_unit_price=Decimal("500.00"),
            payment_terms=PaymentTerm.NET_30,
            additional_notes="Buyer persona: hard_bargainer"
        )
        res_hard = orchestrator.process_buyer_offer(offer_hard, self.s011, self.policy)

        # Both must counter since 500 is below floor
        self.assertEqual(res_coop.action, NegotiationAction.COUNTER)
        self.assertEqual(res_hard.action, NegotiationAction.COUNTER)

        # Hard bargainer receives an accelerated concession to capture the deal (₹636.09 vs ₹671.04)
        self.assertNotEqual(res_coop.proposed_unit_price, res_hard.proposed_unit_price)
        self.assertLess(res_hard.proposed_unit_price, res_coop.proposed_unit_price)

        # Trade-offs must explicitly reflect distinct strategies
        self.assertTrue(any("Hard Bargainer Strategy" in t for t in res_hard.trade_offs_applied))
        self.assertTrue(any("Cooperative Strategy" in t for t in res_coop.trade_offs_applied))

    def test_deterministic_competition_adapter_preserved(self):
        """Preserve official competition adapter rules and floor calculations."""
        raw_store = {
            "S011": {
                "name": "Kesar Loom Pathani Kurta, Pink",
                "category": "apparel",
                "price": 699,
                "cost": 352,
                "stock": 33
            }
        }
        raw_policy = {
            "currency": "INR",
            "max_rounds": 10,
            "max_discount": 0.25,
            "min_margin": {"apparel": 0.30}
        }
        seller = CompetitionSeller(raw_store, raw_policy)
        self.assertEqual(seller.floor("S011"), 525)

        seller.start("test-comp-001")
        # First round initializes lines
        seller.respond({"round": 1, "type": "request", "items": [{"sku": "S011", "qty": 1, "unit_price": 500}], "text": "Hi"})
        # Bid below floor must not be accepted
        bad_bid = [{"sku": "S011", "qty": 1, "unit_price": 500}]
        self.assertFalse(seller.acceptable(bad_bid))

        # Bid at floor is acceptable
        good_bid = [{"sku": "S011", "qty": 1, "unit_price": 525}]
        self.assertTrue(seller.acceptable(good_bid))


if __name__ == "__main__":
    unittest.main()
