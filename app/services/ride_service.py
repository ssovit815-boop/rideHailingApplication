import logging
from typing import Optional, List, Dict, Any
from datetime import datetime
from geopy.distance import geodesic
from sqlalchemy.orm import Session
import random
import time
import json

from .. import models, schemas
from ..core.config import settings
from ..core.redis import redis_client

logger = logging.getLogger(__name__)

class RideService:
    @staticmethod
    def calculate_estimated_fare(distance_km: float, ride_type: str = "standard") -> float:
        """Calculate estimated fare based on distance and ride type"""
        base_fare = settings.BASE_FARE
        per_km_rate = settings.PER_KM_RATE
        
        # Apply surge pricing if needed
        surge_multiplier = 1.0  # Default no surge
        
        # In a real app, we'd check current demand here
        # surge_multiplier = self._get_surge_multiplier()
        
        # Apply ride type multiplier
        ride_type_multiplier = settings.RIDE_TYPE_MULTIPLIERS.get(ride_type, 1.0)
        
        fare = (base_fare + (distance_km * per_km_rate)) * surge_multiplier * ride_type_multiplier
        return round(fare, 2)
    
    @staticmethod
    def calculate_distance(coord1: Dict[str, float], coord2: Dict[str, float]) -> float:
        """Calculate distance between two coordinates in kilometers"""
        return geodesic(
            (coord1['lat'], coord1['lng']),
            (coord2['lat'], coord2['lng'])
        ).kilometers
    
    @classmethod
    def find_nearby_drivers(
        cls, 
        db: Session, 
        pickup_location: Dict[str, float], 
        radius_km: float = 5.0,
        limit: int = 10
    ) -> List[models.Driver]:
        """Find available drivers within a certain radius of the pickup location"""
        # In production, use Redis GEO commands for real-time location queries
        # This is a simplified version that checks all available drivers
        available_drivers = db.query(models.Driver).filter(
            models.Driver.status == models.DriverStatus.AVAILABLE,
            models.Driver.is_active == True
        ).all()
        
        nearby_drivers = []
        for driver in available_drivers:
            if driver.current_lat is None or driver.current_lng is None:
                continue
                
            driver_location = {'lat': driver.current_lat, 'lng': driver.current_lng}
            distance = cls.calculate_distance(pickup_location, driver_location)
            
            if distance <= radius_km:
                driver.distance = distance  # Add distance as a dynamic property
                nearby_drivers.append(driver)
        
        # Sort by distance and limit results
        nearby_drivers.sort(key=lambda x: x.distance)
        return nearby_drivers[:limit]
    
    @classmethod
    def create_ride_request(
        cls,
        db: Session,
        ride_request: schemas.RideRequest
    ) -> models.Ride:
        """Create a new ride request and find available drivers"""
        # Calculate distance and estimated fare
        distance_km = cls.calculate_distance(
            ride_request.pickup_location.dict(),
            ride_request.dropoff_location.dict()
        )
        
        estimated_fare = cls.calculate_estimated_fare(distance_km, ride_request.ride_type)
        
        # Create ride record
        ride = models.Ride(
            rider_id=ride_request.rider_id,
            pickup_lat=ride_request.pickup_location.lat,
            pickup_lng=ride_request.pickup_location.lng,
            dropoff_lat=ride_request.dropoff_location.lat,
            dropoff_lng=ride_request.dropoff_location.lng,
            status=models.RideStatus.REQUESTED,
            estimated_fare=estimated_fare,
            distance=distance_km
        )
        
        db.add(ride)
        db.commit()
        db.refresh(ride)
        
        # Find and assign a driver (in a real app, this would be more sophisticated)
        cls._assign_driver(db, ride)
        
        return ride
    
    @classmethod
    def _assign_driver(cls, db: Session, ride: models.Ride) -> Optional[models.Driver]:
        """Find and assign an available driver to the ride"""
        pickup_location = {'lat': ride.pickup_lat, 'lng': ride.pickup_lng}
        nearby_drivers = cls.find_nearby_drivers(
            db=db,
            pickup_location=pickup_location
        )
        
        if not nearby_drivers:
            logger.warning(f"No drivers available for ride {ride.id}")
            return None
        
        # In a real app, we'd have a more sophisticated matching algorithm
        # This is a simplified version that picks the closest available driver
        driver = nearby_drivers[0]
        
        # Update ride with driver assignment
        ride.driver_id = driver.id
        ride.status = models.RideStatus.DRIVER_ASSIGNED
        
        # Update driver status
        driver.status = models.DriverStatus.IN_RIDE
        driver.current_ride_id = ride.id
        
        db.commit()
        db.refresh(ride)
        
        # Invalidate relevant caches
        cls._invalidate_driver_cache(driver.id)
        cls._invalidate_ride_cache(ride.id)
        
        return driver
    
    @staticmethod
    def update_ride_status(
        db: Session,
        ride_id: int,
        new_status: models.RideStatus,
        **updates
    ) -> Optional[models.Ride]:
        """Update ride status with additional updates if provided"""
        ride = db.query(models.Ride).filter(models.Ride.id == ride_id).first()
        if not ride:
            return None
            
        ride.status = new_status
        
        # Update timestamps based on status
        now = datetime.utcnow()
        if new_status == models.RideStatus.DRIVER_ASSIGNED:
            ride.accepted_at = now
        elif new_status == models.RideStatus.IN_PROGRESS:
            ride.started_at = now
        elif new_status == models.RideStatus.COMPLETED:
            ride.completed_at = now
        elif new_status == models.RideStatus.CANCELLED:
            ride.cancelled_at = now
        
        # Apply any additional updates
        for key, value in updates.items():
            if hasattr(ride, key):
                setattr(ride, key, value)
        
        db.commit()
        db.refresh(ride)
        
        # Invalidate cache
        cls._invalidate_ride_cache(ride_id)
        
        return ride
    
    @staticmethod
    def _invalidate_ride_cache(ride_id: int) -> None:
        """Invalidate cached ride data"""
        cache_key = f"ride:{ride_id}"
        redis_client.delete(cache_key)
    
    @staticmethod
    def _invalidate_driver_cache(driver_id: int) -> None:
        """Invalidate cached driver data"""
        cache_key = f"driver:{driver_id}"
        redis_client.delete(cache_key)
        
        # Also remove from any geospatial indexes
        redis_client.zrem("drivers:available", driver_id)
