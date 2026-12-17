from fastapi import APIRouter

from app.api.v1 import (
    admin,
    analytics,
    auth,
    billing,
    competitors,
    discover,
    notifications,
    opportunities,
    referrals,
    reports,
    sources,
    trends,
    validation,
    watchlists,
)

api_v1_router = APIRouter()
api_v1_router.include_router(auth.router)
api_v1_router.include_router(discover.router)
api_v1_router.include_router(opportunities.router)
api_v1_router.include_router(trends.router)
api_v1_router.include_router(competitors.router)
api_v1_router.include_router(watchlists.router)
api_v1_router.include_router(validation.router)
api_v1_router.include_router(reports.router)
api_v1_router.include_router(sources.router)
api_v1_router.include_router(analytics.router)
api_v1_router.include_router(billing.router)
api_v1_router.include_router(notifications.router)
api_v1_router.include_router(referrals.router)
api_v1_router.include_router(admin.router)
