"""
JWT authentication and security utilities.
"""

from datetime import datetime, timedelta
from typing import Optional, Union
from jose import JWTError, jwt
from passlib.context import CryptContext
from fastapi import HTTPException, status, Depends, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from app.core.config import get_fastapi_settings

# Password hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# JWT token scheme
security = HTTPBearer()


def get_optional_auth():
    """Get optional authentication dependency based on settings."""
    settings = get_fastapi_settings()
    
    if not settings.enable_auth:
        # Return a function that doesn't require authentication
        async def no_auth():
            return {"username": "anonymous", "role": "user"}
        return no_auth
    else:
        # Return the normal authentication dependency
        return get_current_user


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a password against its hash."""
    return pwd_context.verify(plain_password, hashed_password)


def get_password_hash(password: str) -> str:
    """Hash a password."""
    return pwd_context.hash(password)


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    """Create a JWT access token."""
    settings = get_fastapi_settings()
    
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=settings.jwt_access_token_expire_minutes)
    
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)
    return encoded_jwt


def verify_token(token: str) -> dict:
    """Verify and decode a JWT token."""
    settings = get_fastapi_settings()
    
    try:
        payload = jwt.decode(token, settings.jwt_secret_key, algorithms=[settings.jwt_algorithm])
        return payload
    except JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )


async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)) -> dict:
    """Get the current authenticated user from JWT token."""
    settings = get_fastapi_settings()
    
    if not settings.enable_auth:
        # Return a default user when auth is disabled
        return {"username": "anonymous", "role": "user"}
    
    try:
        token = credentials.credentials
        payload = verify_token(token)
        username: str = payload.get("sub")
        
        if username is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Could not validate credentials",
                headers={"WWW-Authenticate": "Bearer"},
            )
        
        return {"username": username, "role": payload.get("role", "user")}
    except Exception as e:
        # If auth is disabled, return default user even if token is invalid
        if not settings.enable_auth:
            return {"username": "anonymous", "role": "user"}
        raise


async def get_conditional_current_user(request: Request) -> dict:
    """Get current user with conditional authentication based on settings."""
    settings = get_fastapi_settings()
    
    if not settings.enable_auth:
        # Return default user when auth is disabled
        return {"username": "anonymous", "role": "user"}
    
    # When auth is enabled, check for Authorization header
    auth_header = request.headers.get("Authorization")
    if not auth_header:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # Validate the Bearer token
    if not auth_header.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication scheme",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    token = auth_header.replace("Bearer ", "")
    try:
        payload = verify_token(token)
        username: str = payload.get("sub")
        
        if username is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Could not validate credentials",
                headers={"WWW-Authenticate": "Bearer"},
            )
        
        return {"username": username, "role": payload.get("role", "user")}
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )


# For development/testing - create a test user
def create_test_user() -> dict:
    """Create a test user for development."""
    return {
        "username": "testuser",
        "email": "test@example.com",
        "hashed_password": get_password_hash("testpassword123"),
        "role": "user"
    }


def authenticate_user(username: str, password: str, stored_user: dict) -> bool:
    """Authenticate a user with username and password."""
    if username != stored_user["username"]:
        return False
    if not verify_password(password, stored_user["hashed_password"]):
        return False
    return True
