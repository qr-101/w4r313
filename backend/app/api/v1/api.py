from fastapi import APIRouter

from app.api.v1.endpoints import auth, events, subscription, nlp

api_router = APIRouter()

# Include all endpoint routers
api_router.include_router(auth.router)
api_router.include_router(events.router)
api_router.include_router(subscription.router)
api_router.include_router(nlp.router)

@api_router.get("/")
async def root():
    """API v1 root."""
    return {"message": "ConflictRadar API v1"}
