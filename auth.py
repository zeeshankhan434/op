from datetime import datetime, timedelta
from typing import Optional
from jose import JWTError, jwt
from fastapi import APIRouter, Depends, HTTPException, status, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
import models, database
import random
import os
from dotenv import load_dotenv

load_dotenv()

SECRET_KEY = os.getenv("SECRET_KEY", "fallback-secret-key-for-jwt")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24  # 1 day

router = APIRouter(prefix="/auth", tags=["auth"])
security = HTTPBearer()

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=15)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security), db: Session = Depends(database.get_db)):
    token = credentials.credentials
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        email: str = payload.get("sub")
        if email is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception
    user = db.query(models.User).filter(models.User.email == email).first()
    if user is None:
        raise credentials_exception
    return user

def get_current_admin(current_user: models.User = Depends(get_current_user)):
    if not current_user.is_admin:
        raise HTTPException(status_code=403, detail="Admin privileges required")
    return current_user

@router.post("/", summary="Send OTP to email")
def send_otp(request: models.OTPRequest, db: Session = Depends(database.get_db)):
    """Generates and sends a 6-digit OTP to the user's email."""
    otp_code = str(random.randint(100000, 999999))
    
    # Clear old OTPs for this email to prevent spam/abuse
    db.query(models.OTP).filter(models.OTP.email == request.email).delete()
    
    new_otp = models.OTP(email=request.email, otp_code=otp_code)
    db.add(new_otp)
    db.commit()
    
    # In a production app, we would integrate an email provider (e.g. Resend, SendGrid) here.
    print(f"[Simulated Email] Sending OTP {otp_code} to {request.email}")
    
    return {"message": "OTP sent successfully"}

@router.post("/verify-otp", response_model=models.Token, summary="Verify OTP and return JWT")
def verify_otp(request: models.OTPVerify, db: Session = Depends(database.get_db)):
    """Verifies OTP and returns a JWT access token. Creates a user if they do not exist."""
    otp_record = db.query(models.OTP).filter(models.OTP.email == request.email, models.OTP.otp_code == request.otp_code).first()
    if not otp_record:
        raise HTTPException(status_code=400, detail="Invalid or expired OTP")
        
    # Check if user exists, else create new
    user = db.query(models.User).filter(models.User.email == request.email).first()
    if not user:
        user = models.User(email=request.email, credits=3)  # Give 3 free credits on signup
        db.add(user)
    
    # Clean up used OTP
    db.delete(otp_record)
    db.commit()
    
    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": request.email}, expires_delta=access_token_expires
    )
    return {"access_token": access_token, "token_type": "bearer"}
