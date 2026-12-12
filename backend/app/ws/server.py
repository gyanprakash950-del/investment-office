"""WebSocket server for real-time updates."""

import logging
from typing import Dict, Set, Any
from fastapi import WebSocket, WebSocketDisconnect
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db as get_db_session
from app.services.agent_manager import AgentManager
from app.services.portfolio import PortfolioService
from app.services.trading import TradingService
from app.services.market_data import MarketDataService
from app.services.governance import GovernanceService

logger = logging.getLogger(__name__)


class ConnectionManager:
    """Manage WebSocket connections."""

    def __init__(self):
        # channel -> set of connections
        self.active_connections: Dict[str, Set[WebSocket]] = {}
        # connection -> metadata
        self.connection_metadata: Dict[WebSocket, Dict[str, Any]] = {}

    async def connect(self, websocket: WebSocket, channels: list[str] = None):
        """Accept connection and subscribe to channels."""
        await websocket.accept()
        channels = channels or ["general"]

        for channel in channels:
            if channel not in self.active_connections:
                self.active_connections[channel] = set()
            self.active_connections[channel].add(websocket)

        self.connection_metadata[websocket] = {
            "channels": channels,
            "connected_at": __import__("datetime").datetime.utcnow(),
        }
        logger.info(f"WebSocket connected to channels: {channels}")

    def disconnect(self, websocket: WebSocket):
        """Remove connection from all channels."""
        metadata = self.connection_metadata.get(websocket, {})
        channels = metadata.get("channels", [])

        for channel in channels:
            if channel in self.active_connections:
                self.active_connections[channel].discard(websocket)
                if not self.active_connections[channel]:
                    del self.active_connections[channel]

        if websocket in self.connection_metadata:
            del self.connection_metadata[websocket]
        logger.info(f"WebSocket disconnected from channels: {channels}")

    async def send_personal_message(self, message: dict, websocket: WebSocket):
        """Send message to specific connection."""
        try:
            await websocket.send_json(message)
        except Exception as e:
            logger.error(f"Error sending personal message: {e}")

    async def broadcast(self, channel: str, message: dict):
        """Broadcast message to all connections in a channel."""
        if channel not in self.active_connections:
            return

        dead_connections = set()
        for connection in self.active_connections[channel]:
            try:
                await connection.send_json(message)
            except Exception as e:
                logger.error(f"Error broadcasting to connection: {e}")
                dead_connections.add(connection)

        # Clean up dead connections
        for conn in dead_connections:
            self.disconnect(conn)

    async def broadcast_to_all(self, message: dict):
        """Broadcast to all connections across all channels."""
        for channel in self.active_connections:
            await self.broadcast(channel, message)

    def get_connection_count(self, channel: str = None) -> int:
        """Get number of active connections."""
        if channel:
            return len(self.active_connections.get(channel, set()))
        total = 0
        for conns in self.active_connections.values():
            total += len(conns)
        return total


manager = ConnectionManager()


