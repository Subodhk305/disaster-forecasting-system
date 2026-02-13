from fastapi import APIRouter, Depends, HTTPException, Query
from typing import List, Dict, Any, Optional
import httpx
import json
from datetime import datetime, timedelta
import logging

from ..auth import get_current_user
from ..websocket_manager import websocket_manager

router = APIRouter()
logger = logging.getLogger(__name__)

@router.get("/summary")
async def get_dashboard_summary(
    current_user: Dict = Depends(get_current_user)
):
    """
    Get dashboard summary statistics
    """
    try:
        # In production, this would aggregate from multiple services
        # For now, return sample data matching paper expectations
        
        return {
            "active_alerts": {
                "critical": 3,
                "high": 7,
                "medium": 12,
                "low": 8
            },
            "forecast_summary": {
                "total_predictions": 15420,
                "high_risk_events": 234,
                "average_confidence": 0.87,
                "model_f1_score": 0.873
            },
            "resource_summary": {
                "total_depots": 45,
                "total_supply": 157500,
                "allocated_resources": 123450,
                "unmet_demand": 2340,
                "satisfaction_rate": 0.985
            },
            "optimization_performance": {
                "cost_reduction": "23.4%",
                "time_improvement": "33.5%",
                "average_solve_time": 12.5,
                "total_optimizations": 1250
            },
            "timestamp": datetime.utcnow().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error generating dashboard summary: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/recent-alerts")
async def get_recent_alerts(
    limit: int = Query(20, ge=1, le=100),
    severity: Optional[str] = None,
    current_user: Dict = Depends(get_current_user)
):
    """
    Get recent disaster alerts
    """
    try:
        # In production, fetch from Redis
        # Sample data matching research paper
        alerts = [
            {
                "id": f"alert_{i}",
                "type": "earthquake",
                "severity": severity or "HIGH",
                "probability": 0.89,
                "location": {
                    "lat": 35.6762 + i * 0.1,
                    "lon": 139.6503 + i * 0.1
                },
                "timestamp": (datetime.utcnow() - timedelta(minutes=i*5)).isoformat(),
                "affected_population": 250000,
                "recommended_action": "Evacuate coastal areas"
            }
            for i in range(min(limit, 10))
        ]
        
        return {"alerts": alerts, "total": len(alerts)}
        
    except Exception as e:
        logger.error(f"Error fetching recent alerts: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/resource-allocation")
async def get_resource_allocation(
    optimization_id: Optional[str] = None,
    current_user: Dict = Depends(get_current_user)
):
    """
    Get current resource allocation plan
    """
    try:
        # Sample allocation matching paper results
        return {
            "optimization_id": optimization_id or "opt_20240101_123456",
            "status": "optimal",
            "total_cost": 15750.50,
            "total_response_time": 325.75,
            "demand_satisfaction_rate": 1.0,
            "allocation_plan": [
                {
                    "depot_id": "D001",
                    "location_id": "L001",
                    "allocation": 500,
                    "distance_km": 120.5,
                    "travel_time_min": 156.7
                },
                {
                    "depot_id": "D002",
                    "location_id": "L001",
                    "allocation": 300,
                    "distance_km": 85.3,
                    "travel_time_min": 110.9
                }
            ],
            "depot_utilization": {
                "D001": 0.85,
                "D002": 0.92,
                "D003": 0.78
            },
            "timestamp": datetime.utcnow().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error fetching resource allocation: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/heatmap-data")
async def get_heatmap_data(
    hazard_type: str = Query("all", regex="^(all|earthquake|flood|fire|storm)$"),
    current_user: Dict = Depends(get_current_user)
):
    """
    Get geospatial heatmap data for hazards
    """
    try:
        # Sample heatmap data
        heatmap_points = []
        
        # Generate sample points around major cities
        cities = [
            {"lat": 35.6762, "lon": 139.6503, "intensity": 0.89},  # Tokyo
            {"lat": 34.0522, "lon": -118.2437, "intensity": 0.76},  # LA
            {"lat": 40.7128, "lon": -74.0060, "intensity": 0.45},  # NYC
            {"lat": 51.5074, "lon": -0.1278, "intensity": 0.34},   # London
            {"lat": -33.8688, "lon": 151.2093, "intensity": 0.67}, # Sydney
            {"lat": 19.0760, "lon": 72.8777, "intensity": 0.82},   # Mumbai
            {"lat": 31.2304, "lon": 121.4737, "intensity": 0.71},  # Shanghai
            {"lat": -23.5505, "lon": -46.6333, "intensity": 0.52}, # Sao Paulo
            {"lat": 55.7558, "lon": 37.6173, "intensity": 0.38},   # Moscow
            {"lat": 28.6139, "lon": 77.2090, "intensity": 0.79}    # Delhi
        ]
        
        for city in cities:
            heatmap_points.append({
                "lat": city["lat"],
                "lng": city["lon"],
                "intensity": city["intensity"],
                "radius": city["intensity"] * 15,
                "hazard_type": hazard_type if hazard_type != "all" else "earthquake"
            })
        
        return {
            "type": "FeatureCollection",
            "features": [
                {
                    "type": "Feature",
                    "geometry": {
                        "type": "Point",
                        "coordinates": [point["lng"], point["lat"]]
                    },
                    "properties": {
                        "intensity": point["intensity"],
                        "radius": point["radius"],
                        "hazard_type": point["hazard_type"]
                    }
                }
                for point in heatmap_points
            ],
            "timestamp": datetime.utcnow().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error generating heatmap data: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/performance-charts")
async def get_performance_charts(
    days: int = Query(30, ge=1, le=90),
    current_user: Dict = Depends(get_current_user)
):
    """
    Get performance chart data
    """
    try:
        # Generate sample time series data
        dates = [(datetime.utcnow() - timedelta(days=i)).strftime("%Y-%m-%d") 
                for i in range(days, 0, -1)]
        
        return {
            "model_performance": {
                "dates": dates[-14:],  # Last 14 days
                "f1_score": [0.87, 0.88, 0.87, 0.89, 0.88, 0.87, 0.86, 
                           0.88, 0.89, 0.87, 0.88, 0.89, 0.88, 0.87],
                "precision": [0.89, 0.90, 0.89, 0.91, 0.90, 0.89, 0.88,
                            0.90, 0.91, 0.89, 0.90, 0.91, 0.90, 0.89],
                "recall": [0.86, 0.87, 0.86, 0.88, 0.87, 0.86, 0.85,
                         0.87, 0.88, 0.86, 0.87, 0.88, 0.87, 0.86]
            },
            "optimization_performance": {
                "dates": dates[-14:],
                "cost_reduction": [23.4, 23.5, 23.3, 23.6, 23.4, 23.2, 23.5,
                                  23.7, 23.4, 23.5, 23.6, 23.4, 23.5, 23.6],
                "satisfaction_rate": [100, 100, 100, 100, 99.8, 100, 100,
                                    100, 100, 100, 100, 99.9, 100, 100]
            },
            "alert_distribution": {
                "earthquake": 35,
                "flood": 28,
                "storm": 22,
                "fire": 15
            },
            "resource_allocation": {
                "medical_teams": 450,
                "shelters": 230,
                "food_packs": 12500,
                "water_liters": 50000,
                "blankets": 8000
            }
        }
        
    except Exception as e:
        logger.error(f"Error generating performance charts: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/simulation-presets")
async def get_simulation_presets(
    current_user: Dict = Depends(get_current_user)
):
    """
    Get predefined simulation scenarios
    """
    return {
        "presets": [
            {
                "id": "blocked_roads",
                "name": "Blocked Roads Scenario",
                "description": "Simulate impact of road closures on response time",
                "parameters": {
                    "blocked_roads": 0.3,
                    "capacity_reduction": 0.2,
                    "demand_increase": 0.15
                }
            },
            {
                "id": "reduced_capacity",
                "name": "Reduced Depot Capacity",
                "description": "Simulate supply chain disruptions",
                "parameters": {
                    "blocked_roads": 0.1,
                    "capacity_reduction": 0.4,
                    "demand_increase": 0.1
                }
            },
            {
                "id": "increased_demand",
                "name": "Increased Demand Scenario",
                "description": "Simulate secondary disasters",
                "parameters": {
                    "blocked_roads": 0.2,
                    "capacity_reduction": 0.1,
                    "demand_increase": 0.5
                }
            },
            {
                "id": "cascading_disaster",
                "name": "Cascading Disaster",
                "description": "Simulate earthquake followed by tsunami",
                "parameters": {
                    "blocked_roads": 0.5,
                    "capacity_reduction": 0.3,
                    "demand_increase": 0.8
                }
            }
        ]
    }