import json
from asyncio import Lock
from typing import List

from fastapi import WebSocket

from app.core.logging import logger


class WebSocketManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = []
        self.lock = Lock()

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        async with self.lock:
            self.active_connections.append(websocket)
        logger.info(f"[WebSocket] Connected: Total: {len(self.active_connections)}")

    def disconnect(self, websocket: WebSocket):
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)
        logger.info(
            f"[WebSocket] Disconnected: Remaining: {len(self.active_connections)}"
        )

    async def broadcast_json(self, data: dict):
        async with self.lock:
            for connection in list(self.active_connections):
                try:
                    await connection.send_json(data)
                except Exception as e:
                    logger.error(f"[WebSocket] Failed to send JSON: {e}")
                    self.disconnect(connection)

    async def broadcast_text(self, message: dict):
        for connection in list(self.active_connections):
            try:
                await connection.send_text(json.dumps(message))
            except Exception:
                self.disconnect(connection)

    async def send_personal_message(self, websocket: WebSocket, data: dict):
        try:
            await websocket.send_json(data)
        except Exception as e:
            logger.error(f"[WebSocket] Personal send error: {e}")


websocket_manager = WebSocketManager()
