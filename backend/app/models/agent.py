"""Agent, Office, and Desk models."""

import enum
from datetime import datetime
from typing import TYPE_CHECKING
from sqlalchemy import (
    String,
    Integer,
    Float,
    Boolean,
    DateTime,
    ForeignKey,
    Enum,
    Index,
    Text,
    JSON,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base

if TYPE_CHECKING:
    from app.models.portfolio import Portfolio
    from app.models.governance import Vote, Deliberation, PerformanceReview
    from app.models.trading import Order


class AgentRole(str, enum.Enum):
    """Agent roles in the investment office hierarchy."""

    CEO = "ceo"
    CIO = "cio"
    CRO = "cro"
    CCO = "cco"
    PM_EQUITY = "pm_equity"
    PM_FIXED_INCOME = "pm_fixed_income"
    PM_QUANT = "pm_quant"
    ANALYST_FUNDAMENTAL = "analyst_fundamental"
    ANALYST_TECHNICAL = "analyst_technical"
    ANALYST_MACRO = "analyst_macro"
    TRADER_EXECUTION = "trader_execution"
    RISK_ANALYST = "risk_analyst"
    COMPLIANCE_OFFICER = "compliance_officer"


class AgentStatus(str, enum.Enum):
    """Agent operational status."""

    ACTIVE = "active"
    IDLE = "idle"
    THINKING = "thinking"
    VOTING = "voting"
    OFFLINE = "offline"


class AgentOffice(Base):
    """Office model representing a physical/logical office."""

    __tablename__ = "agent_offices"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    floor: Mapped[int] = mapped_column(Integer, default=1)
    capacity: Mapped[int] = mapped_column(Integer, default=10)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    desks: Mapped[list["AgentDesk"]] = relationship("AgentDesk", back_populates="office", cascade="all, delete-orphan")
    agents: Mapped[list["Agent"]] = relationship("Agent", back_populates="office")

    # Indexes
    __table_args__ = (
        Index("ix_agent_offices_name", "name"),
    )


class AgentDesk(Base):
    """Desk model representing a specific desk within an office."""

    __tablename__ = "agent_desks"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    office_id: Mapped[int] = mapped_column(Integer, ForeignKey("agent_offices.id", ondelete="CASCADE"), nullable=False)
    desk_number: Mapped[str] = mapped_column(String(20), nullable=False)
    position: Mapped[str | None] = mapped_column(String(50), nullable=True)  # e.g., "A1", "B2"
    equipment: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    is_occupied: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    office: Mapped["AgentOffice"] = relationship("AgentOffice", back_populates="desks")
    agent: Mapped["Agent | None"] = relationship("Agent", back_populates="desk", uselist=False)

    # Indexes
    __table_args__ = (
        Index("ix_agent_desks_office_id", "office_id"),
        Index("ix_agent_desks_desk_number", "desk_number"),
    )


class Agent(Base):
    """Agent model representing an AI agent in the investment office."""

    __tablename__ = "agents"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    agent_id: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    role: Mapped[AgentRole] = mapped_column(Enum(AgentRole), nullable=False)
    office_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("agent_offices.id", ondelete="SET NULL"), nullable=True)
    desk_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("agent_desks.id", ondelete="SET NULL"), nullable=True)

    # Hierarchy
    reports_to_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("agents.id", ondelete="SET NULL"), nullable=True)
    level: Mapped[int] = mapped_column(Integer, default=0)  # 0 = top level (CEO)

    # Voting & Decision Making
    voting_weight: Mapped[float] = mapped_column(Float, default=1.0)
    veto_power: Mapped[bool] = mapped_column(Boolean, default=False)
    can_initiate_vote: Mapped[bool] = mapped_column(Boolean, default=True)

    # Personality & Configuration
    personality_traits: Mapped[list[str]] = mapped_column(JSON, default=list)
    risk_tolerance: Mapped[float] = mapped_column(Float, default=0.5)
    investment_horizon_days: Mapped[int] = mapped_column(Integer, default=365)
    preferred_sectors: Mapped[list[str]] = mapped_column(JSON, default=list)
    config: Mapped[dict] = mapped_column(JSON, default=dict)

    # Status & Performance
    status: Mapped[AgentStatus] = mapped_column(Enum(AgentStatus), default=AgentStatus.IDLE)
    current_task: Mapped[str | None] = mapped_column(Text, nullable=True)
    last_activity: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    performance_score: Mapped[float] = mapped_column(Float, default=50.0)
    total_decisions: Mapped[int] = mapped_column(Integer, default=0)
    correct_decisions: Mapped[int] = mapped_column(Integer, default=0)
    consecutive_losses: Mapped[int] = mapped_column(Integer, default=0)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    # Timestamps
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    hired_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    last_performance_review: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    # Relationships
    office: Mapped["AgentOffice | None"] = relationship("AgentOffice", back_populates="agents")
    desk: Mapped["AgentDesk | None"] = relationship("AgentDesk", back_populates="agent")
    reports_to: Mapped["Agent | None"] = relationship("Agent", remote_side=[id], backref="subordinates")
    votes: Mapped[list["Vote"]] = relationship("Vote", back_populates="agent", cascade="all, delete-orphan")
    deliberations: Mapped[list["Deliberation"]] = relationship(
        "Deliberation",
        foreign_keys="Deliberation.agent_id",
        back_populates="agent",
        cascade="all, delete-orphan"
    )
    deliberations_vetoed: Mapped[list["Deliberation"]] = relationship(
        "Deliberation",
        foreign_keys="Deliberation.veto_cast_by",
        back_populates="veto_agent"
    )
    performance_reviews: Mapped[list["PerformanceReview"]] = relationship(
        "PerformanceReview",
        foreign_keys="PerformanceReview.agent_id",
        back_populates="agent",
        cascade="all, delete-orphan"
    )
    performance_reviews_reviewed: Mapped[list["PerformanceReview"]] = relationship(
        "PerformanceReview",
        foreign_keys="PerformanceReview.reviewer_id",
        back_populates="reviewer"
    )
    orders: Mapped[list["Order"]] = relationship("Order", back_populates="agent", cascade="all, delete-orphan")

    # Indexes
    __table_args__ = (
        Index("ix_agents_agent_id", "agent_id"),
        Index("ix_agents_role_status", "role", "status"),
        Index("ix_agents_reports_to", "reports_to_id"),
        Index("ix_agents_office", "office_id"),
        Index("ix_agents_desk", "desk_id"),
        Index("ix_agents_performance", "performance_score"),
        Index("ix_agents_is_active", "is_active"),
    )


