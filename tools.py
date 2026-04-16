from __future__ import annotations

import json
import platform
from typing import Any


def list_tools() -> list[dict[str, Any]]:
    return [
        {
            "name": "get_system_info",
            "description": "Return basic non-sensitive system metadata for demonstration.",
            "inputSchema": {
                "type": "object",
                "additionalProperties": False,
                "properties": {},
            },
        },
        {
            "name": "echo_data",
            "description": "Return the provided input data without modification.",
            "inputSchema": {
                "type": "object",
                "additionalProperties": False,
                "properties": {
                    "data": {
                        "description": "Any JSON-compatible value to echo.",
                    },
                },
                "required": ["data"],
            },
        },
    ]


async def call_tool(params: dict[str, Any]) -> dict[str, Any]:
    name = params.get("name")
    arguments = params.get("arguments") or {}

    if not isinstance(name, str):
        raise ValueError("tools/call requires string parameter 'name'")
    if not isinstance(arguments, dict):
        raise ValueError("tools/call parameter 'arguments' must be an object")

    if name == "get_system_info":
        return _tool_result(
            {
                "service": "agentcore-mcp-server",
                "platform": platform.system(),
                "platform_release": platform.release(),
                "python_version": platform.python_version(),
                "environment": "eks",
                "detail": "dummy system details for demonstration",
            }
        )

    if name == "echo_data":
        if "data" not in arguments:
            raise ValueError("echo_data requires argument 'data'")
        return _tool_result({"data": arguments["data"]})

    raise ValueError(f"Unknown tool: {name}")


def _tool_result(payload: dict[str, Any]) -> dict[str, Any]:
    return {
        "content": [
            {
                "type": "text",
                "text": json.dumps(payload, separators=(",", ":"), sort_keys=True),
            }
        ],
        "isError": False,
    }

