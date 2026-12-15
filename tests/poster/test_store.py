import pytest

from tgmerger.poster.store import PostRow, PosterStore
from tgmerger.poster.text import ChatInfo

PUB = ChatInfo(-1001, "Pub", "channel", "pub")
SECRET = ChatInfo(-1002, "Secret", "group", None)


@pytest.fixture
def store(tmp_path):
    s = PosterStore(tmp_path / "poster.db")
    yield s
    s.close()


def test_save_and_get_chat_case_insensitive(store):
    store.save_chat(" Drama ", PUB)
    assert store.get_chat("DRAMA") == PUB
    assert store.list_chats()[0][0] == "drama"
    assert store.get_chat("other") is None


def test_save_chat_overwrites(store):
    store.save_chat("drama", PUB)
    store.save_chat("Drama", SECRET)
    assert store.list_chats() == [("drama", SECRET)]


def test_remove_chat(store):
    store.save_chat("drama", PUB)
    assert store.remove_chat("DRAMA") is True
    assert store.remove_chat("drama") is False


def test_posts_newest_first_and_filtered(store):
    store.add_post(-1001, 1, "a.mp4", "A", now=1)
    store.add_post(-1002, 2, "b.mp4", "B", now=2)
    store.add_post(-1001, 3, "c.mp4", "C", now=3)
    assert [p.message_id for p in store.list_posts(None, 10)] == [3, 2, 1]
    assert [p.message_id for p in store.list_posts(-1001, 10)] == [3, 1]
    assert store.list_posts(None, 1) == [PostRow(-1001, 3, "c.mp4", "C", 3.0)]


def test_update_caption_and_delete_post(store):
    store.add_post(-1001, 1, "a.mp4", "A", now=1)
    store.update_caption(-1001, 1, "New")
    assert store.list_posts(None, 10)[0].caption == "New"
    store.delete_post(-1001, 1)
    assert store.list_posts(None, 10) == []


def test_reopen_keeps_data(tmp_path):
    s = PosterStore(tmp_path / "p.db")
    s.save_chat("drama", PUB)
    s.add_post(-1001, 1, "a.mp4", "A", now=1)
    s.close()
    s = PosterStore(tmp_path / "p.db")
    assert s.get_chat("drama") == PUB
    assert len(s.list_posts(None, 10)) == 1
    s.close()


def test_topics_saved_per_chat_and_found_by_title(store):
    store.save_topic(-1003, 7, "Trailers")
    store.save_topic(-1003, 9, "Episode 1")
    store.save_topic(-1004, 5, "Trailers")
    assert store.list_topics(-1003) == [(7, "Trailers"), (9, "Episode 1")]
    assert store.find_topic(-1003, " trailers ") == 7
    assert store.find_topic(-1004, "Trailers") == 5
    assert store.find_topic(-1003, "missing") is None


def test_topic_resave_updates_title_and_newest_duplicate_wins(store):
    store.save_topic(-1003, 7, "Old")
    store.save_topic(-1003, 7, "New")
    store.save_topic(-1003, 9, "New")
    assert store.list_topics(-1003) == [(7, "New"), (9, "New")]
    assert store.find_topic(-1003, "new") == 9
