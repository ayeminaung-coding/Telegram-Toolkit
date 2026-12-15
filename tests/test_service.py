from tests.conftest import FakePort


async def test_fake_port_records(tmp_path):
    src = tmp_path / "clip.mp4"
    src.write_bytes(b"data")
    port = FakePort(clips={(1, 10): src})
    seen = []
    out = await port.download_video(1, 10, tmp_path / "d.mp4", lambda a, b: seen.append((a, b)))
    assert out.read_bytes() == b"data"
    assert seen[-1] == (4, 4)
    mid = await port.send_text(1, "hi", [[("A", "a:1")]])
    await port.edit_text(1, mid, "edited")
    assert port.texts[-1] == (1, mid, "edited", None)
    assert ("send_text", 1, "hi") in [c[:3] for c in port.calls]


import asyncio

import pytest

from tgmerger.config import load_config
from tgmerger.service import BotService, IncomingVideo
from tgmerger.states import JobState

BASE = {"API_ID": "1", "API_HASH": "h", "BOT_TOKEN": "t", "ADMIN_ID": "9"}
NOW = 1_000_000.0
SUMMARY_DELAY = 0.01


async def settle():
    await asyncio.sleep(SUMMARY_DELAY * 5)


class StubRunner:
    def __init__(self):
        self.enqueued, self.cancelled = [], []
        self.recovered = []
        self.queued = 0

    def enqueue(self, job_id):
        self.enqueued.append(job_id)

    def cancel(self, job_id):
        self.cancelled.append(job_id)
        return True

    def queue_position(self, job_id):
        return 1 if job_id in self.enqueued else None

    def queued_count(self):
        return self.queued

    def recover_on_startup(self):
        return self.recovered


@pytest.fixture
def svc(db, fake_port):
    return make_svc(db, fake_port)


def make_svc(db, port, **env):
    cfg = load_config({**BASE, "ALLOWED_USER_IDS": "1,2", **{k: str(v) for k, v in env.items()}})
    return BotService(db, cfg, StubRunner(), port, summary_delay=SUMMARY_DELAY)


def vid(user=1, mid=1, doc=None, post=None, size=1000):
    return IncomingVideo(user_id=user, chat_id=user, message_id=mid,
                         document_id=doc if doc is not None else mid * 10 + user,
                         file_size=size, duration=60.0,
                         fwd_channel_id=100 if post is not None else None,
                         fwd_post_id=post, caption_first_line="Ep")


async def test_not_allowed_gets_id(svc):
    r = await svc.on_video(555, 555, vid(user=555))
    assert "555" in r.text and r.react is None


async def test_myid_for_anyone(svc):
    assert "777" in (await svc.on_myid(777)).text


async def test_video_reacts(svc):
    r = await svc.on_video(1, 1, vid(doc=5))
    assert r.react == "👍" and r.text is None
    r2 = await svc.on_video(1, 1, vid(mid=2, doc=5))
    assert r2.react is None and "already in your list" in r2.text


async def test_parts_limit(db, fake_port):
    svc = make_svc(db, fake_port, MAX_PARTS=2)
    await svc.on_video(1, 1, vid(mid=1))
    await svc.on_video(1, 1, vid(mid=2))
    r = await svc.on_video(1, 1, vid(mid=3))
    assert "Up to 2 parts" in r.text
    assert len(db.waiting_videos(1)) == 2


@pytest.mark.parametrize("count", [0, 1])
async def test_merge_needs_two(svc, db, count):
    for m in range(count):
        await svc.on_video(1, 1, vid(mid=m + 1))
    r = await svc.on_merge(1, 1)
    assert "at least 2" in r.text
    assert db.active_job(1) is None
    assert len(db.waiting_videos(1)) == count


async def test_merge_queues_and_enqueues(svc, db, fake_port):
    await svc.on_video(1, 1, vid(mid=1, post=10))
    await svc.on_video(1, 1, vid(mid=2, post=11))
    await svc.on_merge(1, 1)
    job = db.active_job(1)
    assert job.state is JobState.QUEUED
    assert svc.runner.enqueued == [job.id]
    chat, msg_id, text, _ = fake_port.texts[-1]
    assert job.status_msg_id == msg_id
    assert "2 parts" in text and "Position 1" in text


async def test_merge_out_of_order_prompts(svc, db, fake_port):
    await svc.on_video(1, 1, vid(mid=1, post=11))
    await svc.on_video(1, 1, vid(mid=2, post=10))
    await svc.on_merge(1, 1)
    job = db.active_job(1)
    assert job.state is JobState.AWAITING_ORDER
    buttons = fake_port.texts[-1][3]
    assert [b[1] for row in buttons for b in row] == [
        f"ord:as:{job.id}", f"ord:ch:{job.id}", f"ord:x:{job.id}"]
    assert svc.runner.enqueued == []


