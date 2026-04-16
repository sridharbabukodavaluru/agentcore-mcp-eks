from __future__ import annotations

import logging
from typing import Any

from .tools import call_tool, list_tools

LOGGER = logging.getLogger(__name__)

SUPPORTED_PROTOCOL_VERSIONS = {"2025-06-18", "2025-03-26"}
DEFAULT_PROTOCOL_VERSION = "2025-06-18"


class McpProtocol:
    def __init__(self, server_name: str) -> None:
        self._server_name = server_name

    async def handle(self, message: dict[str, Any]) -> dict[str, Any] | None:
        if not isinstance(message, dict):
            return _error_response(None, -32600, "Invalid Request")

        message_id = message.get("id")
        method = message.get("method")

        if message.get("jsonrpc") != "2.0" or not isinstance(method, str):
            return _error_response(message_id, -32600, "Invalid Request")

        if method.startswith("notifications/"):
            LOGGER.debug("Ignoring notification method %s", method)
            return None

        try:
            if method == "initialize":
                return _success_response(message_id, self._initialize_result(message.get("params") or {}))
            if method == "ping":
                return _success_response(message_id, {})
            if method == "tools/list":
                return _success_response(message_id, {"tools": list_tools()})
            if method == "tools/call":
                return _success_response(message_id, await call_tool(message.get("params") or {}))
        except ValueError as exc:
            return _error_response(message_id, -32602, str(exc))
        except Exception as exc:
            LOGGER.exception("Unhandled MCP method error")
            return _error_response(message_id, -32603, f"Internal error: {exc}")

        return _error_response(message_id, -32601, f"Method not found: {method}")

    def _initialize_result(self, params: dict[str, Any]) -> dict[str, Any]:
        requested_version = params.get("protocolVersion")
        protocol_version = (
            requested_version
            if requested_version in SUPPORTED_PROTOCOL_VERSIONS
            else DEFAULT_PROTOCOL_VERSION
        )
        return {
            "protocolVersion": protocol_version,
            "capabilities": {
                "tools": {
                    "listChanged": False,
                },
            },
            "serverInfo": {
                "name": self._server_name,
                "version": "0.1.0",
            },
        }


def _success_response(message_id: Any, result: dict[str, Any]) -> dict[str, Any]:
    return {
        "jsonrpc": "2.0",
        "id": message_id,
        "result": result,
    }


def _error_response(message_id: Any, code: int, message: str) -> dict[str, Any]:
    return {
        "jsonrpc": "2.0",
        "id": message_id,
        "error": {
            "code": code,
            "message": message,
        },
    }

