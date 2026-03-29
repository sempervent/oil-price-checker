from fastapi import APIRouter

from app.api.v1.endpoints import (
    admin,
    alerts,
    auth,
    benchmarks,
    gas,
    health,
    jobs,
    map,
    ops,
    providers,
)

api_router = APIRouter()

api_router.include_router(auth.router, prefix="")
api_router.include_router(admin.router, prefix="")
api_router.include_router(benchmarks.router, prefix="")
api_router.include_router(gas.router, prefix="")
api_router.include_router(map.router, prefix="")
api_router.include_router(alerts.router, prefix="")
api_router.include_router(providers.router, prefix="")
api_router.include_router(jobs.router, prefix="")
api_router.include_router(ops.router, prefix="")
api_router.include_router(health.router, prefix="")
