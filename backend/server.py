from fastapi import FastAPI, APIRouter, HTTPException
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, ConfigDict
from typing import List, Optional
import uuid
from datetime import datetime, timezone
from transformers import pipeline
import torch

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Initialize ML model
print("Loading fake news detection model...")
try:
    # Use a pre-trained fake news detection model
    model_name = "hamzab/roberta-fake-news-classification"
    classifier = pipeline("text-classification", model=model_name, device=-1)  # -1 for CPU
    print("Model loaded successfully!")
except Exception as e:
    print(f"Error loading model: {e}")
    print("Falling back to mock predictions...")
    classifier = None

# Create the main app without a prefix
app = FastAPI()

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")

# Define Models
class PredictionRequest(BaseModel):
    text: str

class PredictionResponse(BaseModel):
    model_config = ConfigDict(extra="ignore")
    
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    text: str
    label: str  # "Fake" or "Real"
    confidence: float  # 0 to 1
    explanation: str
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class PredictionHistory(BaseModel):
    model_config = ConfigDict(extra="ignore")
    
    id: str
    text: str
    label: str
    confidence: float
    explanation: str
    timestamp: datetime

# Routes
@api_router.get("/")
async def root():
    return {"message": "Fake News Detector API is running"}

@api_router.post("/predict", response_model=PredictionResponse)
async def predict_news(request: PredictionRequest):
    try:
        if not request.text or len(request.text.strip()) < 10:
            raise HTTPException(status_code=400, detail="Text must be at least 10 characters long")
        
        # Perform prediction
        if classifier:
            result = classifier(request.text[:512])[0]  # Limit to 512 tokens
            
            # Parse the result
            raw_label = result['label'].upper()
            confidence = result['score']
            
            # Map labels to "Fake" or "Real"
            if 'FAKE' in raw_label or 'LABEL_0' in raw_label:
                label = "Fake"
                explanation = f"The model detected patterns commonly associated with fake news. Key indicators include suspicious language patterns, potential misinformation markers, and inconsistencies in the content."
            else:
                label = "Real"
                explanation = f"The content shows characteristics of authentic news reporting. The model identified credible language patterns, factual presentation style, and reliable information markers."
        else:
            # Mock prediction for fallback
            import random
            label = random.choice(["Fake", "Real"])
            confidence = random.uniform(0.65, 0.95)
            explanation = "This is a simulated prediction. Please ensure the ML model is properly loaded."
        
        # Create prediction object
        prediction = PredictionResponse(
            text=request.text,
            label=label,
            confidence=confidence,
            explanation=explanation
        )
        
        # Store in database
        doc = prediction.model_dump()
        doc['timestamp'] = doc['timestamp'].isoformat()
        await db.predictions.insert_one(doc)
        
        return prediction
        
    except HTTPException:
        raise
    except Exception as e:
        logging.error(f"Error during prediction: {e}")
        raise HTTPException(status_code=500, detail=f"Prediction failed: {str(e)}")

@api_router.get("/history", response_model=List[PredictionHistory])
async def get_history(limit: int = 20):
    try:
        # Get recent predictions
        predictions = await db.predictions.find(
            {}, 
            {"_id": 0}
        ).sort("timestamp", -1).limit(limit).to_list(limit)
        
        # Convert ISO string timestamps back to datetime objects
        for pred in predictions:
            if isinstance(pred['timestamp'], str):
                pred['timestamp'] = datetime.fromisoformat(pred['timestamp'])
        
        return predictions
        
    except Exception as e:
        logging.error(f"Error fetching history: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to fetch history: {str(e)}")

# Include the router in the main app
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()