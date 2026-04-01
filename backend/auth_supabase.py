from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
import logging
# FIX: Import the error class directly from the 'gotrue' library.
# 'gotrue' is the underlying authentication library used by supabase-py,
# and this is the most direct way to access the authentication-specific error.
from gotrue.errors import AuthApiError

# Use HTTPBearer for a simpler token-only authentication in Swagger UI
http_bearer_scheme = HTTPBearer(
    description="Enter your Supabase JWT access token. You can get this by logging into the frontend and copying it from the browser's developer console."
)

async def get_current_user_id(credentials: HTTPAuthorizationCredentials = Depends(http_bearer_scheme)) -> str:
    """
    Validates the Supabase JWT token from the Authorization header and returns the user's ID.
    """
    # Import here to prevent a circular dependency with main.py
    from .main import supabase

    token = credentials.credentials
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication token is missing",
        )
    
    try:
        # The supabase-py library validates the token by fetching the user.
        # This is secure as it checks against Supabase's servers.
        if supabase is None:
             # This is a safeguard in case the dependency is called before the lifespan manager has run.
             logging.error("Supabase client not initialized. The server might be starting up.")
             raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Authentication service is not ready.")

        response = await supabase.auth.get_user(token)
        user = response.user
        if not user:
            # This case should ideally not be hit if AuthApiError is caught, but serves as a fallback.
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired token")
        
        return str(user.id)
    # Catch the specific error for invalid/expired tokens from Supabase.
    except AuthApiError as e:
        # The gotrue library has a helpful message in the error object
        logging.warning(f"Supabase token validation failed: {e.message}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        )
    # Catch other exceptions, like network errors when trying to contact Supabase.
    except Exception as e:
        logging.error(f"An unexpected error occurred during token validation: {e}")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Could not contact authentication service",
        )
