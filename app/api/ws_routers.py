import asyncio

import websockets
from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.core.logging import logger
from app.core.websocket import websocket_manager

router = APIRouter()


@router.websocket("/ws/global")
async def websocket_universal(websocket: WebSocket):
    await websocket_manager.connect(websocket)
    logger.info("Client connected to universal WebSocket")

    try:
        while True:
            data = await websocket.receive_text()
            logger.info("Received from client: %s", data)
    except WebSocketDisconnect:
        websocket_manager.disconnect(websocket)
        logger.info("Client disconnected from universal WebSocket")
    except Exception as e:
        logger.error("Unexpected WebSocket error: %s", e)
        websocket_manager.disconnect(websocket)


async def check_ws():
    url = "wss://dev-be-ticketing.bpkpenaburjakarta.or.id/ws/global"
    try:
        async with websockets.connect(url) as ws:
            logger.info("Connected to %s", url)

            # kirim pesan singkat untuk test
            await ws.send("ping")
            logger.info("Sent: ping")

            try:
                reply = await asyncio.wait_for(ws.recv(), timeout=3)
                logger.info("Received: %s", reply)
            except asyncio.TimeoutError:
                logger.warning("No reply (server tidak kirim balik)")
    except Exception as e:
        logger.error("Connection failed: %s", e)
