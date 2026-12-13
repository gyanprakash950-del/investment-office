"""Governance Pydantic schemas."""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from app.models.governance import (
    DeliberationStatus,
    DeliberationType,
    PerformanceReviewType,
    VoteStatus,
    VoteType,
)


class VoteBase(BaseModel):
    """Base vote schema."""

    model_config = ConfigDict(from_attributes=True)

    agent_id: int
    signal_id: int | None = None
    deliberation_id: int | None = None
    vote_type: VoteType
    weight: float = Field(default=1.0, ge=0.1, le=3.0)
    is_veto: bool = False
    veto_reason: str | None = None
    reasoning: str | None = None
    confidence: float = Field(default=0.5, ge=0.0, le=1.0)


class VoteCreate(VoteBase):
    """Schema for creating a vote."""
    pass


class VoteResponse(VoteBase):
    """Schema for vote response."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    vote_id: str
    status: VoteStatus
    created_at: datetime
    cast_at: datetime | None
    withdrawn_at: datetime | None
    agent_name: str | None = None
    agent_role: str | None = None


class DeliberationBase(BaseModel):
    """Base deliberation schema."""

    model_config = ConfigDict(from_attributes=True)

    agent_id: int
    signal_id: int | None = None
    order_id: int | None = None
    portfolio_id: int | None = None
    deliberation_type: DeliberationType = DeliberationType.DISCUSSION
    title: str = Field(..., min_length=1, max_length=200)
    description: str | None = None
    context: dict[str, Any] = Field(default_factory=dict)
    priority: int = Field(default=1, ge=1, le=4)
    requires_vote: bool = False
    voting_threshold: float = Field(default=0.5, ge=0.5, le=1.0)
    voting_deadline: datetime | None = None
    participants: list[int] = Field(default_factory=list)


class DeliberationCreate(DeliberationBase):
    """Schema for creating a deliberation."""
    pass


class DeliberationUpdate(BaseModel):
    """Schema for updating a deliberation."""

    model_config = ConfigDict(from_attributes=True)

    title: str | None = Field(None, min_length=1, max_length=200)
    description: str | None = None
    context: dict[str, Any] | None = None
    status: DeliberationStatus | None = None
    priority: int | None = Field(None, ge=1, le=4)
    requires_vote: bool | None = None
    voting_threshold: float | None = Field(None, ge=0.5, le=1.0)
    voting_deadline: datetime | None = None
    votes_for_weight: float | None = Field(None, ge=0.0)
    votes_against_weight: float | None = Field(None, ge=0.0)
    total_voting_weight: float | None = Field(None, ge=0.0)
    veto_cast: bool | None = None
    veto_cast_by: int | None = None
    outcome: str | None = None
    decision: str | None = None
    action_items: list[dict[str, Any]] | None = None
    participants: list[int] | None = None


class DeliberationResponse(DeliberationBase):
    """Schema for deliberation response."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    deliberation_id: str
    status: DeliberationStatus
    votes_for_weight: float
    votes_against_weight: float
    total_voting_weight: float
    veto_cast: bool
    veto_cast_by: int | None
    outcome: str | None
    decision: str | None
    action_items: list[dict[str, Any]]
    created_at: datetime
    updated_at: datetime
    started_at: datetime | None
    concluded_at: datetime | None
    agent_name: str | None = None
    agent_role: str | None = None
    votes: list[VoteResponse] = Field(default_factory=list)


class PerformanceReviewResponse(BaseModel):
    """Schema for performance review response."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    review_id: str
    agent_id: int
    reviewer_id: int | None
    review_type: PerformanceReviewType
    period_start: datetime
    period_end: datetime
    total_decisions: int
    correct_decisions: int
    accuracy_pct: float
    total_pnl_contribution: float
    signals_generated: int
    signals_executed: int
    signals_successful: int
    votes_cast: int
    vetoes_used: int
    vetoes_justified: int
    deliberations_initiated: int
    deliberations_participated: int
    max_drawdown_period: float
    var_breaches: int
    risk_limit_breaches: int
    collaboration_score: float
    initiative_score: float
    compliance_score: float
    learning_score: float
    overall_score: float
    performance_grade: str
    warning_issued: bool
    probation: bool
    demotion_risk: bool
    termination_risk: bool
    bonus_eligible: bool
    strengths: list[str]
    weaknesses: list[str]
    improvement_areas: list[str]
    reviewer_notes: str | None
    agent_response: str | None
    created_at: datetime
    updated_at: datetime
    reviewed_at: datetime | None
    acknowledged_at: datetime | None
    agent_name: str | None = None
    agent_role: str | None = None
    reviewer_name: str | None = None
