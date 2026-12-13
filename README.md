# Investment Office

A personal investment research & paper trading system with multi-agent simulation that runs 24/7 locally. Simulates a full investment firm hierarchy (CEO, CFO, CTO, Risk Officer, Compliance, Research Analysts, Traders, Portfolio Manager) with chain of command, voting weights, and veto powers.

## Features

### Multi-Agent Investment Office
- **13 Specialized Agents** with hierarchical decision-making
- **Chain of Command**: CEO → C-Level → Department Heads → Analysts
- **Voting System**: Weighted voting with veto powers for risk/compliance
- **Escalation**: Decisions can be escalated up the chain
- **Message Passing**: Inter-agent communication with priority queues

### Data Sources (All Free/Legal)
- **Yahoo Finance** - Equities, ETFs, indices, fundamentals
- **NSE/BSE** - Indian market data, option chains
- **Alpha Vantage** - Forex, crypto, macro indicators
- **NewsAPI** - Financial news with sentiment analysis
- **RBI/SEBI** - Regulatory data, circulars

### Paper Trading Engine
- Realistic Indian market cost structure (STT, stamp duty, GST, SEBI fees)
- Order slicing algorithms (TWAP, VWAP, POV, IS)
- Slippage modeling with spread and market impact
- Portfolio-level risk management (VaR, position limits, concentration)

### Compliance (RBI/SEBI)
- Position limit enforcement
- Insider trading window checks
- Disclosure threshold monitoring (2%, 5%)
- Audit trail for all decisions and trades

### 24/7 Operation
- APScheduler with market hours awareness
- Pre-market (9:00-9:15), Market (9:15-15:30), Post-market (15:30-16:00)
- Automated data fetching, risk checks, agent deliberation cycles

### Interfaces
- **FastAPI Web Dashboard** - REST API + WebSocket real-time updates
- **Telegram Bot** - Commands for portfolio, positions, orders, agents, research, market

## Architecture

```
investment-office/
├── config/
│   ├── .env.example          # Environment variables template
│   ├── agents.yaml           # Agent hierarchy & personalities
│   ├── data_sources.yaml     # API endpoints & rate limits
│   └── trading_rules.yaml    # Trading parameters & compliance
├── scripts/
│   ├── init_db.py            # Database initialization
│   ├── run_office.py         # Full system (web + bot + scheduler)
│   └── run_bot.py            # Telegram bot only
├── src/
│   ├── config/settings.py    # Pydantic Settings with YAML override
│   ├── models/               # 15 SQLAlchemy 2.0 models
│   ├── agents/               # Base + 8 concrete agents
│   ├── data/
│   │   ├── providers/        # 4 data providers
│   │   └── repository.py     # Repository pattern
│   ├── trading/              # Paper trading engine
│   ├── web/                  # FastAPI + WebSocket
│   ├── bot/                  # Telegram bot
│   └── scheduler/            # 24/7 task scheduler
└── tests/
```

## Quick Start

### Prerequisites
- Python 3.11+
- Telegram Bot Token (from @BotFather)
- Optional: Alpha Vantage API key, NewsAPI key

### Installation

```bash
# Clone and enter directory
cd investment-office

# Create virtual environment
python -m venv venv
venv\Scripts\activate  # Windows

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp config/.env.example .env
# Edit .env with your API keys and Telegram credentials

# Initialize database
python scripts/init_db.py

# Run full system (web dashboard + bot + scheduler)
python scripts/run_office.py

# Or run just the bot
python scripts/run_bot.py
```

### Configuration

Edit `.env` with your credentials:
```bash
# Required
TELEGRAM_BOT_TOKEN=your_bot_token
TELEGRAM_CHAT_ID=your_chat_id

# Optional (free tiers available)
ALPHA_VANTAGE_API_KEY=your_key
NEWSAPI_KEY=your_key
```

### Access Points
- **Web Dashboard**: http://localhost:8000
- **API Docs**: http://localhost:8000/docs
- **Telegram**: Message your bot with `/start`

## Agent Hierarchy

| Agent | Role | Weight | Veto | Reports To |
|-------|------|--------|------|------------|
| CEO | Chief Executive Officer | 3.0 | ✅ | — |
| CFO | Chief Financial Officer | 2.5 | ❌ | CEO |
| CTO | Chief Technology Officer | 1.5 | ❌ | CEO |
| Risk Officer | Risk Management | 2.0 | ✅ | CFO |
| Compliance Officer | RBI/SEBI Compliance | 2.0 | ✅ | CEO |
| Head of Research | Research Coordination | 1.5 | ❌ | CEO |
| Fundamental Analyst | Financial Analysis | 1.0 | ❌ | Head of Research |
| Technical Analyst | Chart/Indicator Analysis | 1.0 | ❌ | Head of Research |
| Macro Analyst | Economic/Policy Analysis | 1.0 | ❌ | Head of Research |
| Head of Trading | Execution Coordination | 2.0 | ❌ | CEO |
| Execution Trader | Order Placement | 1.0 | ❌ | Head of Trading |
| Portfolio Manager | Position Management | 1.5 | ❌ | Head of Trading |

