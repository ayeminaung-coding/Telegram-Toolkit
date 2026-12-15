"""Captions, chat references and post links. No network."""

from __future__ import annotations

import html
import re
from dataclasses import dataclass

from telethon.extensions import html as tl_html

from tgmerger.poster import PosterError

CAPTION_LIMIT = 1024

_USERNAME = re.compile(r"^[A-Za-z][A-Za-z0-9_]{3,31}$")
# A "&" that doesn't start an entity, and a "<" that doesn't start a tag: Telethon's HTML
# parser never flushes its buffer, so text after them would silently vanish.
_BARE_AMP = re.compile(r"&(?!(?:[A-Za-z][A-Za-z0-9]*|#\d+|#x[0-9A-Fa-f]+);)")
_BARE_LT = re.compile(r"<(?![A-Za-z/!])")
_LINK = re.compile(r"^(?:https?://)?(?:www\.)?(?:t\.me|telegram\.me)/(.+)$", re.IGNORECASE)


@dataclass(frozen=True)
class ChatRef:
    username: str | None = None
    chat_id: int | None = None


@dataclass(frozen=True)
class ChatInfo:
    chat_id: int
    title: str
    kind: str  # "channel" or "group"
    username: str | None


def build_caption(title: str | None, description: str | None) -> str:
    """Title in bold (escaped), a blank line, then the description (Telegram HTML)."""
    title = (title or "").strip()
    description = (description or "").strip()
    parts = []
    if title:
        parts.append(f"<b>{html.escape(title, quote=False)}</b>")
    if description:
        parts.append(_BARE_LT.sub("&lt;", _BARE_AMP.sub("&amp;", description)))
    return "\n\n".join(parts)


def caption_length(caption: str) -> int:
    """Length of the visible text in UTF-16 units, the way Telegram counts it."""
    text, _ = tl_html.parse(caption)
    return len(text.encode("utf-16-le")) // 2


def check_caption(caption: str) -> None:
    n = caption_length(caption)
    if n > CAPTION_LIMIT:
        raise PosterError(f"Caption is {n} characters; Telegram allows {CAPTION_LIMIT}. "
                          "Shorten the description.")


def parse_chat_ref(ref: str) -> ChatRef:
    """Accept @username, t.me links, numeric IDs and private post links (t.me/c/<id>/<post>)."""
    raw = (ref or "").strip()
    if not raw:
        raise PosterError("No chat given. Use a saved name, @username, a t.me link or a chat ID.")
    if re.fullmatch(r"-?\d+", raw):
        return ChatRef(chat_id=int(raw))
    m = _LINK.match(raw)
    if m:
        path = m.group(1).strip("/").split("/")
        if path[0].startswith("+") or path[0].lower() == "joinchat":
            raise PosterError("Invite links can't be used. Add the bot to the chat, then use "
                              "a post link or the chat ID instead.")
        if path[0] == "c" and len(path) >= 2 and path[1].isdigit():
            return ChatRef(chat_id=int(f"-100{path[1]}"))
        raw = path[0]
    name = raw[1:] if raw.startswith("@") else raw
    if _USERNAME.match(name):
        return ChatRef(username=name)
    raise PosterError(f"Can't understand chat {ref!r}. Use a saved name, @username, a t.me link "
                      "or a chat ID like -1001234567890.")


def parse_topic_ref(ref: str | None) -> int | str | None:
    """A forum topic: None for no topic, an int for an ID or link, else a title to look up.

    Links: t.me/c/<chat>/<topic>, t.me/c/<chat>/<topic>/<message>, t.me/<user>/<topic>[/<msg>]
    and the older ...?thread=<topic> form.
    """
    raw = (ref or "").strip()
    if not raw:
        return None
    if raw.isdigit():
        return int(raw)
    m = _LINK.match(raw)
    if not m:
        return raw
    rest, _, query = m.group(1).partition("?")
    thread = re.search(r"(?:^|&)thread=(\d+)", query)
    if thread:
        return int(thread.group(1))
    path = rest.strip("/").split("/")
    i = 2 if path[0] == "c" else 1
    if len(path) > i and path[i].isdigit():
        return int(path[i])
    raise PosterError(f"Can't find a topic in {ref!r}. Use 'Copy link' on the topic, or on a "
                      "message inside it.")


def _base_link(chat: ChatInfo) -> str | None:
    if chat.username:
        return f"https://t.me/{chat.username}"
    s = str(chat.chat_id)
    if s.startswith("-100"):
        return f"https://t.me/c/{s[4:]}"
    return None


def post_link(chat: ChatInfo, message_id: int, topic_id: int | None = None) -> str | None:
    base = _base_link(chat)
    if base is None:
        return None
    return f"{base}/{topic_id}/{message_id}" if topic_id else f"{base}/{message_id}"


def topic_link(chat: ChatInfo, topic_id: int) -> str | None:
    base = _base_link(chat)
    return f"{base}/{topic_id}" if base else None
