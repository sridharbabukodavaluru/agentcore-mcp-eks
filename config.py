from __future__ import annotations

import os
from dataclasses import dataclass


def _get_required_env(name: str) -> str:
    value = os.getenv(name, "").strip()
    if not value:
        raise ValueError(f"{name} is required")
    return value


def _get_int_env(name: str, default: int) -> int:
    raw = os.getenv(name, "").strip()
    if not raw:
        return default
    return int(raw)


def _get_float_env(name: str, default: float) -> float:
    raw = os.getenv(name, "").strip()
    if not raw:
        return default
    return float(raw)


@dataclass(frozen=True)
class Settings:
    gateway_endpoint: str
    auth_token: str
    server_name: str
    connector_id: str
    log_level: str
    health_host: str
    health_port: int
    ping_interval_seconds: int
    ping_timeout_seconds: int
    reconnect_initial_seconds: float
    reconnect_max_seconds: float

    @classmethod
    def from_env(cls) -> "Settings":
        endpoint = _get_required_env("AGENTCORE_GATEWAY_ENDPOINT")
        if not endpoint.startswith("wss://"):
            raise ValueError("AGENTCORE_GATEWAY_ENDPOINT must start with wss://")

        return cls(
            gateway_endpoint=endpoint,
            auth_token=_get_required_env("AGENTCORE_AUTH_TOKEN"),
            server_name=os.getenv("MCP_SERVER_NAME", "eks-agentcore-mcp").strip(),
            connector_id=os.getenv(
                "MCP_CONNECTOR_ID",
                os.getenv("HOSTNAME", "eks-agentcore-mcp-connector"),
            ).strip(),
            log_level=os.getenv("LOG_LEVEL", "INFO").strip().upper(),
            health_host=os.getenv("HEALTH_HOST", "0.0.0.0").strip(),
            health_port=_get_int_env("HEALTH_PORT", 8080),
            ping_interval_seconds=_get_int_env("WEBSOCKET_PING_INTERVAL_SECONDS", 30),
            ping_timeout_seconds=_get_int_env("WEBSOCKET_PING_TIMEOUT_SECONDS", 15),
            reconnect_initial_seconds=_get_float_env("RECONNECT_INITIAL_SECONDS", 1.0),
            reconnect_max_seconds=_get_float_env("RECONNECT_MAX_SECONDS", 30.0),
        )
