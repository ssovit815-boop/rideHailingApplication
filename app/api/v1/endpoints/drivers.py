from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List

from ....core.redis import redis_client

from .... import models, schemas
from ....database import get_db
from ....core.security import get_current_user

router = APIRouter()

@router.post("/register", response_model=schemas.DriverResponse)
async def register_driver(
    driver_data: schemas.DriverCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """Register a new driver"""
    # Check if user is already a driver
    existing_driver = db.query(models.Driver).filter(
        models.Driver.user_id == current_user.id
    ).first()
    
    if existing_driver:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User is already registered as a driver"
        )
    
    # Check if vehicle number is already registered
    existing_vehicle = db.query(models.Driver).filter(
        models.Driver.vehicle_number == driver_data.vehicle_number
    ).first()
    
    if existing_vehicle:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Vehicle number already registered"
        )
    
    # Create new driver
    driver = models.Driver(
        user_id=current_user.id,
        vehicle_number=driver_data.vehicle_number,
        vehicle_model=driver_data.vehicle_model,
        status=models.DriverStatus.OFFLINE
    )
    
    db.add(driver)
    db.commit()
    db.refresh(driver)
    
    return driver

@router.put("/me/status", response_model=schemas.DriverResponse)
async def update_driver_status(
    status_update: schemas.DriverStatusUpdate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """Update driver's status (online/offline)"""
    driver = db.query(models.Driver).filter(
        models.Driver.user_id == current_user.id
    ).first()
    
    if not driver:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Driver not found"
        )
    
    # Update status
    driver.status = status_update.status
    
    # If going offline, clear current location
    if status_update.status == models.DriverStatus.OFFLINE:
        driver.current_lat = None
        driver.current_lng = None
        # Remove from available drivers in Redis
        await redis_client.zrem("drivers:available", str(driver.id))
    
    db.add(driver)
    db.commit()
    db.refresh(driver)
    
    # Invalidate driver cache
    cache_key = f"driver:{driver.id}"
    await redis_client.delete(cache_key)
    
    return driver

@router.get("/me", response_model=schemas.DriverResponse)
async def get_current_driver(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """Get current driver's profile"""
    driver = db.query(models.Driver).filter(
        models.Driver.user_id == current_user.id
    ).first()
    
    if not driver:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Driver not found"
        )
    
    return driver

@router.get("/nearby", response_model=List[schemas.DriverResponse])
async def get_nearby_drivers(
    lat: float,
    lng: float,
    radius_km: float = 5.0,
    limit: int = 10,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """Find nearby available drivers"""
    # First try to get from Redis geospatial index
    driver_ids = await redis_client.georadius(
        "drivers:available",
        lng,
        lat,
        radius_km,
        unit="km",
        withdist=True,
        withcoord=True,
        sort="ASC",
        count=limit
    )
    
    if not driver_ids:
        return []
    
    # Get driver details from database
    driver_ids = [int(driver_id) for driver_id, _, _ in driver_ids]
    drivers = db.query(models.Driver).filter(
        models.Driver.id.in_(driver_ids),
        models.Driver.status == models.DriverStatus.AVAILABLE
    ).all()
    
    # Add distance to each driver
    for driver in drivers:
        for driver_id, distance, _ in driver_ids:
            if driver.id == int(driver_id):
                driver.distance = distance
                break
    
    # Sort by distance
    drivers.sort(key=lambda x: x.distance)
    
    return drivers[:limit]
