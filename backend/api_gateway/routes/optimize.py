from fastapi import APIRouter, Depends, HTTPException, Query, Body
from typing import List, Dict, Any, Optional
import httpx
import json
from datetime import datetime
import logging

from ..auth import get_current_user, require_operator, require_admin

router = APIRouter()
logger = logging.getLogger(__name__)

# Optimization service URL
OPTIMIZATION_URL = "http://optimization:8000"

@router.post("/allocate")
async def optimize_resources(
    request: Dict[str, Any],
    current_user: Dict = Depends(require_operator)
):
    """
    Optimize resource allocation using Linear Programming
    """
    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{OPTIMIZATION_URL}/optimize",
                json=request,
                timeout=120.0
            )
            
            if response.status_code == 200:
                return response.json()
            else:
                raise HTTPException(
                    status_code=response.status_code,
                    detail="Optimization failed"
                )
                
    except httpx.TimeoutException:
        raise HTTPException(status_code=504, detail="Optimization service timeout")
    except httpx.ConnectionError:
        raise HTTPException(status_code=503, detail="Optimization service unavailable")
    except Exception as e:
        logger.error(f"Error in optimization: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/allocate/multi-objective")
async def multi_objective_optimization(
    request: Dict[str, Any],
    current_user: Dict = Depends(require_operator)
):
    """
    Optimize resources with multiple objectives (cost, time, equity)
    """
    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{OPTIMIZATION_URL}/optimize/multi-objective",
                json=request,
                timeout=120.0
            )
            
            if response.status_code == 200:
                return response.json()
            else:
                raise HTTPException(
                    status_code=response.status_code,
                    detail="Multi-objective optimization failed"
                )
                
    except Exception as e:
        logger.error(f"Error in multi-objective optimization: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/simulate")
async def simulate_scenario(
    request: Dict[str, Any],
    current_user: Dict = Depends(require_operator)
):
    """
    Run what-if scenario simulation
    """
    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{OPTIMIZATION_URL}/optimize/simulate",
                json=request,
                timeout=120.0
            )
            
            if response.status_code == 200:
                return response.json()
            else:
                raise HTTPException(
                    status_code=response.status_code,
                    detail="Scenario simulation failed"
                )
                
    except Exception as e:
        logger.error(f"Error in scenario simulation: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/compare")
async def compare_methods(
    request: Dict[str, Any] = Body(...),
    current_user: Dict = Depends(require_operator)
):
    """
    Compare LP optimization with heuristic methods
    """
    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{OPTIMIZATION_URL}/optimize/compare",
                json=request,
                timeout=120.0
            )
            
            if response.status_code == 200:
                return response.json()
            else:
                raise HTTPException(
                    status_code=response.status_code,
                    detail="Comparison failed"
                )
                
    except Exception as e:
        logger.error(f"Error in comparison: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/results/{optimization_id}")
async def get_optimization_results(
    optimization_id: str,
    current_user: Dict = Depends(get_current_user)
):
    """
    Get optimization results by ID
    """
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{OPTIMIZATION_URL}/results/{optimization_id}",
                timeout=30.0
            )
            
            if response.status_code == 200:
                return response.json()
            elif response.status_code == 404:
                raise HTTPException(status_code=404, detail="Optimization not found")
            else:
                raise HTTPException(
                    status_code=response.status_code,
                    detail="Failed to fetch results"
                )
                
    except Exception as e:
        logger.error(f"Error fetching optimization results: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/performance")
async def get_optimization_performance(
    current_user: Dict = Depends(require_operator)
):
    """
    Get optimization performance metrics
    """
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{OPTIMIZATION_URL}/optimize/performance",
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
        logger.error(f"Error fetching optimization performance: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/depots")
async def get_depots(
    region: Optional[str] = None,
    current_user: Dict = Depends(get_current_user)
):
    """
    Get available resource depots
    """
    try:
        async with httpx.AsyncClient() as client:
            params = {}
            if region:
                params['region'] = region
                
            response = await client.get(
                f"{OPTIMIZATION_URL}/depots",
                params=params,
                timeout=30.0
            )
            
            if response.status_code == 200:
                return response.json()
            else:
                raise HTTPException(
                    status_code=response.status_code,
                    detail="Failed to fetch depots"
                )
                
    except Exception as e:
        logger.error(f"Error fetching depots: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/depots")
async def create_depot(
    depot_data: Dict[str, Any],
    current_user: Dict = Depends(require_admin)
):
    """
    Create a new resource depot (admin only)
    """
    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{OPTIMIZATION_URL}/depots",
                json=depot_data,
                timeout=30.0
            )
            
            if response.status_code == 200:
                return response.json()
            else:
                raise HTTPException(
                    status_code=response.status_code,
                    detail="Failed to create depot"
                )
                
    except Exception as e:
        logger.error(f"Error creating depot: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.put("/depots/{depot_id}")
async def update_depot(
    depot_id: str,
    depot_data: Dict[str, Any],
    current_user: Dict = Depends(require_admin)
):
    """
    Update depot information (admin only)
    """
    try:
        async with httpx.AsyncClient() as client:
            response = await client.put(
                f"{OPTIMIZATION_URL}/depots/{depot_id}",
                json=depot_data,
                timeout=30.0
            )
            
            if response.status_code == 200:
                return response.json()
            else:
                raise HTTPException(
                    status_code=response.status_code,
                    detail="Failed to update depot"
                )
                
    except Exception as e:
        logger.error(f"Error updating depot: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.delete("/depots/{depot_id}")
async def delete_depot(
    depot_id: str,
    current_user: Dict = Depends(require_admin)
):
    """
    Delete a resource depot (admin only)
    """
    try:
        async with httpx.AsyncClient() as client:
            response = await client.delete(
                f"{OPTIMIZATION_URL}/depots/{depot_id}",
                timeout=30.0
            )
            
            if response.status_code == 200:
                return {"message": "Depot deleted successfully"}
            else:
                raise HTTPException(
                    status_code=response.status_code,
                    detail="Failed to delete depot"
                )
                
    except Exception as e:
        logger.error(f"Error deleting depot: {e}")
        raise HTTPException(status_code=500, detail=str(e))