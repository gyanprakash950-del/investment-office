"""Governance service for voting, deliberation, and decision making."""

import logging
from datetime import datetime
from typing import TYPE_CHECKING
from sqlalchemy import select, and_, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.governance import (
    Vote, Deliberation, PerformanceReview,
    VoteType, VoteStatus, DeliberationType, DeliberationStatus,
)
from app.models.agent import Agent
from app.models.market import Signal
from app.models.trading import Order
from app.schemas.governance import VoteCreate, DeliberationCreate, DeliberationUpdate

if TYPE_CHECKING:
    from app.services.agent_manager import AgentManager

logger = logging.getLogger(__name__)


class GovernanceService:
    """Service for governance operations: voting, deliberation, performance reviews."""

    def __init__(self, session: AsyncSession, agent_manager: "AgentManager" | None = None):
        self.session = session
        self.agent_manager = agent_manager

    # Voting
    async def cast_vote(self, data: VoteCreate) -> Vote:
        """Cast a vote on a signal or deliberation."""
        # Validate agent
        agent = await self.session.get(Agent, data.agent_id)
        if not agent:
            raise ValueError(f"Agent {data.agent_id} not found")

        if not agent.is_active:
            raise ValueError(f"Agent {agent.name} is not active")

        # Validate subject
        if data.signal_id:
            signal = await self.session.get(Signal, data.signal_id)
            if not signal:
                raise ValueError(f"Signal {data.signal_id} not found")
            if signal.status not in ["pending", "approved"]:
                raise ValueError(f"Signal is not votable (status: {signal.status})")

        if data.deliberation_id:
            deliberation = await self.session.get(Deliberation, data.deliberation_id)
            if not deliberation:
                raise ValueError(f"Deliberation {data.deliberation_id} not found")
            if not deliberation.requires_vote:
                raise ValueError("Deliberation does not require voting")
            if deliberation.voting_deadline and datetime.utcnow() > deliberation.voting_deadline:
                raise ValueError("Voting deadline has passed")

        # Check if already voted
        if data.signal_id:
            stmt = select(Vote).where(
                and_(Vote.agent_id == data.agent_id, Vote.signal_id == data.signal_id)
            )
            result = await self.session.execute(stmt)
            if result.scalar_one_or_none():
                raise ValueError("Agent has already voted on this signal")

        if data.deliberation_id:
            stmt = select(Vote).where(
                and_(Vote.agent_id == data.agent_id, Vote.deliberation_id == data.deliberation_id)
            )
            result = await self.session.execute(stmt)
            if result.scalar_one_or_none():
                raise ValueError("Agent has already voted on this deliberation")

        # Create vote
        vote = Vote(
            vote_id=f"VOTE-{datetime.utcnow().strftime('%Y%m%d')}-{agent.agent_id}",
            agent_id=data.agent_id,
            signal_id=data.signal_id,
            deliberation_id=data.deliberation_id,
            vote_type=data.vote_type,
            weight=agent.voting_weight,
            is_veto=data.is_veto and agent.veto_power,
            veto_reason=data.veto_reason if data.is_veto and agent.veto_power else None,
            reasoning=data.reasoning,
            confidence=data.confidence,
            status=VoteStatus.CAST,
            cast_at=datetime.utcnow(),
        )
        self.session.add(vote)

        # Update subject vote counts
        if data.signal_id:
            signal = await self.session.get(Signal, data.signal_id)
            if data.vote_type == VoteType.FOR:
                signal.votes_for += 1
            elif data.vote_type == VoteType.AGAINST:
                signal.votes_against += 1
            if vote.is_veto:
                signal.vetoed = True
                signal.vetoed_by = agent.id
                signal.vetoed_reason = data.veto_reason
                signal.status = "rejected"

        if data.deliberation_id:
            deliberation = await self.session.get(Deliberation, data.deliberation_id)
            if data.vote_type == VoteType.FOR:
                deliberation.votes_for_weight += agent.voting_weight
            elif data.vote_type == VoteType.AGAINST:
                deliberation.votes_against_weight += agent.voting_weight
            deliberation.total_voting_weight += agent.voting_weight
            if vote.is_veto:
                deliberation.veto_cast = True
                deliberation.veto_cast_by = agent.id
                deliberation.status = DeliberationStatus.CONCLUDED

        await self.session.commit()
        await self.session.refresh(vote)

        # Check if voting threshold reached
        if data.deliberation_id:
            await self._check_voting_threshold(data.deliberation_id)

        return vote

    async def withdraw_vote(self, vote_id: int) -> Vote | None:
        """Withdraw a vote."""
        vote = await self.session.get(Vote, vote_id)
        if not vote:
            return None

        if vote.status != VoteStatus.CAST:
            raise ValueError("Only cast votes can be withdrawn")

        # Revert subject vote counts
        if vote.signal_id:
            signal = await self.session.get(Signal, vote.signal_id)
            if vote.vote_type == VoteType.FOR:
                signal.votes_for -= 1
            elif vote.vote_type == VoteType.AGAINST:
                signal.votes_against -= 1
            if vote.is_veto:
                signal.vetoed = False
                signal.vetoed_by = None
                signal.vetoed_reason = None
                signal.status = "pending"

        if vote.deliberation_id:
            deliberation = await self.session.get(Deliberation, vote.deliberation_id)
            if vote.vote_type == VoteType.FOR:
                deliberation.votes_for_weight -= vote.weight
            elif vote.vote_type == VoteType.AGAINST:
                deliberation.votes_against_weight -= vote.weight
            deliberation.total_voting_weight -= vote.weight
            if vote.is_veto:
                deliberation.veto_cast = False
                deliberation.veto_cast_by = None
                deliberation.status = DeliberationStatus.IN_PROGRESS

        vote.status = VoteStatus.WITHDRAWN
        vote.withdrawn_at = datetime.utcnow()
        await self.session.commit()
        await self.session.refresh(vote)
        return vote

    async def get_votes_for_signal(self, signal_id: int) -> list[Vote]:
        """Get all votes for a signal."""
        stmt = select(Vote).where(Vote.signal_id == signal_id).options(
            selectinload(Vote.agent)
        ).order_by(Vote.cast_at)
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def get_votes_for_deliberation(self, deliberation_id: int) -> list[Vote]:
        """Get all votes for a deliberation."""
        stmt = select(Vote).where(Vote.deliberation_id == deliberation_id).options(
            selectinload(Vote.agent)
        ).order_by(Vote.cast_at)
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def _check_voting_threshold(self, deliberation_id: int) -> None:
        """Check if voting threshold has been reached."""
        deliberation = await self.session.get(Deliberation, deliberation_id)
        if not deliberation or not deliberation.requires_vote:
            return

        # Check veto
        if deliberation.veto_cast:
            deliberation.status = DeliberationStatus.CONCLUDED
            deliberation.concluded_at = datetime.utcnow()
            deliberation.decision = "Vetoed"
            await self.session.commit()
            return

        # Check if all eligible voters have voted or deadline passed
        if deliberation.voting_deadline and datetime.utcnow() > deliberation.voting_deadline:
            await self._conclude_deliberation_vote(deliberation_id)
            return

        # Check threshold (simplified - in production, check against all eligible voters)
        if deliberation.total_voting_weight > 0:
            for_ratio = deliberation.votes_for_weight / deliberation.total_voting_weight
            if for_ratio >= deliberation.voting_threshold:
                await self._conclude_deliberation_vote(deliberation_id)

    async def _conclude_deliberation_vote(self, deliberation_id: int) -> None:
        """Conclude deliberation voting."""
        deliberation = await self.session.get(Deliberation, deliberation_id)
        if not deliberation:
            return

        if deliberation.veto_cast:
            deliberation.decision = "Vetoed"
        elif deliberation.total_voting_weight > 0:
            for_ratio = deliberation.votes_for_weight / deliberation.total_voting_weight
            if for_ratio >= deliberation.voting_threshold:
                deliberation.decision = "Approved"
            else:
                deliberation.decision = "Rejected"
        else:
            deliberation.decision = "No votes cast"

        deliberation.status = DeliberationStatus.CONCLUDED
        deliberation.concluded_at = datetime.utcnow()
        await self.session.commit()

    # Deliberation
    async def create_deliberation(self, data: DeliberationCreate) -> Deliberation:
        """Create a new deliberation."""
        agent = await self.session.get(Agent, data.agent_id)
        if not agent:
            raise ValueError(f"Agent {data.agent_id} not found")

        deliberation = Deliberation(
            deliberation_id=f"DELIB-{datetime.utcnow().strftime('%Y%m%d')}-{agent.agent_id}",
            agent_id=data.agent_id,
            signal_id=data.signal_id,
            order_id=data.order_id,
            portfolio_id=data.portfolio_id,
            deliberation_type=data.deliberation_type,
            title=data.title,
            description=data.description,
            context=data.context,
            priority=data.priority,
            requires_vote=data.requires_vote,
            voting_threshold=data.voting_threshold,
            voting_deadline=data.voting_deadline,
            participants=data.participants,
            status=DeliberationStatus.OPEN,
        )
        self.session.add(deliberation)
        await self.session.commit()
        await self.session.refresh(deliberation)
        return deliberation

    async def get_deliberation(self, deliberation_id: int) -> Deliberation | None:
        """Get deliberation by ID."""
        stmt = select(Deliberation).where(Deliberation.id == deliberation_id).options(
            selectinload(Deliberation.agent),
            selectinload(Deliberation.votes).selectinload(Vote.agent),
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def list_deliberations(
        self,
        skip: int = 0,
        limit: int = 100,
        status: DeliberationStatus | None = None,
        agent_id: int | None = None,
        signal_id: int | None = None,
    ) -> list[Deliberation]:
        """List deliberations with filters."""
        stmt = select(Deliberation).options(selectinload(Deliberation.agent))
        if status:
            stmt = stmt.where(Deliberation.status == status)
        if agent_id:
            stmt = stmt.where(Deliberation.agent_id == agent_id)
        if signal_id:
            stmt = stmt.where(Deliberation.signal_id == signal_id)
        stmt = stmt.offset(skip).limit(limit).order_by(Deliberation.created_at.desc())
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def update_deliberation(self, deliberation_id: int, data: DeliberationUpdate) -> Deliberation | None:
        """Update deliberation."""
        deliberation = await self.get_deliberation(deliberation_id)
        if not deliberation:
            return None

        update_data = data.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(deliberation, field, value)

        # Handle status transitions
        if "status" in update_data:
            new_status = update_data["status"]
            if new_status == DeliberationStatus.IN_PROGRESS and deliberation.status == DeliberationStatus.OPEN:
                deliberation.started_at = datetime.utcnow()
            elif new_status == DeliberationStatus.CONCLUDED and deliberation.status != DeliberationStatus.CONCLUDED:
                deliberation.concluded_at = datetime.utcnow()
            elif new_status == DeliberationStatus.ARCHIVED:
                pass

        deliberation.updated_at = datetime.utcnow()
        await self.session.commit()
        await self.session.refresh(deliberation)
        return deliberation

    async def add_participant(self, deliberation_id: int, agent_id: int) -> Deliberation | None:
        """Add participant to deliberation."""
        deliberation = await self.get_deliberation(deliberation_id)
        if not deliberation:
            return None

        agent = await self.session.get(Agent, agent_id)
        if not agent:
            raise ValueError(f"Agent {agent_id} not found")

        if agent_id not in deliberation.participants:
            deliberation.participants.append(agent_id)
            deliberation.updated_at = datetime.utcnow()
            await self.session.commit()
            await self.session.refresh(deliberation)

        return deliberation

    # Signal Approval Workflow
    async def process_signal_approval(self, signal_id: int) -> Signal:
        """Process signal approval based on votes."""
        signal = await self.session.get(Signal, signal_id)
        if not signal:
            raise ValueError(f"Signal {signal_id} not found")

        if signal.vetoed:
            signal.status = "rejected"
            await self.session.commit()
            return signal

        # Get all agents with voting rights
        stmt = select(Agent).where(Agent.can_initiate_vote == True, Agent.is_active == True)
        result = await self.session.execute(stmt)
        eligible_agents = list(result.scalars().all())

        if not eligible_agents:
            signal.status = "approved"  # Auto-approve if no voters
            await self.session.commit()
            return signal

        # Calculate weighted votes
        total_weight = sum(a.voting_weight for a in eligible_agents)
        for_weight = sum(a.voting_weight for a in eligible_agents)  # Simplified - would check actual votes

        # In production, query actual votes
        votes = await self.get_votes_for_signal(signal_id)
        for_weight = sum(v.weight for v in votes if v.vote_type == VoteType.FOR)
        against_weight = sum(v.weight for v in votes if v.vote_type == VoteType.AGAINST)
        voted_weight = for_weight + against_weight

        # Check threshold (50% of total eligible weight by default)
        threshold = 0.5
        if voted_weight / total_weight >= threshold and for_weight > against_weight:
            signal.status = "approved"
        elif voted_weight / total_weight >= threshold:
            signal.status = "rejected"
        else:
            signal.status = "pending"  # Not enough votes yet

        await self.session.commit()
        await self.session.refresh(signal)
        return signal

    # Performance Reviews
    async def create_performance_review(
        self,
        agent_id: int,
        reviewer_id: int | None = None,
        review_type: str = "monthly",
    ) -> PerformanceReview:
        """Create a performance review for an agent."""
        agent = await self.session.get(Agent, agent_id)
        if not agent:
            raise ValueError(f"Agent {agent_id} not found")

        # Determine period
        period_end = datetime.utcnow()
        if review_type == "monthly":
            period_start = period_end.replace(day=1) - timedelta(days=1)
            period_start = period_start.replace(day=1)
        elif review_type == "quarterly":
            quarter = (period_end.month - 1) // 3
            period_start = period_end.replace(month=quarter * 3 + 1, day=1)
        elif review_type == "annual":
            period_start = period_end.replace(month=1, day=1)
        else:
            period_start = period_end - timedelta(days=30)

        # Get metrics
        votes_stmt = select(func.count(Vote.id)).where(
            and_(Vote.agent_id == agent_id, Vote.created_at >= period_start)
        )
        result = await self.session.execute(votes_stmt)
        votes_cast = result.scalar() or 0

        deliberation_stmt = select(func.count(Deliberation.id)).where(
            and_(Deliberation.agent_id == agent_id, Deliberation.created_at >= period_start)
        )
        result = await self.session.execute(deliberation_stmt)
        deliberations_initiated = result.scalar() or 0

        review = PerformanceReview(
            review_id=f"REV-{agent.agent_id}-{period_end.strftime('%Y%m%d')}",
            agent_id=agent_id,
            reviewer_id=reviewer_id,
            period_start=period_start,
            period_end=period_end,
            total_decisions=agent.total_decisions,
            correct_decisions=agent.correct_decisions,
            accuracy_pct=agent.performance_score,
            votes_cast=votes_cast,
            vetoes_used=agent.veto_power and agent.consecutive_losses or 0,  # Simplified
            deliberations_initiated=deliberations_initiated,
            overall_score=agent.performance_score,
            performance_grade=self._calculate_grade(agent.performance_score),
        )

        # Set consequences based on score
        if agent.performance_score < 30:
            review.termination_risk = True
        elif agent.performance_score < 40:
            review.probation = True
        elif agent.performance_score < 50:
            review.warning_issued = True
        elif agent.performance_score >= 80:
            review.bonus_eligible = True

        self.session.add(review)
        agent.last_performance_review = period_end
        await self.session.commit()
        await self.session.refresh(review)
        return review

    def _calculate_grade(self, score: float) -> str:
        if score >= 95: return "A+"
        if score >= 90: return "A"
        if score >= 85: return "B+"
        if score >= 80: return "B"
        if score >= 75: return "C+"
        if score >= 70: return "C"
        if score >= 60: return "D"
        return "F"

    # Import timedelta
    from datetime import timedelta