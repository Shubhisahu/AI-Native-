import uuid
import logging
from fastapi import Request
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from sqlalchemy import select

from backbone.db.database import async_session
from backbone.db.models import Tenant

logger = logging.getLogger("tenant_middleware")

class TenantMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        # Allow health checks and OpenAPI docs without X-Tenant-ID
        path = request.url.path
        if path in [
            "/docs", 
            "/openapi.json", 
            "/redoc", 
            "/api/v1/health",
            "/api/v1/prospect/runs/seed" # dev endpoint
        ]:
            return await call_next(request)
            
        tenant_id_header = request.headers.get("X-Tenant-ID")
        
        # Quality Gate Check: Test that missing/wrong X-Tenant-ID header returns 401
        if not tenant_id_header:
            logger.warning("Request blocked: Missing X-Tenant-ID header")
            return JSONResponse(
                status_code=401, 
                content={"detail": "Missing X-Tenant-ID header"}
            )
            
        try:
            tenant_uuid = uuid.UUID(tenant_id_header)
        except ValueError:
            logger.warning(f"Request blocked: Invalid UUID format in X-Tenant-ID '{tenant_id_header}'")
            return JSONResponse(
                status_code=401, 
                content={"detail": "Invalid X-Tenant-ID format. Must be a valid UUID."}
            )
            
        # Verify tenant exists in the database
        async with async_session() as session:
            stmt = select(Tenant.id).where(Tenant.id == tenant_uuid)
            res = await session.execute(stmt)
            tenant_exists = res.scalar() is not None
            
        if not tenant_exists:
            logger.warning(f"Request blocked: Tenant UUID '{tenant_uuid}' does not exist in DB")
            return JSONResponse(
                status_code=401, 
                content={"detail": "Tenant unauthorized or does not exist"}
            )
            
        # Enforce multi-tenancy context
        request.state.tenant_id = tenant_uuid
        
        response = await call_next(request)
        return response
