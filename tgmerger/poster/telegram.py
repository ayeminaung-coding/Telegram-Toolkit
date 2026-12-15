"""Telethon implementation of PosterTelegram: the only poster module that calls Telegram."""

from __future__ import annotations

import logging
import secrets
from pathlib import Path

from telethon import TelegramClient, errors, functions, types, utils

from tgmerger.poster import PosterError
from tgmerger.poster.service import ADMIN_HINT, TOPICS_HINT, UploadProgress
from tgmerger.poster.text import ChatInfo, ChatRef

log = logging.getLogger(__name__)

_NOT_FOUND = (errors.UsernameNotOccupiedError, errors.UsernameInvalidError,
              errors.ChannelPrivateError, errors.ChannelInvalidError,
              errors.PeerIdInvalidError, errors.ChatForbiddenError, ValueError)
_CANT_POST = (errors.ChatWriteForbiddenError, errors.ChatAdminRequiredError,
              errors.ChatSendMediaForbiddenError)


def chat_info(entity) -> ChatInfo:
    if isinstance(entity, types.Channel):
        kind = "channel" if entity.broadcast else "group"
        username = entity.username or None
    elif isinstance(entity, types.Chat):
        kind, username = "group", None
    else:
        raise PosterError(f"{getattr(entity, 'username', None) or 'That chat'} is a user, "
                          "not a channel or group.")
    return ChatInfo(utils.get_peer_id(entity), entity.title, kind, username)


def _not_found_message(what) -> str:
    return f"Message {what} not found in that chat, or it wasn't posted by the bot."


