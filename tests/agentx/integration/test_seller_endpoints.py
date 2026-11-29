import unittest
from decimal import Decimal
from fastapi.testclient import TestClient
from backend.app.main import app

client = TestClient(app)


class TestSellerAgentEndpoints(unittest.TestCase):
    def test_seller_health(self):
        response = client.get("/api/seller/health")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["status"], "ONLINE")
        self.assertIn("capabilities", data)

    def test_get_seller_inventory(self):
        response = client.get("/api/seller/inventory")
        self.assertEqual(response.status_code, 200)
        items = response.json()
        self.assertIsInstance(items, list)
        self.assertGreater(len(items), 0)
        skus = [it["sku"] for it in items]
        self.assertIn("SKF-6205", skus)

    def test_get_seller_policy(self):
        response = client.get("/api/seller/policies")
        self.assertEqual(response.status_code, 200)
        policy = response.json()
        self.assertIn("min_gross_margin_pct", policy)
        self.assertIn("allowed_payment_terms", policy)

    def test_negotiate_respond_endpoint(self):
        payload = {
            "session_id": "TEST-SESSION-001",
            "round_number": 1,
            "sku": "SKF-6205",
            "item_name": "Deep Groove Ball Bearing 6205",
            "quantity": 100,
            "offered_unit_price": 180.00,
            "target_delivery_days": 7,
            "payment_terms": "Net 30 Days",
            "additional_notes": "Urgent procurement"
        }
        response = client.post("/api/seller/negotiate/respond", json=payload)
        self.assertEqual(response.status_code, 200)
        proposal = response.json()
        self.assertEqual(proposal["session_id"], "TEST-SESSION-001")
        self.assertIn(proposal["action"], ["ACCEPT", "COUNTER"])
        self.assertGreater(float(proposal["proposed_unit_price"]), 0)
        self.assertIn("rationale", proposal)


if __name__ == "__main__":
    unittest.main()
