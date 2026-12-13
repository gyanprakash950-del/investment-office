"""Governance API routes."""


from fastapi import APIRouter, Depends, HTTPException, Query, Request
from slowapi import Limiter
from slowapi.util import get_remote_address

from app.api.dependencies import (
    get_admin_user,
    get_current_active_user,
    get_governance_service,
    get_pagination,
)
from app.models.governance import DeliberationStatus
from app.schemas.governance import (
    DeliberationCreate,
    DeliberationResponse,
    DeliberationUpdate,
    PerformanceReviewResponse,
    VoteCreate,
    VoteResponse,
)

router = APIRouter(prefix="/governance", tags=["governance"])

# Rate limiter
limiter = Limiter(key_func=get_remote_address)


# Voting
@router.post("/votes", response_model=VoteResponse, status_code=201)
@limiter.limit("20/minute")
async def cast_vote(
    request: Request,
    data: VoteCreate,
    governance_service=Depends(get_governance_service),
    current_user=Depends(get_current_active_user),
):
    """Cast a vote on a signal or deliberation."""
    try:
        return await governance_service.cast_vote(data)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/votes/{vote_id}/withdraw")
@limiter.limit("10/minute")
async def withdraw_vote(
    request: Request,
    vote_id: int,
    governance_service=Depends(get_governance_service),
    current_user=Depends(get_current_active_user),
):
    """Withdraw a vote."""
    vote = await governance_service.withdraw_vote(vote_id)
    if not vote:
        raise HTTPException(status_code=404, detail="Vote not found")
    return vote


@router.get("/signals/{signal_id}/votes", response_model=list[VoteResponse])
@limiter.limit("60/minute")
async def get_votes_for_signal(
    request: Request,
    signal_id: int,
    governance_service=Depends(get_governance_service),
    current_user=Depends(get_current_active_user),
):
    """Get all votes for a signal."""
    return await governance_service.get_votes_for_signal(signal_id)


@router.get("/deliberations/{deliberation_id}/votes", response_model=list[VoteResponse])
@limiter.limit("60/minute")
async def get_votes_for_deliberation(
    request: Request,
    deliberation_id: int,
    governance_service=Depends(get_governance_service),
    current_user=Depends(get_current_active_user),
):
    """Get all votes for a deliberation."""
    return await governance_service.get_votes_for_deliberation(deliberation_id)


# Deliberation
@router.post("/deliberations", response_model=DeliberationResponse, status_code=201)
@limiter.limit("10/minute")
async def create_deliberation(
    request: Request,
    data: DeliberationCreate,
    governance_service=Depends(get_governance_service),
    current_user=Depends(get_current_active_user),
):
    """Create a new deliberation."""
    try:
        return await governance_service.create_deliberation(data)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/deliberations", response_model=list[DeliberationResponse])
@limiter.limit("60/minute")
async def list_deliberations(
    request: Request,
    status: DeliberationStatus | None = Query(None),
    agent_id: int | None = Query(None),
    signal_id: int | None = Query(None),
    pagination: dict = Depends(get_pagination),
    governance_service=Depends(get_governance_service),
    current_user=Depends(get_current_active_user),
):
    """List deliberations with filters."""
    return await governance_service.list_deliberations(
        skip=pagination["skip"],
        limit=pagination["limit"],
        status=status,
        agent_id=agent_id,
        signal_id=signal_id,
    )


@router.get("/deliberations/{deliberation_id}", response_model=DeliberationResponse)
@limiter.limit("60/minute")
async def get_deliberation(
    request: Request,
    deliberation_id: int,
    governance_service=Depends(get_governance_service),
    current_user=Depends(get_current_active_user),
):
    """Get deliberation by ID."""
    deliberation = await governance_service.get_deliberation(deliberation_id)
    if not deliberation:
        raise HTTPException(status_code=404, detail="Deliberation not found")
    return deliberation


@router.patch("/deliberations/{deliberation_id}", response_model=DeliberationResponse)
@limiter.limit("20/minute")
async def update_deliberation(
    request: Request,
    deliberation_id: int,
    data: DeliberationUpdate,
    governance_service=Depends(get_governance_service),
    current_user=Depends(get_current_active_user),
):
    """Update deliberation."""
    deliberation = await governance_service.update_deliberation(deliberation_id, data)
    if not deliberation:
        raise HTTPException(status_code=404, detail="Deliberation not found")
    return deliberation


@router.post("/deliberations/{deliberation_id}/participants/{agent_id}")
@limiter.limit("10/minute")
async def add_participant(
    request: Request,
    deliberation_id: int,
    agent_id: int,
    governance_service=Depends(get_governance_service),
    current_user=Depends(get_admin_user),
):
    """Add participant to deliberation (admin only)."""
    deliberation = await governance_service.add_participant(deliberation_id, agent_id)
    if not deliberation:
        raise HTTPException(status_code=404, detail="Deliberation or agent not found")
    return deliberation


# Signal Approval Workflow
@router.post("/signals/{signal_id}/approve")
@limiter.limit("10/minute")
async def process_signal_approval(
    request: Request,
    signal_id: int,
    governance_service=Depends(get_governance_service),
    current_user=Depends(get_admin_user),
):
    """Process signal approval based on votes (admin only)."""
    return await governance_service.process_signal_approval(signal_id)


# Performance Reviews
@router.post("/reviews", response_model=PerformanceReviewResponse, status_code=201)
@limiter.limit("10/minute")
async def create_performance_review(
    request: Request,
    agent_id: int,
    reviewer_id: int | None = None,
    review_type: str = "monthly",
    governance_service=Depends(get_governance_service),
    current_user=Depends(get_admin_user),
):
    """Create a performance review for an agent (admin only)."""
    return await governance_service.create_performance_review(agent_id, reviewer_id, review_type)


@router.get("/agents/{agent_id}/reviews", response_model=list[PerformanceReviewResponse])
@limiter.limit("60/minute")
async def get_agent_reviews(
    request: Request,
    agent_id: int,
    pagination: dict = Depends(get_pagination),
    governance_service=Depends(get_governance_service),
    current_user=Depends(get_current_active_user),
):
    """Get performance reviews for an agent."""
    # Query database
    return []


# Voting Analytics
@router.get("/analytics/voting-power")
@limiter.limit("30/minute")
async def get_voting_power_distribution(
    request: Request,
    governance_service=Depends(get_governance_service),
    current_user=Depends(get_current_active_user),
):
    """Get voting power distribution across agents."""
    return await governance_service.get_voting_power_distribution()


@router.get("/analytics/decision-quality")
@limiter.limit("30/minute")
async def get_decision_quality(
    request: Request,
    agent_id: int | None = Query(None),
    start_date: str | None = Query(None),
    end_date: str | None = Query(None),
    governance_service=Depends(get_governance_service),
    current_user=Depends(get_current_active_user),
):
    """Get decision quality metrics."""
    return await governance_service.get_decision_quality(agent_id, start_date, end_date)
