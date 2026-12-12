"""Agent manager service for agent lifecycle and operations."""

import logging
import uuid
from datetime import datetime, timedelta
from typing import TYPE_CHECKING
from sqlalchemy import select, and_, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.agent import (
    Agent, AgentOffice, AgentDesk,
    AgentRole, AgentStatus, DEFAULT_AGENTS,
)
from app.models.governance import Vote, Deliberation, PerformanceReview
from app.schemas.agent import AgentCreate, AgentUpdate, AgentOfficeCreate, AgentDeskCreate

if TYPE_CHECKING:
    from app.services.market_data import MarketDataService
    from app.services.trading import TradingService
    from app.services.portfolio import PortfolioService

logger = logging.getLogger(__name__)


class AgentManager:
    """Service for managing agents, offices, and desks."""

    def __init__(self, session: AsyncSession):
        self.session = session

    # Office Management
    async def create_office(self, data: AgentOfficeCreate) -> AgentOffice:
        """Create a new office."""
        office = AgentOffice(
            name=data.name,
            description=data.description,
            floor=data.floor,
            capacity=data.capacity,
        )
        self.session.add(office)
        await self.session.commit()
        await self.session.refresh(office)
        return office

    async def get_office(self, office_id: int) -> AgentOffice | None:
        """Get office by ID."""
        stmt = select(AgentOffice).where(AgentOffice.id == office_id).options(
            selectinload(AgentOffice.desks),
            selectinload(AgentOffice.agents),
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def list_offices(self) -> list[AgentOffice]:
        """List all offices."""
        stmt = select(AgentOffice).options(
            selectinload(AgentOffice.desks),
            selectinload(AgentOffice.agents),
        ).order_by(AgentOffice.floor, AgentOffice.name)
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    # Desk Management
    async def create_desk(self, data: AgentDeskCreate) -> AgentDesk:
        """Create a new desk."""
        # Check office exists
        office = await self.get_office(data.office_id)
        if not office:
            raise ValueError(f"Office {data.office_id} not found")

        # Check capacity
        stmt = select(func.count(AgentDesk.id)).where(
            and_(AgentDesk.office_id == data.office_id, AgentDesk.is_occupied == True)
        )
        result = await self.session.execute(stmt)
        occupied = result.scalar() or 0
        if occupied >= office.capacity:
            raise ValueError(f"Office {office.name} is at capacity")

        desk = AgentDesk(
            office_id=data.office_id,
            desk_number=data.desk_number,
            position=data.position,
            equipment=data.equipment,
        )
        self.session.add(desk)
        await self.session.commit()
        await self.session.refresh(desk)
        return desk

    async def get_desk(self, desk_id: int) -> AgentDesk | None:
        """Get desk by ID."""
        stmt = select(AgentDesk).where(AgentDesk.id == desk_id).options(
            selectinload(AgentDesk.office),
            selectinload(AgentDesk.agent),
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def list_desks(self, office_id: int | None = None) -> list[AgentDesk]:
        """List desks."""
        stmt = select(AgentDesk).options(selectinload(AgentDesk.office), selectinload(AgentDesk.agent))
        if office_id:
            stmt = stmt.where(AgentDesk.office_id == office_id)
        stmt = stmt.order_by(AgentDesk.office_id, AgentDesk.desk_number)
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def assign_agent_to_desk(self, agent_id: int, desk_id: int) -> AgentDesk | None:
        """Assign agent to desk."""
        desk = await self.get_desk(desk_id)
        if not desk:
            return None

        if desk.is_occupied:
            raise ValueError(f"Desk {desk.desk_number} is already occupied")

        agent = await self.get_agent(agent_id)
        if not agent:
            raise ValueError(f"Agent {agent_id} not found")

        # Unassign from current desk if any
        if agent.desk_id:
            old_desk = await self.get_desk(agent.desk_id)
            if old_desk:
                old_desk.is_occupied = False
                old_desk.agent = None

        # Assign to new desk
        desk.is_occupied = True
        desk.agent = agent
        agent.desk_id = desk_id
        agent.office_id = desk.office_id
        agent.updated_at = datetime.utcnow()

        await self.session.commit()
        await self.session.refresh(desk)
        return desk

    async def unassign_agent_from_desk(self, agent_id: int) -> bool:
        """Unassign agent from desk."""
        agent = await self.get_agent(agent_id)
        if not agent or not agent.desk_id:
            return False

        desk = await self.get_desk(agent.desk_id)
        if desk:
            desk.is_occupied = False
            desk.agent = None

        agent.desk_id = None
        agent.office_id = None
        agent.updated_at = datetime.utcnow()

        await self.session.commit()
        return True

    # Agent CRUD
    async def create_agent(self, data: AgentCreate) -> Agent:
        """Create a new agent."""
        # Check if agent_id already exists
        stmt = select(Agent).where(Agent.agent_id == data.agent_id)
        result = await self.session.execute(stmt)
        if result.scalar_one_or_none():
            raise ValueError(f"Agent ID {data.agent_id} already exists")

        # Validate reports_to if provided
        if data.reports_to_id:
            stmt = select(Agent).where(Agent.id == data.reports_to_id)
            result = await self.session.execute(stmt)
            if not result.scalar_one_or_none():
                raise ValueError(f"Reports-to agent {data.reports_to_id} not found")

        agent = Agent(
            agent_id=data.agent_id,
            name=data.name,
            role=data.role,
            office_id=data.office_id,
            desk_id=data.desk_id,
            reports_to_id=data.reports_to_id,
            level=data.level,
            voting_weight=data.voting_weight,
            veto_power=data.veto_power,
            can_initiate_vote=data.can_initiate_vote,
            personality_traits=data.personality_traits,
            risk_tolerance=data.risk_tolerance,
            investment_horizon_days=data.investment_horizon_days,
            preferred_sectors=data.preferred_sectors,
            config=data.config,
            status=AgentStatus.IDLE,
        )
        self.session.add(agent)
        await self.session.commit()
        await self.session.refresh(agent)
        return agent

    async def get_agent(self, agent_id: int) -> Agent | None:
        """Get agent by ID."""
        stmt = select(Agent).where(Agent.id == agent_id).options(
            selectinload(Agent.office),
            selectinload(Agent.desk),
            selectinload(Agent.reports_to),
            selectinload(Agent.subordinates),
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_agent_by_code(self, agent_code: str) -> Agent | None:
        """Get agent by agent_id code."""
        stmt = select(Agent).where(Agent.agent_id == agent_code).options(
            selectinload(Agent.office),
            selectinload(Agent.desk),
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def list_agents(
        self,
        skip: int = 0,
        limit: int = 100,
        role: AgentRole | None = None,
        status: AgentStatus | None = None,
        office_id: int | None = None,
        is_active: bool | None = None,
    ) -> list[Agent]:
        """List agents with filters."""
        stmt = select(Agent).options(
            selectinload(Agent.office),
            selectinload(Agent.desk),
            selectinload(Agent.reports_to),
        )
        if role:
            stmt = stmt.where(Agent.role == role)
        if status:
            stmt = stmt.where(Agent.status == status)
        if office_id:
            stmt = stmt.where(Agent.office_id == office_id)
        if is_active is not None:
            stmt = stmt.where(Agent.is_active == is_active)
        stmt = stmt.offset(skip).limit(limit).order_by(Agent.level, Agent.role)
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def update_agent(self, agent_id: int, data: AgentUpdate) -> Agent | None:
        """Update agent."""
        agent = await self.get_agent(agent_id)
        if not agent:
            return None

        update_data = data.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(agent, field, value)

        agent.updated_at = datetime.utcnow()
        await self.session.commit()
        await self.session.refresh(agent)
        return agent

    async def delete_agent(self, agent_id: int) -> bool:
        """Delete agent (deactivate)."""
        agent = await self.get_agent(agent_id)
        if not agent:
            return False

        agent.is_active = False
        agent.status = AgentStatus.OFFLINE
        agent.updated_at = datetime.utcnow()
        await self.session.commit()
        return True

    # Agent Operations
    async def set_agent_status(self, agent_id: int, status: AgentStatus, task: str | None = None) -> Agent | None:
        """Update agent status."""
        agent = await self.get_agent(agent_id)
        if not agent:
            return None

        agent.status = status
        if task:
            agent.current_task = task
        agent.last_activity = datetime.utcnow()
        agent.updated_at = datetime.utcnow()
        await self.session.commit()
        await self.session.refresh(agent)
        return agent

    async def record_decision(self, agent_id: int, correct: bool) -> Agent | None:
        """Record a decision outcome for performance tracking."""
        agent = await self.get_agent(agent_id)
        if not agent:
            return None

        agent.total_decisions += 1
        if correct:
            agent.correct_decisions += 1
            agent.consecutive_losses = 0
        else:
            agent.consecutive_losses += 1

        # Update performance score
        if agent.total_decisions > 0:
            agent.performance_score = (agent.correct_decisions / agent.total_decisions) * 100

        agent.updated_at = datetime.utcnow()
        await self.session.commit()
        await self.session.refresh(agent)
        return agent

    async def get_agent_hierarchy(self) -> dict:
        """Get full agent hierarchy tree."""
        agents = await self.list_agents(limit=1000)

        # Build tree
        root_agents = [a for a in agents if a.reports_to_id is None]
        agent_map = {a.id: a for a in agents}

        def build_node(agent: Agent) -> dict:
            subordinates = [a for a in agents if a.reports_to_id == agent.id]
            return {
                "id": agent.id,
                "agent_id": agent.agent_id,
                "name": agent.name,
                "role": agent.role.value,
                "office": agent.office.name if agent.office else None,
                "desk": agent.desk.desk_number if agent.desk else None,
                "status": agent.status.value,
                "voting_weight": agent.voting_weight,
                "veto_power": agent.veto_power,
                "performance_score": agent.performance_score,
                "subordinates": [build_node(sub) for sub in subordinates],
            }

        return {
            "hierarchy": [build_node(root) for root in root_agents],
            "total_agents": len(agents),
            "active_agents": len([a for a in agents if a.is_active]),
        }

    async def get_office_layout(self) -> dict:
        """Get visual office layout with desks and agents."""
        offices = await self.list_offices()
        layout = {}

        for office in offices:
            desks = await self.list_desks(office.id)
            layout[office.name] = {
                "floor": office.floor,
                "capacity": office.capacity,
                "desks": [
                    {
                        "desk_number": desk.desk_number,
                        "position": desk.position,
                        "is_occupied": desk.is_occupied,
                        "agent": {
                            "name": desk.agent.name,
                            "role": desk.agent.role.value,
                            "status": desk.agent.status.value,
                        } if desk.agent else None,
                    }
                    for desk in desks
                ],
            }

        return {"layout": layout}

    # Default Agent Initialization
    async def initialize_default_agents(self) -> list[Agent]:
        """Initialize the default 13 agents (idempotent)."""
        created = []

        # First create offices and desks if they don't exist
        office_names = set()
        desk_configs = []

        for agent_config in DEFAULT_AGENTS:
            office_names.add(agent_config["office"])
            desk_configs.append({
                "office": agent_config["office"],
                "desk": agent_config["desk"],
            })

        # Create offices (idempotent)
        office_map = {}
        for i, office_name in enumerate(sorted(office_names)):
            # Check if office already exists
            stmt = select(AgentOffice).where(AgentOffice.name == office_name)
            result = await self.session.execute(stmt)
            office = result.scalar_one_or_none()
            if not office:
                office = await self.create_office(AgentOfficeCreate(
                    name=office_name,
                    description=f"{office_name} - Investment Office",
                    floor=i + 1,
                    capacity=10,
                ))
            office_map[office_name] = office

        # Create desks (idempotent)
        desk_map = {}
        for desk_config in desk_configs:
            office = office_map[desk_config["office"]]
            # Check if desk already exists
            stmt = select(AgentDesk).where(
                and_(AgentDesk.office_id == office.id, AgentDesk.desk_number == desk_config["desk"])
            )
            result = await self.session.execute(stmt)
            desk = result.scalar_one_or_none()
            if not desk:
                desk = await self.create_desk(AgentDeskCreate(
                    office_id=office.id,
                    desk_number=desk_config["desk"],
                    position=f"Row {hash(desk_config['desk']) % 5 + 1}",
                ))
            desk_map[desk_config["desk"]] = desk

        # Create agents (idempotent) - First pass: create all agents without reports_to
        agents_to_link = []  # Store (agent, reports_to_code) for second pass

        for agent_config in DEFAULT_AGENTS:
            # Check if already exists
            existing = await self.get_agent_by_code(agent_config["agent_id"])
            if existing:
                created.append(existing)
                continue

            office = office_map[agent_config["office"]]
            desk = desk_map[agent_config["desk"]]

            agent = Agent(
                agent_id=agent_config["agent_id"],
                name=agent_config["name"],
                role=agent_config["role"],
                office_id=office.id,
                desk_id=desk.id,
                voting_weight=agent_config["voting_weight"],
                veto_power=agent_config["veto_power"],
                personality_traits=agent_config["personality_traits"],
                risk_tolerance=agent_config["risk_tolerance"],
                level=agent_config["level"],
                can_initiate_vote=True,
                status=AgentStatus.IDLE,
            )

            # Store reports_to for second pass
            if "reports_to" in agent_config:
                agents_to_link.append((agent, agent_config["reports_to"]))

            self.session.add(agent)
            created.append(agent)

        await self.session.commit()

        # Second pass: set reports_to relationships (now agents are committed)
        for agent, reports_to_code in agents_to_link:
            reports_to_agent = await self.get_agent_by_code(reports_to_code)
            if reports_to_agent:
                agent.reports_to_id = reports_to_agent.id

        await self.session.commit()

        # Assign agents to desks
        for agent in created:
            if agent.desk_id:
                desk = await self.get_desk(agent.desk_id)
                if desk:
                    desk.is_occupied = True
                    desk.agent = agent

        await self.session.commit()
        return created

    # Performance & Review
    async def trigger_performance_review(self, agent_id: int) -> PerformanceReview | None:
        """Trigger a performance review for an agent."""
        agent = await self.get_agent(agent_id)
        if not agent:
            return None

        # Calculate period (last 30 days)
        period_end = datetime.utcnow()
        period_start = period_end - timedelta(days=30)

        # Get agent's decisions in period
        stmt = select(func.count(Vote.id)).where(
            and_(Vote.agent_id == agent_id, Vote.created_at >= period_start)
        )
        result = await self.session.execute(stmt)
        votes_cast = result.scalar() or 0

        stmt = select(func.count(Deliberation.id)).where(
            and_(Deliberation.agent_id == agent_id, Deliberation.created_at >= period_start)
        )
        result = await self.session.execute(stmt)
        deliberations_initiated = result.scalar() or 0

        # Create review
        review = PerformanceReview(
            review_id=f"REV-{agent.agent_id}-{period_end.strftime('%Y%m%d')}",
            agent_id=agent_id,
            reviewer_id=None,  # System review
            period_start=period_start,
            period_end=period_end,
            total_decisions=agent.total_decisions,
            correct_decisions=agent.correct_decisions,
            accuracy_pct=agent.performance_score,
            signals_generated=0,  # Would query signals
            votes_cast=votes_cast,
            deliberations_initiated=deliberations_initiated,
            overall_score=agent.performance_score,
            performance_grade=self._calculate_grade(agent.performance_score),
        )

        # Check for warnings
        if agent.performance_score < 40:
            review.warning_issued = True
            review.probation = True
        if agent.performance_score < 30:
            review.termination_risk = True

        agent.last_performance_review = period_end
        self.session.add(review)
        await self.session.commit()
        await self.session.refresh(review)
        return review

    def _calculate_grade(self, score: float) -> str:
        """Calculate performance grade from score."""
        if score >= 95: return "A+"
        if score >= 90: return "A"
        if score >= 85: return "B+"
        if score >= 80: return "B"
        if score >= 75: return "C+"
        if score >= 70: return "C"
        if score >= 60: return "D"
        return "F"

    async def apply_performance_pressure(self) -> dict:
        """Apply performance pressure - warn/probation/terminate underperformers."""
        agents = await self.list_agents(is_active=True, limit=1000)

        actions = {
            "warnings": 0,
            "probations": 0,
            "demotions": 0,
            "terminations": 0,
        }

        for agent in agents:
            if agent.performance_score < 30 and agent.consecutive_losses >= 5:
                # Termination risk
                agent.status = AgentStatus.OFFLINE
                agent.is_active = False
                actions["terminations"] += 1
                logger.warning(f"Agent {agent.name} ({agent.agent_id}) terminated for poor performance")
            elif agent.performance_score < 40:
                # Probation
                if not any("probation" in str(a).lower() for a in agent.performance_reviews[-3:] if a.probation):
                    actions["probations"] += 1
                    logger.warning(f"Agent {agent.name} ({agent.agent_id}) placed on probation")
            elif agent.performance_score < 50:
                # Warning
                actions["warnings"] += 1
                logger.info(f"Agent {agent.name} ({agent.agent_id}) received performance warning")

        await self.session.commit()
        return actions