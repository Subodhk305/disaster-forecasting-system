from fastapi import APIRouter, Depends, HTTPException, Query
from typing import List, Dict, Any, Optional
import httpx
import json
from datetime import datetime
import logging

from ..auth import get_current_user, require_operator

router = APIRouter()
logger = logging.getLogger(__name__)

# AI Prediction service URL
AI_PREDICTION_URL = "http://ai_prediction:8000"

@router.get("/current")
async def get_current_forecasts(
    lat: Optional[float] = Query(None, ge=-90, le=90),
    lon: Optional[float] = Query(None, ge=-180, le=180),
    radius_km: Optional[float] = Query(100, ge=0, le=1000),
    disaster_type: Optional[str] = None,
    current_user: Dict = Depends(get_current_user)
):
    """
    Get current disaster forecasts
    """
    try:
        async with httpx.AsyncClient() as client:
            params = {}
            if lat and lon:
                params['lat'] = lat
                params['lon'] = lon
                params['radius'] = radius_km
            if disaster_type:
                params['disaster_type'] = disaster_type
            
            response = await client.get(
                f"{AI_PREDICTION_URL}/predict/current",
                params=params,
                timeout=30.0
            )
            
            if response.status_code == 200:
                return response.json()
            else:
                raise HTTPException(
                    status_code=response.status_code,
                    detail="Failed to fetch forecasts"
                )
                
    except httpx.TimeoutException:
        raise HTTPException(status_code=504, detail="Prediction service timeout")
    except httpx.ConnectionError:
        raise HTTPException(status_code=503, detail="Prediction service unavailable")
    except Exception as e:
        logger.error(f"Error fetching forecasts: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/predict")
async def predict_disaster(
    request: Dict[str, Any],
    current_user: Dict = Depends(require_operator)
):
    """
    Make a disaster prediction
    """
    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{AI_PREDICTION_URL}/predict",
                json=request,
                timeout=60.0
            )
            
            if response.status_code == 200:
                return response.json()
            else:
                raise HTTPException(
                    status_code=response.status_code,
                    detail="Prediction failed"
                )
                
    except httpx.TimeoutException:
        raise HTTPException(status_code=504, detail="Prediction service timeout")
    except Exception as e:
        logger.error(f"Error making prediction: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/predict/batch")
async def batch_predict(
    request: Dict[str, Any],
    current_user: Dict = Depends(require_operator)
):
    """
    Make batch disaster predictions
    """
    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{AI_PREDICTION_URL}/predict/batch",
                json=request,
                timeout=300.0
            )
            
            if response.status_code == 200:
                return response.json()
            else:
                raise HTTPException(
                    status_code=response.status_code,
                    detail="Batch prediction failed"
                )
                
    except Exception as e:
        logger.error(f"Error making batch predictions: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/predict/uncertainty")
async def predict_with_uncertainty(
    request: Dict[str, Any],
    current_user: Dict = Depends(require_operator)
):
    """
    Make prediction with uncertainty estimation
    """
    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{AI_PREDICTION_URL}/predict/uncertainty",
                json=request,
                timeout=60.0
            )
            
            if response.status_code == 200:
                return response.json()
            else:
                raise HTTPException(
                    status_code=response.status_code,
                    detail="Uncertainty prediction failed"
                )
                
    except Exception as e:
        logger.error(f"Error making uncertainty prediction: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/history")
async def get_forecast_history(
    days: int = Query(7, ge=1, le=30),
    region: Optional[str] = None,
    current_user: Dict = Depends(get_current_user)
):
    """
    Get historical forecast data
    """
    try:
        async with httpx.AsyncClient() as client:
            params = {
                'days': days,
                'region': region
            }
            
            response = await client.get(
                f"{AI_PREDICTION_URL}/predict/history",
                params=params,
                timeout=30.0
            )
            
            if response.status_code == 200:
                return response.json()
            else:
                raise HTTPException(
                    status_code=response.status_code,
                    detail="Failed to fetch forecast history"
                )
                
    except Exception as e:
        logger.error(f"Error fetching forecast history: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/hotspots")
async def get_disaster_hotspots(
    threshold: float = Query(0.7, ge=0, le=1),
    current_user: Dict = Depends(get_current_user)
):
    """
    Get current disaster hotspots
    """
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{AI_PREDICTION_URL}/predict/hotspots",
                params={'threshold': threshold},
                timeout=30.0
            )
            
            if response.status_code == 200:
                return response.json()
            else:
                raise HTTPException(
                    status_code=response.status_code,
                    detail="Failed to fetch hotspots"
                )
                
    except Exception as e:
        logger.error(f"Error fetching hotspots: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/performance")
async def get_model_performance(
    current_user: Dict = Depends(require_operator)
):
    """
    Get model performance metrics
    """
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{AI_PREDICTION_URL}/model/performance",
                timeout=30.0
            )
            
            if response.status_code == 200:
                return response.json()
            else:
                raise HTTPException(
                    status_code=response.status_code,
                    detail="Failed to fetch performance metrics"
                )
                
    except Exception as e:
        logger.error(f"Error fetching performance metrics: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/explain/{prediction_id}")
async def explain_prediction(
    prediction_id: str,
    current_user: Dict = Depends(require_operator)
):
    """
    Get SHAP explanation for a prediction
    """
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{AI_PREDICTION_URL}/explain/{prediction_id}",
                timeout=30.0
            )
            
            if response.status_code == 200:
                return response.json()
            else:
                raise HTTPException(
                    status_code=response.status_code,
                    detail="Failed to fetch explanation"
                )
                
    except Exception as e:
        logger.error(f"Error fetching explanation: {e}")
        raise HTTPException(status_code=500, detail=str(e))