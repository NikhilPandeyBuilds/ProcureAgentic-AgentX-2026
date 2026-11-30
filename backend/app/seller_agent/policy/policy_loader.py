import json
import os
from decimal import Decimal
from typing import Dict, List, Optional
from backend.app.seller_agent.protocol.schemas import CommercialPolicyRule, InventoryItem, PaymentTerm


class PolicyLoader:
    """Loads competition policy rules and category-specific margins from policy.json."""

    @staticmethod
    def load_policy(filepath: str = "policy.json") -> CommercialPolicyRule:
        if not os.path.exists(filepath):
            # Fallback if file not provided
            return CommercialPolicyRule(
                policy_id="POL-AGENTX-DEFAULT",
                max_negotiation_rounds=10,
                min_gross_margin_pct=15.0,
                target_gross_margin_pct=25.0,
                max_discount_from_list_pct=15.0
            )

        try:
            with open(filepath, "r", encoding="utf-8") as f:
                data = json.load(f)

            cat_margins: Dict[str, float] = {}
            cat_discounts: Dict[str, float] = {}
            cat_targets: Dict[str, float] = {}
            categories = data.get("categories", {})
            for cat, rules in categories.items():
                if "min_margin_pct" in rules:
                    cat_margins[cat] = float(rules["min_margin_pct"])
                if "max_discount_pct" in rules:
                    cat_discounts[cat] = float(rules["max_discount_pct"])
                if "target_margin_pct" in rules:
                    cat_targets[cat] = float(rules["target_margin_pct"])

            # Also incorporate official top-level min_margin dict and max_discount float
            top_min_margin = data.get("min_margin", {})
            if isinstance(top_min_margin, dict):
                for cat, m in top_min_margin.items():
                    if cat not in cat_margins:
                        cat_margins[cat] = float(m) * 100.0 if float(m) < 1.0 else float(m)

            top_max_discount = data.get("max_discount")
            default_max_disc = 25.0
            if top_max_discount is not None:
                default_max_disc = float(top_max_discount) * 100.0 if float(top_max_discount) < 1.0 else float(top_max_discount)

            default_rules = categories.get("default", {})
            min_margin = default_rules.get("min_margin_pct", 15.0)
            target_margin = default_rules.get("target_margin_pct", 25.0)
            max_discount = default_rules.get("max_discount_pct", default_max_disc)
            max_rounds = int(data.get("max_rounds", 10))

            terms = [PaymentTerm(t) for t in data.get("allowed_payment_terms", []) if t in [e.value for e in PaymentTerm]]
            if not terms:
                terms = [PaymentTerm.ADVANCE, PaymentTerm.NET_15, PaymentTerm.NET_30]

            return CommercialPolicyRule(
                policy_id="POL-AGENTX-LOADED",
                max_negotiation_rounds=max_rounds,
                min_gross_margin_pct=min_margin,
                target_gross_margin_pct=target_margin,
                max_discount_from_list_pct=max_discount,
                category_min_margins=cat_margins,
                category_max_discounts=cat_discounts,
                category_target_margins=cat_targets,
                allowed_payment_terms=terms
            )
        except Exception:
            return CommercialPolicyRule(
                policy_id="POL-AGENTX-FALLBACK",
                max_negotiation_rounds=10
            )


class StoreDataLoader:
    """Loads actual store stock and catalogue data from store.json."""

    @staticmethod
    def load_store(filepath: str = "store.json") -> Dict[str, InventoryItem]:
        if not os.path.exists(filepath):
            return {}

        try:
            with open(filepath, "r", encoding="utf-8") as f:
                raw_items = json.load(f)
            
            store: Dict[str, InventoryItem] = {}
            for it in raw_items:
                item = InventoryItem(
                    sku=it["sku"],
                    name=it["name"],
                    category=it.get("category", "General"),
                    available_stock=int(it["available_stock"]),
                    reserved_stock=int(it.get("reserved_stock", 0)),
                    cost_price=Decimal(str(it["cost_price"])),
                    base_list_price=Decimal(str(it["base_list_price"])),
                    floor_price=Decimal(str(it.get("floor_price", it["cost_price"]))),
                    standard_lead_time_days=int(it.get("standard_lead_time_days", 7)),
                    expedited_lead_time_days=int(it.get("expedited_lead_time_days", 3)),
                    moq=int(it.get("moq", 1))
                )
                store[item.sku] = item
            return store
        except Exception:
            return {}
