"""
FastAPI main application module for AI Inventory Management System
"""
import logging
from datetime import datetime

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.database import engine
from app.models import Base
from app.routes import ai, inventory, dashboard

# Configure logging FIRST — before anything that logs
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Create database tables
Base.metadata.create_all(bind=engine)

# Initialize FastAPI app
app = FastAPI(
    title="AI Inventory Management System",
    description="A production-ready inventory management API with SQLAlchemy and FastAPI",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Register routers (ONE time each) ─────────────────────────────────────────
# All product CRUD + bulk + low-stock + stats live in inventory.router
# All dashboard analytics live in dashboard.router
# All AI endpoints live in ai.router
app.include_router(inventory.router)
app.include_router(dashboard.router)
app.include_router(ai.router)


# ── Health check ──────────────────────────────────────────────────────────────
@app.get("/health", tags=["Health"])
async def health_check():
    """Health check endpoint to verify API is running."""
    logger.info("Health check requested")
    return {
        "status": "healthy",
        "message": "AI Inventory Management System is running",
        "timestamp": datetime.utcnow().isoformat(),
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
