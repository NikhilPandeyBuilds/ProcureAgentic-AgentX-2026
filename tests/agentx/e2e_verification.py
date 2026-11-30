import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

from fastapi.testclient import TestClient
from backend.app.main import app

def run_e2e_verification():
    client = TestClient(app)

    print("--- 1. Testing Root (Frontend HTML) ---")
    res_root = client.get("/")
    print("Root status:", res_root.status_code, "content-type:", res_root.headers.get("content-type"))
    assert res_root.status_code == 200
    assert "ProcureAgentic" in res_root.text
    assert "Negotiation Simulator" in res_root.text

    print("--- 2. Testing /api/seller/health ---")
    res_health = client.get("/api/seller/health")
    print("Health status:", res_health.status_code, "body:", res_health.json()["status"])
    assert res_health.status_code == 200

    print("--- 3. Testing /api/seller/inventory (Store & Floor Prices) ---")
    res_inv = client.get("/api/seller/inventory")
    inv_data = res_inv.json()
    print("Inventory status:", res_inv.status_code, "items count:", len(inv_data))
    assert res_inv.status_code == 200
    assert len(inv_data) >= 100
    sample = [i for i in inv_data if i["sku"] == "S001"][0]
    print(f"Sample S001: list={sample['base_list_price']}, floor={sample['floor_price']}, cost={sample['cost_price']}")

    print("--- 4. Testing /api/seller/policies (Policy Inspector) ---")
    res_pol = client.get("/api/seller/policies")
    pol_data = res_pol.json()
    print("Policy status:", res_pol.status_code, "max_rounds:", pol_data["max_negotiation_rounds"])
    assert res_pol.status_code == 200

    print("--- 5. Testing Negotiation Simulator: Counter, Out-of-Stock, Walk-Away, Accept ---")
    # A. In-stock item with fair price -> Counter
    req_counter = {
        "session_id": "E2E-TEST-001",
        "round_number": 1,
        "sku": "SKF-6205",
        "item_name": "Deep Groove Ball Bearing 6205",
        "quantity": 50,
        "offered_unit_price": 180.00,
        "payment_terms": "NET30",
        "additional_notes": "Buyer persona: cooperative"
    }
    res_c = client.post("/api/seller/negotiate/respond", json=req_counter)
    print("Turn 1 (Counter) status:", res_c.status_code, "action:", res_c.json()["action"], "price:", res_c.json()["proposed_unit_price"])
    assert res_c.status_code == 200
    assert res_c.json()["action"] == "COUNTER"

    # B. Out of stock item -> Reject
    req_reject = {
        "session_id": "E2E-TEST-002",
        "round_number": 1,
        "sku": "S098", # stock 0
        "item_name": "Tikkra Field Watch",
        "quantity": 1,
        "offered_unit_price": 6000.00,
        "payment_terms": "Net 30 Days"
    }
    res_r = client.post("/api/seller/negotiate/respond", json=req_reject)
    print("Turn Out-of-Stock (Reject) status:", res_r.status_code, "action:", res_r.json()["action"], "rationale:", res_r.json()["rationale"])
    assert res_r.status_code == 200
    assert res_r.json()["action"] == "REJECT"

    # C. Round 10 Final round below floor -> Walk Away
    req_walk = {
        "session_id": "E2E-TEST-003",
        "round_number": 10,
        "sku": "SKF-6205",
        "item_name": "Deep Groove Ball Bearing 6205",
        "quantity": 50,
        "offered_unit_price": 100.00, # below floor 172
        "payment_terms": "Net 30 Days"
    }
    res_w = client.post("/api/seller/negotiate/respond", json=req_walk)
    print("Turn Round 10 (Walk Away) status:", res_w.status_code, "action:", res_w.json()["action"], "rationale:", res_w.json()["rationale"])
    assert res_w.status_code == 200
    assert res_w.json()["action"] == "WALK_AWAY"

    # D. Round 10 Final round at or above floor -> Accept
    req_accept = {
        "session_id": "E2E-TEST-004",
        "round_number": 10,
        "sku": "SKF-6205",
        "item_name": "Deep Groove Ball Bearing 6205",
        "quantity": 50,
        "offered_unit_price": 190.00, # above floor 172
        "payment_terms": "Net 30 Days"
    }
    res_a = client.post("/api/seller/negotiate/respond", json=req_accept)
    print("Turn Round 10 (Accept) status:", res_a.status_code, "action:", res_a.json()["action"], "price:", res_a.json()["proposed_unit_price"])
    assert res_a.status_code == 200
    assert res_a.json()["action"] == "ACCEPT"

    print("--- 6. Testing IntentParser Endpoint ---")
    res_ip = client.post("/api/seller/intent/parse", json={"text": "Need 20 units of S001 at Rs 1800 deliver in 3 days"})
    print("IntentParser status:", res_ip.status_code, "parsed items:", res_ip.json()["items"])
    assert res_ip.status_code == 200
    assert len(res_ip.json()["items"]) == 1
    assert res_ip.json()["items"][0]["sku"] == "S001"

    print("--- ALL END-TO-END VERIFICATIONS PASSED CLEANLY ---")

if __name__ == "__main__":
    run_e2e_verification()
