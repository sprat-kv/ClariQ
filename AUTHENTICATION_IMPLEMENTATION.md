# G-SIA Authentication Implementation

## Overview

The G-SIA API implements a conditional JWT-based authentication system that can be enabled or disabled based on configuration settings.

## Architecture

### 1. Configuration Management

**File**: `app/core/config.py`

- Uses Pydantic settings for type-safe configuration
- Loads environment variables from `.env` file using `python-dotenv`
- Supports both enabled and disabled authentication modes

**Key Settings**:
```python
FASTAPI_ENABLE_AUTH=false  # Disable authentication for testing
FASTAPI_JWT_SECRET_KEY=your-secret-key
FASTAPI_JWT_ALGORITHM=HS256
FASTAPI_JWT_ACCESS_TOKEN_EXPIRE_MINUTES=30
```

### 2. Authentication Implementation

**File**: `app/core/security.py`

**Core Function**: `get_conditional_current_user(request: Request) -> dict`

```python
async def get_conditional_current_user(request: Request) -> dict:
    """Get current user with conditional authentication based on settings."""
    settings = get_fastapi_settings()
    
    if not settings.enable_auth:
        # Return default user when auth is disabled
        return {"username": "anonymous", "role": "user"}
    
    # When auth is enabled, check for Authorization header
    auth_header = request.headers.get("Authorization")
    if not auth_header:
        raise HTTPException(status_code=401, detail="Not authenticated")
    
    # Validate Bearer token
    if not auth_header.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Invalid authentication scheme")
    
    token = auth_header.replace("Bearer ", "")
    # Verify JWT token and return user info
    return {"username": username, "role": role}
```

### 3. Endpoint Integration

All protected endpoints use the conditional authentication:

```python
from app.core.security import get_conditional_current_user

@router.get("/health")
async def health_check(
    current_user: dict = Depends(get_conditional_current_user)
):
    # Endpoint logic here
    pass
```

## Authentication Modes

### Mode 1: Authentication Disabled (`FASTAPI_ENABLE_AUTH=false`)

**Behavior**:
- No Authorization header required
- Returns default user: `{"username": "anonymous", "role": "user"}`
- All endpoints accessible without authentication
- Perfect for testing and development

**Example Request**:
```bash
curl http://localhost:8000/api/v1/health
# Returns: 200 OK with health data
```

### Mode 2: Authentication Enabled (`FASTAPI_ENABLE_AUTH=true`)

**Behavior**:
- Requires valid Bearer token in Authorization header
- Validates JWT token against configured secret
- Returns authenticated user information
- Returns 401 for missing/invalid tokens

**Example Request**:
```bash
curl -H "Authorization: Bearer <jwt-token>" http://localhost:8000/api/v1/health
# Returns: 200 OK with health data
```

## Protected Endpoints

All `/api/v1/*` endpoints require authentication when enabled:

- `/api/v1/health` - Health check
- `/api/v1/status` - System status
- `/api/v1/query` - Query processing
- `/api/v1/session/*` - Session management

## Unprotected Endpoints

These endpoints are always accessible:

- `/` - Root endpoint
- `/health` - Root health check
- `/api/info` - API information

## Testing

### Test Script

**File**: `scripts/test_api.py`

Comprehensive test suite that validates:
- Authentication behavior in both modes
- Endpoint accessibility
- Error handling
- Rate limiting

### Test Results

**Authentication Disabled**:
- ✅ All endpoints accessible without tokens
- ✅ Default user returned: `anonymous`
- ✅ No 403 authentication errors
- ✅ Proper error handling for invalid requests

**Authentication Enabled**:
- ✅ Proper 401 errors for missing tokens
- ✅ JWT validation working
- ✅ User information returned correctly

## Security Features

1. **JWT Token Validation**: Secure token verification with configurable algorithm
2. **Environment-Based Configuration**: Easy to switch between auth modes
3. **Proper Error Handling**: Clear error messages for authentication failures
4. **Rate Limiting**: Built-in rate limiting for all endpoints
5. **CORS Support**: Configurable CORS settings
6. **Audit Logging**: All requests logged for compliance

## Configuration

### Environment Variables

```bash
# Authentication
FASTAPI_ENABLE_AUTH=false
FASTAPI_JWT_SECRET_KEY=your-super-secret-jwt-key-change-this-in-production
FASTAPI_JWT_ALGORITHM=HS256
FASTAPI_JWT_ACCESS_TOKEN_EXPIRE_MINUTES=30

# API Configuration
FASTAPI_TITLE=G-SIA API
FASTAPI_DESCRIPTION=GovAI Secure Intelligence Assistant API
FASTAPI_VERSION=0.1.0
FASTAPI_DEBUG=true

# CORS
CORS_ORIGINS="*"
CORS_ALLOW_CREDENTIALS=true
CORS_ALLOW_METHODS="*"
CORS_ALLOW_HEADERS="*"

# Rate Limiting
RATE_LIMIT_REQUESTS=100
RATE_LIMIT_WINDOW=60
```

## Implementation Benefits

1. **Flexible**: Easy to enable/disable authentication
2. **Secure**: Proper JWT validation when enabled
3. **Testable**: Can test without authentication complexity
4. **Production Ready**: Full authentication support when needed
5. **Maintainable**: Clean separation of concerns
6. **Compliant**: Proper error handling and logging

## Future Enhancements

1. **Role-Based Access Control**: Different permissions for different user roles
2. **Token Refresh**: Implement refresh token mechanism
3. **Multi-Factor Authentication**: Add MFA support
4. **OAuth Integration**: Support for OAuth providers
5. **Session Management**: Enhanced session tracking and management







