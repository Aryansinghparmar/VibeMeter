from typing import List

from fastapi import WebSocket


class WebSocketManager:
    def __init__(self):
        self.active_connections: dict[str, List[WebSocket]] = {}

    async def connect(self, websocket: WebSocket, user_id: str):
        """Associate the websocket with the user_id."""
        await websocket.accept()
        if user_id not in self.active_connections:
            self.active_connections[user_id] = []
        self.active_connections[user_id].append(websocket)

    def disconnect(self, websocket: WebSocket, user_id: str):
        """Disconnect a user."""
        if user_id in self.active_connections:
            if websocket in self.active_connections[user_id]:
                self.active_connections[user_id].remove(websocket)
            if not self.active_connections[user_id]:
                del self.active_connections[user_id]

    async def notify_meeting_update(self, message: str, user_id: str):
        """Send a personal message to a specific user."""
        websockets = self.active_connections.get(user_id, [])
        for ws in websockets:
            await ws.send_json({"event": "meeting_update", "message": message})

    async def send_message(self, message: str, user_id: str):
        """Send a message to a specific user."""
        websockets = self.active_connections.get(user_id, [])
        for ws in websockets:
            await ws.send_json({"event": "ai_message", "message": message})

    async def send_thinking(self, user_id: str):
        """Send a thinking indicator to a specific user."""
        websockets = self.active_connections.get(user_id, [])
        for ws in websockets:
            await ws.send_json({"event": "thinking", "message": "Typing..."})

    async def send_escalation(self, user_id: str):
        """Send an escalation message to admin users."""
        websockets = self.active_connections.get("admin", [])
        for ws in websockets:
            await ws.send_json({"event": "escalation", "message": user_id})

    async def broadcast(self, message: str):
        """Broadcast a message to all connected users."""
        for websockets in self.active_connections.values():
            for ws in websockets:
                await ws.send_text(message)


# Create an instance of the manager
manager = WebSocketManager()
