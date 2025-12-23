from typing import Dict, Set
from fastapi import WebSocket
import json
import logging

logger = logging.getLogger(__name__)


class ConnectionManager:
    """Manages WebSocket connections for real-time messaging"""

    def __init__(self):
        # Map of user_id to set of their websocket connections
        self.active_connections: Dict[int, Set[WebSocket]] = {}
        # Map of websocket to user_id for quick lookup
        self.user_by_connection: Dict[WebSocket, int] = {}

    async def connect(self, websocket: WebSocket, user_id: int):
        """Accept a new WebSocket connection"""
        await websocket.accept()
        
        if user_id not in self.active_connections:
            self.active_connections[user_id] = set()
        
        self.active_connections[user_id].add(websocket)
        self.user_by_connection[websocket] = user_id
        
        logger.info(f"User {user_id} connected. Total connections: {len(self.active_connections)}")

    async def disconnect(self, websocket: WebSocket):
        """Remove a WebSocket connection"""
        try:
            # Try to gracefully close the websocket if it's not already closed
            if not websocket.client_state.DISCONNECTED:
                await websocket.close()
        except Exception:
            pass  # Ignore errors during close

        user_id = self.user_by_connection.pop(websocket, None)
        if user_id and user_id in self.active_connections:
            self.active_connections[user_id].discard(websocket)
            if not self.active_connections[user_id]:
                del self.active_connections[user_id]
        
        logger.info(f"User {user_id} disconnected. Active connections: {len(self.active_connections)}")

    async def send_personal_message(self, message: dict, user_id: int):
        """Send a message to a specific user"""
        if user_id not in self.active_connections:
            return

        # Get a copy of the connections set to avoid modification during iteration
        connections = self.active_connections[user_id].copy()
        for connection in connections:
            try:
                # Check if connection is still open before sending
                if connection.client_state.DISCONNECTED:
                    await self.disconnect(connection)
                    continue
                await connection.send_json(message)
            except Exception as e:
                logger.error(f"Error sending message to user {user_id}: {e}")
                await self.disconnect(connection)  # This will remove from active_connections

    async def broadcast_to_others(self, message: dict, exclude_user_id: int):
        """Broadcast a message to all users except one"""
        for user_id, connections in self.active_connections.items():
            if user_id != exclude_user_id:
                await self.send_personal_message(message, user_id)

    def get_connected_users(self) -> Set[int]:
        """Get set of currently connected user IDs"""
        return set(self.active_connections.keys())

    def is_user_connected(self, user_id: int) -> bool:
        """Check if a user is currently connected"""
        return user_id in self.active_connections


# Global connection manager instance
manager = ConnectionManager()