async def test_order_choice_queues(svc, db, fake_port):
    await svc.on_video(1, 1, vid(mid=1, post=11))
    await svc.on_video(1, 1, vid(mid=2, post=10))
    await svc.on_merge(1, 1)
    job = db.active_job(1)
    await svc.on_callback(1, f"ord:ch:{job.id}")
    j = db.get_job(job.id)
    assert j.state is JobState.QUEUED and j.mode == "channel_order"
    assert svc.runner.enqueued == [job.id]


async def test_merge_while_active(svc):
    for m in (1, 2):
        await svc.on_video(1, 1, vid(mid=m))
    await svc.on_merge(1, 1)
    for m in (3, 4):
        await svc.on_video(1, 1, vid(mid=m))
    r = await svc.on_merge(1, 1)
    assert "still in progress" in r.text


async def test_failed_job_does_not_block_merge(svc, db):
    for m in (1, 2):
        await svc.on_video(1, 1, vid(mid=m))
    await svc.on_merge(1, 1)
    job = db.active_job(1)
    db.set_state(job.id, JobState.RUNNING)
    db.set_state(job.id, JobState.FAILED)
    for m in (3, 4):
        await svc.on_video(1, 1, vid(mid=m))
    await svc.on_merge(1, 1)
    assert db.active_job(1).id != job.id


async def test_too_big_non_admin_only(db, fake_port):
    svc = make_svc(db, fake_port, MAX_JOB_MB=1)
    big = 600 * 1024
    for m in (1, 2):
        await svc.on_video(1, 1, vid(mid=m, size=big))
        await svc.on_video(9, 9, vid(user=9, mid=m, size=big))
    r = await svc.on_merge(1, 1)
    assert "at most" in r.text and db.active_job(1) is None
    await svc.on_merge(9, 9)
    assert db.active_job(9).state is JobState.QUEUED


async def test_queue_full(db, fake_port):
    svc = make_svc(db, fake_port, MAX_QUEUE=1)
    svc.runner.queued = 1
    for m in (1, 2):
        await svc.on_video(1, 1, vid(mid=m))
    r = await svc.on_merge(1, 1)
    assert "busy" in r.text and db.active_job(1) is None


async def test_callback_other_user_ignored(svc, db):
    for m in (1, 2):
        await svc.on_video(1, 1, vid(mid=m))
    await svc.on_merge(1, 1)
    job = db.active_job(1)
    await svc.on_callback(2, f"cancel:{job.id}")
    await svc.on_callback(2, f"discard:{job.id}")
    assert svc.runner.cancelled == [] and db.get_job(job.id) is not None


async def test_order_cancel_returns_videos(svc, db):
    await svc.on_video(1, 1, vid(mid=1, post=11))
    await svc.on_video(1, 1, vid(mid=2, post=10))
    await svc.on_merge(1, 1)
    job = db.active_job(1)
    await svc.on_callback(1, f"ord:x:{job.id}")
    assert db.get_job(job.id) is None
    assert len(db.waiting_videos(1)) == 2


async def test_retry_and_discard(svc, db):
    for m in (1, 2):
        await svc.on_video(1, 1, vid(mid=m))
    await svc.on_merge(1, 1)
    job = db.active_job(1)
    db.set_state(job.id, JobState.RUNNING)
    db.set_state(job.id, JobState.FAILED)
    await svc.on_callback(1, f"retry:{job.id}")
    assert db.get_job(job.id).state is JobState.QUEUED
    assert svc.runner.enqueued.count(job.id) == 2
    db.set_state(job.id, JobState.RUNNING)
    db.set_state(job.id, JobState.FAILED)
    await svc.on_callback(1, f"discard:{job.id}")
    assert db.get_job(job.id) is None


async def test_cancel_clears_waiting(svc, db):
    for m in (1, 2, 3):
        await svc.on_video(1, 1, vid(mid=m))
    r = await svc.on_cancel(1)
    assert "Cleared 3" in r.text and db.waiting_videos(1) == []
    assert "No videos waiting" in (await svc.on_cancel(1)).text


async def test_cancel_stops_active_job(svc, db):
    for m in (1, 2):
        await svc.on_video(1, 1, vid(mid=m))
    await svc.on_merge(1, 1)
    job = db.active_job(1)
    await svc.on_cancel(1)
    assert svc.runner.cancelled == [job.id]


async def test_list_and_status(svc):
    assert "No videos" in (await svc.on_list(1)).text
    for m in (1, 2):
        await svc.on_video(1, 1, vid(mid=m))
    assert "2 videos waiting" in (await svc.on_list(1)).text
    assert "No merge" in (await svc.on_status(1)).text
    await svc.on_merge(1, 1)
    assert "queued" in (await svc.on_status(1)).text


