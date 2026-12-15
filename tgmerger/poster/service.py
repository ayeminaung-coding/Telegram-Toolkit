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
    ChatInfo, ChatRef, build_caption, check_caption, parse_chat_ref, post_link,
)

log = logging.getLogger(__name__)

UploadProgress = Callable[[int, int], "Awaitable[None] | None"]

IMAGE_CODECS = frozenset({"mjpeg", "png", "bmp", "webp", "tiff", "jpegls"})

ADMIN_HINT = ("Add it as an admin with 'Post messages' (channel) "
              "or let it send media (group).")


class PosterTelegram(Protocol):
    async def resolve(self, ref: ChatRef) -> ChatInfo:
        """Find the chat. Raises PosterError if it doesn't exist or the bot can't see it."""

    async def can_post(self, chat_id: int) -> bool: ...

    async def send_video(self, chat_id: int, path: Path, caption: str, duration: float,
                         width: int, height: int, thumb: Path | None, as_document: bool,
                         silent: bool, progress: UploadProgress | None) -> int:
        """Send the video and return the new message's ID."""

    async def edit_caption(self, chat_id: int, message_id: int, caption: str) -> None: ...

    async def delete(self, chat_id: int, message_id: int) -> None: ...


def _chat_dict(name: str, info: ChatInfo) -> dict:
    return {"name": name, "chat_id": info.chat_id, "title": info.title, "kind": info.kind,
            "username": info.username}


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
                         progress: UploadProgress | None = None) -> dict:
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
                info.video.height, thumb, as_document, silent, progress)
        self.store.add_post(chat_info.chat_id, msg_id, path.name, caption)
        return {"chat": chat_info.title, "chat_id": chat_info.chat_id, "message_id": msg_id,
                "link": post_link(chat_info, msg_id)}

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
