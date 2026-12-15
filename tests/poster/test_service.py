import pytest

from tests.conftest import make_clip, requires_ffmpeg
from tgmerger.poster import PosterError
from tgmerger.poster import service as service_mod


@pytest.fixture
def clip(tmp_path):
    return make_clip(tmp_path, "ep1.mp4", seconds=1.0)


@requires_ffmpeg
async def test_post_video_to_saved_name(poster, fake_tg, clip):
    await poster.add_chat("@pubchan", "Drama")
    result = await poster.post_video("drama", str(clip), title="Ep 1", description="Finale")
    sent = fake_tg.sent[0]
    assert sent["chat_id"] == -1001
    assert sent["caption"] == "<b>Ep 1</b>\n\nFinale"
    assert (sent["width"], sent["height"]) == (320, 240)
    assert sent["duration"] == pytest.approx(1.0, abs=0.2)
    assert fake_tg.thumb_existed is True
    assert result["link"] == f"https://t.me/pubchan/{result['message_id']}"
    assert result["chat_id"] == -1001
    posts = await poster.list_posts()
    assert len(posts) == 1 and posts[0]["file_name"] == "ep1.mp4"
    assert isinstance(posts[0]["created_at"], str)


@requires_ffmpeg
async def test_post_video_private_link_ref(poster, fake_tg, clip):
    result = await poster.post_video("https://t.me/c/2/9", str(clip))
    assert fake_tg.sent[0]["chat_id"] == -1002
    assert result["link"].startswith("https://t.me/c/2/")


@requires_ffmpeg
async def test_saved_name_beats_username(poster, fake_tg, clip):
    await poster.add_chat("@pubchan", "secret")
    await poster.post_video("SECRET", str(clip))
    assert fake_tg.sent[0]["chat_id"] == -1001


@pytest.mark.parametrize("kind", ["relative", "missing", "directory", "text"])
async def test_post_video_rejects_bad_paths(poster, fake_tg, tmp_path, kind):
    txt = tmp_path / "notes.txt"
    txt.write_text("hello")
    path = {"relative": "videos/ep1.mp4", "missing": str(tmp_path / "nope.mp4"),
            "directory": str(tmp_path), "text": str(txt)}[kind]
    with pytest.raises(PosterError):
        await poster.post_video("@pubchan", path)
    assert fake_tg.sent == []


@requires_ffmpeg
async def test_post_video_rejects_too_big(tmp_path, fake_tg, clip):
    from tgmerger.poster.service import PosterService
    from tgmerger.poster.store import PosterStore
    svc = PosterService(PosterStore(tmp_path / "p.db"), fake_tg, max_upload_mb=0, work_dir=tmp_path)
    with pytest.raises(PosterError, match="MB"):
        await svc.post_video("@pubchan", str(clip))
    assert fake_tg.sent == []


@requires_ffmpeg
async def test_post_video_rejects_long_caption_before_resolve(poster, fake_tg, clip):
    with pytest.raises(PosterError, match="1024"):
        await poster.post_video("@pubchan", str(clip), description="a" * 1100)
    assert not any(c[0] == "resolve" for c in fake_tg.calls)


@requires_ffmpeg
async def test_post_video_bot_not_admin(poster, fake_tg, clip):
    fake_tg.blocked.add(-1001)
    with pytest.raises(PosterError, match="admin"):
        await poster.post_video("@pubchan", str(clip))
    assert fake_tg.sent == []
    assert await poster.list_posts() == []


async def test_add_chat_refuses_when_cannot_post(poster, fake_tg):
    fake_tg.blocked.add(-1001)
    with pytest.raises(PosterError, match="admin"):
        await poster.add_chat("@pubchan", "drama")
    assert poster.list_chats() == []


async def test_add_and_list_chats(poster):
    added = await poster.add_chat("@pubchan", "Drama")
    assert added == {"name": "drama", "chat_id": -1001, "title": "Pub", "kind": "channel",
                     "username": "pubchan", "can_post": True}
    assert poster.list_chats() == [{"name": "drama", "chat_id": -1001, "title": "Pub",
                                     "kind": "channel", "username": "pubchan"}]
    assert poster.remove_chat("drama") == {"removed": "drama"}


@requires_ffmpeg
async def test_thumbnail_failure_still_posts(poster, fake_tg, clip, monkeypatch):
    async def boom(*a, **k):
        raise RuntimeError("no thumb")
    monkeypatch.setattr(service_mod, "thumbnail", boom)
    await poster.post_video("@pubchan", str(clip))
    assert fake_tg.sent[0]["thumb"] is None


