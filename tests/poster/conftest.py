import pytest

from tgmerger.poster import PosterError
from tgmerger.poster.text import ChatInfo, ChatRef

KNOWN = {
    ChatRef(username="pubchan"): ChatInfo(-1001, "Pub", "channel", "pubchan"),
    ChatRef(chat_id=-1002): ChatInfo(-1002, "Secret", "channel", None),
}


class FakeTelegram:
    """Records calls; knows @pubchan (-1001) and -1002."""

    def __init__(self):
        self.calls = []
        self.sent = []  # dicts of send_video arguments
        self.blocked = set()
        self.thumb_existed = None

    async def resolve(self, ref):
        self.calls.append(("resolve", ref))
        if ref not in KNOWN:
            raise PosterError(f"Can't find {ref}")
        return KNOWN[ref]

    async def can_post(self, chat_id):
        self.calls.append(("can_post", chat_id))
        return chat_id not in self.blocked

    async def send_video(self, chat_id, path, caption, duration, width, height, thumb,
                         as_document, silent, progress):
        self.calls.append(("send_video", chat_id))
        self.thumb_existed = thumb is not None and thumb.exists()
        self.sent.append(dict(chat_id=chat_id, path=path, caption=caption, duration=duration,
                              width=width, height=height, thumb=thumb,
                              as_document=as_document, silent=silent))
        if progress:
            r = progress(1, 1)
            if r is not None:
                await r
        return 500 + len(self.calls)

    async def edit_caption(self, chat_id, message_id, caption):
        self.calls.append(("edit_caption", chat_id, message_id, caption))

    async def delete(self, chat_id, message_id):
        self.calls.append(("delete", chat_id, message_id))


@pytest.fixture
def fake_tg():
    return FakeTelegram()


@pytest.fixture
def poster(tmp_path, fake_tg):
    from tgmerger.poster.service import PosterService
    from tgmerger.poster.store import PosterStore
    store = PosterStore(tmp_path / "poster.db")
    work = tmp_path / "work"
    work.mkdir()
    yield PosterService(store, fake_tg, max_upload_mb=1950, work_dir=work)
    store.close()