class WSEventHandler:
    """Handle WebSocket events from clients."""

    def __init__(self, db: AsyncSession):
        self.db = db
        self.agent_manager = AgentManager(db)
        self.portfolio_service = PortfolioService(db)
        self.trading_service = TradingService(db)
        self.market_data_service = MarketDataService(db)
        self.governance_service = GovernanceService(db)

    async def handle_message(self, websocket: WebSocket, message: dict):
        """Route incoming message to handler."""
        event_type = message.get("type")
        payload = message.get("payload", {})

        handlers = {
            "subscribe": self.handle_subscribe,
            "unsubscribe": self.handle_unsubscribe,
            "ping": self.handle_ping,
            "get_agents": self.handle_get_agents,
            "get_portfolios": self.handle_get_portfolios,
            "get_market_data": self.handle_get_market_data,
            "get_orders": self.handle_get_orders,
            "get_signals": self.handle_get_signals,
            "get_deliberations": self.handle_get_deliberations,
            "cast_vote": self.handle_cast_vote,
        }

        handler = handlers.get(event_type)
        if handler:
            await handler(websocket, payload)
        else:
            await manager.send_personal_message(
                {"type": "error", "message": f"Unknown event type: {event_type}"},
                websocket
            )

    async def handle_subscribe(self, websocket: WebSocket, payload: dict):
        """Handle channel subscription."""
        channels = payload.get("channels", [])
        for channel in channels:
            if channel not in manager.active_connections:
                manager.active_connections[channel] = set()
            manager.active_connections[channel].add(websocket)

        # Update metadata
        if websocket in manager.connection_metadata:
            current = manager.connection_metadata[websocket].get("channels", [])
            manager.connection_metadata[websocket]["channels"] = list(set(current + channels))

        await manager.send_personal_message(
            {"type": "subscribed", "channels": channels},
            websocket
        )

    async def handle_unsubscribe(self, websocket: WebSocket, payload: dict):
        """Handle channel unsubscription."""
        channels = payload.get("channels", [])
        for channel in channels:
            if channel in manager.active_connections:
                manager.active_connections[channel].discard(websocket)

        if websocket in manager.connection_metadata:
            current = manager.connection_metadata[websocket].get("channels", [])
            manager.connection_metadata[websocket]["channels"] = [
                c for c in current if c not in channels
            ]

        await manager.send_personal_message(
            {"type": "unsubscribed", "channels": channels},
            websocket
        )

    async def handle_ping(self, websocket: WebSocket, payload: dict):
        """Handle ping."""
        await manager.send_personal_message(
            {"type": "pong", "timestamp": __import__("datetime").datetime.utcnow().isoformat()},
            websocket
        )

    async def handle_get_agents(self, websocket: WebSocket, payload: dict):
        """Get agents list."""
        agents = await self.agent_manager.list_agents(limit=1000)
        await manager.send_personal_message(
            {
                "type": "agents",
                "payload": [
                    {
                        "id": a.id,
                        "agent_id": a.agent_id,
                        "name": a.name,
                        "role": a.role.value,
                        "office": a.office.name if a.office else None,
                        "desk": a.desk.desk_number if a.desk else None,
                        "status": a.status.value,
                        "voting_weight": a.voting_weight,
                        "veto_power": a.veto_power,
                        "performance_score": a.performance_score,
                    }
                    for a in agents
                ],
            },
            websocket
        )

    async def handle_get_portfolios(self, websocket: WebSocket, payload: dict):
        """Get portfolios list."""
        portfolios = await self.portfolio_service.list_portfolios(limit=1000)
        await manager.send_personal_message(
            {
                "type": "portfolios",
                "payload": [
                    {
                        "id": p.id,
                        "name": p.name,
                        "total_value": float(p.total_value),
                        "cash_balance": float(p.cash_balance),
                        "total_pnl": float(p.total_pnl),
                        "total_return_pct": p.total_return_pct,
                        "is_active": p.is_active,
                    }
                    for p in portfolios
                ],
            },
            websocket
        )

    async def handle_get_market_data(self, websocket: WebSocket, payload: dict):
        """Get market data for symbols."""
        symbols = payload.get("symbols", [])
        data = {}
        for symbol in symbols:
            quote = await self.market_data_service.get_latest_quote(symbol)
            if quote:
                data[symbol] = {
                    "symbol": quote.symbol,
                    "price": float(quote.close_price),
                    "change": float(quote.change),
                    "change_pct": float(quote.change_pct),
                    "volume": quote.volume,
                    "timestamp": quote.timestamp.isoformat(),
                }

        await manager.send_personal_message(
            {"type": "market_data", "payload": data},
            websocket
        )

    async def handle_get_orders(self, websocket: WebSocket, payload: dict):
        """Get orders list."""
        orders = await self.trading_service.list_orders(limit=100)
        await manager.send_personal_message(
            {
                "type": "orders",
                "payload": [
                    {
                        "id": o.id,
                        "order_id": o.order_id,
                        "symbol": o.symbol,
                        "side": o.side.value,
                        "quantity": float(o.quantity),
                        "filled_quantity": float(o.filled_quantity),
                        "price": float(o.price) if o.price else None,
                        "status": o.status.value,
                        "created_at": o.created_at.isoformat(),
                    }
                    for o in orders
                ],
            },
            websocket
        )

    async def handle_get_signals(self, websocket: WebSocket, payload: dict):
        """Get signals list."""
        # Would query database
        await manager.send_personal_message(
            {"type": "signals", "payload": []},
            websocket
        )

    async def handle_get_deliberations(self, websocket: WebSocket, payload: dict):
        """Get deliberations list."""
        deliberations = await self.governance_service.list_deliberations(limit=100)
        await manager.send_personal_message(
            {
                "type": "deliberations",
                "payload": [
                    {
                        "id": d.id,
                        "deliberation_id": d.deliberation_id,
                        "title": d.title,
                        "type": d.deliberation_type.value,
                        "status": d.status.value,
                        "agent": d.agent.name if d.agent else None,
                        "votes_for": float(d.votes_for_weight),
                        "votes_against": float(d.votes_against_weight),
                        "created_at": d.created_at.isoformat(),
                    }
                    for d in deliberations
                ],
            },
            websocket
        )

    async def handle_cast_vote(self, websocket: WebSocket, payload: dict):
        """Cast a vote via WebSocket."""
        from app.schemas.governance import VoteCreate
        from app.models.governance import VoteType

        try:
            vote_data = VoteCreate(
                agent_id=payload["agent_id"],
                signal_id=payload.get("signal_id"),
                deliberation_id=payload.get("deliberation_id"),
                vote_type=VoteType(payload["vote_type"]),
                is_veto=payload.get("is_veto", False),
                veto_reason=payload.get("veto_reason"),
                reasoning=payload.get("reasoning"),
                confidence=payload.get("confidence"),
            )
            vote = await self.governance_service.cast_vote(vote_data)

            # Broadcast vote update
            await manager.broadcast("governance", {
                "type": "vote_cast",
                "payload": {
                    "vote_id": vote.id,
                    "agent_id": vote.agent_id,
                    "vote_type": vote.vote_type.value,
                    "weight": float(vote.weight),
                    "is_veto": vote.is_veto,
                }
            })

            await manager.send_personal_message(
                {"type": "vote_confirmed", "payload": {"vote_id": vote.id}},
                websocket
            )
        except Exception as e:
            await manager.send_personal_message(
                {"type": "error", "message": str(e)},
                websocket
            )


# Background tasks for pushing updates
async def push_agent_updates():
    """Push agent status updates periodically."""
    pass


async def push_market_updates():
    """Push market data updates."""
    pass


async def push_portfolio_updates():
    """Push portfolio valuation updates."""
    pass


async def push_governance_updates():
    """Push governance events (votes, deliberations)."""
    pass