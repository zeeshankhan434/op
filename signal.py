from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Request
from sqlalchemy.orm import Session
import models, database, auth, gemini

router = APIRouter(prefix="/signals", tags=["signals"])

MAX_IMAGE_SIZE_BYTES = 3 * 1024 * 1024  # 3MB

@router.post("/analyze-chart", response_model=models.SignalResponse, summary="Upload a chart and get AI trading signal")
async def analyze_chart(
    request: Request,
    file: UploadFile = File(...),
    db: Session = Depends(database.get_db),
    current_user: models.User = Depends(auth.get_current_user)
):
    """
    Analyzes an uploaded chart image using Gemini Vision API.
    Costs 1 credit per analysis. Max image size: 3MB.
    """
    # 1. Check if user has sufficient credits
    if current_user.credits <= 0:
        raise HTTPException(status_code=402, detail="Insufficient credits. Please submit a payment to top up.")
        
    # 2. Validate Image Type
    if file.content_type not in ["image/jpeg", "image/png", "image/webp"]:
        raise HTTPException(status_code=415, detail="Unsupported file format. Please upload JPEG, PNG, or WEBP.")
        
    # 3. Validate Image Size
    contents = await file.read()
    if len(contents) > MAX_IMAGE_SIZE_BYTES:
        raise HTTPException(status_code=413, detail="Image size exceeds the 3MB limit.")
        
    # 4. Deduct credit
    current_user.credits -= 1
    db.commit()
    
    # 5. Analyze the chart
    try:
        analysis = gemini.analyze_chart_with_gemini(contents, file.content_type)
        return models.SignalResponse(
            trend=analysis.get("trend", "neutral"),
            signal=analysis.get("signal", "hold"),
            confidence=float(analysis.get("confidence", 0.0))
        )
    except Exception as e:
        # Refund the credit if analysis failed
        current_user.credits += 1
        db.commit()
        raise HTTPException(status_code=500, detail=f"Analysis failed: {str(e)}")
