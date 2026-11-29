import os
from pathlib import Path
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from backend.app.seller_agent.router import router as seller_router

app = FastAPI(
    title="ProcureAgentic Seller Agent API",
    description="Autonomous Seller Agent API for Techfest IIT Bombay AgentX 2026 Challenge 2",
    version="1.0.0"
)

# Mount API routes
app.include_router(seller_router, prefix="/api")

# Mount Static UI Directory
STATIC_DIR = Path(__file__).parent / "static"
if STATIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

    @app.get("/", include_in_schema=False)
    async def serve_dashboard():
        """Serves the standalone Seller Operations Console."""
        return FileResponse(str(STATIC_DIR / "index.html"))