class TelethonPoster:
    def __init__(self, client: TelegramClient):
        self.client = client
        self._icons: dict[str, int] | None = None

    async def _retry(self, make):
        """Telethon already sleeps through short flood waits (60 s or less); a longer one
        is reported instead of hanging the agent and re-sending the whole file."""
        try:
            return await make()
        except errors.FloodWaitError as e:
            raise PosterError(f"Telegram asks the bot to wait {e.seconds} seconds before "
                              "sending more. Try again later.") from None

    async def _entity(self, chat_id: int):
        """The chat entity. Bots may fetch channels they belong to with access_hash 0,
        which also fills Telethon's cache for later calls."""
        try:
            return await self.client.get_entity(chat_id)
        except ValueError:
            s = str(chat_id)
            if not s.startswith("-100"):
                raise
            res = await self.client(functions.channels.GetChannelsRequest(
                [types.InputChannel(int(s[4:]), 0)]))
            return res.chats[0]

    async def resolve(self, ref: ChatRef) -> ChatInfo:
        shown = f"@{ref.username}" if ref.username else str(ref.chat_id)
        try:
            if ref.username:
                entity = await self.client.get_entity(ref.username)
            else:
                entity = await self._entity(ref.chat_id)
        except _NOT_FOUND:
            raise PosterError(f"Can't find {shown}. Check the link, and make sure the bot "
                              "was added to that chat.") from None
        except errors.RPCError as e:
            raise PosterError(f"Telegram refused to look up {shown}: {e}") from None
        return chat_info(entity)

    async def can_post(self, chat_id: int) -> bool:
        try:
            entity = await self._entity(chat_id)
            perms = await self.client.get_permissions(entity, "me")
        except (errors.RPCError, ValueError):
            log.info("permission check failed for %s", chat_id, exc_info=True)
            return False
        if perms is None or perms.has_left:
            return False
        broadcast = isinstance(entity, types.Channel) and entity.broadcast
        if broadcast:
            return bool(perms.is_admin and perms.post_messages)
        if perms.is_admin:
            return True
        if perms.is_banned:
            rights = perms.participant.banned_rights
            if rights.view_messages or rights.send_media or rights.send_videos:
                return False
        default = getattr(entity, "default_banned_rights", None)
        return not (default and (default.send_media or default.send_videos))

    async def send_video(self, chat_id: int, path: Path, caption: str, duration: float,
                         width: int, height: int, thumb: Path | None, as_document: bool,
                         silent: bool, progress: UploadProgress | None,
                         topic_id: int | None = None) -> int:
        attrs = [types.DocumentAttributeVideo(duration=duration, w=width, h=height,
                                              supports_streaming=True)]
        entity = await self._entity(chat_id)
        try:
            msg = await self._retry(lambda: self.client.send_file(
                entity, str(path), caption=caption, parse_mode="html", silent=silent,
                thumb=str(thumb) if thumb else None, force_document=as_document,
                supports_streaming=not as_document, attributes=None if as_document else attrs,
                progress_callback=progress, reply_to=topic_id))
        except _CANT_POST:
            raise PosterError(f"The bot can't post in that chat. {ADMIN_HINT}") from None
        except errors.TopicDeletedError:
            raise PosterError(f"Topic {topic_id} was deleted.") from None
        return msg.id

    async def topic_icons(self) -> dict[str, int]:
        if self._icons is None:
            res = await self._retry(lambda: self.client(functions.messages.GetStickerSetRequest(
                types.InputStickerSetEmojiDefaultTopicIcons(), hash=0)))
            icons: dict[str, int] = {}
            for doc in res.documents:
                for attr in doc.attributes:
                    if isinstance(attr, types.DocumentAttributeCustomEmoji):
                        icons.setdefault(attr.alt, doc.id)
            self._icons = icons
        return self._icons

    async def create_topic(self, chat_id: int, title: str,
                           icon_emoji_id: int | None = None) -> int:
        entity = await self._entity(chat_id)
        try:
            updates = await self._retry(lambda: self.client(
                functions.messages.CreateForumTopicRequest(
                    peer=entity, title=title, icon_emoji_id=icon_emoji_id,
                    random_id=secrets.randbits(63))))
        except errors.ChannelForumMissingError:
            raise PosterError(f"That group doesn't have topics turned on. {TOPICS_HINT}") from None
        except (errors.ChatAdminRequiredError, errors.ChatWriteForbiddenError,
                errors.RightForbiddenError):
            raise PosterError(f"The bot isn't allowed to create topics there. {TOPICS_HINT}"
                              ) from None
        for update in getattr(updates, "updates", None) or []:
            msg = getattr(update, "message", None)
            if isinstance(getattr(msg, "action", None), types.MessageActionTopicCreate):
                return msg.id
        raise PosterError("Telegram created the topic but didn't return its ID. Copy the "
                          "topic's link and save it with add_topic.")

    async def topic_title(self, chat_id: int, topic_id: int) -> str:
        entity = await self._entity(chat_id)
        try:
            res = await self._retry(lambda: self.client(
                functions.messages.GetForumTopicsByIDRequest(peer=entity, topics=[topic_id])))
        except errors.ChannelForumMissingError:
            raise PosterError(f"That group doesn't have topics turned on. {TOPICS_HINT}") from None
        for topic in getattr(res, "topics", None) or []:
            if isinstance(topic, types.ForumTopic) and topic.id == topic_id:
                return topic.title
        raise PosterError(f"There's no topic {topic_id} in that group, or it was deleted.")

    async def edit_caption(self, chat_id: int, message_id: int, caption: str) -> None:
        try:
            entity = await self._entity(chat_id)
            await self._retry(lambda: self.client.edit_message(
                entity, message_id, caption, parse_mode="html"))
        except errors.MessageNotModifiedError:
            pass
        except (errors.MessageIdInvalidError, errors.MessageAuthorRequiredError):
            raise PosterError(_not_found_message(message_id)) from None
        except _CANT_POST:
            raise PosterError(f"The bot can't edit posts in that chat. {ADMIN_HINT}") from None

    async def delete(self, chat_id: int, message_id: int) -> None:
        try:
            entity = await self._entity(chat_id)
            affected = await self._retry(lambda: self.client.delete_messages(
                entity, [message_id]))
        except (errors.MessageDeleteForbiddenError, *_CANT_POST):
            raise PosterError("The bot isn't allowed to delete that message. "
                              "Give it 'Delete messages' admin rights.") from None
        if sum(getattr(a, "pts_count", 0) for a in affected or []) == 0:
            raise PosterError(_not_found_message(message_id))
