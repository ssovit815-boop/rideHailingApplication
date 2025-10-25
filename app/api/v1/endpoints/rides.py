from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.encoders import jsonable_encoder
from sqlalchemy.orm import Session
from typing import List
from app.core.redis import redis_client
from app.core.config import settings

from .... import models, schemas
from ....database import get_db
from ....services import ride_service
from ....core.security import get_current_user

router = APIRouter()

@router.post("/rides", response_model=schemas.RideResponse, status_code=status.HTTP_201_CREATED)
def create_ride(
    ride_request: schemas.RideRequest,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """
    Create a new ride request
    """
    # In a real app, we'd validate that the current user is the rider
    # and has permission to request a ride
    
    try:
        ride = ride_service.RideService.create_ride_request(db=db, ride_request=ride_request)
        return ride
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )

@router.get("/rides/{ride_id}", response_model=schemas.RideResponse)
def get_ride(
    ride_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """
    Get ride details by ID
    """
    # Try to get from cache first
    cache_key = f"ride:{ride_id}"
    cached_ride = redis_client.get(cache_key)
    
    if cached_ride:
        return jsonable_encoder(cached_ride)
    
    # If not in cache, query the database
    ride = db.query(models.Ride).filter(models.Ride.id == ride_id).first()
    
    if not ride:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ride not found"
        )
    
    # Cache the ride data
    redis_client.setex(
        cache_key,
        settings.RIDE_CACHE_TTL,
        jsonable_encoder(ride)
    )
    
    return ride

@router.post("/drivers/{driver_id}/location", status_code=status.HTTP_200_OK)
def update_driver_location(
    driver_id: int,
    location: schemas.DriverLocationUpdate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """
    Update driver's current location
    """
    # In a real app, verify that current_user is the driver
    
    driver = db.query(models.Driver).filter(models.Driver.id == driver_id).first()
    if not driver:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Driver not found"
        )
    
    # Update driver location
    driver.current_lat = location.lat
    driver.current_lng = location.lng
    
    # Record location in history
    location_history = models.DriverLocationHistory(
        driver_id=driver_id,
        latitude=location.lat,
        longitude=location.lng
    )
    
    db.add(location_history)
    db.commit()
    
    # Update Redis geospatial index for nearby driver search
    if driver.status == models.DriverStatus.AVAILABLE:
        redis_client.geoadd(
            "drivers:available",
            location.lng,
            location.lat,
            driver_id
        )
    
    return {"status": "location_updated"}

@router.post("/drivers/{driver_id}/accept", status_code=status.HTTP_200_OK)
def accept_ride(
    driver_id: int,
    ride_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """
    Driver accepts a ride request
    """
    # In a real app, verify that current_user is the driver
    
    ride = db.query(models.Ride).filter(
        models.Ride.id == ride_id,
        models.Ride.status == models.RideStatus.REQUESTED
    ).first()
    
    if not ride:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ride not found or already accepted"
        )
    
    # Update ride status
    ride.driver_id = driver_id
    ride.status = models.RideStatus.DRIVER_ASSIGNED
    ride.accepted_at = datetime.utcnow()
    
    # Update driver status
    driver = db.query(models.Driver).filter(models.Driver.id == driver_id).first()
    if driver:
        driver.status = models.DriverStatus.IN_RIDE
        driver.current_ride_id = ride_id
    
    db.commit()
    
    # Invalidate caches
    ride_service.RideService._invalidate_ride_cache(ride_id)
    ride_service.RideService._invalidate_driver_cache(driver_id)
    
    return {"status": "ride_accepted", "ride_id": ride_id}

@router.post("/trips/{trip_id}/end", status_code=status.HTTP_200_OK)
def end_trip(
    trip_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """
    End a trip and calculate final fare
    """
    ride = ride_service.RideService.update_ride_status(
        db=db,
        ride_id=trip_id,
        new_status=models.RideStatus.COMPLETED,
        completed_at=datetime.utcnow()
    )
    
    if not ride:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Trip not found"
        )
    
    # Calculate final fare (in a real app, this would be more sophisticated)
    if ride.final_fare is None:
        ride.final_fare = ride.estimated_fare
    
    # Update driver status
    if ride.driver_id:
        driver = db.query(models.Driver).filter(models.Driver.id == ride.driver_id).first()
        if driver:
            driver.status = models.DriverStatus.AVAILABLE
            driver.current_ride_id = None
    
    db.commit()
    
    # Invalidate caches
    ride_service.RideService._invalidate_ride_cache(trip_id)
    if ride.driver_id:
        ride_service.RideService._invalidate_driver_cache(ride.driver_id)
    
    return {"status": "trip_completed", "final_fare": ride.final_fare}
