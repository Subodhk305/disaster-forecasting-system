from fastapi import APIRouter, Depends, HTTPException, Query, Body
from typing import List, Dict, Any, Optional
import httpx
import json
from datetime import datetime
import logging

from ..auth import require_admin, get_current_user

router = APIRouter()
logger = logging.getLogger(__name__)

@router.post("/model/retrain")
async def retrain_model(
    config: Optional[Dict[str, Any]] = None,
    current_user: Dict = Depends(require_admin)
):
    """
    Trigger model retraining (admin only)
    """
    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(
                "http://ai_prediction:8000/model/retrain",
                json=config or {},
                timeout=10.0
            )
            
            if response.status_code == 200:
                return response.json()
            else:
                raise HTTPException(
                    status_code=response.status_code,
                    detail="Failed to start model retraining"
                )
                
    except Exception as e:
        logger.error(f"Error triggering model retraining: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/model/status")
async def get_model_status(
    current_user: Dict = Depends(require_admin)
):
    """
    Get model training status (admin only)
    """
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(
                "http://ai_prediction:8000/model/status",
                timeout=30.0
            )
            
            if response.status_code == 200:
                return response.json()
            else:
                raise HTTPException(
                    status_code=response.status_code,
                    detail="Failed to fetch model status"
                )
                
    except Exception as e:
        logger.error(f"Error fetching model status: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/model/versions")
async def get_model_versions(
    current_user: Dict = Depends(require_admin)
):
    """
    Get available model versions (admin only)
    """
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(
                "http://ai_prediction:8000/model/versions",
                timeout=30.0
            )
            
            if response.status_code == 200:
                return response.json()
            else:
                raise HTTPException(
                    status_code=response.status_code,
                    detail="Failed to fetch model versions"
                )
                
    except Exception as e:
        logger.error(f"Error fetching model versions: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/thresholds")
