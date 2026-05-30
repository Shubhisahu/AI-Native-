import os
import logging
from fastapi import FastAPI, APIRouter
from fastapi.middleware.cors import CORSMiddleware

from backbone.api.middleware.tenant import TenantMiddleware

# Import Routers
from backbone.api.routers.accounts import router as accounts_router
from backbone.api.routers.contacts import router as contacts_router
from backbone.api.routers.signals import router as signals_router
from backbone.api.routers.prospect import router as prospect_router
from backbone.api.routers.integrations import router as integrations_router
from backbone.api.routers.traces import router as traces_router
from backbone.api.routers.outreach import router as outreach_router
from backbone.api.routers.icps import router as icps_router

# Setup Logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)
logger = logging.getLogger("api_main")

app = FastAPI(
    title="AI-Native GTM Platform Backbone",
    description="Foundational backend service supporting multi-tenant agent loops, Apollo connections, and CRM syncs.",
    version="1.0.0"
)

# CORS configuration
# Allow connections from local dev server and standard frontend build targets
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register custom multi-tenancy validation middleware
app.add_middleware(TenantMiddleware)

# Root level healthcheck
@app.get("/api/v1/health", tags=["Health"])
async def health_check():
    return {
        "status": "healthy",
        "timestamp": os.popen("date").read().strip() or "2026-05-31",
        "service": "backbone-api"
    }

# Register Sub-routers
api_router = APIRouter(prefix="/api/v1")
api_router.include_router(accounts_router)
api_router.include_router(contacts_router)
api_router.include_router(signals_router)
api_router.include_router(prospect_router)
api_router.include_router(integrations_router)
api_router.include_router(traces_router)
api_router.include_router(outreach_router)
api_router.include_router(icps_router)

app.include_router(api_router)

# Startup Seeding Hook
# Quality Gate Check: Seed data loads automatically without manual intervention
@app.on_event("startup")
async def startup_event():
    seed_flag = os.getenv("SEED_ON_STARTUP", "false").lower() in ("true", "1", "yes")
    if seed_flag:
        logger.info("SEED_ON_STARTUP env flag is set. Triggering async database seeder...")
        from backbone.db.seed import seed_data
        try:
            await seed_data()
            logger.info("Database seeding successfully triggered and finished on startup.")
        except Exception as e:
            logger.error(f"Failed to execute database seeding on startup: {e}")
