from __future__ import annotations

import asyncio
import json
from dataclasses import dataclass


@dataclass
class HealthState:
    ready: bool = False

    def set_ready(self, value: bool) -> None:
        self.ready = value


async def serve_health(host: str, port: int, state: HealthState) -> None:
    server = await asyncio.start_server(
        lambda reader, writer: _handle_health(reader, writer, state),
        host=host,
        port=port,
    )
    async with server:
        await server.serve_forever()


async def _handle_health(
    reader: asyncio.StreamReader,
    writer: asyncio.StreamWriter,
    state: HealthState,
) -> None:
    try:
        request_line = await reader.readline()
        path = _parse_path(request_line.decode("utf-8", errors="ignore"))
        while True:
            line = await reader.readline()
            if line in {b"\r\n", b"\n", b""}:
                break

        if path == "/healthz":
            await _write_json(writer, 200, {"status": "ok"})
        elif path == "/readyz":
            status = 200 if state.ready else 503
            await _write_json(writer, status, {"ready": state.ready})
        else:
            await _write_json(writer, 404, {"error": "not found"})
    finally:
        writer.close()
        await writer.wait_closed()


def _parse_path(request_line: str) -> str:
    parts = request_line.split()
    if len(parts) < 2:
        return "/"
    return parts[1]


async def _write_json(writer: asyncio.StreamWriter, status: int, payload: dict[str, object]) -> None:
    reason = {200: "OK", 404: "Not Found", 503: "Service Unavailable"}.get(status, "OK")
    body = json.dumps(payload, separators=(",", ":")).encode("utf-8")
    writer.write(
        b"\r\n".join(
            [
                f"HTTP/1.1 {status} {reason}".encode("utf-8"),
                b"Content-Type: application/json",
                f"Content-Length: {len(body)}".encode("utf-8"),
                b"Connection: close",
                b"",
                body,
            ]
        )
    )
    await writer.drain()

