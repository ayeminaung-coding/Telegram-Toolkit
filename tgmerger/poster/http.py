"""Serve the poster over HTTP, for MCP clients that connect with a URL and a token.

Every request must carry `Authorization: Bearer <POSTER_TOKEN>`; anything else gets 401
before it reaches the MCP server.
"""

from __future__ import annotations

import hmac
import secrets

from mcp.server.mcpserver import MCPServer
from mcp.server.transport_security import TransportSecuritySettings

MIN_TOKEN_LEN = 32
PATH = "/mcp"


def new_token() -> str:
    return secrets.token_urlsafe(32)


def token_problem(token: str | None) -> str | None:
    """Why this token can't be used, or None if it's fine."""
    if not token:
        return "POSTER_TOKEN is not set."
    if len(token) < MIN_TOKEN_LEN:
        return f"POSTER_TOKEN is too short (at least {MIN_TOKEN_LEN} characters)."
    return None


class BearerAuth:
    """ASGI middleware: lets HTTP requests through only with the right bearer token."""

    def __init__(self, app, token: str):
        self.app = app
        self._token = token.encode()

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":  # lifespan events pass straight through
            await self.app(scope, receive, send)
            return
        header = b""
        for name, value in scope["headers"]:
            if name == b"authorization":
                header = value
                break
        scheme, _, given = header.partition(b" ")
        if scheme.lower() == b"bearer" and hmac.compare_digest(given.strip(), self._token):
            await self.app(scope, receive, send)
            return
        body = b'{"error": "missing or wrong token"}'
        await send({"type": "http.response.start", "status": 401,
                    "headers": [(b"content-type", b"application/json"),
                                (b"content-length", str(len(body)).encode()),
                                (b"www-authenticate", b"Bearer")]})
        await send({"type": "http.response.body", "body": body})


def build_app(server: MCPServer, token: str):
    """The MCP server as an ASGI app at /mcp, behind the token check.

    DNS-rebinding protection is off because it checks the Host header, which is the public
    tunnel name here; a browser page can't supply the bearer token, which is what that
    protection guards against.
    """
    inner = server.streamable_http_app(
        streamable_http_path=PATH,
        transport_security=TransportSecuritySettings(enable_dns_rebinding_protection=False))
    return BearerAuth(inner, token)
