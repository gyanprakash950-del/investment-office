"""Agent API routes."""

from typing import List
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_agent_manager, get_pagination
from app.schemas.agent import (
    AgentCreate, AgentUpdate, AgentResponse,
    AgentOfficeCreate, AgentOfficeResponse,
    AgentDeskCreate, AgentDeskResponse,
    AgentHierarchyResponse, AgentOfficeLayoutResponse,
)
from app.models.agent import AgentRole, AgentStatus

router = APIRouter(prefix="/agents", tags=["agents"])


# Agent CRUD
@router.post("/", response_model=AgentResponse, status_code=201)
async def create_agent(
    data: AgentCreate,
    agent_manager=Depends(get_agent_manager),
):
    """Create a new agent."""
    try:
        agent = await agent_manager.create_agent(data)
        return agent
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/", response_model=List[AgentResponse])
async def list_agents(
    role: AgentRole | None = Query(None),
    status: AgentStatus | None = Query(None),
    office_id: int | None = Query(None),
    is_active: bool | None = Query(None),
    pagination: dict = Depends(get_pagination),
    agent_manager=Depends(get_agent_manager),
):
    """List agents with filters."""
    agents = await agent_manager.list_agents(
        skip=pagination["skip"],
        limit=pagination["limit"],
        role=role,
        status=status,
        office_id=office_id,
        is_active=is_active,
    )
    return agents


@router.get("/hierarchy", response_model=AgentHierarchyResponse)
async def get_hierarchy(
    agent_manager=Depends(get_agent_manager),
):
    """Get full agent hierarchy tree."""
    return await agent_manager.get_agent_hierarchy()


@router.get("/layout", response_model=AgentOfficeLayoutResponse)
async def get_office_layout(
    agent_manager=Depends(get_agent_manager),
):
    """Get visual office layout with desks and agents."""
    return await agent_manager.get_office_layout()


@router.get("/initialize", response_model=List[AgentResponse])
async def initialize_default_agents(
    agent_manager=Depends(get_agent_manager),
):
    """Initialize the default 13 agents."""
    return await agent_manager.initialize_default_agents()


@router.get("/{agent_id}", response_model=AgentResponse)
async def get_agent(
    agent_id: int,
    agent_manager=Depends(get_agent_manager),
):
    """Get agent by ID."""
    agent = await agent_manager.get_agent(agent_id)
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")
    return agent


@router.get("/code/{agent_code}", response_model=AgentResponse)
async def get_agent_by_code(
    agent_code: str,
    agent_manager=Depends(get_agent_manager),
):
    """Get agent by agent_id code."""
    agent = await agent_manager.get_agent_by_code(agent_code)
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")
    return agent


@router.patch("/{agent_id}", response_model=AgentResponse)
async def update_agent(
    agent_id: int,
    data: AgentUpdate,
    agent_manager=Depends(get_agent_manager),
):
    """Update agent."""
    agent = await agent_manager.update_agent(agent_id, data)
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")
    return agent


@router.delete("/{agent_id}", status_code=204)
async def delete_agent(
    agent_id: int,
    agent_manager=Depends(get_agent_manager),
):
    """Delete agent (deactivate)."""
    success = await agent_manager.delete_agent(agent_id)
    if not success:
        raise HTTPException(status_code=404, detail="Agent not found")


# Agent Operations
@router.post("/{agent_id}/status")
async def set_agent_status(
    agent_id: int,
    status: AgentStatus,
    task: str | None = None,
    agent_manager=Depends(get_agent_manager),
):
    """Update agent status."""
    agent = await agent_manager.set_agent_status(agent_id, status, task)
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")
    return {"status": "updated", "agent": agent}


@router.post("/{agent_id}/decision")
async def record_decision(
    agent_id: int,
    correct: bool,
    agent_manager=Depends(get_agent_manager),
):
    """Record a decision outcome for performance tracking."""
    agent = await agent_manager.record_decision(agent_id, correct)
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")
    return {"status": "recorded", "performance_score": agent.performance_score}


@router.post("/{agent_id}/performance-review")
async def trigger_performance_review(
    agent_id: int,
    agent_manager=Depends(get_agent_manager),
):
    """Trigger a performance review for an agent."""
    review = await agent_manager.trigger_performance_review(agent_id)
    if not review:
        raise HTTPException(status_code=404, detail="Agent not found")
    return review


@router.post("/performance-pressure")
async def apply_performance_pressure(
    agent_manager=Depends(get_agent_manager),
):
    """Apply performance pressure to all agents."""
    return await agent_manager.apply_performance_pressure()


# Office Management
@router.post("/offices", response_model=AgentOfficeResponse, status_code=201)
async def create_office(
    data: AgentOfficeCreate,
    agent_manager=Depends(get_agent_manager),
):
    """Create a new office."""
    office = await agent_manager.create_office(data)
    return office


@router.get("/offices", response_model=List[AgentOfficeResponse])
async def list_offices(
    agent_manager=Depends(get_agent_manager),
):
    """List all offices."""
    return await agent_manager.list_offices()


@router.get("/offices/{office_id}", response_model=AgentOfficeResponse)
async def get_office(
    office_id: int,
    agent_manager=Depends(get_agent_manager),
):
    """Get office by ID."""
    office = await agent_manager.get_office(office_id)
    if not office:
        raise HTTPException(status_code=404, detail="Office not found")
    return office


# Desk Management
@router.post("/desks", response_model=AgentDeskResponse, status_code=201)
async def create_desk(
    data: AgentDeskCreate,
    agent_manager=Depends(get_agent_manager),
):
    """Create a new desk."""
    try:
        desk = await agent_manager.create_desk(data)
        return desk
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/desks", response_model=List[AgentDeskResponse])
async def list_desks(
    office_id: int | None = Query(None),
    agent_manager=Depends(get_agent_manager),
):
    """List desks."""
    return await agent_manager.list_desks(office_id)


@router.get("/desks/{desk_id}", response_model=AgentDeskResponse)
async def get_desk(
    desk_id: int,
    agent_manager=Depends(get_agent_manager),
):
    """Get desk by ID."""
    desk = await agent_manager.get_desk(desk_id)
    if not desk:
        raise HTTPException(status_code=404, detail="Desk not found")
    return desk


@router.post("/desks/{desk_id}/assign/{agent_id}", response_model=AgentDeskResponse)
async def assign_agent_to_desk(
    desk_id: int,
    agent_id: int,
    agent_manager=Depends(get_agent_manager),
):
    """Assign agent to desk."""
    try:
        desk = await agent_manager.assign_agent_to_desk(agent_id, desk_id)
        if not desk:
            raise HTTPException(status_code=404, detail="Desk or agent not found")
        return desk
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/agents/{agent_id}/unassign-desk")
async def unassign_agent_from_desk(
    agent_id: int,
    agent_manager=Depends(get_agent_manager),
):
    """Unassign agent from desk."""
    success = await agent_manager.unassign_agent_from_desk(agent_id)
    if not success:
        raise HTTPException(status_code=404, detail="Agent not found or not assigned to desk")
    return {"status": "unassigned"}