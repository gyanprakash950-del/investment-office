"""Agent API routes."""


from fastapi import APIRouter, Depends, HTTPException, Query, Request
from slowapi import Limiter
from slowapi.util import get_remote_address

from app.api.dependencies import (
    get_admin_user,
    get_agent_manager,
    get_current_active_user,
    get_pagination,
)
from app.models.agent import AgentRole, AgentStatus
from app.schemas.agent import (
    AgentCreate,
    AgentDeskCreate,
    AgentDeskResponse,
    AgentHierarchyResponse,
    AgentOfficeCreate,
    AgentOfficeLayoutResponse,
    AgentOfficeResponse,
    AgentResponse,
    AgentUpdate,
)

router = APIRouter(prefix="/agents", tags=["agents"])

# Rate limiter
limiter = Limiter(key_func=get_remote_address)


# Agent CRUD
@router.post("/", response_model=AgentResponse, status_code=201)
@limiter.limit("10/minute")
async def create_agent(
    request: Request,
    data: AgentCreate,
    agent_manager=Depends(get_agent_manager),
    current_user=Depends(get_admin_user),
) -> AgentResponse:
    """Create a new agent (admin only)."""
    try:
        return await agent_manager.create_agent(data)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e


@router.get("/", response_model=list[AgentResponse])
@limiter.limit("60/minute")
async def list_agents(
    request: Request,
    role: AgentRole | None = Query(None),
    status: AgentStatus | None = Query(None),
    office_id: int | None = Query(None),
    is_active: bool | None = Query(None),
    pagination: dict = Depends(get_pagination),
    agent_manager=Depends(get_agent_manager),
    current_user=Depends(get_current_active_user),
) -> list[AgentResponse]:
    """List agents with filters."""
    return await agent_manager.list_agents(
        skip=pagination["skip"],
        limit=pagination["limit"],
        role=role,
        status=status,
        office_id=office_id,
        is_active=is_active,
    )


@router.get("/hierarchy", response_model=AgentHierarchyResponse)
@limiter.limit("30/minute")
async def get_hierarchy(
    request: Request,
    agent_manager=Depends(get_agent_manager),
    current_user=Depends(get_current_active_user),
):
    """Get full agent hierarchy tree."""
    return await agent_manager.get_agent_hierarchy()


@router.get("/layout", response_model=AgentOfficeLayoutResponse)
@limiter.limit("30/minute")
async def get_office_layout(
    request: Request,
    agent_manager=Depends(get_agent_manager),
    current_user=Depends(get_current_active_user),
):
    """Get visual office layout with desks and agents."""
    return await agent_manager.get_office_layout()


@router.get("/initialize", response_model=list[AgentResponse])
@limiter.limit("5/minute")
async def initialize_default_agents(
    request: Request,
    agent_manager=Depends(get_agent_manager),
    current_user=Depends(get_admin_user),
):
    """Initialize the default 13 agents (admin only)."""
    return await agent_manager.initialize_default_agents()


@router.get("/{agent_id}", response_model=AgentResponse)
@limiter.limit("60/minute")
async def get_agent(
    request: Request,
    agent_id: int,
    agent_manager=Depends(get_agent_manager),
    current_user=Depends(get_current_active_user),
):
    """Get agent by ID."""
    agent = await agent_manager.get_agent(agent_id)
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")
    return agent


@router.get("/code/{agent_code}", response_model=AgentResponse)
@limiter.limit("60/minute")
async def get_agent_by_code(
    request: Request,
    agent_code: str,
    agent_manager=Depends(get_agent_manager),
    current_user=Depends(get_current_active_user),
):
    """Get agent by agent_id code."""
    agent = await agent_manager.get_agent_by_code(agent_code)
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")
    return agent


@router.patch("/{agent_id}", response_model=AgentResponse)
@limiter.limit("20/minute")
async def update_agent(
    request: Request,
    agent_id: int,
    data: AgentUpdate,
    agent_manager=Depends(get_agent_manager),
    current_user=Depends(get_admin_user),
):
    """Update agent (admin only)."""
    agent = await agent_manager.update_agent(agent_id, data)
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")
    return agent


@router.delete("/{agent_id}", status_code=204)
@limiter.limit("5/minute")
async def delete_agent(
    request: Request,
    agent_id: int,
    agent_manager=Depends(get_agent_manager),
    current_user=Depends(get_admin_user),
):
    """Delete agent (deactivate) - admin only."""
    success = await agent_manager.delete_agent(agent_id)
    if not success:
        raise HTTPException(status_code=404, detail="Agent not found")


# Agent Operations
@router.post("/{agent_id}/status")
@limiter.limit("20/minute")
async def set_agent_status(
    request: Request,
    agent_id: int,
    status: AgentStatus,
    task: str | None = None,
    agent_manager=Depends(get_agent_manager),
    current_user=Depends(get_admin_user),
):
    """Update agent status (admin only)."""
    agent = await agent_manager.set_agent_status(agent_id, status, task)
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")
    return {"status": "updated", "agent": agent}