async def test_admin_allow_deny(svc, db):
    r = await svc.on_allow(9, "42")
    assert "42" in r.text
    assert (await svc.on_video(42, 42, vid(user=42))).react == "👍"
    assert "42" in (await svc.on_users(9)).text
    await svc.on_deny(9, "42")
    assert (await svc.on_video(42, 42, vid(user=42, mid=2))).react is None
    refused = await svc.on_allow(1, "43")
    assert "can't use" in refused.text and 43 not in db.allowed_users()


async def test_offline_warning_sent(svc, db, fake_port):
    await svc.on_video(1, 1, vid(mid=1))
    db.set_meta("last_seen", str(NOW - 7 * 3600))
    await svc.on_startup(NOW)
    warned = [c for c in fake_port.calls if c[0] == "send_text" and "offline" in c[2]]
    assert [c[1] for c in warned] == [1]
    assert float(db.get_meta("last_seen")) == NOW


async def test_no_offline_warning_first_run(svc, db, fake_port):
    await svc.on_video(1, 1, vid(mid=1))
    await svc.on_startup(NOW)
    assert not [c for c in fake_port.calls if c[0] == "send_text"]


async def test_startup_tells_recovered_users(svc, db, fake_port):
    for m in (1, 2):
        await svc.on_video(1, 1, vid(mid=m))
    job = db.claim_job(1, 1, 5, JobState.QUEUED, "as_sent")
    svc.runner.recovered = [job]
    await svc.on_startup(NOW)
    assert any("restarted" in c[2] for c in fake_port.calls if c[0] == "send_text")


async def test_startup_resends_order_prompt(svc, db, fake_port):
    await svc.on_video(1, 1, vid(mid=1, post=11))
    await svc.on_video(1, 1, vid(mid=2, post=10))
    await svc.on_merge(1, 1)
    job = db.active_job(1)
    fake_port.calls.clear()
    await svc.on_startup(NOW)
    sent = [c for c in fake_port.calls if c[0] == "send_text"]
    assert sent and sent[0][3][0][0][1] == f"ord:as:{job.id}"
    assert db.get_job(job.id).status_msg_id == fake_port.texts[-1][1]


async def test_queued_message_has_cancel_button(svc, db, fake_port):
    for m in (1, 2):
        await svc.on_video(1, 1, vid(mid=m))
    await svc.on_merge(1, 1)
    job = db.active_job(1)
    assert fake_port.texts[-1][3] == [[("❌ Cancel", f"cancel:{job.id}")]]


async def test_merge_releases_job_if_status_message_fails(db, fake_port):
    svc = make_svc(db, fake_port)
    for m in (1, 2):
        await svc.on_video(1, 1, vid(mid=m))

    async def boom(*a, **k):
        raise RuntimeError("telegram down")

    fake_port.send_text = boom
    with pytest.raises(RuntimeError):
        await svc.on_merge(1, 1)
    assert db.active_job(1) is None
    assert len(db.waiting_videos(1)) == 2
    assert svc.runner.enqueued == []


async def test_received_summary_after_forwarding(svc, fake_port):
    for m in (1, 2, 3):
        await svc.on_video(1, 1, vid(mid=m))
    await settle()
    sends = [c for c in fake_port.calls if c[0] == "send_text"]
    assert len(sends) == 1
    _, chat, text, buttons = sends[0]
    assert chat == 1 and "3 parts received" in text and "/merge" in text
    assert buttons == [[("🔀 Merge now", "merge")]]


async def test_received_summary_is_edited_not_resent(svc, fake_port):
    await svc.on_video(1, 1, vid(mid=1))
    await settle()
    await svc.on_video(1, 1, vid(mid=2))
    await settle()
    assert [c[0] for c in fake_port.calls] == ["send_text", "edit_text"]
    first_id = fake_port.texts[0][1]
    assert fake_port.texts[-1][1] == first_id and "2 parts received" in fake_port.texts[-1][2]


async def test_merge_button_starts_merge(svc, db, fake_port):
    await svc.on_video(1, 1, vid(mid=1))
    await svc.on_video(1, 1, vid(mid=2))
    await settle()
    await svc.on_callback(1, "merge", chat_id=1)
    job = db.active_job(1)
    assert job is not None and svc.runner.enqueued == [job.id]


async def test_merge_drops_pending_summary(svc, fake_port):
    await svc.on_video(1, 1, vid(mid=1))
    await svc.on_video(1, 1, vid(mid=2))
    await svc.on_merge(1, 1)
    await settle()
    assert not any("parts received" in c[2] for c in fake_port.calls if c[0] == "send_text")


