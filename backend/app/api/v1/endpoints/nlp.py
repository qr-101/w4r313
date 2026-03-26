"""
NLP API Endpoints
نقاط نهاية API لتحليل النصوص والكيانات
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List, Dict, Any, Optional
import logging

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/nlp", tags=["nlp"])


class EntitiesResponse(BaseModel):
    locations: List[Dict[str, Any]]
    organizations: List[Dict[str, Any]]
    military_terms: List[Dict[str, Any]]
    numbers: Dict[str, int]
    sentiment: Dict[str, Any]
    timestamp: str


class SentimentResponse(BaseModel):
    score: float
    positive: int
    negative: int
    label: str


class GeocodeResponse(BaseModel):
    lat: float
    lng: float
    country: str
    confidence: float


@router.get("/entities")
async def analyze_entities(text: str):
    """تحليل الكيانات في النص"""
    try:
        from app.services.nlp.extractor import entity_extractor
        result = entity_extractor.extract_all(text)
        return result
    except Exception as e:
        logger.error(f"Error in entities endpoint: {e}")
        return {
            "error": str(e),
            "locations": [],
            "organizations": [],
            "military_terms": [],
            "numbers": {"dead": 0, "injured": 0},
            "sentiment": {"score": 0, "positive": 0, "negative": 0, "label": "neutral"},
            "timestamp": "2026-01-01T00:00:00"
        }


@router.get("/sentiment")
async def analyze_sentiment(text: str):
    """تحليل المشاعر في النص"""
    try:
        from app.services.nlp.extractor import entity_extractor
        result = entity_extractor.extract_sentiment(text)
        return result
    except Exception as e:
        logger.error(f"Error in sentiment endpoint: {e}")
        return {"score": 0, "positive": 0, "negative": 0, "label": "neutral", "error": str(e)}


@router.get("/geocode")
async def geocode_location(location: str):
    """تحويل الموقع إلى إحداثيات"""
    try:
        from app.services.nlp.geocoder import geocoder
        import asyncio
        result = await geocoder.geocode(location)
        return result
    except Exception as e:
        logger.error(f"Error in geocode endpoint: {e}")
        # إحداثيات افتراضية لدمشق
        return {"lat": 33.5138, "lng": 36.2765, "country": "SY", "confidence": 0.8, "error": str(e)}


@router.get("/test")
async def test_nlp():
    """نقطة اختبار NLP"""
    try:
        from app.services.nlp.extractor import entity_extractor
        test_text = "غارة جوية على إدلب أسفرت عن 5 قتلى و 10 جرحى"
        result = entity_extractor.extract_all(test_text)
        return {
            "test_text": test_text,
            "result": result
        }
    except Exception as e:
        return {"error": str(e)}
