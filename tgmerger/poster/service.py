"""Posting logic: check everything locally, then talk to Telegram through PosterTelegram."""

from __future__ import annotations

import logging
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Awaitable, Callable, Protocol

from tgmerger.media.ffmpeg import thumbnail
from tgmerger.media.probe import probe
from tgmerger.poster import PosterError
from tgmerger.poster.store import PosterStore
from tgmerger.poster.text import (
    ChatInfo, ChatRef, build_caption, check_caption, parse_chat_ref, parse_topic_ref, post_link,
    topic_link,
)

log = logging.getLogger(__name__)

UploadProgress = Callable[[int, int], "Awaitable[None] | None"]

IMAGE_CODECS = frozenset({"mjpeg", "png", "bmp", "webp", "tiff", "jpegls"})

ADMIN_HINT = ("Add it as an admin with 'Post messages' (channel) "
              "or let it send media (group).")
TOPICS_HINT = ("Turn on Topics in the group's settings and make the bot an admin with "
               "'Manage topics'.")
GENERAL_TOPIC = 1  # the forum's built-in General topic: post there without a topic
TOPIC_TITLE_LIMIT = 128


class PosterTelegram(Protocol):
    async def resolve(self, ref: ChatRef) -> ChatInfo:
        """Find the chat. Raises PosterError if it doesn't exist or the bot can't see it."""

    async def can_post(self, chat_id: int) -> bool: ...

    async def send_video(self, chat_id: int, path: Path, caption: str, duration: float,
                         width: int, height: int, thumb: Path | None, as_document: bool,
                         silent: bool, progress: UploadProgress | None,
                         topic_id: int | None = None) -> int:
        """Send the video (into a forum topic if topic_id is given); return the message ID."""

    async def edit_caption(self, chat_id: int, message_id: int, caption: str) -> None: ...

    async def delete(self, chat_id: int, message_id: int) -> None: ...

    async def topic_icons(self) -> dict[str, int]:
        """Emoji Telegram allows as topic icons, mapped to their custom-emoji IDs."""

    async def create_topic(self, chat_id: int, title: str,
                           icon_emoji_id: int | None = None) -> int:
        """Create a forum topic and return its ID."""

    async def topic_title(self, chat_id: int, topic_id: int) -> str:
        """The topic's title. Raises PosterError if there's no such topic."""


def _chat_dict(name: str, info: ChatInfo) -> dict:
    return {"name": name, "chat_id": info.chat_id, "title": info.title, "kind": info.kind,
            "username": info.username}


def _plain_emoji(s: str) -> str:
    """Emoji without the variation selector, so ⚡ and ⚡️ compare equal."""
    return s.replace("\ufe0f", "").strip()


