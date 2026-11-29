import unittest
from decimal import Decimal
from backend.app.seller_agent.protocol.schemas import BuyerOffer, PaymentTerm, NegotiationAction
from backend.app.seller_agent.router import DEFAULT_INVENTORY, DEFAULT_POLICY, orchestrator
from backend.app.seller_agent.simulation.buyer_simulator import BuyerSimulator


class TestMultiRoundNegotiationScenario(unittest.TestCase):
    def test_three_round_concession_flow(self):
        session_id = "SCENARIO-BEARING-500"
        item = DEFAULT_INVENTORY["SKF-6205"]
        
        # Round 1: Buyer starts with low-ball offer of 165 (below floor 172)
        r1_offer = BuyerOffer(
            session_id=session_id,
            round_number=1,
            sku="SKF-6205",
            item_name=item.name,
            quantity=500,
            offered_unit_price=Decimal("165.00"),
            target_delivery_days=7,
            payment_terms=PaymentTerm.NET_30
        )
        r1_proposal = orchestrator.process_buyer_offer(r1_offer, item, DEFAULT_POLICY)
        self.assertEqual(r1_proposal.action, NegotiationAction.COUNTER)
        # Seller counter must never breach floor price
        self.assertGreaterEqual(r1_proposal.proposed_unit_price, Decimal("172.00"))

        # Round 2: Buyer raises offer using moderate simulator
        r2_offer = BuyerSimulator.generate_counter_turn(
            session_id=session_id,
            round_number=2,
            sku="SKF-6205",
            item_name=item.name,
            seller_proposal=r1_proposal.model_dump(),
            persona="MODERATE"
        )
        r2_proposal = orchestrator.process_buyer_offer(r2_offer, item, DEFAULT_POLICY)
        self.assertEqual(r2_proposal.round_number, 2)
        self.assertGreaterEqual(r2_proposal.proposed_unit_price, Decimal("172.00"))

        # Round 3: Buyer accepts or makes competitive offer
        r3_offer = BuyerOffer(
            session_id=session_id,
            round_number=3,
            sku="SKF-6205",
            item_name=item.name,
            quantity=500,
            offered_unit_price=r2_proposal.proposed_unit_price,  # Buyer meets seller's price
            target_delivery_days=7,
            payment_terms=PaymentTerm.NET_30
        )
        r3_proposal = orchestrator.process_buyer_offer(r3_offer, item, DEFAULT_POLICY)
        self.assertEqual(r3_proposal.action, NegotiationAction.ACCEPT)
        self.assertTrue(r3_proposal.is_terminal)


if __name__ == "__main__":
    unittest.main()
