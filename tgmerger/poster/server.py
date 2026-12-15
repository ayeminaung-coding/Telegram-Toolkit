"""MCP tools for posting videos to Telegram channels and groups."""

from __future__ import annotations

from typing import Callable

from telethon import errors
from mcp.server.mcpserver import Context, MCPServer
from mcp.server.mcpserver.exceptions import ToolError

from tgmerger.poster import PosterError
from tgmerger.poster.service import PosterService

INSTRUCTIONS = """Posts videos from this computer to Telegram channels and groups through the
owner's bot. The bot must be an admin with 'Post messages' in a channel, or a member allowed to
send media in a group. Save chats once with add_chat, then refer to them by that short name.
Captions are Telegram HTML: the title is shown in bold, then the description.
In a group with Topics turned on, create_topic makes a topic (the bot needs 'Manage topics')
and post_video's topic argument posts into it. Bots can't list a group's topics from
Telegram, so list_topics shows only topics made with create_topic or saved with add_topic."""


def _none(s: str) -> str | None:
    return s if s and s.strip() else None


def create_server(get_service: Callable[[], PosterService], lifespan=None) -> MCPServer:
    mcp = MCPServer("telegram-poster", instructions=INSTRUCTIONS, lifespan=lifespan)

    async def run(make):
        try:
            return await make(get_service())
        except PosterError as e:
            raise ToolError(str(e)) from None
        except errors.RPCError as e:
            raise ToolError(f"Telegram refused the request: {e}") from None
        except (ConnectionError, OSError) as e:
            raise ToolError(f"Couldn't reach Telegram ({e}). Check the internet "
                            "connection and try again.") from None

    @mcp.tool()
    async def add_chat(chat: str, name: str) -> dict:
        """Save a channel or group under a short name and check the bot can post there.

        chat: @username, a t.me link, a numeric chat ID (like -1001234567890), or a link to any
        post in a private channel (https://t.me/c/1234567890/5 from 'Copy post link').
        name: a short name to use later, like 'drama'. Case doesn't matter.
        """
        return await run(lambda s: s.add_chat(chat, name))

    @mcp.tool()
    async def list_chats() -> list[dict]:
        """List the saved channels and groups with their short names."""
        return await run(lambda s: _async(s.list_chats()))

    @mcp.tool()
    async def remove_chat(name: str) -> dict:
        """Forget a saved short name. Nothing changes in Telegram."""
        return await run(lambda s: _async(s.remove_chat(name)))

    @mcp.tool()
    async def create_topic(chat: str, title: str, icon: str = "") -> dict:
        """Create a topic in a group that has Topics turned on, and remember it.

        chat: a saved short name, @username, t.me link, chat ID or private post link.
        title: the topic's name, up to 128 characters.
        icon: optional emoji shown as the topic's icon, like 🎬. Only Telegram's topic icons
        are allowed (see list_topic_icons); leave empty for the default colored icon.
        The bot must be an admin with 'Manage topics'. Returns topic_id and a link.
        """
        return await run(lambda s: s.create_topic(chat, title, _none(icon)))

    @mcp.tool()
    async def list_topic_icons() -> list[str]:
        """The emoji Telegram allows as topic icons, for create_topic's icon."""
        return await run(lambda s: s.list_topic_icons())

    @mcp.tool()
    async def add_topic(chat: str, topic: str) -> dict:
        """Remember a topic that already exists, so post_video can use it by title.

        topic: the topic's ID, or a link from 'Copy link' on the topic or on a message in it
        (like https://t.me/c/1234567890/45 or https://t.me/c/1234567890/45/67).
        """
        return await run(lambda s: s.add_topic(chat, topic))

    @mcp.tool()
    async def list_topics(chat: str) -> list[dict]:
        """List the topics known for a group: ones made with create_topic or saved with
        add_topic. Telegram doesn't let bots list every topic in a group."""
        return await run(lambda s: s.list_topics(chat))

    @mcp.tool()
    async def post_video(chat: str, video_path: str, ctx: Context, title: str = "",
                         description: str = "", silent: bool = False,
                         as_document: bool = False, topic: str = "") -> dict:
        """Upload a video file from this computer and post it with a caption.

        chat: a saved short name, @username, t.me link, chat ID or private post link.
        video_path: absolute path to the video file.
        topic: in a group with Topics, the topic to post in: a known topic's title (see
        list_topics), its ID, or its link. Leave empty for no topic / General.
        title: shown in bold on the first line (plain text).
        description: shown under the title; may use <b>, <i>, <u>, <a href="...">.
        Title plus description must fit in 1024 visible characters.
        silent: post without a notification sound. as_document: send as a file, not a player.
        Large uploads can take several minutes. Returns the message_id and a link.
        """
        last = [-1]

        async def progress(sent: int, total: int) -> None:
            if not total:
                return
            step = int(sent * 20 / total)  # every 5 %
            if step != last[0]:
                last[0] = step
                await ctx.report_progress(sent, total)

        return await run(lambda s: s.post_video(chat, video_path, _none(title),
                                                _none(description), silent, as_document,
                                                progress, _none(topic)))

    @mcp.tool()
    async def edit_post(chat: str, message_id: int, title: str = "",
                        description: str = "") -> dict:
        """Replace the whole caption of a video the bot posted (same rules as post_video)."""
        return await run(lambda s: s.edit_post(chat, message_id, _none(title),
                                               _none(description)))

    @mcp.tool()
    async def delete_post(chat: str, message_id: int) -> dict:
        """Delete a post from the channel or group."""
        return await run(lambda s: s.delete_post(chat, message_id))

    @mcp.tool()
    async def list_posts(chat: str = "", limit: int = 20) -> list[dict]:
        """List recent posts made through this server, newest first, optionally for one chat."""
        return await run(lambda s: s.list_posts(_none(chat), limit))

    return mcp


async def _async(value):
    return value
