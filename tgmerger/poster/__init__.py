"""Post videos to Telegram channels and groups through the bot, for AI agents (MCP)."""

from __future__ import annotations


class PosterError(Exception):
    """A problem the agent can fix; the message says how."""