## Trading Costs (Indian Markets)

| Charge | Rate |
|--------|------|
| STT (Delivery) | 0.1% |
| STT (Intraday) | 0.025% |
| STT (F&O) | 0.01-0.05% |
| Exchange Transaction | 0.00325% |
| SEBI Turnover Fee | ₹10/crore |
| Stamp Duty | 0.015% (delivery) |
| GST | 18% on brokerage + transaction |
| Brokerage | ₹0 (paper trading) |

## API Endpoints

### Portfolio
- `GET /api/portfolio` - Portfolio summary
- `GET /api/portfolio/performance` - Performance metrics
- `GET /api/portfolio/history` - Historical snapshots

### Positions & Orders
- `GET /api/positions` - Open positions
- `GET /api/orders` - Pending orders
- `GET /api/trades` - Trade history

### Agents
- `GET /api/agents` - All agents
- `GET /api/agents/decisions` - Agent decisions
- `GET /api/agents/messages` - Inter-agent messages

### Research & Market
- `GET /api/research/reports` - Research reports
- `GET /api/market/quotes` - Market quotes
- `GET /api/market/news` - Financial news
- `GET /api/market/macro` - Macro indicators

### WebSocket Events
- `portfolio_update` - Portfolio value changes
- `position_update` - Position P&L changes
- `order_update` - Order status changes
- `trade_executed` - Trade fills
- `agent_decision` - New agent decisions
- `market_quote` - Real-time quotes
- `news_alert` - Breaking news
- `risk_alert` - Risk limit breaches

## Telegram Commands

| Command | Description |
|---------|-------------|
| `/start` | Welcome message |
| `/help` | Show help |
| `/portfolio` | Portfolio summary |
| `/positions` | Open positions |
| `/orders` | Pending orders |
| `/trades` | Recent trades |
| `/agents` | Agent status & decisions |
| `/research` | Research reports |
| `/market` | Market data & news |
| `/settings` | Bot settings |

## Development

### Run Tests
```bash
pytest tests/ -v --cov=src --cov-report=term-missing
```

### Code Quality
```bash
# Format
black src/ scripts/
isort src/ scripts/

# Lint
ruff check src/ scripts/

# Type check
mypy src/
```

### Database Migrations
```bash
# Create migration
alembic revision --autogenerate -m "description"

# Apply migrations
alembic upgrade head
```

## Project Structure Details

### Models (15 tables)
- **Symbol** - Instruments (equity, F&O, ETF)
- **Quote** - Market quotes (LTP, OHLCV, bid/ask)
- **Fundamental** - Financial statements, ratios, valuations
- **Position** - Open/closed positions with P&L
- **Order** - Order management with slicing
- **Trade** - Executed trades with costs
- **PortfolioSnapshot** - Daily portfolio snapshots
- **AgentDecision** - All agent decisions with rationale
- **AgentMessage** - Inter-agent communication
- **Agent** - Agent configurations
- **ResearchReport** - Published research
- **NewsItem** - Financial news with sentiment
- **MacroIndicator** - Economic indicators
- **AuditLog** - Complete audit trail
- **Strategy** - Strategy configurations

### Data Providers
All providers implement async interfaces with:
- Rate limiting (asyncio-throttle)
- Retry with exponential backoff (tenacity)
- Error handling and fallbacks

### Scheduler Tasks
- **1 min (market hours)**: Quotes, positions P&L, risk limits
- **5 min (market hours)**: Option chains, risk checks
- **30 min**: News fetching
- **1 hour**: Fundamentals
- **Daily (7 AM)**: Agent deliberation cycle
- **Daily (4 PM)**: Portfolio snapshot
- **Weekly (Friday)**: Rebalance check, performance review

## Security

- No hardcoded secrets (uses `.env`)
- All API keys in environment variables
- SQLite with WAL mode for concurrency
- Audit logging for all financial decisions
- Input validation at all boundaries

## License

Personal use only. Not for public distribution.

---

Built with Python, FastAPI, SQLAlchemy 2.0, APScheduler, python-telegram-bot

build with love
