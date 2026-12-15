import pytest
from telethon.extensions import html as tl_html

from tgmerger.poster import PosterError
from tgmerger.poster.text import (
    CAPTION_LIMIT, ChatInfo, ChatRef, build_caption, caption_length, check_caption,
    parse_chat_ref, post_link,
)


def test_build_caption_title_and_description():
    assert build_caption("Ep 1 <final>", "Part one") == "<b>Ep 1 &lt;final&gt;</b>\n\nPart one"
    assert build_caption("T", None) == "<b>T</b>"
    assert build_caption(None, " desc ") == "desc"
    assert build_caption("  ", None) == ""


def test_caption_length_ignores_tags_and_keeps_literal_ampersand():
    cap = build_caption(None, "Ep 1 & 2 <3 <i>x</i>")
    text, _ = tl_html.parse(cap)
    assert text == "Ep 1 & 2 <3 x"
    assert caption_length("<b>ab</b>") == 2


def test_caption_length_myanmar_and_limit():
    assert CAPTION_LIMIT == 1024
    assert caption_length("မြန်မာ") == len("မြန်မာ")
    check_caption("a" * 1024)
    with pytest.raises(PosterError, match="1025.*1024"):
        check_caption("<b>" + "a" * 1025 + "</b>")


@pytest.mark.parametrize("ref,expected", [
    ("@MyChan", ChatRef(username="MyChan")),
    ("https://t.me/MyChan", ChatRef(username="MyChan")),
    ("t.me/MyChan/12", ChatRef(username="MyChan")),
    ("MyChan", ChatRef(username="MyChan")),
    ("-1001234567890", ChatRef(chat_id=-1001234567890)),
    ("-4567", ChatRef(chat_id=-4567)),
    ("https://t.me/c/1234567890/5", ChatRef(chat_id=-1001234567890)),
])
def test_parse_chat_ref(ref, expected):
    assert parse_chat_ref(ref) == expected


@pytest.mark.parametrize("bad", ["", "   ", "https://t.me/+AbCdEf", "two words"])
def test_parse_chat_ref_rejects(bad):
    with pytest.raises(PosterError):
        parse_chat_ref(bad)


def test_post_link():
    assert post_link(ChatInfo(-1001, "x", "channel", "pub"), 7) == "https://t.me/pub/7"
    assert post_link(ChatInfo(-1001234567890, "x", "channel", None), 7) == "https://t.me/c/1234567890/7"
    assert post_link(ChatInfo(-4567, "x", "group", None), 7) is None


@pytest.mark.parametrize("desc,visible", [
    ("Behind the scenes of R&D", "Behind the scenes of R&D"),
    ("see https://x.com/?a=1&b=2", "see https://x.com/?a=1&b=2"),
    ("rated 5 <", "rated 5 <"),
    ("AT&T &amp; co", "AT&T & co"),
    ("<i>Ep</i> 1 & 2", "Ep 1 & 2"),
])
def test_description_text_is_never_lost(desc, visible):
    text, _ = tl_html.parse(build_caption(None, desc))
    assert text == visible
