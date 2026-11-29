from pydantic import BaseModel
import os

class SellerSettings(BaseModel):
    SELLER_LLM_PROVIDER: str = os.getenv("SELLER_LLM_PROVIDER", "deterministic")
    SELLER_LLM_MODEL: str = os.getenv("SELLER_LLM_MODEL", "gemini-2.5-flash")
    SELLER_LLM_API_KEY: str = os.getenv("SELLER_LLM_API_KEY", "")
    SELLER_MAX_ROUNDS: int = int(os.getenv("SELLER_MAX_ROUNDS", "10"))
    SELLER_POLICY_FILE: str = os.getenv("SELLER_POLICY_FILE", "policy.json")
    SELLER_STORE_FILE: str = os.getenv("SELLER_STORE_FILE", "store.json")

settings = SellerSettings()