@router.post("/{agent_id}/decision")
@limiter.limit("20/minute")
async def record_decision(
    request: Request,
    agent_id: int,
    correct: bool,
    agent_manager=Depends(get_agent_manager),
    current_user=Depends(get_admin_user),
):
    """Record a decision outcome for performance tracking (admin only)."""
    agent = await agent_manager.record_decision(agent_id, correct)
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")
    return {"status": "recorded", "performance_score": agent.performance_score}


@router.post("/{agent_id}/performance-review")
@limiter.limit("10/minute")
async def trigger_performance_review(
    request: Request,
    agent_id: int,
    agent_manager=Depends(get_agent_manager),
    current_user=Depends(get_admin_user),
):
    """Trigger a performance review for an agent (admin only)."""
    review = await agent_manager.trigger_performance_review(agent_id)
    if not review:
        raise HTTPException(status_code=404, detail="Agent not found")
    return review


@router.post("/performance-pressure")
@limiter.limit("5/minute")
async def apply_performance_pressure(
    request: Request,
    agent_manager=Depends(get_agent_manager),
    current_user=Depends(get_admin_user),
):
    """Apply performance pressure to all agents (admin only)."""
    return await agent_manager.apply_performance_pressure()


# Office Management
@router.post("/offices", response_model=AgentOfficeResponse, status_code=201)
@limiter.limit("10/minute")
async def create_office(
    request: Request,
    data: AgentOfficeCreate,
    agent_manager=Depends(get_agent_manager),
    current_user=Depends(get_admin_user),
) -> AgentOfficeResponse:
    """Create a new office (admin only)."""
    return await agent_manager.create_office(data)


@router.get("/offices", response_model=list[AgentOfficeResponse])
@limiter.limit("30/minute")
async def list_offices(
    request: Request,
    agent_manager=Depends(get_agent_manager),
    current_user=Depends(get_current_active_user),
):
    """List all offices."""
    return await agent_manager.list_offices()


@router.get("/offices/{office_id}", response_model=AgentOfficeResponse)
@limiter.limit("30/minute")
async def get_office(
    request: Request,
    office_id: int,
    agent_manager=Depends(get_agent_manager),
    current_user=Depends(get_current_active_user),
):
    """Get office by ID."""
    office = await agent_manager.get_office(office_id)
    if not office:
        raise HTTPException(status_code=404, detail="Office not found")
    return office


# Desk Management
@router.post("/desks", response_model=AgentDeskResponse, status_code=201)
@limiter.limit("10/minute")
async def create_desk(
    request: Request,
    data: AgentDeskCreate,
    agent_manager=Depends(get_agent_manager),
    current_user=Depends(get_admin_user),
) -> AgentDeskResponse:
    """Create a new desk (admin only)."""
    try:
        return await agent_manager.create_desk(data)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e


@router.get("/desks", response_model=list[AgentDeskResponse])
@limiter.limit("30/minute")
async def list_desks(
    request: Request,
    office_id: int | None = Query(None),
    agent_manager=Depends(get_agent_manager),
    current_user=Depends(get_current_active_user),
):
    """List desks."""
    return await agent_manager.list_desks(office_id)


@router.get("/desks/{desk_id}", response_model=AgentDeskResponse)
@limiter.limit("30/minute")
async def get_desk(
    request: Request,
    desk_id: int,
    agent_manager=Depends(get_agent_manager),
    current_user=Depends(get_current_active_user),
):
    """Get desk by ID."""
    desk = await agent_manager.get_desk(desk_id)
    if not desk:
        raise HTTPException(status_code=404, detail="Desk not found")
    return desk


@router.post("/desks/{desk_id}/assign/{agent_id}", response_model=AgentDeskResponse)
@limiter.limit("10/minute")
async def assign_agent_to_desk(
    request: Request,
    desk_id: int,
    agent_id: int,
    agent_manager=Depends(get_agent_manager),
    current_user=Depends(get_admin_user),
) -> AgentDeskResponse:
    """Assign agent to desk (admin only)."""
    try:
        desk = await agent_manager.assign_agent_to_desk(agent_id, desk_id)
        if not desk:
            raise HTTPException(status_code=404, detail="Desk or agent not found")
        return desk
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e


@router.post("/agents/{agent_id}/unassign-desk")
@limiter.limit("10/minute")
async def unassign_agent_from_desk(
    request: Request,
    agent_id: int,
    agent_manager=Depends(get_agent_manager),
    current_user=Depends(get_admin_user),
):
    """Unassign agent from desk (admin only)."""
    success = await agent_manager.unassign_agent_from_desk(agent_id)
    if not success:
        raise HTTPException(status_code=404, detail="Agent not found or not assigned to desk")
    return {"status": "unassigned"}
