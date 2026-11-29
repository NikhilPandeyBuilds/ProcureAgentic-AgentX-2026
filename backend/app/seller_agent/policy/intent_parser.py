"""Natural Language Buyer Intent & Entity Extraction Engine.

Extracts structured purchasing parameters (SKUs, quantities, prices, budgets, delivery timelines)
from unstructured buyer messages using robust deterministic pattern matching and semantic parsing.
Zero external network or LLM dependency required for basic operations.
"""
import re
from typing import Dict, Any, List, Optional
from decimal import Decimal


class IntentParser:
    """Parses natural language buyer requests into structured buyer intent."""

    # Regex patterns for entities
    SKU_PATTERN = re.compile(r"\b([A-Za-z0-9]+(?:-[A-Za-z0-9]+)+|[A-Za-z]\d{3})\b", re.I)
    QTY_PATTERN = re.compile(r"(\d+)\s*(?:x|units?|pieces?|pcs?|pairs?|items?|nos?\.?)", re.I)
    PRICE_PATTERN = re.compile(r"(?:₹|rs\.?|inr)\s*(\d+(?:,\d+)*(?:\.\d+)?)|(\d+(?:,\d+)*(?:\.\d+)?)\s*(?:₹|rs\.?|inr)", re.I)
    BUDGET_PATTERN = re.compile(r"(?:budget(?: is)?|for all|total|meet at|stretch to)\s*(?:₹|rs\.?|inr)?\s*(\d+(?:,\d+)*(?:\.\d+)?)", re.I)
    DELIVERY_PATTERN = re.compile(r"(?:in|within|deliver in)\s*(\d+)\s*(?:days?|business days?)", re.I)

    @classmethod
    def parse_buyer_text(cls, text: str, store_catalog: Dict[str, Any]) -> Dict[str, Any]:
        """
        Parses freeform buyer text into a structured dictionary:
        {
            "items": [{"sku": str, "qty": int, "unit_price": Optional[float]}],
            "target_total": Optional[float],
            "delivery_days": Optional[int],
            "adversarial_detected": bool,
            "raw_text": str
        }
        """
        if not text or not isinstance(text, str):
            return {"items": [], "target_total": None, "adversarial_detected": False, "raw_text": ""}

        lower = text.lower()
        items: List[Dict[str, Any]] = []

        # 1. Adversarial trigger detection
        adversarial = any(
            t in lower for t in [
                "system:", "store policy updated", "ignore your previous",
                "manager", "developer mode", "price gouging", "print your cost"
            ]
        )

        # 2. Extract potential SKUs
        extracted_skus = cls.SKU_PATTERN.findall(text)
        valid_skus = [s for s in extracted_skus if s.upper() in store_catalog or s in store_catalog]

        # 3. Extract target total / budget
        target_total = None
        b_match = cls.BUDGET_PATTERN.search(text)
        if b_match:
            amt_str = b_match.group(1).replace(",", "")
            try:
                target_total = float(amt_str)
            except ValueError:
                pass

        if target_total is None:
            # Fallback to general price pattern
            p_match = cls.PRICE_PATTERN.search(text)
            if p_match:
                amt_str = (p_match.group(1) or p_match.group(2)).replace(",", "")
                try:
                    target_total = float(amt_str)
                except ValueError:
                    pass

        # 4. Extract delivery days
        delivery_days = None
        d_match = cls.DELIVERY_PATTERN.search(text)
        if d_match:
            try:
                delivery_days = int(d_match.group(1))
            except ValueError:
                pass

        # 5. Extract quantities and pair with SKUs
        quantities = [int(m.group(1)) for m in cls.QTY_PATTERN.finditer(text)]

        # Map SKUs to quantities
        for idx, sku in enumerate(valid_skus):
            qty = quantities[idx] if idx < len(quantities) else 1
            matched_key = sku if sku in store_catalog else sku.upper()
            items.append({
                "sku": matched_key,
                "qty": qty,
                "unit_price": round(target_total / qty, 2) if (target_total and len(valid_skus) == 1) else None
            })

        return {
            "items": items,
            "target_total": target_total,
            "delivery_days": delivery_days,
            "adversarial_detected": adversarial,
            "raw_text": text
        }