class PosterService:
    def __init__(self, store: PosterStore, tg: PosterTelegram, max_upload_mb: int,
                 work_dir: Path):
        self.store = store
        self.tg = tg
        self.max_upload_mb = max_upload_mb
        self.work_dir = work_dir

    async def _chat(self, ref: str) -> ChatInfo:
        saved = self.store.get_chat(ref or "")
        if saved is not None:
            return saved
        return await self.tg.resolve(parse_chat_ref(ref))

    async def add_chat(self, ref: str, name: str) -> dict:
        name = (name or "").strip().lower()
        if not name:
            raise PosterError("Give the chat a short name, like 'drama'.")
        info = await self.tg.resolve(parse_chat_ref(ref))
        if not await self.tg.can_post(info.chat_id):
            raise PosterError(f"The bot can't post in {info.title}. {ADMIN_HINT}")
        self.store.save_chat(name, info)
        return {**_chat_dict(name, info), "can_post": True}

    def list_chats(self) -> list[dict]:
        return [_chat_dict(name, info) for name, info in self.store.list_chats()]

    def remove_chat(self, name: str) -> dict:
        if not self.store.remove_chat(name):
            raise PosterError(f"No saved chat named {name!r}. See list_chats.")
        return {"removed": name}

    async def _group(self, chat: str) -> ChatInfo:
        info = await self._chat(chat)
        if info.kind != "group":
            raise PosterError(f"{info.title} is a channel. Topics only exist in groups with "
                              "Topics turned on.")
        return info

    async def list_topic_icons(self) -> list[str]:
        return list(await self.tg.topic_icons())

    async def _icon_id(self, icon: str | None) -> tuple[str, int] | None:
        icon = _plain_emoji(icon or "")
        if not icon:
            return None
        icons = await self.tg.topic_icons()
        for emoji, doc_id in icons.items():
            if _plain_emoji(emoji) == icon:
                return emoji, doc_id
        raise PosterError(f"{icon} can't be a topic icon. Telegram allows only these: "
                          f"{' '.join(icons)}")

    def _topic_dict(self, info: ChatInfo, topic_id: int, title: str) -> dict:
        return {"chat": info.title, "chat_id": info.chat_id, "topic_id": topic_id,
                "title": title, "link": topic_link(info, topic_id)}

    async def create_topic(self, chat: str, title: str, icon: str | None = None) -> dict:
        title = (title or "").strip()
        if not title:
            raise PosterError("Give the topic a title.")
        if len(title) > TOPIC_TITLE_LIMIT:
            raise PosterError(f"Topic titles can be at most {TOPIC_TITLE_LIMIT} characters "
                              f"(this one is {len(title)}).")
        info = await self._group(chat)
        found = await self._icon_id(icon)
        topic_id = await self.tg.create_topic(info.chat_id, title, found[1] if found else None)
        self.store.save_topic(info.chat_id, topic_id, title)
        return {**self._topic_dict(info, topic_id, title), "icon": found[0] if found else None}

    async def add_topic(self, chat: str, topic: str) -> dict:
        info = await self._group(chat)
        ref = parse_topic_ref(topic)
        if not isinstance(ref, int):
            raise PosterError("Give the topic's ID or link ('Copy link' on the topic, or on a "
                              "message inside it).")
        title = await self.tg.topic_title(info.chat_id, ref)
        self.store.save_topic(info.chat_id, ref, title)
        return self._topic_dict(info, ref, title)

    async def list_topics(self, chat: str) -> list[dict]:
        info = await self._chat(chat)
        return [self._topic_dict(info, tid, title)
                for tid, title in self.store.list_topics(info.chat_id)]

    def _topic_id(self, info: ChatInfo, topic: str | None) -> int | None:
        ref = parse_topic_ref(topic)
        if ref is None:
            return None
        if info.kind != "group":
            raise PosterError(f"{info.title} is a channel; channels don't have topics.")
        if isinstance(ref, str):
            found = self.store.find_topic(info.chat_id, ref)
            if found is None:
                raise PosterError(f"No topic named {ref!r} is known in {info.title}. Create it "
                                  "with create_topic, or save an existing one with add_topic "
                                  "(its link or ID). See list_topics.")
            ref = found
        return None if ref == GENERAL_TOPIC else ref

    def _check_file(self, video_path: str) -> Path:
        path = Path(video_path or "")
        if not path.is_absolute():
            raise PosterError(f"video_path must be an absolute path (got {video_path!r}).")
        if not path.exists():
            raise PosterError(f"No file at {path}.")
        if not path.is_file():
            raise PosterError(f"{path} is a folder, not a video file.")
        size_mb = path.stat().st_size / (1024 * 1024)
        if size_mb > self.max_upload_mb:
            raise PosterError(f"{path.name} is {size_mb:.0f} MB; the limit is "
                              f"{self.max_upload_mb} MB (MAX_UPLOAD_MB).")
        return path

    async def post_video(self, chat: str, video_path: str, title: str | None = None,
                         description: str | None = None, silent: bool = False,
                         as_document: bool = False,
                         progress: UploadProgress | None = None,
                         topic: str | None = None) -> dict:
        path = self._check_file(video_path)
        caption = build_caption(title, description)
        check_caption(caption)
        try:
            info = await probe(path)
        except ValueError:
            raise PosterError(f"{path.name} is not a video ffprobe can read.") from None
        if info.video.codec in IMAGE_CODECS:
            raise PosterError(f"{path.name} is not a video (it's a picture or audio with a "
                              "cover image).")
        chat_info = await self._chat(chat)
        topic_id = self._topic_id(chat_info, topic)
        if not await self.tg.can_post(chat_info.chat_id):
            raise PosterError(f"The bot can't post in {chat_info.title}. {ADMIN_HINT}")
        with tempfile.TemporaryDirectory(dir=self.work_dir) as tmp:
            thumb: Path | None
            try:
                thumb = await thumbnail(path, Path(tmp) / "thumb.jpg", info.duration * 0.1)
            except Exception:
                log.info("thumbnail failed for %s", path.name, exc_info=True)
                thumb = None
            msg_id = await self.tg.send_video(
                chat_info.chat_id, path, caption, info.duration, info.video.width,
                info.video.height, thumb, as_document, silent, progress, topic_id)
        self.store.add_post(chat_info.chat_id, msg_id, path.name, caption)
        return {"chat": chat_info.title, "chat_id": chat_info.chat_id, "topic_id": topic_id,
                "message_id": msg_id, "link": post_link(chat_info, msg_id, topic_id)}

    async def edit_post(self, chat: str, message_id: int, title: str | None,
                        description: str | None) -> dict:
        caption = build_caption(title, description)
        check_caption(caption)
        info = await self._chat(chat)
        await self.tg.edit_caption(info.chat_id, message_id, caption)
        self.store.update_caption(info.chat_id, message_id, caption)
        return {"chat_id": info.chat_id, "message_id": message_id, "caption": caption}

    async def delete_post(self, chat: str, message_id: int) -> dict:
        info = await self._chat(chat)
        await self.tg.delete(info.chat_id, message_id)
        self.store.delete_post(info.chat_id, message_id)
        return {"deleted": True, "chat_id": info.chat_id, "message_id": message_id}

    async def list_posts(self, chat: str | None = None, limit: int = 20) -> list[dict]:
        chat_id = (await self._chat(chat)).chat_id if chat else None
        return [{"chat_id": p.chat_id, "message_id": p.message_id, "file_name": p.file_name,
                 "caption": p.caption,
                 "created_at": datetime.fromtimestamp(p.created_at, timezone.utc).isoformat()}
                for p in self.store.list_posts(chat_id, max(1, limit))]
