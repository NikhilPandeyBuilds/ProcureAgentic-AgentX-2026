from fastapi import FastAPI
from backend.app.seller_agent.router import router as seller_router

app = FastAPI(
    title="ProcureAgentic Seller Agent API",
    description="Autonomous Seller Agent API for Techfest IIT Bombay AgentX 2026 Challenge 2",
    version="1.0.0"
)

# router has prefix="/seller", so including with prefix="/api" gives "/api/seller/..."
app.include_router(seller_router, prefix="/api")
