import pytest
from mcp import Client

from tests.conftest import make_clip, requires_ffmpeg
from tgmerger.poster.server import create_server

TOOLS = {"add_chat", "list_chats", "remove_chat", "post_video", "edit_post", "delete_post",
         "list_posts", "create_topic", "add_topic", "list_topics", "list_topic_icons"}


def text_of(result) -> str:
    return "".join(getattr(c, "text", "") for c in result.content)


async def test_tool_names(poster):
    async with Client(create_server(lambda: poster)) as client:
        tools = (await client.list_tools()).tools
    assert {t.name for t in tools} == TOOLS
    assert all(t.description for t in tools)


@requires_ffmpeg
async def test_post_video_roundtrip(poster, fake_tg, tmp_path):
    clip = make_clip(tmp_path, "ep1.mp4", seconds=1.0)
    seen = []

    async def on_progress(progress, total, message):
        seen.append((progress, total))

    async with Client(create_server(lambda: poster)) as client:
        added = await client.call_tool("add_chat", {"chat": "@pubchan", "name": "drama"})
        assert not added.is_error, text_of(added)
        result = await client.call_tool(
            "post_video", {"chat": "drama", "video_path": str(clip), "title": "Ep 1"},
            progress_callback=on_progress)
    assert not result.is_error, text_of(result)
    assert "message_id" in text_of(result)
    assert fake_tg.sent[0]["caption"] == "<b>Ep 1</b>"
    assert seen


async def test_poster_error_is_tool_error(poster):
    async with Client(create_server(lambda: poster)) as client:
        result = await client.call_tool("post_video", {"chat": "@pubchan",
                                                       "video_path": "videos/ep1.mp4"})
    assert result.is_error
    assert "absolute" in text_of(result)


async def test_empty_strings_become_none(poster, fake_tg):
    async with Client(create_server(lambda: poster)) as client:
        result = await client.call_tool("edit_post", {"chat": "@pubchan", "message_id": 5,
                                                      "title": "", "description": "Hi"})
    assert not result.is_error, text_of(result)
    assert ("edit_caption", -1001, 5, "Hi") in fake_tg.calls


def test_main_bad_env_exits_2(tmp_path, capsys, monkeypatch):
    from tgmerger.poster.__main__ import main
    for key in ("API_ID", "API_HASH", "BOT_TOKEN", "ADMIN_ID"):
        monkeypatch.delenv(key, raising=False)
    env = tmp_path / ".env"
    env.write_text("LANGUAGE=en\n")
    assert main(["--env", str(env)]) == 2
    out = capsys.readouterr()
    assert "API_ID is required" in out.err
    assert out.out == ""


async def test_unexpected_telegram_error_is_readable(poster, fake_tg):
    from telethon import errors

    async def private(*a):
        raise errors.ChannelPrivateError(request=None)
    fake_tg.edit_caption = private
    async with Client(create_server(lambda: poster)) as client:
        result = await client.call_tool("edit_post", {"chat": "@pubchan", "message_id": 5,
                                                      "title": "T"})
    assert result.is_error
    assert "Telegram refused the request" in text_of(result) and "private" in text_of(result)


@requires_ffmpeg
async def test_create_topic_then_post_into_it(poster, fake_tg, tmp_path):
    clip = make_clip(tmp_path, "ep1.mp4", seconds=1.0)
    async with Client(create_server(lambda: poster)) as client:
        made = await client.call_tool("create_topic", {"chat": "-1003", "title": "Episode 1"})
        assert not made.is_error, text_of(made)
        result = await client.call_tool("post_video", {"chat": "-1003", "topic": "episode 1",
                                                       "video_path": str(clip)})
    assert not result.is_error, text_of(result)
    made_id = next(tid for tid, t in fake_tg.topics.items() if t == "Episode 1")
    assert f'"topic_id": {made_id}' in text_of(made).replace("\n", "")
    assert fake_tg.sent[0]["topic_id"] == made_id
