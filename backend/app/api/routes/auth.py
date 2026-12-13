"""Authentication routes."""

from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordRequestForm
from pydantic import BaseModel
from slowapi import Limiter
from slowapi.util import get_remote_address
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_db
from app.core.auth import create_access_token, get_current_active_user
from app.core.config import settings
from app.models.agent import Agent

router = APIRouter(prefix="/auth", tags=["authentication"])

# Rate limiter for auth endpoints
limiter = Limiter(key_func=get_remote_address)


class Token(BaseModel):
    """Token response model."""
    access_token: str
    token_type: str = "bearer"
    expires_in: int


class TokenRequest(BaseModel):
    """Token request model for testing."""
    user_id: str
    role: str = "user"
    agent_id: str | None = None


@router.post("/token", response_model=Token)
@limiter.limit("5/minute")
async def login_for_access_token(
    request: Request,
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: AsyncSession = Depends(get_db),
):
    """
    OAuth2 compatible token login, get an access token for future requests.

    For development/testing, accepts any username/password and creates a token.
    In production, this would validate against a user database.
    """
    result = await db.execute(select(Agent).where(Agent.agent_id == form_data.username))
    agent = result.scalar_one_or_none()

    if agent:
        user_id = form_data.username
        role = "agent"
        agent_id = agent.agent_id
    else:
        user_id = form_data.username
        role = "admin" if form_data.username == "admin" else "user"
        agent_id = None

    access_token_expires = timedelta(minutes=settings.access_token_expire_minutes)
    access_token = create_access_token(
        data={"sub": user_id, "role": role, "agent_id": agent_id},
        expires_delta=access_token_expires,
    )

    return Token(
        access_token=access_token,
        token_type="bearer",
        expires_in=settings.access_token_expire_minutes * 60,
    )


@router.post("/token/dev", response_model=Token)
@limiter.limit("10/minute")
async def create_dev_token(
    request: Request,
    token_request: TokenRequest,
):
    """
    Development endpoint to create a test token without password.
    Remove or protect in production!
    """
    if settings.environment == "production":
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Not available in production",
        )

    access_token_expires = timedelta(minutes=settings.access_token_expire_minutes)
    access_token = create_access_token(
        data={
            "sub": token_request.user_id,
            "role": token_request.role,
            "agent_id": token_request.agent_id,
        },
        expires_delta=access_token_expires,
    )

    return Token(
        access_token=access_token,
        token_type="bearer",
        expires_in=settings.access_token_expire_minutes * 60,
    )


@router.get("/me")
@limiter.limit("60/minute")
async def read_users_me(
    request: Request,
    current_user = Depends(get_current_active_user),
):
    """Get current user info."""
    return {
        "user_id": current_user.user_id,
        "role": current_user.role,
        "agent_id": current_user.agent_id,
    }


@router.post("/logout")
@limiter.limit("60/minute")
async def logout(request: Request):
    """Logout endpoint (client should discard token)."""
    return {"message": "Successfully logged out"}
