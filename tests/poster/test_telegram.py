from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from telethon import errors, functions, types

from tgmerger.poster import PosterError
from tgmerger.poster.telegram import TelethonPoster, chat_info
from tgmerger.poster.text import ChatInfo, ChatRef


def channel(id=1234567890, broadcast=True, megagroup=False, username="pubchan"):
    return types.Channel(id=id, title="Chan", photo=types.ChatPhotoEmpty(), date=None,
                         broadcast=broadcast, megagroup=megagroup, access_hash=99,
                         username=username)


def small_chat():
    return types.Chat(id=4567, title="Old group", photo=types.ChatPhotoEmpty(),
                      participants_count=3, date=None, version=1)


class Client:
    """Telethon client stand-in: awaitable call plus the methods TelethonPoster uses."""

    def __init__(self):
        self.requests = []
        self.reply = None
        self.get_entity = AsyncMock()
        self.get_input_entity = AsyncMock(side_effect=lambda x: x)
        self.get_permissions = AsyncMock()
        self.send_file = AsyncMock(return_value=SimpleNamespace(id=77))
        self.edit_message = AsyncMock()
        self.delete_messages = AsyncMock(return_value=[SimpleNamespace(pts_count=1)])

    async def __call__(self, request):
        self.requests.append(request)
        if isinstance(self.reply, Exception):
            raise self.reply
        return self.reply


def test_chat_info_kinds():
    assert chat_info(channel()) == ChatInfo(-1001234567890, "Chan", "channel", "pubchan")
    assert chat_info(channel(broadcast=False, megagroup=True, username=None)).kind == "group"
    assert chat_info(small_chat()) == ChatInfo(-4567, "Old group", "group", None)


async def test_resolve_username():
    c = Client()
    c.get_entity.return_value = channel()
    assert (await TelethonPoster(c).resolve(ChatRef(username="pubchan"))).chat_id == -1001234567890
    c.get_entity.assert_awaited_with("pubchan")


async def test_resolve_falls_back_to_get_channels():
    c = Client()
    c.get_entity.side_effect = ValueError("not cached")
    c.reply = SimpleNamespace(chats=[channel(username=None)])
    info = await TelethonPoster(c).resolve(ChatRef(chat_id=-1001234567890))
    assert info == ChatInfo(-1001234567890, "Chan", "channel", None)
    req = c.requests[0]
    assert isinstance(req, functions.channels.GetChannelsRequest)
    assert req.id[0].channel_id == 1234567890 and req.id[0].access_hash == 0


@pytest.mark.parametrize("exc", [errors.UsernameNotOccupiedError(request=None), ValueError("x")])
async def test_resolve_unknown_raises_poster_error(exc):
    c = Client()
    c.get_entity.side_effect = exc
    with pytest.raises(PosterError, match="bot was added"):
        await TelethonPoster(c).resolve(ChatRef(username="nobodyhere"))


async def test_resolve_user_is_refused():
    c = Client()
    c.get_entity.return_value = types.User(id=5, first_name="A")
    with pytest.raises(PosterError, match="user"):
        await TelethonPoster(c).resolve(ChatRef(username="someperson"))


def perms(participant, chat=False):
    from telethon.tl.custom.participantpermissions import ParticipantPermissions
    return ParticipantPermissions(participant, chat)


def admin(post_messages):
    return types.ChannelParticipantAdmin(
        user_id=1, promoted_by=2, date=None, admin_rights=types.ChatAdminRights(
            post_messages=post_messages))


async def test_can_post_channel_requires_post_messages():
    c = Client()
    c.get_entity.return_value = channel()
    c.get_permissions.return_value = perms(admin(True))
    assert await TelethonPoster(c).can_post(-1001234567890) is True
    c.get_permissions.return_value = perms(admin(False))
    assert await TelethonPoster(c).can_post(-1001234567890) is False
    c.get_permissions.return_value = perms(types.ChannelParticipantSelf(user_id=1, inviter_id=2, date=None))
    assert await TelethonPoster(c).can_post(-1001234567890) is False


async def test_can_post_group_member_unless_media_banned():
    c = Client()
    group = channel(broadcast=False, megagroup=True)
    c.get_entity.return_value = group
    c.get_permissions.return_value = perms(types.ChannelParticipantSelf(user_id=1, inviter_id=2, date=None))
    assert await TelethonPoster(c).can_post(-1001234567890) is True
    group.default_banned_rights = types.ChatBannedRights(until_date=None, send_media=True)
    assert await TelethonPoster(c).can_post(-1001234567890) is False


async def test_can_post_error_is_false():
    c = Client()
    c.get_entity.return_value = channel()
    c.get_permissions.side_effect = errors.ChannelPrivateError(request=None)
    assert await TelethonPoster(c).can_post(-1001234567890) is False


async def test_send_video_returns_id_and_uses_html():
    c = Client()
    mid = await TelethonPoster(c).send_video(-100, Path("/v.mp4"), "<b>T</b>", 1.0, 320, 240,
                                             None, False, True, None)
    assert mid == 77
    kw = c.send_file.call_args.kwargs
    assert kw["parse_mode"] == "html" and kw["silent"] is True and kw["supports_streaming"]


