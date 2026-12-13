"""Database initialization script."""

import asyncio
import logging
import sys
from pathlib import Path

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy import text

from config.settings import get_settings
from models.base import Base
from models import (
    Symbol, Quote, Fundamental, Position, Order, Trade,
    PortfolioSnapshot, AgentDecision, AgentMessage, AgentModel,
    ResearchReport, NewsItem, MacroIndicator, AuditLog, Strategy
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


async def init_database() -> None:
    """Initialize the database with all tables."""
    settings = get_settings()

    # Ensure data directory exists
    db_path = Path(settings.database.url.replace("sqlite:///", ""))
    db_path.parent.mkdir(parents=True, exist_ok=True)

    # Create engine
    engine = create_async_engine(settings.database.url, echo=settings.database.echo)

    async with engine.begin() as conn:
        # Create all tables
        await conn.run_sync(Base.metadata.create_all)
        logger.info("All tables created successfully")

        # Create indexes for better performance
        await create_custom_indexes(conn)

    # Insert default agents
    await insert_default_agents(engine)

    # Insert default strategies
    await insert_default_strategies(engine)

    # Insert sample symbols (NIFTY 50)
    await insert_sample_symbols(engine)

    await engine.dispose()
    logger.info("Database initialization complete")


async def create_custom_indexes(conn) -> None:
    """Create additional custom indexes."""
    indexes = [
        # Quotes
        "CREATE INDEX IF NOT EXISTS ix_quotes_symbol_time_desc ON quotes (symbol_id, timestamp DESC)",
        "CREATE INDEX IF NOT EXISTS ix_quotes_latest ON quotes (symbol_id, quote_type, timestamp DESC)",

        # Positions
        "CREATE INDEX IF NOT EXISTS ix_positions_portfolio_open ON positions (portfolio_id, status) WHERE status = 'open'",

        # Orders
        "CREATE INDEX IF NOT EXISTS ix_orders_portfolio_active ON orders (portfolio_id, status) WHERE status IN ('pending', 'open', 'partial')",

        # Trades
        "CREATE INDEX IF NOT EXISTS ix_trades_portfolio_date ON trades (portfolio_id, executed_at DESC)",

        # Agent decisions
        "CREATE INDEX IF NOT EXISTS ix_agent_decisions_agent_status ON agent_decisions (agent_id, status)",
        "CREATE INDEX IF NOT EXISTS ix_agent_decisions_type_date ON agent_decisions (decision_type, created_at DESC)",

        # News
        "CREATE INDEX IF NOT EXISTS ix_news_published_sentiment ON news_items (published_at DESC, sentiment)",

        # Macro
        "CREATE INDEX IF NOT EXISTS ix_macro_country_category ON macro_indicators (country, category)",
    ]

    for idx_sql in indexes:
        try:
            await conn.execute(text(idx_sql))
        except Exception as e:
            logger.warning(f"Index creation skipped: {e}")

    logger.info("Custom indexes created")


async def insert_default_agents(engine) -> None:
    """Insert default agent configurations."""
    from sqlalchemy.ext.asyncio import AsyncSession
    from models.agent import Agent, AgentRole, HierarchyLevel

# Backend AgentRole enum values (must match backend/app/models/agent.py):
# CEO, CIO, CRO, CCO, PM_EQUITY, PM_FIXED_INCOME, PM_QUANT,
# ANALYST_FUNDAMENTAL, ANALYST_TECHNICAL, ANALYST_MACRO,
# TRADER_EXECUTION, RISK_ANALYST, COMPLIANCE_OFFICER

    agents_data = [
        {
            "agent_id": "ceo",
            "name": "Chief Executive Officer",
            "role": AgentRole.CEO,
            "hierarchy_level": HierarchyLevel.CEO,
            "voting_weight": 3.0,
            "veto_power": True,
            "supervisor_id": None,
            "personality": "Strategic, decisive, long-term focused. Makes final calls on all major decisions.",
            "system_prompt": "You are the CEO of a personal investment office. You have final authority on all decisions. Consider strategic direction, capital allocation, and risk posture.",
        },
        {
            "agent_id": "cio",
            "name": "Chief Investment Officer",
            "role": AgentRole.CIO,
            "hierarchy_level": HierarchyLevel.C_LEVEL,
            "voting_weight": 2.5,
            "veto_power": False,
            "supervisor_id": "ceo",
            "personality": "Analytical, strategic, data-driven. Manages investment strategy and portfolio construction.",
            "system_prompt": "You are the CIO. Manage investment strategy, portfolio construction, and capital allocation. Report to CEO.",
        },
        {
            "agent_id": "cro",
            "name": "Chief Risk Officer",
            "role": AgentRole.CRO,
            "hierarchy_level": HierarchyLevel.C_LEVEL,
            "voting_weight": 2.0,
            "veto_power": True,
            "supervisor_id": "ceo",
            "personality": "Conservative, quantitative, vigilant. Protects capital through rigorous risk management.",
            "system_prompt": "You are the CRO. Monitor VaR, position limits, stress tests, and concentration risk. Veto power on risk grounds.",
        },
        {
            "agent_id": "cco",
            "name": "Chief Compliance Officer",
            "role": AgentRole.CCO,
            "hierarchy_level": HierarchyLevel.C_LEVEL,
            "voting_weight": 2.0,
            "veto_power": True,
            "supervisor_id": "ceo",
            "personality": "Rule-following, meticulous, regulatory expert. Ensures RBI/SEBI compliance.",
            "system_prompt": "You are the CCO. Check all trades for regulatory compliance. Veto power on compliance grounds.",
        },
        {
            "agent_id": "pm_equity",
            "name": "Portfolio Manager - Equity",
            "role": AgentRole.PM_EQUITY,
            "hierarchy_level": HierarchyLevel.DEPARTMENT_HEAD,
            "voting_weight": 1.5,
            "veto_power": False,
            "supervisor_id": "cio",
            "personality": "Growth-oriented, sector expert, conviction investor. Manages equity portfolio.",
            "system_prompt": "You are a Portfolio Manager for Equity. Manage equity positions, sector allocation, and stock selection.",
        },
        {
            "agent_id": "pm_fixed_income",
            "name": "Portfolio Manager - Fixed Income",
            "role": AgentRole.PM_FIXED_INCOME,
            "hierarchy_level": HierarchyLevel.DEPARTMENT_HEAD,
            "voting_weight": 1.5,
            "veto_power": False,
            "supervisor_id": "cio",
            "personality": "Yield-focused, duration manager, credit analyst. Manages fixed income portfolio.",
            "system_prompt": "You are a Portfolio Manager for Fixed Income. Manage bond positions, duration, and credit risk.",
        },
        {
            "agent_id": "pm_quant",
            "name": "Portfolio Manager - Quantitative",
            "role": AgentRole.PM_QUANT,
            "hierarchy_level": HierarchyLevel.DEPARTMENT_HEAD,
            "voting_weight": 1.5,
            "veto_power": False,
            "supervisor_id": "cio",
            "personality": "Systematic, model-driven, backtest-obsessed. Manages quantitative strategies.",
            "system_prompt": "You are a Portfolio Manager for Quantitative Strategies. Develop and manage systematic trading models.",
        },
        {
            "agent_id": "analyst_fundamental",
            "name": "Fundamental Analyst",
            "role": AgentRole.ANALYST_FUNDAMENTAL,
            "hierarchy_level": HierarchyLevel.ANALYST,
            "voting_weight": 1.0,
            "veto_power": False,
            "supervisor_id": "pm_equity",
            "personality": "Deep-dive, valuation-focused, long-term. Analyzes financial statements and business quality.",
            "system_prompt": "You are a Fundamental Analyst. Analyze financial statements, valuation, and business quality.",
        },
        {
            "agent_id": "analyst_technical",
            "name": "Technical Analyst",
            "role": AgentRole.ANALYST_TECHNICAL,
            "hierarchy_level": HierarchyLevel.ANALYST,
            "voting_weight": 1.0,
            "veto_power": False,
            "supervisor_id": "pm_equity",
            "personality": "Pattern-oriented, momentum-aware, timing-focused. Charts and indicators expert.",
            "system_prompt": "You are a Technical Analyst. Analyze charts, patterns, indicators, and market structure.",
        },
        {
            "agent_id": "analyst_macro",
            "name": "Macro Analyst",
            "role": AgentRole.ANALYST_MACRO,
            "hierarchy_level": HierarchyLevel.ANALYST,
            "voting_weight": 1.0,
            "veto_power": False,
            "supervisor_id": "cio",
            "personality": "Big-picture, policy-aware, regime-focused. Economic cycles and thematic trends.",
            "system_prompt": "You are a Macro Analyst. Analyze economic indicators, policy, and macro themes.",
        },
        {
            "agent_id": "trader_execution",
            "name": "Execution Trader",
            "role": AgentRole.TRADER_EXECUTION,
            "hierarchy_level": HierarchyLevel.ANALYST,
            "voting_weight": 1.0,
            "veto_power": False,
            "supervisor_id": "pm_equity",
            "personality": "Precise, patient, market-savvy. Minimizes market impact and slippage.",
            "system_prompt": "You are an Execution Trader. Place orders, manage fills, minimize slippage.",
        },
        {
            "agent_id": "risk_analyst",
            "name": "Risk Analyst",
            "role": AgentRole.RISK_ANALYST,
            "hierarchy_level": HierarchyLevel.ANALYST,
            "voting_weight": 1.3,
            "veto_power": False,
            "supervisor_id": "cro",
            "personality": "VaR expert, stress tester, correlation watcher. Supports risk management.",
            "system_prompt": "You are a Risk Analyst. Monitor VaR, stress tests, position limits, and correlation risk.",
        },
        {
            "agent_id": "compliance_officer",
            "name": "Compliance Officer",
            "role": AgentRole.COMPLIANCE_OFFICER,
            "hierarchy_level": HierarchyLevel.ANALYST,
            "voting_weight": 1.3,
            "veto_power": True,
            "supervisor_id": "cco",
            "personality": "Regulatory expert, audit-ready, zero-tolerance. Ensures compliance.",
            "system_prompt": "You are a Compliance Officer. Check all trades for regulatory compliance. Veto power on compliance grounds.",
        },
    ]

    async with AsyncSession(engine) as session:
        for agent_data in agents_data:
            # Check if already exists
            from sqlalchemy import select
            result = await session.execute(
                select(Agent).where(Agent.agent_id == agent_data["agent_id"])
            )
            if not result.scalar_one_or_none():
                agent = Agent(**agent_data)
                session.add(agent)

        await session.commit()
        logger.info(f"Inserted {len(agents_data)} default agents")


async def insert_default_strategies(engine) -> None:
    """Insert default strategy configurations."""
    from sqlalchemy.ext.asyncio import AsyncSession
    from models.strategy import Strategy, StrategyType, StrategyStatus
    from decimal import Decimal

    strategies_data = [
        {
            "name": "Core Fundamental",
            "strategy_type": StrategyType.CORE_FUNDAMENTAL,
            "status": StrategyStatus.ACTIVE,
            "allocation_pct": Decimal("0.50"),
            "max_positions": 15,
            "min_holding_days": 180,
            "max_position_size": Decimal("0.10"),
            "max_sector_exposure": Decimal("0.30"),
            "stop_loss_pct": Decimal("0.08"),
            "description": "Long-term fundamental holdings (6-24 months)",
            "benchmark": "NIFTY 50",
        },
        {
            "name": "Tactical Momentum",
            "strategy_type": StrategyType.TACTICAL_MOMENTUM,
            "status": StrategyStatus.ACTIVE,
            "allocation_pct": Decimal("0.25"),
            "max_positions": 10,
            "min_holding_days": 20,
            "max_position_size": Decimal("0.08"),
            "max_sector_exposure": Decimal("0.25"),
            "stop_loss_pct": Decimal("0.06"),
            "description": "Medium-term momentum/trend (1-6 months)",
            "benchmark": "NIFTY 500",
        },
        {
            "name": "Event Driven",
            "strategy_type": StrategyType.EVENT_DRIVEN,
            "status": StrategyStatus.ACTIVE,
            "allocation_pct": Decimal("0.15"),
            "max_positions": 5,
            "min_holding_days": 1,
            "max_position_size": Decimal("0.05"),
            "max_sector_exposure": Decimal("0.20"),
            "stop_loss_pct": Decimal("0.05"),
            "description": "Earnings, corporate actions, policy events (1-30 days)",
            "benchmark": "NIFTY 50",
        },
        {
            "name": "Macro Thematic",
            "strategy_type": StrategyType.MACRO_THEMATIC,
            "status": StrategyStatus.ACTIVE,
            "allocation_pct": Decimal("0.10"),
            "max_positions": 5,
            "min_holding_days": 90,
            "max_position_size": Decimal("0.08"),
            "max_sector_exposure": Decimal("0.30"),
            "stop_loss_pct": Decimal("0.10"),
            "description": "Macro themes - rate cycles, commodity, currency (3-12 months)",
            "benchmark": "NIFTY 50",
        },
    ]

    async with AsyncSession(engine) as session:
        from sqlalchemy import select
        for strat_data in strategies_data:
            result = await session.execute(
                select(Strategy).where(Strategy.name == strat_data["name"])
            )
            if not result.scalar_one_or_none():
                strategy = Strategy(**strat_data)
                session.add(strategy)

        await session.commit()
        logger.info(f"Inserted {len(strategies_data)} default strategies")


async def insert_sample_symbols(engine) -> None:
    """Insert sample NIFTY 50 symbols."""
    from sqlalchemy.ext.asyncio import AsyncSession
    from models.symbol import Symbol, InstrumentType, Exchange

    nifty50 = [
        ("RELIANCE", "Reliance Industries Ltd", "Energy", "Oil & Gas"),
        ("TCS", "Tata Consultancy Services Ltd", "Technology", "IT Services"),
        ("HDFCBANK", "HDFC Bank Ltd", "Financial Services", "Banking"),
        ("ICICIBANK", "ICICI Bank Ltd", "Financial Services", "Banking"),
        ("HINDUNILVR", "Hindustan Unilever Ltd", "Consumer Goods", "Personal Care"),
        ("INFY", "Infosys Ltd", "Technology", "IT Services"),
        ("ITC", "ITC Ltd", "Consumer Goods", "Tobacco"),
        ("SBIN", "State Bank of India", "Financial Services", "Banking"),
        ("BHARTIARTL", "Bharti Airtel Ltd", "Telecommunications", "Telecom"),
        ("KOTAKBANK", "Kotak Mahindra Bank Ltd", "Financial Services", "Banking"),
        ("LT", "Larsen & Toubro Ltd", "Construction", "Infrastructure"),
        ("ASIANPAINT", "Asian Paints Ltd", "Consumer Goods", "Paints"),
        ("AXISBANK", "Axis Bank Ltd", "Financial Services", "Banking"),
        ("MARUTI", "Maruti Suzuki India Ltd", "Automobile", "Passenger Vehicles"),
        ("SUNPHARMA", "Sun Pharmaceutical Industries Ltd", "Healthcare", "Pharmaceuticals"),
        ("TITAN", "Titan Company Ltd", "Consumer Goods", "Jewellery"),
        ("BAJFINANCE", "Bajaj Finance Ltd", "Financial Services", "NBFC"),
        ("HCLTECH", "HCL Technologies Ltd", "Technology", "IT Services"),
        ("ULTRACEMCO", "UltraTech Cement Ltd", "Construction Materials", "Cement"),
        ("NESTLEIND", "Nestle India Ltd", "Consumer Goods", "Food & Beverages"),
        ("WIPRO", "Wipro Ltd", "Technology", "IT Services"),
        ("POWERGRID", "Power Grid Corporation of India Ltd", "Utilities", "Power"),
        ("NTPC", "NTPC Ltd", "Utilities", "Power"),
        ("TECHM", "Tech Mahindra Ltd", "Technology", "IT Services"),
        ("TATAMOTORS", "Tata Motors Ltd", "Automobile", "Commercial Vehicles"),
        ("BAJAJFINSV", "Bajaj Finserv Ltd", "Financial Services", "Insurance"),
        ("ONGC", "Oil and Natural Gas Corporation Ltd", "Energy", "Oil & Gas"),
        ("COALINDIA", "Coal India Ltd", "Energy", "Mining"),
        ("GRASIM", "Grasim Industries Ltd", "Construction Materials", "Cement"),
        ("ADANIENT", "Adani Enterprises Ltd", "Conglomerate", "Diversified"),
        ("ADANIPORTS", "Adani Ports and Special Economic Zone Ltd", "Services", "Ports"),
        ("JSWSTEEL", "JSW Steel Ltd", "Metals", "Steel"),
        ("TATASTEEL", "Tata Steel Ltd", "Metals", "Steel"),
        ("HINDALCO", "Hindalco Industries Ltd", "Metals", "Aluminium"),
        ("INDUSINDBK", "IndusInd Bank Ltd", "Financial Services", "Banking"),
        ("CIPLA", "Cipla Ltd", "Healthcare", "Pharmaceuticals"),
        ("DRREDDY", "Dr. Reddy's Laboratories Ltd", "Healthcare", "Pharmaceuticals"),
        ("EICHERMOT", "Eicher Motors Ltd", "Automobile", "Two Wheelers"),
        ("HEROMOTOCO", "Hero MotoCorp Ltd", "Automobile", "Two Wheelers"),
        ("BPCL", "Bharat Petroleum Corporation Ltd", "Energy", "Oil & Gas"),
        ("TATACONSUM", "Tata Consumer Products Ltd", "Consumer Goods", "Food & Beverages"),
        ("DIVISLAB", "Divi's Laboratories Ltd", "Healthcare", "Pharmaceuticals"),
        ("APOLLOHOSP", "Apollo Hospitals Enterprise Ltd", "Healthcare", "Hospitals"),
        ("SBILIFE", "SBI Life Insurance Company Ltd", "Financial Services", "Insurance"),
        ("HDFCLIFE", "HDFC Life Insurance Company Ltd", "Financial Services", "Insurance"),
        ("BRITANNIA", "Britannia Industries Ltd", "Consumer Goods", "Food & Beverages"),
        ("UPL", "UPL Ltd", "Chemicals", "Agrochemicals"),
    ]

    async with AsyncSession(engine) as session:
        from sqlalchemy import select
        for i, (sym, name, sector, industry) in enumerate(nifty50):
            result = await session.execute(
                select(Symbol).where(
                    Symbol.symbol == sym,
                    Symbol.exchange == Exchange.NSE
                )
            )
            if not result.scalar_one_or_none():
                symbol = Symbol(
                    symbol=sym,
                    exchange=Exchange.NSE,
                    instrument_type=InstrumentType.EQUITY,
                    name=name,
                    sector=sector,
                    industry=industry,
                    is_active=True,
                    is_tradable=True,
                    lot_size=1,
                    tick_size=0.05,
                )
                session.add(symbol)

        await session.commit()
        logger.info(f"Inserted {len(nifty50)} NIFTY 50 symbols")


if __name__ == "__main__":
    asyncio.run(init_database())