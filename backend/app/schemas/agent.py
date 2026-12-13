"""Agent Pydantic schemas."""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from app.models.agent import AgentRole, AgentStatus


class AgentBase(BaseModel):
    """Base agent schema."""

    model_config = ConfigDict(from_attributes=True)

    agent_id: str = Field(..., min_length=1, max_length=50)
    name: str = Field(..., min_length=1, max_length=100)
    role: AgentRole
    office_id: int | None = None
    desk_id: int | None = None
    reports_to_id: int | None = None
    level: int = Field(default=0, ge=0)
    voting_weight: float = Field(default=1.0, ge=0.1, le=3.0)
    veto_power: bool = False
    can_initiate_vote: bool = True
    personality_traits: list[str] = Field(default_factory=list)
    risk_tolerance: float = Field(default=0.5, ge=0.0, le=1.0)
    investment_horizon_days: int = Field(default=365, ge=1)
    preferred_sectors: list[str] = Field(default_factory=list)
    config: dict[str, Any] = Field(default_factory=dict)


class AgentCreate(AgentBase):
    """Schema for creating an agent."""
    pass


class AgentUpdate(BaseModel):
    """Schema for updating an agent."""

    model_config = ConfigDict(from_attributes=True)

    name: str | None = Field(None, min_length=1, max_length=100)
    role: AgentRole | None = None
    office_id: int | None = None
    desk_id: int | None = None
    reports_to_id: int | None = None
    level: int | None = Field(None, ge=0)
    voting_weight: float | None = Field(None, ge=0.1, le=3.0)
    veto_power: bool | None = None
    can_initiate_vote: bool | None = None
    personality_traits: list[str] | None = None
    risk_tolerance: float | None = Field(None, ge=0.0, le=1.0)
    investment_horizon_days: int | None = Field(None, ge=1)
    preferred_sectors: list[str] | None = None
    config: dict[str, Any] | None = None
    status: AgentStatus | None = None
    current_task: str | None = None
    is_active: bool | None = None


class AgentResponse(AgentBase):
    """Schema for agent response."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    status: AgentStatus
    current_task: str | None
    last_activity: datetime
    performance_score: float
    total_decisions: int
    correct_decisions: int
    consecutive_losses: int
    is_active: bool
    created_at: datetime
    updated_at: datetime
    hired_at: datetime
    last_performance_review: datetime | None

    # Computed fields
    accuracy_pct: float | None = None
    subordinates_count: int = 0
    office_name: str | None = None
    desk_number: str | None = None


class AgentOfficeBase(BaseModel):
    """Base office schema."""

    model_config = ConfigDict(from_attributes=True)

    name: str = Field(..., min_length=1, max_length=100)
    description: str | None = None
    floor: int = Field(default=1, ge=1)
    capacity: int = Field(default=10, ge=1)


class AgentOfficeCreate(AgentOfficeBase):
    """Schema for creating an office."""
    pass


class AgentOfficeResponse(AgentOfficeBase):
    """Schema for office response."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime
    updated_at: datetime
    desks_count: int = 0
    agents_count: int = 0


class AgentDeskBase(BaseModel):
    """Base desk schema."""

    model_config = ConfigDict(from_attributes=True)

    office_id: int
    desk_number: str = Field(..., min_length=1, max_length=20)
    position: str | None = Field(None, max_length=50)
    equipment: dict[str, Any] | None = None


class AgentDeskCreate(AgentDeskBase):
    """Schema for creating a desk."""
    pass


class AgentDeskResponse(AgentDeskBase):
    """Schema for desk response."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    is_occupied: bool
    created_at: datetime
    updated_at: datetime
    office_name: str | None = None
    agent_name: str | None = None
    agent_role: AgentRole | None = None


class AgentPerformanceReview(BaseModel):
    """Agent performance review summary."""

    model_config = ConfigDict(from_attributes=True)

    agent_id: int
    agent_name: str
    agent_role: AgentRole
    period_start: datetime
    period_end: datetime
    overall_score: float
    performance_grade: str
    total_decisions: int
    accuracy_pct: float
    total_pnl_contribution: float
    warning_issued: bool
    probation: bool
    demotion_risk: bool
    termination_risk: bool
    bonus_eligible: bool


class AgentHierarchyNode(BaseModel):
    """Agent hierarchy tree node."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    agent_id: str
    name: str
    role: str
    office: str | None
    desk: str | None
    status: str
    voting_weight: float
    veto_power: bool
    performance_score: float
    subordinates: list["AgentHierarchyNode"] = []


class AgentHierarchyResponse(BaseModel):
    """Agent hierarchy response."""

    hierarchy: list[AgentHierarchyNode]
    total_agents: int
    active_agents: int


class AgentOfficeLayoutDesk(BaseModel):
    """Desk in office layout."""

    model_config = ConfigDict(from_attributes=True)

    desk_number: str
    position: str | None
    is_occupied: bool
    agent: dict | None = None


class AgentOfficeLayoutOffice(BaseModel):
    """Office in layout."""

    model_config = ConfigDict(from_attributes=True)

    floor: int
    capacity: int
    desks: list[AgentOfficeLayoutDesk]


class AgentOfficeLayoutResponse(BaseModel):
    """Office layout response."""

    model_config = ConfigDict(from_attributes=True)

    layout: dict[str, AgentOfficeLayoutOffice]
