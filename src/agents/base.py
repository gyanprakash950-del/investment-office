"""Abstract base class for all agents in the Investment Office system."""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional, Set
from uuid import uuid4

from sqlalchemy.ext.asyncio import AsyncSession

from src.config.settings import get_settings
from src.models.agent import AgentDecision, AgentMessage, AgentRole, HierarchyLevel, DecisionStatus, MessageType


class VoteType(str, Enum):
    """Vote options for agent decisions."""
    APPROVE = "approve"
    REJECT = "reject"
    ABSTAIN = "abstain"


@dataclass(frozen=True)
class AgentConfig:
    """Immutable agent configuration from settings."""
    model: str
    temperature: float
    max_tokens: int
    timeout: int


@dataclass(frozen=True)
class Vote:
    """Immutable vote record."""
    voter_id: str
    voter_role: AgentRole
    vote: VoteType
    weight: float
    rationale: Optional[str]
    timestamp: datetime = field(default_factory=datetime.utcnow)


@dataclass(frozen=True)
class Message:
    """Immutable message between agents."""
    id: str = field(default_factory=lambda: str(uuid4()))
    sender_id: str = ""
    sender_role: AgentRole = AgentRole.FUNDAMENTAL_ANALYST
    recipient_id: str = ""
    recipient_role: AgentRole = AgentRole.FUNDAMENTAL_ANALYST
    message_type: str = "query"
    content: Dict[str, Any] = field(default_factory=dict)
    priority: int = 0
    requires_response: bool = True
    timestamp: datetime = field(default_factory=datetime.utcnow)
    read: bool = False
    response_to: Optional[str] = None


