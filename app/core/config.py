from pydantic import Field, PostgresDsn, RedisDsn
from pydantic_settings import BaseSettings
from typing import Optional, Any, Dict, List, Union

class Settings(BaseSettings):
    # Application
    PROJECT_NAME: str = "GoComet DAW - Ride Hailing"
    DEBUG: bool = True
    
    # API
    API_V1_STR: str = "/api/v1"
    SECRET_KEY: str = Field(default="your-secret-key-here", description="Change this in production")
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7  # 7 days
    
    # Database
    DATABASE_URL: str = "postgresql://postgres:postgres@localhost/ridehailing"
    TEST_DATABASE_URL: str = "postgresql://postgres:postgres@localhost/ridehailing_test"
    
    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"
    
    class Config:
        env_file = ".env"
        case_sensitive = True
    
    # Caching
    RIDE_CACHE_TTL: int = 300  # 5 minutes
    USER_CACHE_TTL: int = 3600  # 1 hour
    DRIVER_CACHE_TTL: int = 300  # 5 minutes
    PAYMENT_CACHE_TTL: int = 3600  # 1 hour
    
    # Ride pricing
    BASE_FARE: float = 2.50
    PER_KM_RATE: float = 1.50
    RIDE_TYPE_MULTIPLIERS: dict = {
        "standard": 1.0,
        "premium": 1.5,
        "xl": 1.8,
        "pool": 0.7
    }
    
    # New Relic
    NEW_RELIC_LICENSE_KEY: Optional[str] = None
    NEW_RELIC_APP_NAME: str = "ride-hailing-api"
    
    class Config:
        case_sensitive = True
        env_file = ".env"

# Create settings instance
settings = Settings()
