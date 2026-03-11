from fastapi import Security, HTTPException, status
from fastapi.security import APIKeyHeader
from app.config import settings

api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)


async def verify_api_key(api_key: str = Security(api_key_header)) -> None:
    """
    Optional API key guard. If API_KEY is set in env, all protected routes
    require the matching 'X-API-Key' header. If API_KEY is empty, the guard
    is bypassed (useful during local development).
    """
    if not settings.API_KEY:
        return  # Guard is disabled

    if api_key != settings.API_KEY:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing API key.",
            headers={"WWW-Authenticate": "ApiKey"},
        )
