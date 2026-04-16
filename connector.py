from __future__ import annotations

import asyncio
import json
import logging
import random
import signal
from collections.abc import Awaitable, Callable
from contextlib import suppress
from typing import Any

import websockets
from websockets.asyncio.client import ClientConnection

from .config import Settings
from .health import HealthState, serve_health
from .protocol import McpProtocol

LOGGER = logging.getLogger(__name__)


class AgentCoreReverseConnector:
    def __init__(self, settings: Settings, health_state: HealthState) -> None:
        self._settings = settings
        self._health_state = health_state
        self._protocol = McpProtocol(server_name=settings.server_name)
        self._stopping = asyncio.Event()

    async def run_forever(self) -> None:
        delay = self._settings.reconnect_initial_seconds
        while not self._stopping.is_set():
            try:
                await self._connect_once()
                delay = self._settings.reconnect_initial_seconds
            except asyncio.CancelledError:
                raise
            except Exception as exc:
                self._health_state.set_ready(False)
                LOGGER.warning("Gateway connection failed: %s", exc)
                sleep_for = min(delay, self._settings.reconnect_max_seconds)
                sleep_for = sleep_for + random.uniform(0, sleep_for * 0.2)
                LOGGER.info("Reconnecting in %.1f seconds", sleep_for)
                await asyncio.sleep(sleep_for)
                delay = min(delay * 2, self._settings.reconnect_max_seconds)

    def stop(self) -> None:
        self._stopping.set()

    async def _connect_once(self) -> None:
        headers = {
            "Authorization": f"Bearer {self._settings.auth_token}",
            "X-MCP-Connector-ID": self._settings.connector_id,
            "X-MCP-Server-Name": self._settings.server_name,
        }

        try:
            LOGGER.info("Dialing AgentCore Gateway reverse connector endpoint")
            async with websockets.connect(
                self._settings.gateway_endpoint,
                additional_headers=headers,
                ping_interval=self._settings.ping_interval_seconds,
                ping_timeout=self._settings.ping_timeout_seconds,
                close_timeout=10,
                max_size=2 * 1024 * 1024,
            ) as websocket:
                LOGGER.info("Connected to AgentCore Gateway")
                self._health_state.set_ready(True)
                await self._serve_messages(websocket)
        finally:
            self._health_state.set_ready(False)

    async def _serve_messages(self, websocket: ClientConnection) -> None:
        async for raw_message in websocket:
            LOGGER.debug("Received gateway message: %s", raw_message)
            response = await self._handle_raw_message(raw_message)
            if response is not None:
                await websocket.send(json.dumps(response, separators=(",", ":")))

    async def _handle_raw_message(self, raw_message: str | bytes) -> dict[str, Any] | None:
        try:
            if isinstance(raw_message, bytes):
                raw_message = raw_message.decode("utf-8")
            message = json.loads(raw_message)
            return await self._protocol.handle(message)
        except json.JSONDecodeError as exc:
            LOGGER.warning("Invalid JSON from gateway: %s", exc)
            return {
                "jsonrpc": "2.0",
                "id": None,
                "error": {"code": -32700, "message": "Parse error"},
            }


async def _main() -> None:
    settings = Settings.from_env()
    logging.basicConfig(
        level=settings.log_level,
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )

    health_state = HealthState()
    connector = AgentCoreReverseConnector(settings=settings, health_state=health_state)

    loop = asyncio.get_running_loop()
    stop_event = asyncio.Event()

    def request_shutdown() -> None:
        LOGGER.info("Shutdown requested")
        connector.stop()
        stop_event.set()

    for sig in (signal.SIGINT, signal.SIGTERM):
        with suppress(NotImplementedError):
            loop.add_signal_handler(sig, request_shutdown)

    health_task = asyncio.create_task(serve_health(settings.health_host, settings.health_port, health_state))
    connector_task = asyncio.create_task(connector.run_forever())

    await stop_event.wait()
    connector_task.cancel()
    health_task.cancel()
    await _gather_cancelled(connector_task, health_task)


async def _gather_cancelled(*tasks: asyncio.Task[Any]) -> None:
    for task in tasks:
        with suppress(asyncio.CancelledError):
            await task


def run(main: Callable[[], Awaitable[None]] = _main) -> None:
    asyncio.run(main())
