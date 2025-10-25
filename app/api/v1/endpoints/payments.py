import logging
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List, Optional

logger = logging.getLogger(__name__)

from .... import models, schemas
from ....database import get_db
from ....services import payment_service
from ....core.security import get_current_user

router = APIRouter()

@router.post("/payments", response_model=schemas.PaymentResponse, status_code=status.HTTP_201_CREATED)
def create_payment(
    payment_request: schemas.PaymentRequest,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """
    Process a payment for a completed ride
    """
    try:
        payment = payment_service.PaymentService.process_payment(
            db=db,
            payment_request=payment_request,
            user_id=current_user.id
        )
        return payment
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Payment processing failed: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Payment processing failed"
        )

@router.get("/payments/{payment_id}", response_model=schemas.PaymentResponse)
def get_payment(
    payment_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """
    Get payment details by ID
    """
    payment = payment_service.PaymentService.get_payment(db, payment_id)
    
    if not payment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Payment not found"
        )
    
    # Verify the current user has permission to view this payment
    if payment.user_id != current_user.id and not current_user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to view this payment"
        )
    
    return payment

@router.get("/rides/{ride_id}/payments", response_model=List[schemas.PaymentResponse])
def get_ride_payments(
    ride_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """
    Get all payments for a specific ride
    """
    # Verify the ride exists and the current user has permission
    ride = db.query(models.Ride).filter(models.Ride.id == ride_id).first()
    if not ride:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ride not found"
        )
    
    if ride.rider_id != current_user.id and not current_user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to view payments for this ride"
        )
    
    return payment_service.PaymentService.get_ride_payments(db, ride_id)

@router.post("/payments/{payment_id}/refund", response_model=schemas.PaymentResponse)
def refund_payment(
    payment_id: int,
    amount: Optional[float] = None,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """
    Process a refund for a payment
    Only admins can process refunds
    """
    if not current_user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only admins can process refunds"
        )
    
    try:
        refund = payment_service.PaymentService.refund_payment(
            db=db,
            payment_id=payment_id,
            amount=amount
        )
        
        if not refund:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Payment not found or already refunded"
            )
            
        return refund
        
    except Exception as e:
        logger.error(f"Refund failed: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Refund failed: {str(e)}"
        )
