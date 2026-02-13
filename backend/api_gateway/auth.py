import jwt
from datetime import datetime, timedelta
from typing import Dict, Optional
from fastapi import HTTPException, Security
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
import logging

logger = logging.getLogger(__name__)

# Configuration
SECRET_KEY = "your-secret-key-change-in-production"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60

# Role-based permissions
ROLES = {
    "admin": {
        "permissions": [
            "manage_users",
            "retrain_models",
            "configure_system",
            "view_audit_logs",
            "manage_depots",
            "manage_supplies",
            "configure_thresholds",
            "view_shap_explanations",
            "trigger_alerts",
            "run_optimization",
            "view_dashboard",
            "read_only"
        ],
        "description": "Full system access"
    },
    "operator": {
        "permissions": [
            "view_forecasts",
            "run_optimization",
            "trigger_alerts",
            "view_dashboard",
            "run_simulations",
            "view_allocations",
            "view_shap_explanations"
        ],
        "description": "Emergency response operator"
    },
    "viewer": {
        "permissions": [
            "view_dashboard",
            "read_only",
            "view_forecasts",
            "view_allocations"
        ],
        "description": "Read-only access"
    }
}

security = HTTPBearer()

def create_token(data: Dict, expires_delta: Optional[timedelta] = None) -> str:
    """
    Create JWT token with user data and expiration
    """
    to_encode = data.copy()
    
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    
    to_encode.update({
        "exp": expire,
        "iat": datetime.utcnow(),
        "iss": "disaster-forecasting-system",
        "aud": "disaster-api"
    })
    
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

def decode_token(token: str) -> Dict:
    """
    Decode and validate JWT token
    """
    try:
        payload = jwt.decode(
            token,
            SECRET_KEY,
            algorithms=[ALGORITHM],
            audience="disaster-api",
            issuer="disaster-forecasting-system"
        )
        return payload
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token has expired")
    except jwt.InvalidAudienceError:
        raise HTTPException(status_code=401, detail="Invalid audience")
    except jwt.InvalidIssuerError:
        raise HTTPException(status_code=401, detail="Invalid issuer")
    except jwt.InvalidTokenError as e:
        raise HTTPException(status_code=401, detail=f"Invalid token: {str(e)}")

async def get_current_user(credentials: HTTPAuthorizationCredentials = Security(security)) -> Dict:
    """
    Get current user from JWT token
    """
    token = credentials.credentials
    payload = decode_token(token)
    
    username = payload.get("sub")
    role = payload.get("role")
    permissions = payload.get("permissions", [])
    
    if not username or not role:
        raise HTTPException(status_code=401, detail="Invalid token payload")
    
    return {
        "username": username,
        "role": role,
        "permissions": permissions,
        "exp": payload.get("exp"),
        "iat": payload.get("iat")
    }

async def require_permission(permission: str):
    """
    Decorator to require specific permission
    """
    async def permission_dependency(current_user: Dict = Depends(get_current_user)):
        if permission not in current_user.get("permissions", []):
            raise HTTPException(
                status_code=403,
                detail=f"Permission denied: {permission} required"
            )
        return current_user
    return permission_dependency

def check_role_permissions(role: str, required_permission: str) -> bool:
    """
    Check if role has specific permission
    """
    role_config = ROLES.get(role, {})
    permissions = role_config.get("permissions", [])
    return required_permission in permissions

def get_role_description(role: str) -> str:
    """
    Get description for a role
    """
    return ROLES.get(role, {}).get("description", "Unknown role")

# Dependency for admin only
async def require_admin(current_user: Dict = Depends(get_current_user)):
    if current_user.get("role") != "admin":
        raise HTTPException(
            status_code=403,
            detail="Admin access required"
        )
    return current_user

# Dependency for operator or admin
async def require_operator(current_user: Dict = Depends(get_current_user)):
    if current_user.get("role") not in ["admin", "operator"]:
        raise HTTPException(
            status_code=403,
            detail="Operator or admin access required"
        )
    return current_user

from fastapi import Depends

# Create alias for Depends to avoid circular imports
Depends = Depends