import string

from tgmerger.strings import STRINGS, t

REQUIRED = {
    "not_allowed", "duplicate", "parts_limit", "need_two", "already_merging",
    "queue_full", "too_big", "queued", "order_prompt", "btn_as_sent", "btn_sort",
    "btn_cancel", "btn_retry", "btn_discard", "downloading", "merging", "uploading",
    "done_caption", "failed", "err_disk", "cancelled", "cleared", "nothing_waiting",
    "list", "status_none", "status", "myid", "restarted", "offline_warn", "allowed",
    "denied", "users", "received", "btn_merge",
    "err_missing", "language_prompt", "language_set", "btn_language", "btn_back",
    "guide_home", "guide_merge", "guide_order", "guide_problems", "guide_commands",
    "guide_admin", "btn_g_merge", "btn_g_order", "btn_g_problems", "btn_g_commands",
    "btn_g_admin", "btn_g_post", "guide_post", "guide_home_admin",
}


def _fields(s: str) -> set[str]:
    return {f for _, f, _, _ in string.Formatter().parse(s) if f}


def test_same_keys_in_all_languages():
    assert set(STRINGS["en"]) == REQUIRED
    assert set(STRINGS["my"]) == REQUIRED


def test_placeholders_match():
    for key in REQUIRED:
        assert _fields(STRINGS["en"][key]) == _fields(STRINGS["my"][key]), key


def test_t_formats():
    assert "5" in t("en", "myid", user_id=5)
    assert "5" in t("my", "myid", user_id=5)


def test_t_falls_back_to_english():
    assert t("xx", "need_two") == STRINGS["en"]["need_two"]
