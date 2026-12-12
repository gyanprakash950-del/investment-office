"""Governance API routes."""

from typing import List
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_governance_service, get_pagination
from app.schemas.governance import (
    VoteCreate, VoteResponse,
    DeliberationCreate, DeliberationUpdate, DeliberationResponse,
    PerformanceReviewResponse,
)
from app.models.governance import VoteType, DeliberationType, DeliberationStatus

router = APIRouter(prefix="/governance", tags=["governance"])


# Voting
@router.post("/votes", response_model=VoteResponse, status_code=201)
async def cast_vote(
    data: VoteCreate,
    governance_service=Depends(get_governance_service),
):
    """Cast a vote on a signal or deliberation."""
    try:
        vote = await governance_service.cast_vote(data)
        return vote
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/votes/{vote_id}/withdraw")
async def withdraw_vote(
    vote_id: int,
    governance_service=Depends(get_governance_service),
):
    """Withdraw a vote."""
    vote = await governance_service.withdraw_vote(vote_id)
    if not vote:
        raise HTTPException(status_code=404, detail="Vote not found")
    return vote


@router.get("/signals/{signal_id}/votes", response_model=List[VoteResponse])
async def get_votes_for_signal(
    signal_id: int,
    governance_service=Depends(get_governance_service),
):
    """Get all votes for a signal."""
    return await governance_service.get_votes_for_signal(signal_id)


@router.get("/deliberations/{deliberation_id}/votes", response_model=List[VoteResponse])
async def get_votes_for_deliberation(
    deliberation_id: int,
    governance_service=Depends(get_governance_service),
):
    """Get all votes for a deliberation."""
    return await governance_service.get_votes_for_deliberation(deliberation_id)


# Deliberation
@router.post("/deliberations", response_model=DeliberationResponse, status_code=201)
async def create_deliberation(
    data: DeliberationCreate,
    governance_service=Depends(get_governance_service),
):
    """Create a new deliberation."""
    try:
        deliberation = await governance_service.create_deliberation(data)
        return deliberation
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/deliberations", response_model=List[DeliberationResponse])
async def list_deliberations(
    status: DeliberationStatus | None = Query(None),
    agent_id: int | None = Query(None),
    signal_id: int | None = Query(None),
    pagination: dict = Depends(get_pagination),
    governance_service=Depends(get_governance_service),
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
async def get_deliberation(
    deliberation_id: int,
    governance_service=Depends(get_governance_service),
):
    """Get deliberation by ID."""
    deliberation = await governance_service.get_deliberation(deliberation_id)
    if not deliberation:
        raise HTTPException(status_code=404, detail="Deliberation not found")
    return deliberation


@router.patch("/deliberations/{deliberation_id}", response_model=DeliberationResponse)
async def update_deliberation(
    deliberation_id: int,
    data: DeliberationUpdate,
    governance_service=Depends(get_governance_service),
):
    """Update deliberation."""
    deliberation = await governance_service.update_deliberation(deliberation_id, data)
    if not deliberation:
        raise HTTPException(status_code=404, detail="Deliberation not found")
    return deliberation


@router.post("/deliberations/{deliberation_id}/participants/{agent_id}")
async def add_participant(
    deliberation_id: int,
    agent_id: int,
    governance_service=Depends(get_governance_service),
):
    """Add participant to deliberation."""
    deliberation = await governance_service.add_participant(deliberation_id, agent_id)
    if not deliberation:
        raise HTTPException(status_code=404, detail="Deliberation or agent not found")
    return deliberation


# Signal Approval Workflow
@router.post("/signals/{signal_id}/approve")
async def process_signal_approval(
    signal_id: int,
    governance_service=Depends(get_governance_service),
):
    """Process signal approval based on votes."""
    signal = await governance_service.process_signal_approval(signal_id)
    return signal


# Performance Reviews
@router.post("/reviews", response_model=PerformanceReviewResponse, status_code=201)
async def create_performance_review(
    agent_id: int,
    reviewer_id: int | None = None,
    review_type: str = "monthly",
    governance_service=Depends(get_governance_service),
):
    """Create a performance review for an agent."""
    review = await governance_service.create_performance_review(agent_id, reviewer_id, review_type)
    return review


@router.get("/agents/{agent_id}/reviews", response_model=List[PerformanceReviewResponse])
async def get_agent_reviews(
    agent_id: int,
    pagination: dict = Depends(get_pagination),
    governance_service=Depends(get_governance_service),
):
    """Get performance reviews for an agent."""
    # Query database
    return []


# Voting Analytics
@router.get("/analytics/voting-power")
async def get_voting_power_distribution(
    governance_service=Depends(get_governance_service),
):
    """Get voting power distribution across agents."""
    return await governance_service.get_voting_power_distribution()


@router.get("/analytics/decision-quality")
async def get_decision_quality(
    agent_id: int | None = Query(None),
    start_date: str | None = Query(None),
    end_date: str | None = Query(None),
    governance_service=Depends(get_governance_service),
):
    """Get decision quality metrics."""
    return await governance_service.get_decision_quality(agent_id, start_date, end_date)