async def test_next_batch_after_merge_gets_new_summary(svc, fake_port):
    await svc.on_video(1, 1, vid(mid=1))
    await svc.on_video(1, 1, vid(mid=2))
    await settle()
    await svc.on_merge(1, 1)
    job_id = svc.db.active_job(1).id
    svc.db.set_state(job_id, JobState.RUNNING)
    svc.db.set_state(job_id, JobState.DONE)
    await svc.on_video(1, 1, vid(mid=3))
    await settle()
    summaries = [c for c in fake_port.calls if c[0] == "send_text" and "received" in c[2]]
    assert len(summaries) == 2 and "1 parts received" in summaries[1][2]


def datas(buttons):
    return [data for row in buttons for _label, data in row]


async def test_language_command_offers_choices(svc):
    r = await svc.on_language(1)
    assert datas(r.buttons) == ["lang:en", "lang:my"]
    assert [label for row in r.buttons for label, _ in row] == ["English", "မြန်မာ"]


async def test_choosing_language_switches_that_users_replies(svc):
    r = await svc.on_callback(1, "lang:my", chat_id=1)
    assert r.edit and "မြန်မာ" in r.text
    assert (await svc.on_list(1)).text == "📭 စောင့်နေတဲ့ ဗီဒီယို မရှိပါ။"
    assert (await svc.on_list(2)).text == "📭 No videos waiting."
    await svc.on_callback(1, "lang:en", chat_id=1)
    assert (await svc.on_list(1)).text == "📭 No videos waiting."


async def test_unknown_language_ignored(svc, db):
    r = await svc.on_callback(1, "lang:xx", chat_id=1)
    assert r.text is None and db.get_language(1) is None


async def test_stranger_can_pick_language(svc):
    await svc.on_callback(555, "lang:my", chat_id=555)
    r = await svc.on_video(555, 555, vid(user=555))
    assert "သုံးခွင့်မရှိသေးပါ" in r.text and "555" in r.text


async def test_help_opens_guide_menu(svc, db, fake_port):
    r = await svc.on_help(1)
    assert "Forward" in r.text and "/merge" in r.text
    assert set(datas(r.buttons)) == {"guide:merge", "guide:order", "guide:problems",
                                     "guide:commands", "lang"}
    admin = make_svc(db, fake_port)
    assert "guide:admin" in datas((await admin.on_help(9)).buttons)


async def test_admin_guide_shows_posting(svc, db, fake_port):
    admin = make_svc(db, fake_port)
    home = await admin.on_help(9)
    assert "guide:post" in datas(home.buttons)
    assert "📢" in home.text
    assert home.text.rstrip().endswith("Tap a topic to learn more.")
    page = await admin.on_callback(9, "guide:post", chat_id=9)
    assert "Post messages" in page.text and "1024" in page.text
    assert datas(page.buttons) == ["guide:home"]


async def test_member_guide_hides_posting(svc):
    home = await svc.on_help(1)
    assert "guide:post" not in datas(home.buttons)
    assert "📢" not in home.text
    assert (await svc.on_callback(1, "guide:post", chat_id=1)).text is None


async def test_guide_page_edits_in_place_with_back(svc):
    r = await svc.on_callback(1, "guide:merge", chat_id=1)
    assert r.edit and "How to merge" in r.text
    assert datas(r.buttons) == ["guide:home"]
    home = await svc.on_callback(1, "guide:home", chat_id=1)
    assert home.edit and home.text == (await svc.on_help(1)).text


async def test_guide_admin_page_only_for_admin(svc):
    assert (await svc.on_callback(1, "guide:admin", chat_id=1)).text is None
    assert "/allow" in (await svc.on_callback(9, "guide:admin", chat_id=9)).text
    assert (await svc.on_callback(1, "guide:bogus", chat_id=1)).text is None


async def test_guide_follows_language(svc):
    await svc.on_callback(1, "lang:my", chat_id=1)
    r = await svc.on_callback(1, "guide:order", chat_id=1)
    assert "အစဉ်" in r.text and r.buttons == [[("⬅️ နောက်သို့", "guide:home")]]


async def test_language_button_on_guide_shows_choices(svc):
    r = await svc.on_callback(1, "lang", chat_id=1)
    assert r.edit and datas(r.buttons) == ["lang:en", "lang:my"]


async def test_choosing_language_returns_to_guide(svc):
    r = await svc.on_callback(1, "lang:my", chat_id=1)
    assert "guide:merge" in datas(r.buttons)


async def test_queued_and_summary_use_users_language(svc, fake_port):
    await svc.on_callback(1, "lang:my", chat_id=1)
    await svc.on_video(1, 1, vid(mid=1))
    await svc.on_video(1, 1, vid(mid=2))
    await settle()
    assert "အပိုင်း 2 ခု ရောက်ပြီ" in fake_port.texts[-1][2]
    await svc.on_merge(1, 1)
    assert "တန်းစီထားပါပြီ" in fake_port.texts[-1][2]