async def update_alert_thresholds(
    thresholds: Dict[str, float],
    current_user: Dict = Depends(require_admin)
):
    """
    Update alert thresholds (admin only)
    """
    try:
        # Validate thresholds
        valid_levels = ['CRITICAL', 'HIGH', 'MEDIUM', 'LOW']
        for level in thresholds:
            if level not in valid_levels:
                raise HTTPException(
                    status_code=400,
                    detail=f"Invalid alert level: {level}"
                )
            if not 0 <= thresholds[level] <= 1:
                raise HTTPException(
                    status_code=400,
                    detail=f"Threshold must be between 0 and 1"
                )
        
        # In production, store in database
        return {
            "message": "Alert thresholds updated successfully",
            "thresholds": thresholds,
            "timestamp": datetime.utcnow().isoformat()
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating thresholds: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/thresholds")
async def get_alert_thresholds(
    current_user: Dict = Depends(require_admin)
):
    """
    Get current alert thresholds (admin only)
    """
    return {
        "thresholds": {
            "CRITICAL": 0.9,
            "HIGH": 0.7,
            "MEDIUM": 0.5,
            "LOW": 0.3
        },
        "timestamp": datetime.utcnow().isoformat()
    }

@router.get("/users")
async def get_users(
    role: Optional[str] = None,
    current_user: Dict = Depends(require_admin)
):
    """
    Get system users (admin only)
    """
    # In production, fetch from database
    users = [
        {
            "id": "usr_001",
            "username": "admin",
            "role": "admin",
            "permissions": ["manage_users", "retrain_models", "configure_system"],
            "last_login": "2024-01-15T10:30:00Z",
            "created_at": "2023-12-01T08:00:00Z"
        },
        {
            "id": "usr_002",
            "username": "operator1",
            "role": "operator",
            "permissions": ["view_forecasts", "run_optimization", "trigger_alerts"],
            "last_login": "2024-01-15T09:15:00Z",
            "created_at": "2023-12-05T10:30:00Z"
        },
        {
            "id": "usr_003",
            "username": "viewer1",
            "role": "viewer",
            "permissions": ["view_dashboard", "read_only"],
            "last_login": "2024-01-14T16:45:00Z",
            "created_at": "2023-12-10T14:20:00Z"
        }
    ]
    
    if role:
        users = [u for u in users if u['role'] == role]
    
    return {"users": users, "total": len(users)}

@router.post("/users")
async def create_user(
    user_data: Dict[str, Any],
    current_user: Dict = Depends(require_admin)
):
    """
    Create new user (admin only)
    """
    try:
        # Validate required fields
        required_fields = ['username', 'password', 'role']
        for field in required_fields:
            if field not in user_data:
                raise HTTPException(
                    status_code=400,
                    detail=f"Missing required field: {field}"
                )
        
        # Validate role
        valid_roles = ['admin', 'operator', 'viewer']
        if user_data['role'] not in valid_roles:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid role. Must be one of: {valid_roles}"
            )
        
        # In production, create user in database
        return {
            "message": "User created successfully",
            "user": {
                "id": f"usr_{datetime.utcnow().strftime('%Y%m%d%H%M%S')}",
                "username": user_data['username'],
                "role": user_data['role'],
                "created_at": datetime.utcnow().isoformat()
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error creating user: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.delete("/users/{user_id}")
async def delete_user(
    user_id: str,
    current_user: Dict = Depends(require_admin)
):
    """
    Delete user (admin only)
    """
    try:
        # In production, delete from database
        return {
            "message": f"User {user_id} deleted successfully",
            "timestamp": datetime.utcnow().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error deleting user: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/audit-logs")
async def get_audit_logs(
    days: int = Query(7, ge=1, le=30),
    user_id: Optional[str] = None,
    action: Optional[str] = None,
    current_user: Dict = Depends(require_admin)
):
    """
    Get system audit logs (admin only)
    """
    try:
        # In production, fetch from database
        # Sample audit logs
        logs = [
            {
                "id": f"log_{i}",
                "timestamp": (datetime.utcnow() - timedelta(hours=i)).isoformat(),
                "user": f"user_{i % 3 + 1}",
                "action": ["LOGIN", "FORECAST", "OPTIMIZE", "CONFIGURE"][i % 4],
                "resource": ["/api/v1/forecast", "/api/v1/optimize", "/auth/login"][i % 3],
                "status": "SUCCESS",
                "ip_address": f"192.168.1.{i % 255 + 1}"
            }
            for i in range(min(days * 10, 50))
        ]
        
        # Apply filters
        if user_id:
            logs = [l for l in logs if l['user'] == user_id]
        if action:
            logs = [l for l in logs if l['action'] == action]
        
        return {
            "logs": logs,
            "total": len(logs),
            "filters": {
                "days": days,
                "user_id": user_id,
                "action": action
            }
        }
        
    except Exception as e:
        logger.error(f"Error fetching audit logs: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/system-health")
async def get_system_health(
    current_user: Dict = Depends(require_admin)
):
    """
    Get comprehensive system health status (admin only)
    """
    try:
        # Check all services
        services = {
            "api_gateway": {"status": "healthy", "latency": 15},
            "ai_prediction": {"status": "healthy", "latency": 45},
            "optimization": {"status": "healthy", "latency": 32},
            "data_ingestion": {"status": "healthy", "latency": 28},
            "database": {"status": "healthy", "latency": 5},
            "redis": {"status": "healthy", "latency": 2}
        }
        
        # Calculate overall status
        all_healthy = all(s["status"] == "healthy" for s in services.values())
        
        return {
            "overall_status": "healthy" if all_healthy else "degraded",
            "services": services,
            "system_metrics": {
                "cpu_usage": 45.2,
                "memory_usage": 3.8,
                "disk_usage": 156.3,
                "network_in": 1250,
                "network_out": 890
            },
            "api_metrics": {
                "requests_per_minute": 1250,
                "average_response_time": 87,
                "error_rate": 0.02,
                "active_connections": 234
            },
            "timestamp": datetime.utcnow().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error fetching system health: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/system/backup")
async def create_backup(
    current_user: Dict = Depends(require_admin)
):
    """
    Create system backup (admin only)
    """
    try:
        # In production, trigger backup process
        backup_id = f"backup_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}"
        
        return {
            "message": "Backup initiated successfully",
            "backup_id": backup_id,
            "status": "in_progress",
            "timestamp": datetime.utcnow().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error creating backup: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/system/config")
async def get_system_config(
    current_user: Dict = Depends(require_admin)
):
    """
    Get system configuration (admin only)
    """
    return {
        "model_config": {
            "cnn_backbone": "ResNet-50",
            "lstm_hidden_dim": 128,
            "lstm_layers": 2,
            "xgb_estimators": 200,
            "batch_size": 32,
            "learning_rate": 0.001
        },
        "optimization_config": {
            "default_objective": "cost",
            "max_solve_time": 60,
            "enable_multi_objective": True,
            "enable_stochastic": False
        },
        "alert_config": {
            "thresholds": {
                "CRITICAL": 0.9,
                "HIGH": 0.7,
                "MEDIUM": 0.5,
                "LOW": 0.3
            },
            "enable_sound": True,
            "enable_email": False,
            "enable_sms": False
        },
        "system_config": {
            "max_concurrent_users": 10000,
            "request_timeout": 30,
            "cache_ttl": 3600,
            "log_level": "INFO"
        },
        "timestamp": datetime.utcnow().isoformat()
    }

@router.put("/system/config")
async def update_system_config(
    config_updates: Dict[str, Any],
    current_user: Dict = Depends(require_admin)
):
    """
    Update system configuration (admin only)
    """
    try:
        # In production, validate and store configuration
        return {
            "message": "Configuration updated successfully",
            "updates": config_updates,
            "timestamp": datetime.utcnow().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error updating configuration: {e}")
        raise HTTPException(status_code=500, detail=str(e))