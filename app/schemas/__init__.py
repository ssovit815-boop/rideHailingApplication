from pydantic import BaseModel, Field, validator
from typing import Optional, List
from datetime import datetime
from enum import Enum

class Location(BaseModel):
    lat: float = Field(..., ge=-90, le=90, description="Latitude between -90 and 90")
    lng: float = Field(..., ge=-180, le=180, description="Longitude between -180 and 180")

class RideStatus(str, Enum):
    REQUESTED = "requested"
    DRIVER_ASSIGNED = "driver_assigned"
    DRIVER_ARRIVED = "driver_arrived"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    CANCELLED = "cancelled"

class RideRequest(BaseModel):
    rider_id: int
    pickup_location: Location
    dropoff_location: Location
    payment_method: str
    ride_type: str = "standard"

    class Config:
        schema_extra = {
            "example": {
                "rider_id": 1,
                "pickup_location": {"lat": 12.9716, "lng": 77.5946},
                "dropoff_location": {"lat": 12.9352, "lng": 77.6245},
                "payment_method": "credit_card",
                "ride_type": "premium"
            }
        }

class RideResponse(BaseModel):
    id: int
    rider_id: int
    driver_id: Optional[int]
    status: RideStatus
    pickup_location: dict
    dropoff_location: dict
    estimated_fare: Optional[float]
    created_at: datetime
    updated_at: datetime

    class Config:
        orm_mode = True

class DriverLocationUpdate(BaseModel):
    lat: float = Field(..., ge=-90, le=90)
    lng: float = Field(..., ge=-180, le=180)

class DriverStatusUpdate(BaseModel):
    status: str  # 'online', 'offline', 'in_ride'

class PaymentRequest(BaseModel):
    ride_id: int
    amount: float
    payment_method: str
    payment_token: str

class PaymentResponse(BaseModel):
    id: int
    ride_id: int
    amount: float
    status: str
    transaction_id: Optional[str]
    created_at: datetime

    class Config:
        orm_mode = True

class DriverCreate(BaseModel):
    vehicle_number: str
    vehicle_model: str

class DriverResponse(BaseModel):
    id: int
    user_id: int
    vehicle_number: str
    vehicle_model: str
    status: str
    current_location: Optional[dict]
    current_ride_id: Optional[int]

    class Config:
        orm_mode = True

class UserCreate(BaseModel):
    name: str
    email: str
    phone: str
    password: str

class UserUpdate(BaseModel):
    name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    password: Optional[str] = None

class UserResponse(BaseModel):
    id: int
    name: str
    email: str
    phone: str
    created_at: datetime

    class Config:
        orm_mode = True
