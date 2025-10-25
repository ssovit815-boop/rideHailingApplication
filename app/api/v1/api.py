from fastapi import APIRouter

from .endpoints import (
    auth,
    rides,
    payments,
    users,
    drivers
)

api_router = APIRouter()

# Include all endpoint routers
api_router.include_router(auth.router, prefix="/auth", tags=["Authentication"])
api_router.include_router(users.router, prefix="/users", tags=["Users"])
api_router.include_router(drivers.router, prefix="/drivers", tags=["Drivers"])
api_router.include_router(rides.router, prefix="/rides", tags=["Rides"])
api_router.include_router(payments.router, prefix="/payments", tags=["Payments"])