class BaseAgent(ABC):
    """
    Abstract base class for all agents in the investment office.

    Provides common functionality for:
    - Agent identity and hierarchy
    - Decision making and voting
    - Message passing between agents
    - Database persistence
    - Chain of command awareness
    """

    def __init__(
        self,
        agent_id: str,
        name: str,
        role: AgentRole,
        hierarchy_level: HierarchyLevel,
        voting_weight: float = 1.0,
        veto_power: bool = False,
        supervisor_id: Optional[str] = None,
        subordinate_ids: Optional[Set[str]] = None,
        config: Optional[AgentConfig] = None,
        db_session: Optional[AsyncSession] = None,
    ) -> None:
        self._agent_id = agent_id
        self._name = name
        self._role = role
        self._hierarchy_level = hierarchy_level
        self._voting_weight = voting_weight
        self._veto_power = veto_power
        self._supervisor_id = supervisor_id
        self._subordinate_ids = subordinate_ids or set()
        self._config = config or self._load_config_from_settings()
        self._db_session = db_session
        self._message_queue: List[Message] = []
        self._decision_history: List[AgentDecision] = []

    @property
    def agent_id(self) -> str:
        return self._agent_id

    @property
    def name(self) -> str:
        return self._name

    @property
    def role(self) -> AgentRole:
        return self._role

    @property
    def hierarchy_level(self) -> HierarchyLevel:
        return self._hierarchy_level

    @property
    def voting_weight(self) -> float:
        return self._voting_weight

    @property
    def veto_power(self) -> bool:
        return self._veto_power

    @property
    def supervisor_id(self) -> Optional[str]:
        return self._supervisor_id

    @property
    def subordinate_ids(self) -> Set[str]:
        return frozenset(self._subordinate_ids)

    @property
    def config(self) -> AgentConfig:
        return self._config

    def _load_config_from_settings(self) -> AgentConfig:
        """Load agent-specific configuration from settings."""
        settings = get_settings()
        agent_config = settings.agents.get(self._agent_id)
        if agent_config:
            return AgentConfig(
                model=agent_config.model,
                temperature=agent_config.temperature,
                max_tokens=agent_config.max_tokens,
                timeout=agent_config.timeout,
            )
        return AgentConfig(
            model="claude-sonnet-5-5",
            temperature=0.3,
            max_tokens=4096,
            timeout=30,
        )

    def add_subordinate(self, subordinate_id: str) -> None:
        """Add a subordinate agent."""
        new_subordinates = set(self._subordinate_ids)
        new_subordinates.add(subordinate_id)
        object.__setattr__(self, '_subordinate_ids', new_subordinates)

    def remove_subordinate(self, subordinate_id: str) -> None:
        """Remove a subordinate agent."""
        new_subordinates = set(self._subordinate_ids)
        new_subordinates.discard(subordinate_id)
        object.__setattr__(self, '_subordinate_ids', new_subordinates)

    def set_supervisor(self, supervisor_id: str) -> None:
        """Set the supervisor agent."""
        object.__setattr__(self, '_supervisor_id', supervisor_id)

    def can_escalate_to(self, target_agent: "BaseAgent") -> bool:
        """Check if this agent can escalate to the target agent."""
        return target_agent.hierarchy_level > self._hierarchy_level

    def can_supervise(self, target_agent: "BaseAgent") -> bool:
        """Check if this agent can supervise the target agent."""
        return self._hierarchy_level > target_agent.hierarchy_level

    @abstractmethod
    async def deliberate(
        self,
        context: Dict[str, Any],
        previous_decisions: Optional[List[AgentDecision]] = None,
    ) -> AgentDecision:
        """
        Perform deliberation on a given context.

        Args:
            context: The decision context (market data, portfolio state, etc.)
            previous_decisions: Optional previous decisions in the debate chain

        Returns:
            An AgentDecision with the agent's conclusion
        """
        pass

    @abstractmethod
    async def vote(
        self,
        decision: AgentDecision,
        context: Dict[str, Any],
    ) -> Vote:
        """
        Vote on another agent's decision.

        Args:
            decision: The decision to vote on
            context: Additional context for voting

        Returns:
            A Vote object with the agent's vote
        """
        pass

    async def escalate(
        self,
        decision: AgentDecision,
        reason: str,
        target_agent: Optional["BaseAgent"] = None,
    ) -> Message:
        """
        Escalate a decision to a higher authority.

        Args:
            decision: The decision to escalate
            reason: Reason for escalation
            target_agent: Optional specific agent to escalate to (defaults to supervisor)

        Returns:
            The escalation message sent
        """
        if target_agent is None:
            if self._supervisor_id is None:
                raise ValueError("No supervisor available for escalation")
            target_id = self._supervisor_id
            target_role = AgentRole.CFO  # Default assumption
        else:
            target_id = target_agent.agent_id
            target_role = target_agent.role

        escalation_message = Message(
            sender_id=self._agent_id,
            sender_role=self._role,
            recipient_id=target_id,
            recipient_role=target_role,
            message_type="escalation",
            content={
                "decision_id": decision.id,
                "original_decision": decision.decision,
                "reason": reason,
                "escalated_by": self._agent_id,
            },
            priority=10,
            requires_response=True,
        )

        await self._send_message(escalation_message)

        # Update decision status
        if self._db_session:
            decision.status = DecisionStatus.ESCALATED
            decision.supervisor_id = target_id
            await self._persist_decision(decision)

        return escalation_message

    async def log_decision(
        self,
        decision_type: str,
        decision: Dict[str, Any],
        rationale: str,
        confidence: float,
    ) -> AgentDecision:
        """
        Log a decision to the database.

        Args:
            decision_type: Type of decision (trade, risk, allocation, research)
            decision: The decision content as a dictionary
            rationale: Explanation for the decision
            confidence: Confidence level (0.0 to 1.0)

        Returns:
            The persisted AgentDecision
        """
        import json

        agent_decision = AgentDecision(
            agent_id=self._agent_id,
            agent_role=self._role,
            hierarchy_level=self._hierarchy_level.value,
            decision_type=decision_type,
            decision=json.dumps(decision),
            rationale=rationale,
            confidence=confidence,
            voting_weight=self._voting_weight,
            veto_power=1 if self._veto_power else 0,
            supervisor_id=self._supervisor_id,
            status=DecisionStatus.PENDING,
        )

        if self._db_session:
            await self._persist_decision(agent_decision)

        self._decision_history.append(agent_decision)
        return agent_decision

    async def _persist_decision(self, decision: AgentDecision) -> None:
        """Persist a decision to the database."""
        if self._db_session:
            self._db_session.add(decision)
            await self._db_session.flush()

    async def _send_message(self, message: Message) -> None:
        """Send a message to another agent (queue for delivery)."""
        self._message_queue.append(message)

        if self._db_session:
            import json
            agent_message = AgentMessage(
                decision_id=message.content.get("decision_id", 0),
                sender_id=message.sender_id,
                sender_role=message.sender_role,
                recipient_id=message.recipient_id,
                recipient_role=message.recipient_role,
                message_type=MessageType(message.message_type),
                content=json.dumps(message.content),
                priority=message.priority,
                requires_response=message.requires_response,
            )
            self._db_session.add(agent_message)
            await self._db_session.flush()

    async def receive_message(self, message: Message) -> None:
        """Receive a message from another agent."""
        self._message_queue.append(message)

        if self._db_session:
            import json
            agent_message = AgentMessage(
                decision_id=message.content.get("decision_id", 0),
                sender_id=message.sender_id,
                sender_role=message.sender_role,
                recipient_id=message.recipient_id,
                recipient_role=message.recipient_role,
                message_type=MessageType(message.message_type),
                content=json.dumps(message.content),
                priority=message.priority,
                requires_response=message.requires_response,
            )
            self._db_session.add(agent_message)
            await self._db_session.flush()

    def get_pending_messages(self) -> List[Message]:
        """Get unread messages."""
        return [msg for msg in self._message_queue if not msg.read]

    def mark_message_read(self, message_id: str) -> None:
        """Mark a message as read."""
        for i, msg in enumerate(self._message_queue):
            if msg.id == message_id:
                read_message = Message(
                    id=msg.id,
                    sender_id=msg.sender_id,
                    sender_role=msg.sender_role,
                    recipient_id=msg.recipient_id,
                    recipient_role=msg.recipient_role,
                    message_type=msg.message_type,
                    content=msg.content,
                    priority=msg.priority,
                    requires_response=msg.requires_response,
                    timestamp=msg.timestamp,
                    read=True,
                    response_to=msg.response_to,
                )
                self._message_queue[i] = read_message
                break

    def get_decision_history(self) -> List[AgentDecision]:
        """Get the agent's decision history."""
        return list(self._decision_history)

    def __repr__(self) -> str:
        return f"<{self.__class__.__name__}(id={self._agent_id}, role={self._role.value}, level={self._hierarchy_level.name})>"