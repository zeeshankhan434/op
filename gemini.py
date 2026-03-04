import os
import google.generativeai as genai
from dotenv import load_dotenv
import json
import re

load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
if GEMINI_API_KEY:
    genai.configure(api_key=GEMINI_API_KEY)

def analyze_chart_with_gemini(image_bytes: bytes, mime_type: str) -> dict:
    """
    Sends the provided image bytes to Gemini Vision API to analyze trading trends.
    Returns a dictionary with trend, signal, and confidence.
    """
    if not GEMINI_API_KEY:
         # Fallback mock for development when API key is missing
         print("[Warning] GEMINI_API_KEY not found. Returning mock data.")
         return {"trend": "bullish", "signal": "buy", "confidence": 0.88}
         
    try:
        model = genai.GenerativeModel('gemini-1.5-flash')
        prompt = (
            "Analyze this crypto trading chart image. Look at the price action, support/resistance, "
            "and common chart patterns. Return ONLY a JSON object with 'trend' (string: bullish, bearish, or neutral), "
            "'signal' (string: buy, sell, or hold), and 'confidence' (float between 0.0 and 1.0)."
        )
        
        response = model.generate_content([
            prompt,
            {"mime_type": mime_type, "data": image_bytes}
        ])
        
        text = response.text
        # Use regex to extract JSON object safely from the response
        match = re.search(r'\{.*\}', text, re.DOTALL)
        if match:
            return json.loads(match.group(0))
            
        return {"trend": "unknown", "signal": "hold", "confidence": 0.0}
    except Exception as e:
        print(f"Error calling Gemini API: {e}")
        raise ValueError("Failed to analyze chart via Gemini API.")