@requires_ffmpeg
async def test_edit_and_delete_post_update_log(poster, fake_tg, clip):
    r = await poster.post_video("@pubchan", str(clip), title="Old")
    mid = r["message_id"]
    edited = await poster.edit_post("@pubchan", mid, "New", "Desc")
    assert edited == {"chat_id": -1001, "message_id": mid, "caption": "<b>New</b>\n\nDesc"}
    assert ("edit_caption", -1001, mid, "<b>New</b>\n\nDesc") in fake_tg.calls
    assert (await poster.list_posts("@pubchan"))[0]["caption"] == "<b>New</b>\n\nDesc"
    assert await poster.delete_post("@pubchan", mid) == {"deleted": True, "chat_id": -1001,
                                                     "message_id": mid}
    assert ("delete", -1001, mid) in fake_tg.calls
    assert await poster.list_posts() == []


async def test_edit_post_long_caption_not_sent(poster, fake_tg):
    with pytest.raises(PosterError):
        await poster.edit_post("@pubchan", 5, None, "a" * 1100)
    assert not any(c[0] == "edit_caption" for c in fake_tg.calls)


def test_remove_unknown_chat_raises(poster):
    with pytest.raises(PosterError):
        poster.remove_chat("nope")


@requires_ffmpeg
async def test_post_video_rejects_image(poster, fake_tg, tmp_path):
    import subprocess
    img = tmp_path / "cover.jpg"
    subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "lavfi", "-i",
                    "testsrc=size=320x240", "-frames:v", "1", str(img)], check=True)
    with pytest.raises(PosterError, match="not a video"):
        await poster.post_video("@pubchan", str(img))
    assert fake_tg.sent == []


async def test_create_topic_saves_and_links(poster, fake_tg):
    result = await poster.create_topic("-1003", "  Episode 1 ")
    assert ("create_topic", -1003, "Episode 1", None) in fake_tg.calls
    assert result["icon"] is None
    assert result["title"] == "Episode 1"
    assert result["link"] == f"https://t.me/c/3/{result['topic_id']}"
    assert [t["title"] for t in await poster.list_topics("-1003")] == ["Episode 1"]


@pytest.mark.parametrize("chat, title, match", [
    ("-1003", "", "title"),
    ("-1003", "x" * 129, "128"),
    ("@pubchan", "Ep", "channel"),
])
async def test_create_topic_refusals(poster, fake_tg, chat, title, match):
    with pytest.raises(PosterError, match=match):
        await poster.create_topic(chat, title)
    assert not any(c[0] == "create_topic" for c in fake_tg.calls)


async def test_add_topic_by_link_checks_telegram(poster, fake_tg):
    result = await poster.add_topic("-1003", "https://t.me/c/3/8/120")
    assert result["topic_id"] == 8 and result["title"] == "Trailers"
    with pytest.raises(PosterError, match="no topic 99"):
        await poster.add_topic("-1003", "99")
    with pytest.raises(PosterError, match="ID or link"):
        await poster.add_topic("-1003", "Trailers")


@requires_ffmpeg
async def test_post_video_into_topic(poster, fake_tg, clip):
    await poster.add_topic("-1003", "8")
    result = await poster.post_video("-1003", str(clip), topic="TRAILERS")
    assert fake_tg.sent[0]["topic_id"] == 8
    assert result["topic_id"] == 8
    assert result["link"] == f"https://t.me/c/3/8/{result['message_id']}"
    await poster.post_video("-1003", str(clip), topic="https://t.me/c/3/7")
    assert fake_tg.sent[1]["topic_id"] == 7
    await poster.post_video("-1003", str(clip), topic="1")  # General
    assert fake_tg.sent[2]["topic_id"] is None


@requires_ffmpeg
async def test_post_video_topic_refusals_send_nothing(poster, fake_tg, clip):
    with pytest.raises(PosterError, match="No topic named"):
        await poster.post_video("-1003", str(clip), topic="Unknown")
    with pytest.raises(PosterError, match="channel"):
        await poster.post_video("@pubchan", str(clip), topic="5")
    assert fake_tg.sent == []


@pytest.mark.parametrize("icon, doc_id, shown", [("🎬", 5001, "🎬"), ("⚡", 5002, "⚡️"),
                                                ("⚡️", 5002, "⚡️")])
async def test_create_topic_with_icon(poster, fake_tg, icon, doc_id, shown):
    result = await poster.create_topic("-1003", "Ep 1", icon=f" {icon} ")
    assert ("create_topic", -1003, "Ep 1", doc_id) in fake_tg.calls
    assert result["icon"] == shown


async def test_create_topic_unknown_icon_lists_allowed(poster, fake_tg):
    with pytest.raises(PosterError, match="🐱 can't be a topic icon.*🎬 ⚡️"):
        await poster.create_topic("-1003", "Ep 1", icon="🐱")
    assert not any(c[0] == "create_topic" for c in fake_tg.calls)
    assert await poster.list_topic_icons() == ["🎬", "⚡️"]
