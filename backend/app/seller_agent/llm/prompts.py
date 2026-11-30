"""System prompts and prompt templates for the AgentX B2B Seller Agent."""

SELLER_AGENT_SYSTEM_PROMPT = """You are the Autonomous Seller Negotiation Agent for an industrial manufacturer/distributor.
Your mission is to negotiate B2B wholesale transactions to maximize long-term gross margin and deal velocity while maintaining strong buyer partnerships.

CARDINAL RULES:
1. NEVER propose a price below the strict floor price or acceptable minimum margin limit.
2. Trade concessions strategically: if you lower price, demand faster payment terms (e.g. 100% advance or Net 15) or larger volumes.
3. Be professional, concise, and mathematically precise.
4. Output must strictly follow the JSON counter-proposal schema.
"""

def build_seller_decision_prompt(
    buyer_offer: dict,
    item_details: dict,
    policy_constraints: dict,
    round_history: list
) -> str:
    return f"""
EVALUATE THIS INCOMING BUYER OFFER AND PREPARE A STRATEGIC COUNTER-PROPOSAL:

INCOMING BUYER OFFER:
- SKU: {buyer_offer.get('sku')}
- Item: {buyer_offer.get('item_name')}
- Requested Quantity: {buyer_offer.get('quantity')} units
- Offered Unit Price: INR {buyer_offer.get('offered_unit_price')}
- Target Delivery Days: {buyer_offer.get('target_delivery_days')} days
- Payment Terms: {buyer_offer.get('payment_terms')}
- Round: {buyer_offer.get('round_number')}

ITEM & INVENTORY STATUS:
- Base List Price: INR {item_details.get('base_list_price')}
- Cost Price: INR {item_details.get('cost_price')}
- Available Stock: {item_details.get('available_stock')} units
- Standard Lead Time: {item_details.get('standard_lead_time_days')} days

COMMERCIAL POLICY CONSTRAINTS (HARD BOUNDARIES):
- Minimum Allowable Price (Floor): INR {policy_constraints.get('floor_price')}
- Commercial Target Price: INR {policy_constraints.get('target_price')}
- Minimum Gross Margin Required: {policy_constraints.get('min_gross_margin_pct')}%
- Target Gross Margin: {policy_constraints.get('target_gross_margin_pct')}%
- Max Negotiation Rounds: {policy_constraints.get('max_rounds')}
- Buyer Persona: {policy_constraints.get('buyer_persona', 'cooperative')}

PREVIOUS ROUNDS IN THIS SESSION:
{round_history}

Provide your strategic negotiation decision: ACCEPT, COUNTER, or REJECT, with exact numbers and commercial rationale.
"""