async def test_send_video_write_forbidden_becomes_poster_error():
    c = Client()
    c.send_file.side_effect = errors.ChatWriteForbiddenError(request=None)
    with pytest.raises(PosterError, match="admin"):
        await TelethonPoster(c).send_video(-100, Path("/v.mp4"), "", 1.0, 1, 1, None, False,
                                           False, None)


async def test_edit_not_modified_is_ignored_and_missing_raises():
    c = Client()
    c.edit_message.side_effect = errors.MessageNotModifiedError(request=None)
    await TelethonPoster(c).edit_caption(-100, 5, "x")
    c.edit_message.side_effect = errors.MessageIdInvalidError(request=None)
    with pytest.raises(PosterError, match="not found"):
        await TelethonPoster(c).edit_caption(-100, 5, "x")


async def test_delete_missing_message_raises():
    c = Client()
    await TelethonPoster(c).delete(-100, 5)
    c.delete_messages.return_value = [SimpleNamespace(pts_count=0)]
    with pytest.raises(PosterError, match="not found"):
        await TelethonPoster(c).delete(-100, 5)


async def test_long_flood_wait_is_poster_error_without_retry():
    c = Client()
    c.send_file.side_effect = errors.FloodWaitError(request=None, capture=600)
    with pytest.raises(PosterError, match="600"):
        await TelethonPoster(c).send_video(-100, Path("/v.mp4"), "", 1.0, 1, 1, None, False,
                                           False, None)
    assert c.send_file.await_count == 1


def forum():
    return channel(broadcast=False, megagroup=True, username=None)


async def test_create_topic_returns_id_from_service_message():
    c = Client()
    c.get_entity.return_value = forum()
    created = types.MessageService(id=45, peer_id=types.PeerChannel(1234567890), date=None,
                                   action=types.MessageActionTopicCreate(title="Ep 1",
                                                                         icon_color=0))
    c.reply = types.Updates(updates=[types.UpdateMessageID(id=45, random_id=1),
                                     types.UpdateNewChannelMessage(created, 1, 1)],
                            users=[], chats=[], date=None, seq=0)
    assert await TelethonPoster(c).create_topic(-1001234567890, "Ep 1") == 45
    req = c.requests[0]
    assert isinstance(req, functions.messages.CreateForumTopicRequest) and req.title == "Ep 1"


@pytest.mark.parametrize("exc, match", [
    (errors.ChannelForumMissingError(request=None), "turned on"),
    (errors.ChatAdminRequiredError(request=None), "Manage topics"),
])
async def test_create_topic_errors_are_readable(exc, match):
    c = Client()
    c.get_entity.return_value = forum()
    c.reply = exc
    with pytest.raises(PosterError, match=match):
        await TelethonPoster(c).create_topic(-1001234567890, "Ep 1")


async def test_topic_title_found_and_missing():
    c = Client()
    c.get_entity.return_value = forum()
    topic = types.ForumTopic(id=45, date=None, peer=types.PeerChannel(1234567890), title="Ep 1",
                             icon_color=0, top_message=45, read_inbox_max_id=0,
                             read_outbox_max_id=0, unread_count=0, unread_mentions_count=0,
                             unread_reactions_count=0, unread_poll_votes_count=0,
                             from_id=types.PeerUser(1),
                             notify_settings=types.PeerNotifySettings())
    c.reply = SimpleNamespace(topics=[topic])
    assert await TelethonPoster(c).topic_title(-1001234567890, 45) == "Ep 1"
    c.reply = SimpleNamespace(topics=[types.ForumTopicDeleted(id=46)])
    with pytest.raises(PosterError, match="no topic 46"):
        await TelethonPoster(c).topic_title(-1001234567890, 46)


async def test_send_video_into_topic_replies_to_it():
    c = Client()
    await TelethonPoster(c).send_video(-100, Path("/v.mp4"), "", 1.0, 1, 1, None, False,
                                       False, None, topic_id=45)
    assert c.send_file.call_args.kwargs["reply_to"] == 45


def emoji_doc(doc_id, alt):
    return SimpleNamespace(id=doc_id, attributes=[
        types.DocumentAttributeImageSize(w=100, h=100),
        types.DocumentAttributeCustomEmoji(alt=alt, stickerset=types.InputStickerSetEmpty())])


async def test_topic_icons_fetched_once_and_sent_with_topic():
    c = Client()
    c.reply = SimpleNamespace(documents=[emoji_doc(5001, "🎬"), emoji_doc(5002, "⚡️")])
    tp = TelethonPoster(c)
    assert await tp.topic_icons() == {"🎬": 5001, "⚡️": 5002}
    assert await tp.topic_icons() == {"🎬": 5001, "⚡️": 5002}
    assert len(c.requests) == 1
    assert isinstance(c.requests[0].stickerset, types.InputStickerSetEmojiDefaultTopicIcons)
    c.get_entity.return_value = forum()
    c.reply = types.Updates(updates=[], users=[], chats=[], date=None, seq=0)
    with pytest.raises(PosterError):
        await tp.create_topic(-1001234567890, "Ep 1", 5001)
    assert c.requests[-1].icon_emoji_id == 5001
