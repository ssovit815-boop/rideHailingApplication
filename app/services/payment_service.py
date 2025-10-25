import logging
from typing import Optional, Dict, Any, List
from datetime import datetime
from sqlalchemy.orm import Session
import time
import json

from .. import models, schemas
from ..core.config import settings
from ..core.redis import redis_client

logger = logging.getLogger(__name__)

class PaymentService:
    """Service for handling payment-related operations"""
    
    @staticmethod
    def process_payment(
        db: Session,
        payment_request: schemas.PaymentRequest,
        user_id: int
    ) -> models.Payment:
        """
        Process a payment for a ride
        
        In a real application, this would integrate with a payment processor like Stripe
        """
        # Check if payment already exists (idempotency)
        existing_payment = db.query(models.Payment).filter(
            models.Payment.ride_id == payment_request.ride_id,
            models.Payment.status.in_(["completed", "pending"])
        ).first()
        
        if existing_payment:
            return existing_payment
        
        # Check if ride exists and is completed
        ride = db.query(models.Ride).filter(
            models.Ride.id == payment_request.ride_id,
            models.Ride.status == models.RideStatus.COMPLETED
        ).first()
        
        if not ride:
            raise ValueError("Ride not found or not completed")
        
        if ride.final_fare is None:
            raise ValueError("Final fare not calculated")
        
        # In a real app, we would call a payment processor API here
        # For now, we'll simulate a successful payment
        payment = models.Payment(
            ride_id=payment_request.ride_id,
            user_id=user_id,
            amount=ride.final_fare,
            payment_method=payment_request.payment_method,
            status=models.PaymentStatus.COMPLETED,
            transaction_id=f"txn_{int(time.time())}_{payment_request.ride_id}"
        )
        
        db.add(payment)
        db.commit()
        db.refresh(payment)
        
        # Invalidate cache
        PaymentService._invalidate_payment_cache(payment.id)
        
        return payment
    
    @staticmethod
    def get_payment(
        db: Session,
        payment_id: int
    ) -> Optional[models.Payment]:
        """Get payment details by ID"""
        # Try to get from cache first
        cache_key = f"payment:{payment_id}"
        cached_payment = redis_client.get(cache_key)
        
        if cached_payment:
            return json.loads(cached_payment)
        
        # If not in cache, query the database
        payment = db.query(models.Payment).filter(
            models.Payment.id == payment_id
        ).first()
        
        if payment:
            # Cache the payment data
            redis_client.setex(
                cache_key,
                settings.PAYMENT_CACHE_TTL,
                json.dumps(payment.to_dict())
            )
        
        return payment
    
    @staticmethod
    def _invalidate_payment_cache(payment_id: int) -> None:
        """Invalidate cached payment data"""
        cache_key = f"payment:{payment_id}"
        redis_client.delete(cache_key)
        
    @staticmethod
    def get_ride_payments(
        db: Session,
        ride_id: int
    ) -> List[models.Payment]:
        """Get all payments for a ride"""
        return db.query(models.Payment).filter(
            models.Payment.ride_id == ride_id
        ).all()
        
    @staticmethod
    def refund_payment(
        db: Session,
        payment_id: int,
        amount: Optional[float] = None
    ) -> Optional[models.Payment]:
        """
        Process a refund for a payment
        
        In a real application, this would integrate with a payment processor
        """
        payment = db.query(models.Payment).filter(
            models.Payment.id == payment_id,
            models.Payment.status == models.PaymentStatus.COMPLETED
        ).first()
        
        if not payment:
            return None
            
        refund_amount = amount if amount is not None else payment.amount
        
        # In a real app, we would call a payment processor API here
        # For now, we'll simulate a successful refund
        refund = models.Payment(
            ride_id=payment.ride_id,
            user_id=payment.user_id,
            amount=-refund_amount,  # Negative amount for refund
            payment_method=payment.payment_method,
            status=models.PaymentStatus.REFUNDED,
            transaction_id=f"refund_{int(time.time())}_{payment_id}",
            refund_of_id=payment.id
        )
        
        db.add(refund)
        db.commit()
        db.refresh(refund)
        
        # Invalidate caches
        PaymentService._invalidate_payment_cache(payment.id)
        
        return refund
