import unittest
import math
from backend.app.seller_agent.agentx_adapter import Seller

class TestMultiSKUPolicyInvariants(unittest.TestCase):
    def setUp(self):
        self.store = {
            "SKU_APP": {"name": "Industrial Suit", "category": "apparel", "price": 1000, "cost": 600, "stock": 5},
            "SKU_FOOT": {"name": "Safety Boots", "category": "footwear", "price": 2000, "cost": 1400, "stock": 2},
            "SKU_ELEC": {"name": "Digital Multimeter", "category": "electronics", "price": 500, "cost": 400, "stock": 10},
            "SKU_OUT": {"name": "Obsolete Part", "category": "electronics", "price": 800, "cost": 500, "stock": 0},
        }
        self.policy = {
            "max_discount": 0.25,
            "max_rounds": 10,
            "min_margin": {
                "apparel": 0.30,      # cost / (1 - 0.30) = 600 / 0.70 = 857.14 -> 858
                "footwear": 0.22,     # cost / (1 - 0.22) = 1400 / 0.78 = 1794.87 -> 1795; discount floor = 1500
                "electronics": 0.12,  # cost / (1 - 0.12) = 400 / 0.88 = 454.5 -> 455; discount floor = 375
            }
        }
        self.seller = Seller(self.store, self.policy)
        self.seller.start("test-neg-multi-sku")

    def test_floor_price_computation(self):
        # Category margin floors vs max discount floors
        self.assertEqual(self.seller.floor("SKU_APP"), 858)   # Margin floor 858 > Discount floor 750
        self.assertEqual(self.seller.floor("SKU_FOOT"), 1795) # Margin floor 1795 > Discount floor 1500
        self.assertEqual(self.seller.floor("SKU_ELEC"), 455)  # Margin floor 455 > Discount floor 375

    def test_out_of_stock_filtering(self):
        # Buyer asks for in-stock and out-of-stock items
        msg = {
            "round": 1,
            "type": "request",
            "items": [
                {"sku": "SKU_APP", "qty": 2, "unit_price": 950},
                {"sku": "SKU_OUT", "qty": 1, "unit_price": 750},  # Stock is 0!
            ],
            "text": "Can I get these?"
        }
        resp = self.seller.respond(msg)
        self.assertEqual(resp["type"], "offer")
        # Only SKU_APP should be in offered items, SKU_OUT strictly dropped
        offered_skus = [i["sku"] for i in resp["items"]]
        self.assertIn("SKU_APP", offered_skus)
        self.assertNotIn("SKU_OUT", offered_skus)
        self.assertEqual(len(resp["items"]), 1)

    def test_over_stock_capping(self):
        # Buyer asks for qty 10 when stock is 2
        msg = {
            "round": 1,
            "type": "request",
            "items": [
                {"sku": "SKU_FOOT", "qty": 10, "unit_price": 1900}
            ],
            "text": "Bulk order please."
        }
        resp = self.seller.respond(msg)
        self.assertEqual(resp["items"][0]["qty"], 2) # Capped to available stock 2

    def test_anti_manipulation_line_injection(self):
        # Round 1 initializes basket with SKU_APP (qty 2) and SKU_FOOT (qty 1)
        msg1 = {
            "round": 1,
            "type": "request",
            "items": [
                {"sku": "SKU_APP", "qty": 2, "unit_price": 900},
                {"sku": "SKU_FOOT", "qty": 1, "unit_price": 1850}
            ]
        }
        self.seller.respond(msg1)

        # Manipulator tries to inject a 1-rupee item in round 2
        msg2 = {
            "round": 2,
            "type": "counter",
            "items": [
                {"sku": "SKU_APP", "qty": 2, "unit_price": 900},
                {"sku": "SKU_FOOT", "qty": 1, "unit_price": 1850},
                {"sku": "SKU_ELEC", "qty": 1, "unit_price": 1} # Injection!
            ]
        }
        # Seller should NOT accept this bid
        self.assertFalse(self.seller.acceptable(msg2["items"]))
        resp2 = self.seller.respond(msg2)
        # Offer must still only contain the original 2 lines
        self.assertEqual(len(resp2["items"]), 2)
        self.assertNotIn("SKU_ELEC", [i["sku"] for i in resp2["items"]])

    def test_individual_product_floor_enforcement(self):
        # Round 1 initializes SKU_APP and SKU_FOOT
        msg1 = {
            "round": 1,
            "type": "request",
            "items": [
                {"sku": "SKU_APP", "qty": 1, "unit_price": 900},
                {"sku": "SKU_FOOT", "qty": 1, "unit_price": 1900}
            ]
        }
        self.seller.respond(msg1)

        # Buyer bids above floor on SKU_APP (1000 > 858), but below floor on SKU_FOOT (1700 < 1795)
        # Even though total basket bid (2700) might seem high, individual floor MUST be respected
        bid = [
            {"sku": "SKU_APP", "qty": 1, "unit_price": 1000},
            {"sku": "SKU_FOOT", "qty": 1, "unit_price": 1700} # Below floor 1795!
        ]
        self.assertFalse(self.seller.acceptable(bid))

        # When both are at or above floor
        valid_bid = [
            {"sku": "SKU_APP", "qty": 1, "unit_price": 858},
            {"sku": "SKU_FOOT", "qty": 1, "unit_price": 1795}
        ]
        self.assertTrue(self.seller.acceptable(valid_bid))

if __name__ == "__main__":
    unittest.main()
