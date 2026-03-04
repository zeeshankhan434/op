from sqlalchemy import Column, Integer, String, Boolean, Float, ForeignKey
from database import Base
from pydantic import BaseModel, EmailStr
from typing import Optional

# --- SQLAlchemy Models (Database) ---

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True)
    credits = Column(Integer, default=0)
    is_admin = Column(Boolean, default=False)

class Payment(Base):
    __tablename__ = "payments"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    txid = Column(String, unique=True, index=True)
    status = Column(String, default="pending")  # pending, approved, rejected
    amount = Column(Float)

class OTP(Base):
    __tablename__ = "otps"
    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, index=True)
    otp_code = Column(String)

# --- Pydantic Models (Validation/Schemas) ---

class OTPRequest(BaseModel):
    email: EmailStr

class OTPVerify(BaseModel):
    email: EmailStr
    otp_code: str

class Token(BaseModel):
    access_token: str
    token_type: str

class PaymentSubmit(BaseModel):
    txid: str
    amount: float

class PaymentResponse(BaseModel):
    id: int
    user_id: int
    txid: str
    status: str
    amount: float

    class Config:
        orm_mode = True

class SignalResponse(BaseModel):
    trend: str
    signal: str
    confidence: float