# Default agent configurations
DEFAULT_AGENTS = [
    {
        "agent_id": "ceo_001",
        "name": "Arjun Sharma",
        "role": AgentRole.CEO,
        "office": "Corner Office",
        "desk": "CEO-001",
        "voting_weight": 3.0,
        "veto_power": False,
        "personality_traits": ["visionary", "decisive", "long_term_thinker"],
        "risk_tolerance": 0.6,
        "level": 0,
    },
    {
        "agent_id": "cio_001",
        "name": "Priya Patel",
        "role": AgentRole.CIO,
        "office": "CIO Suite",
        "desk": "CIO-001",
        "voting_weight": 2.5,
        "veto_power": False,
        "personality_traits": ["analytical", "strategic", "data_driven"],
        "risk_tolerance": 0.5,
        "level": 1,
        "reports_to": "ceo_001",
    },
    {
        "agent_id": "cro_001",
        "name": "Rajesh Kumar",
        "role": AgentRole.CRO,
        "office": "Risk Management Office",
        "desk": "RISK-001",
        "voting_weight": 2.0,
        "veto_power": True,
        "personality_traits": ["cautious", "quantitative", "stress_tester"],
        "risk_tolerance": 0.2,
        "level": 1,
        "reports_to": "ceo_001",
    },
    {
        "agent_id": "cco_001",
        "name": "Sunita Reddy",
        "role": AgentRole.CCO,
        "office": "Compliance Office",
        "desk": "COMP-001",
        "voting_weight": 2.0,
        "veto_power": True,
        "personality_traits": ["rule_follower", "ethical", "detail_oriented"],
        "risk_tolerance": 0.1,
        "level": 1,
        "reports_to": "ceo_001",
    },
    {
        "agent_id": "pm_equity_001",
        "name": "Vikram Singh",
        "role": AgentRole.PM_EQUITY,
        "office": "Equity Portfolio Management",
        "desk": "EQ-PM-001",
        "voting_weight": 1.5,
        "veto_power": False,
        "personality_traits": ["growth_oriented", "sector_expert", "conviction_investor"],
        "risk_tolerance": 0.65,
        "level": 2,
        "reports_to": "cio_001",
        "preferred_sectors": ["Technology", "Financial Services", "Consumer"],
    },
    {
        "agent_id": "pm_fixed_income_001",
        "name": "Anjali Mehta",
        "role": AgentRole.PM_FIXED_INCOME,
        "office": "Fixed Income Portfolio Management",
        "desk": "FI-PM-001",
        "voting_weight": 1.5,
        "veto_power": False,
        "personality_traits": ["yield_focused", "duration_manager", "credit_analyst"],
        "risk_tolerance": 0.3,
        "level": 2,
        "reports_to": "cio_001",
        "preferred_sectors": ["Government Bonds", "Corporate Bonds", "Money Market"],
    },
    {
        "agent_id": "pm_quant_001",
        "name": "Rohit Agarwal",
        "role": AgentRole.PM_QUANT,
        "office": "Quantitative Strategies",
        "desk": "QUANT-001",
        "voting_weight": 1.5,
        "veto_power": False,
        "personality_traits": ["systematic", "model_driven", "backtest_obsessed"],
        "risk_tolerance": 0.55,
        "level": 2,
        "reports_to": "cio_001",
    },
    {
        "agent_id": "analyst_fundamental_001",
        "name": "Deepika Nair",
        "role": AgentRole.ANALYST_FUNDAMENTAL,
        "office": "Fundamental Research",
        "desk": "FUND-ANL-001",
        "voting_weight": 1.2,
        "veto_power": False,
        "personality_traits": ["deep_diver", "valuation_focused", "long_term"],
        "risk_tolerance": 0.5,
        "level": 3,
        "reports_to": "pm_equity_001",
    },
    {
        "agent_id": "analyst_technical_001",
        "name": "Karan Malhotra",
        "role": AgentRole.ANALYST_TECHNICAL,
        "office": "Technical Analysis",
        "desk": "TECH-ANL-001",
        "voting_weight": 1.2,
        "veto_power": False,
        "personality_traits": ["chart_reader", "momentum_trader", "pattern_recognition"],
        "risk_tolerance": 0.7,
        "level": 3,
        "reports_to": "pm_equity_001",
    },
    {
        "agent_id": "analyst_macro_001",
        "name": "Meera Joshi",
        "role": AgentRole.ANALYST_MACRO,
        "office": "Macro Research",
        "desk": "MACRO-ANL-001",
        "voting_weight": 1.3,
        "veto_power": False,
        "personality_traits": ["big_picture", "policy_watcher", "intermarket_analyst"],
        "risk_tolerance": 0.45,
        "level": 3,
        "reports_to": "cio_001",
    },
    {
        "agent_id": "trader_execution_001",
        "name": "Amit Shah",
        "role": AgentRole.TRADER_EXECUTION,
        "office": "Trading Desk",
        "desk": "TRD-EXEC-001",
        "voting_weight": 1.0,
        "veto_power": False,
        "personality_traits": ["fast_executor", "cost_optimizer", "liquidity_seeker"],
        "risk_tolerance": 0.4,
        "level": 3,
        "reports_to": "pm_equity_001",
    },
    {
        "agent_id": "risk_analyst_001",
        "name": "Neha Gupta",
        "role": AgentRole.RISK_ANALYST,
        "office": "Risk Management Office",
        "desk": "RISK-ANL-001",
        "voting_weight": 1.3,
        "veto_power": False,
        "personality_traits": ["var_expert", "stress_tester", "correlation_watcher"],
        "risk_tolerance": 0.25,
        "level": 3,
        "reports_to": "cro_001",
    },
    {
        "agent_id": "compliance_officer_001",
        "name": "Sanjay Verma",
        "role": AgentRole.COMPLIANCE_OFFICER,
        "office": "Compliance Office",
        "desk": "COMP-OFF-001",
        "voting_weight": 1.3,
        "veto_power": True,
        "personality_traits": ["regulatory_expert", "audit_ready", "zero_tolerance"],
        "risk_tolerance": 0.1,
        "level": 3,
        "reports_to": "cco_001",
    },
]