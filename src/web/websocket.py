"""WebSocket manager for real-time updates."""

from typing import Dict, List, Set
from fastapi import WebSocket, WebSocketDisconnect
from fastapi import APIRouter

router = APIRouter()


class ConnectionManager:
    """Manages WebSocket connections for real-time updates."""

    def __init__(self) -> None:
        self.active_connections: Dict[str, Set[WebSocket]] = {}

    async def connect(self, websocket: WebSocket, client_id: str = "default") -> None:
        """Accept a new WebSocket connection."""
        await websocket.accept()
        if client_id not in self.active_connections:
            self.active_connections[client_id] = set()
        self.active_connections[client_id].add(websocket)

    def disconnect(self, websocket: WebSocket, client_id: str = "default") -> None:
        """Remove a WebSocket connection."""
        if client_id in self.active_connections:
            self.active_connections[client_id].discard(websocket)
            if not self.active_connections[client_id]:
                del self.active_connections[client_id]

    async def send_personal_message(self, message: dict, websocket: WebSocket) -> None:
        """Send message to a specific WebSocket."""
        await websocket.send_json(message)

    async def broadcast_to_client(self, message: dict, client_id: str = "default") -> None:
        """Broadcast message to all connections for a client."""
        if client_id in self.active_connections:
            disconnected = set()
            for connection in self.active_connections[client_id]:
                try:
                    await connection.send_json(message)
                except Exception:
                    disconnected.add(connection)

            # Clean up disconnected
            for conn in disconnected:
                self.active_connections[client_id].discard(conn)

    async def broadcast_all(self, message: dict) -> None:
        """Broadcast message to all connected clients."""
        for client_id in list(self.active_connections.keys()):
            await self.broadcast_to_client(message, client_id)

    def get_connection_count(self) -> int:
        """Get total number of active connections."""
        return sum(len(conns) for conns in self.active_connections.values())


manager = ConnectionManager()


@router.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket, client_id: str = "default") -> None:
    """WebSocket endpoint for real-time updates."""
    await manager.connect(websocket, client_id)
    try:
        while True:
            # Keep connection alive, listen for messages
            data = await websocket.receive_json()
            # Echo back or process commands
            await manager.send_personal_message({"type": "ack", "data": data}, websocket)
    except WebSocketDisconnect:
        manager.disconnect(websocket, client_id)


# Event types for broadcasting
class EventType:
    PORTFOLIO_UPDATE = "portfolio_update"
    POSITION_UPDATE = "position_update"
    ORDER_UPDATE = "order_update"
    TRADE_EXECUTED = "trade_executed"
    AGENT_DECISION = "agent_decision"
    AGENT_MESSAGE = "agent_message"
    MARKET_QUOTE = "market_quote"
    NEWS_ALERT = "news_alert"
    RISK_ALERT = "risk_alert"


async def broadcast_portfolio_update(portfolio_data: dict) -> None:
    """Broadcast portfolio update to all clients."""
    await manager.broadcast_all({
        "type": EventType.PORTFOLIO_UPDATE,
        "data": portfolio_data,
    })


async def broadcast_position_update(position_data: dict) -> None:
    """Broadcast position update."""
    await manager.broadcast_all({
        "type": EventType.POSITION_UPDATE,
        "data": position_data,
    })


async def broadcast_order_update(order_data: dict) -> None:
    """Broadcast order update."""
    await manager.broadcast_all({
        "type": EventType.ORDER_UPDATE,
        "data": order_data,
    })


async def broadcast_trade_executed(trade_data: dict) -> None:
    """Broadcast trade execution."""
    await manager.broadcast_all({
        "type": EventType.TRADE_EXECUTED,
        "data": trade_data,
    })


async def broadcast_agent_decision(decision_data: dict) -> None:
    """Broadcast agent decision."""
    await manager.broadcast_all({
        "type": EventType.AGENT_DECISION,
        "data": decision_data,
    })


async def broadcast_market_quote(quote_data: dict) -> None:
    """Broadcast market quote update."""
    await manager.broadcast_all({
        "type": EventType.MARKET_QUOTE,
        "data": quote_data,
    })


async def broadcast_news_alert(news_data: dict) -> None:
    """Broadcast news alert."""
    await manager.broadcast_all({
        "type": EventType.NEWS_ALERT,
        "data": news_data,
    })


async def broadcast_risk_alert(risk_data: dict) -> None:
    """Broadcast risk alert."""
    await manager.broadcast_all({
        "type": EventType.RISK_ALERT,
        "data": risk_data,
    })