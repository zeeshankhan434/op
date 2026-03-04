from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from typing import List
import models, database, auth

router = APIRouter(prefix="/payments", tags=["payments"])

@router.post("/submit", summary="Submit a payment TXID for verification")
def submit_payment(payment: models.PaymentSubmit, db: Session = Depends(database.get_db), current_user: models.User = Depends(auth.get_current_user)):
    """Allows users to submit a transaction ID (TXID) for purchasing credits."""
    try:
        new_payment = models.Payment(
            user_id=current_user.id,
            txid=payment.txid,
            amount=payment.amount
        )
        db.add(new_payment)
        db.commit()
        return {"message": "Payment submitted for admin approval"}
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=400, detail="This TXID has already been submitted")

@router.get("/admin", summary="List all payments (Admin only)", response_model=List[models.PaymentResponse])
def list_payments(db: Session = Depends(database.get_db), admin: models.User = Depends(auth.get_current_admin)):
    """Admin route to list all submitted payments."""
    return db.query(models.Payment).all()

@router.post("/admin/{payment_id}/approve", summary="Approve a payment (Admin only)")
def approve_payment(payment_id: int, db: Session = Depends(database.get_db), admin: models.User = Depends(auth.get_current_admin)):
    """Admin route to approve a TXID and grant credits to the user."""
    payment = db.query(models.Payment).filter(models.Payment.id == payment_id).first()
    if not payment:
        raise HTTPException(status_code=404, detail="Payment not found")
    if payment.status == "approved":
        raise HTTPException(status_code=400, detail="Payment is already approved")
        
    payment.status = "approved"
    
    # Calculate credits (e.g. 1 credit per $5)
    user = db.query(models.User).filter(models.User.id == payment.user_id).first()
    if user:
        credits_to_add = int(payment.amount / 5)
        user.credits += max(1, credits_to_add)  # At least 1 credit granted
        
    db.commit()
    return {"message": f"Payment approved. Granted credits to user."}

@router.post("/admin/{payment_id}/reject", summary="Reject a payment (Admin only)")
def reject_payment(payment_id: int, db: Session = Depends(database.get_db), admin: models.User = Depends(auth.get_current_admin)):
    """Admin route to reject a fraudulent or invalid TXID."""
    payment = db.query(models.Payment).filter(models.Payment.id == payment_id).first()
    if not payment:
        raise HTTPException(status_code=404, detail="Payment not found")
        
    payment.status = "rejected"
    db.commit()
    return {"message": "Payment rejected"}
