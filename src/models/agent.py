"""Agent models for agent decisions and messages."""

import enum
from datetime import datetime
from typing import Annotated, Optional

from sqlalchemy import DateTime, Enum as SQLEnum, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from models.base import Base, created_at, updated_at


class AgentRole(str, enum.Enum):
    """Agent roles in the investment office hierarchy."""

    CEO = "ceo"
    CIO = "cio"
    CRO = "cro"
    CCO = "cco"
    CTO = "cto"
    CFO = "cfo"
    HEAD_OF_RESEARCH = "head_of_research"
    PM_EQUITY = "pm_equity"
    PM_FIXED_INCOME = "pm_fixed_income"
    PM_QUANT = "pm_quant"
    ANALYST_FUNDAMENTAL = "analyst_fundamental"
    ANALYST_TECHNICAL = "analyst_technical"
    ANALYST_MACRO = "analyst_macro"
    TRADER_EXECUTION = "trader_execution"
    RISK_ANALYST = "risk_analyst"
    COMPLIANCE_OFFICER = "compliance_officer"


class HierarchyLevel(int, enum.Enum):
    """Agent hierarchy levels (higher = more authority)."""
    ANALYST = 1
    SENIOR_ANALYST = 2
    DEPARTMENT_HEAD = 3
    C_LEVEL = 4
    CEO = 5


class DecisionStatus(str, enum.Enum):
    """Status of an agent decision."""
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    EXECUTED = "executed"
    ESCALATED = "escalated"


class MessageType(str, enum.Enum):
    """Message types between agents."""
    PROPOSAL = "proposal"
    VOTE = "vote"
    ESCALATION = "escalation"
    FEEDBACK = "feedback"
    QUERY = "query"
    ALERT = "alert"
    REPORT = "report"


class AgentDecision(Base):
    """Represents a decision made by an agent."""

    __tablename__ = "agent_decisions"

    # Primary key
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)

    # Agent info
    agent_id: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    agent_role: Mapped[AgentRole] = mapped_column(SQLEnum(AgentRole), nullable=False)
    hierarchy_level: Mapped[int] = mapped_column(Integer, nullable=False)

    # Decision content
    decision_type: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    decision: Mapped[str] = mapped_column(Text, nullable=False)
    rationale: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    confidence: Mapped[float] = mapped_column(nullable=False)

    # Voting
    voting_weight: Mapped[float] = mapped_column(default=1.0)
    veto_power: Mapped[int] = mapped_column(Integer, default=0)

    # Status
    status: Mapped[DecisionStatus] = mapped_column(
        SQLEnum(DecisionStatus), default=DecisionStatus.PENDING, index=True
    )
    supervisor_id: Mapped[Optional[str]] = mapped_column(String(100), nullable=True, index=True)

    # Related entities
    symbol_id: Mapped[Optional[int]] = mapped_column(index=True, nullable=True)
    portfolio_id: Mapped[Optional[int]] = mapped_column(index=True, nullable=True)
    order_id: Mapped[Optional[int]] = mapped_column(index=True, nullable=True)

    # Timestamps
    created_at: Mapped[created_at]
    updated_at: Mapped[updated_at]
    executed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    # Relationships
    messages: Mapped[list["AgentMessage"]] = relationship(
        "AgentMessage", back_populates="decision", lazy="dynamic", cascade="all, delete-orphan"
    )

    # Indexes
    __table_args__ = (
        Index("ix_agent_decision_agent_status", "agent_id", "status"),
        Index("ix_agent_decision_type_status", "decision_type", "status"),
        Index("ix_agent_decision_created", "created_at"),
    )

    def __repr__(self) -> str:
        return f"<AgentDecision(id={self.id}, agent={self.agent_id}, type={self.decision_type}, status={self.status.value})>"


class AgentMessage(Base):
    """Represents a message between agents."""

    __tablename__ = "agent_messages"

    # Primary key
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)

    # Foreign key
    decision_id: Mapped[int] = mapped_column(ForeignKey("agent_decisions.id"), index=True, nullable=False)

    # Sender/recipient
    sender_id: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    sender_role: Mapped[AgentRole] = mapped_column(SQLEnum(AgentRole), nullable=False)
    recipient_id: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    recipient_role: Mapped[AgentRole] = mapped_column(SQLEnum(AgentRole), nullable=False)

    # Message content
    message_type: Mapped[MessageType] = mapped_column(SQLEnum(MessageType), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    priority: Mapped[int] = mapped_column(default=0)
    requires_response: Mapped[bool] = mapped_column(default=True)

    # Status
    read_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    responded_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    # Timestamps
    created_at: Mapped[created_at]

    # Relationships
    decision: Mapped["AgentDecision"] = relationship("AgentDecision", back_populates="messages", lazy="joined")

    # Indexes
    __table_args__ = (
        Index("ix_agent_message_recipient_read", "recipient_id", "read_at"),
        Index("ix_agent_message_decision", "decision_id"),
    )

    def __repr__(self) -> str:
        return f"<AgentMessage(id={self.id}, from={self.sender_id}, to={self.recipient_id}, type={self.message_type.value})>"


class Agent(Base):
    """Agent configuration and state."""

    __tablename__ = "agents"

    # Primary key
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)

    # Identity
    agent_id: Mapped[str] = mapped_column(String(100), nullable=False, unique=True, index=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    role: Mapped[AgentRole] = mapped_column(SQLEnum(AgentRole), nullable=False)
    hierarchy_level: Mapped[int] = mapped_column(Integer, nullable=False)

    # Voting
    voting_weight: Mapped[float] = mapped_column(default=1.0)
    veto_power: Mapped[bool] = mapped_column(default=False)

    # Chain of command
    supervisor_id: Mapped[Optional[str]] = mapped_column(String(100), nullable=True, index=True)
    subordinate_ids: Mapped[Optional[str]] = mapped_column(Text, nullable=True)  # JSON array

    # Configuration
    model: Mapped[str] = mapped_column(String(100), default="claude-sonnet-5-5")
    temperature: Mapped[float] = mapped_column(default=0.3)
    max_tokens: Mapped[int] = mapped_column(default=4096)
    timeout: Mapped[int] = mapped_column(default=30)

    # Personality
    personality: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    system_prompt: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Status
    is_active: Mapped[bool] = mapped_column(default=True, index=True)
    last_active_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    # Timestamps
    created_at: Mapped[created_at]
    updated_at: Mapped[updated_at]

    def __repr__(self) -> str:
        return f"<Agent(id={self.agent_id}, role={self.role.value}, level={self.hierarchy_level})>"