from fastapi import FastAPI, Request
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from fastapi.middleware.cors import CORSMiddleware
import database, models
import auth, payment, signal

# Initialize the database tables
models.Base.metadata.create_all(bind=database.engine)

# Setup Rate Limiting using remote IP
limiter = Limiter(key_func=get_remote_address)

app = FastAPI(
    title="AI Crypto Trading Signal API",
    description="Backend for AI Crypto Trading Signal Website",
    version="1.0.0"
)

# Connect SlowAPI to FastAPI
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# Configure CORS for frontend access
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Adjust this in production to match frontend domains
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register Sub-Routers
app.include_router(auth.router)
app.include_router(payment.router)
app.include_router(signal.router)

@app.get("/", summary="Root Endpoint")
@limiter.limit("10/minute")
async def root(request: Request):
    """Basic health check and welcome message."""
    return {"message": "Welcome to the AI Crypto Trading Signal API."}

# Protect sensitive routes globally if needed, though most protection is in the routers
