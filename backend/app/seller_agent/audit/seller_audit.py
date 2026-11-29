from datetime import datetime, timezone
from typing import Any, Dict, List
import logging

logger = logging.getLogger("seller_agent_audit")


class SellerAuditLogger:
    """Structured audit trail for autonomous seller agent actions."""

    _audit_entries: List[Dict[str, Any]] = []

    @classmethod
    def log_decision(
        cls,
        session_id: str,
        round_number: int,
        buyer_offer: Dict[str, Any],
        seller_proposal: Dict[str, Any],
        margin_pct: float,
        policy_checks_passed: bool,
        notes: str
    ) -> None:
        entry = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "session_id": session_id,
            "round_number": round_number,
            "buyer_offer": buyer_offer,
            "seller_proposal": seller_proposal,
            "margin_pct": margin_pct,
            "policy_checks_passed": policy_checks_passed,
            "notes": notes,
        }
        cls._audit_entries.append(entry)
        logger.info(f"[SELLER AUDIT] Session {session_id} R{round_number}: Margin {margin_pct}% - {notes}")

    @classmethod
    def get_entries(cls, session_id: str = None) -> List[Dict[str, Any]]:
        if session_id:
            return [e for e in cls._audit_entries if e["session_id"] == session_id]
        return list(cls._audit_entries)
