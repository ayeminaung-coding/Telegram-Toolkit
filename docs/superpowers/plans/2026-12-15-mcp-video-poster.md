# MCP Video Poster Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** An MCP server that lets an AI agent post local video files, with a title and description, to the owner's Telegram channels and groups (private or public) through the existing bot, and then edit, delete and list those posts.

**Architecture:** A new subpackage `tgmerger/poster/` reuses the bot's config and ffprobe/thumbnail code. Pure logic (captions, chat references, SQLite store, `PosterService`) talks to Telegram only through a small `PosterTelegram` protocol, so tests use a fake. `TelethonPoster` implements that protocol. `server.py` exposes the service as MCP tools over stdio. It runs natively as `python -m tgmerger.poster --env /abs/path/.env`, with its own session file (`data/poster.session`) and database (`data/poster.db`), so it never touches the Docker bot's `bot.session` or `bot.db`.

**Tech Stack:** Python ≥3.10, Telethon 1.46, MCP Python SDK (`mcp>=1.2`, `FastMCP`), ffprobe/ffmpeg, SQLite, pytest + pytest-asyncio.

**Spec:** None was written: the owner chose to go straight to planning (conversation of 2026-12-15). Their request: "post videos on private and public channels and groups … an MCP server so agents can manage video posting with captions or descriptions / titles with attachment videos … don't be complex with current features." The decisions below stand in for the spec.

## Decisions (stand-in spec)

- **Posts as the existing bot** (`BOT_TOKEN`), not as the owner's user account. The bot can post only where it is a member: in channels it must be an admin with "Post messages"; in groups it must be allowed to send media. Private and public chats work the same way.
- **The video source is an absolute path to a file on the computer** the server runs on.
- **Caption** = title in bold on the first line, a blank line, then the description. The description may use Telegram HTML (`<b>`, `<i>`, `<a href>`); the title is escaped. The visible text is limited to **1024** characters (counted in UTF-16 units); a longer caption is refused before anything is uploaded.
- **Files over `MAX_UPLOAD_MB`** (existing setting, default 1950) are refused. The poster does not split or re-encode.
- **Chats** can be given as a saved short name ("drama"), `@username`, `https://t.me/username`, a numeric ID (`-1001234567890`), or a private post link (`https://t.me/c/1234567890/5`, which means chat `-1001234567890`). A private channel's link comes from "Copy post link" on any of its posts.
- **Non-goals:** scheduled posts (bots cannot schedule), albums with several videos, posting as the user account, running the poster in Docker, and any change to the merger's behavior.

## Global Constraints

- `$0`, no paid services. Nothing changes in the Docker image or `docker-compose.yml`.
- `mcp` is an optional extra (`pip install ".[mcp]"`) and is also added to `dev`, so the merger bot never needs it.
- The MCP stdio protocol owns stdout: all logging goes to stderr, and nothing in `tgmerger/poster/` may `print()` to stdout.
- The Telethon client is created with `receive_updates=False` and session path `DATA_DIR/poster`.
- Every failure a tool can hit is raised as `PosterError(message)`, written as one sentence that tells the agent what to fix. Nothing else may reach the agent as a raw traceback.
- Existing tests keep passing. Code style follows the repo: `from __future__ import annotations`, dataclasses, module docstring on line 1.

## Review Focus

1. **The video path is wrong:** it's relative, missing, a directory, or not a video (for example a `.txt`). Expect a `PosterError` naming the problem, and nothing sent to Telegram. *(Task 3 tests)*
2. **The caption is too long**, including Myanmar text and HTML tags that don't count toward the limit. Expect a refusal that states the length and the limit, with no upload. *(Task 1 and Task 3 tests)*
3. **A description with literal `&`, `<3` or `Ep 1 & 2`.** It must arrive as the same visible text and must not crash the HTML parser. *(Task 1 test)*
4. **The bot isn't an admin of the channel, or was removed.** Expect a `PosterError` telling the owner to add the bot as admin with "Post messages", and no upload. *(Task 3 test via fake, Task 4 error mapping)*
5. **A name that is both a saved name and a username**, plus mixed case. A saved name wins, matched case-insensitively. *(Task 2 and Task 3 tests)*

---

## File Structure

| File | Responsibility |
|---|---|
| `tgmerger/poster/__init__.py` | `PosterError` |
| `tgmerger/poster/text.py` | Captions, chat-reference parsing, post links (pure) |
| `tgmerger/poster/store.py` | SQLite: saved chats and the post log |
| `tgmerger/poster/service.py` | `PosterTelegram` protocol and `PosterService`: validation and orchestration |
| `tgmerger/poster/telegram.py` | `TelethonPoster`: the only poster module that imports Telethon client APIs |
| `tgmerger/poster/server.py` | `create_server()`: MCP tool definitions |
| `tgmerger/poster/__main__.py` | Entry point: env, config, client, lifespan, `run("stdio")` |
| `tests/poster/` | `test_text.py`, `test_store.py`, `test_service.py`, `test_telegram.py`, `test_server.py` (+ `__init__.py`) |

---

### Task 1: Captions, chat references, links

**Files:**
- Create: `tgmerger/poster/__init__.py`, `tgmerger/poster/text.py`, `tests/poster/__init__.py`, `tests/poster/test_text.py`

**Interfaces:**
- Produces:
  - `class PosterError(Exception)` in `tgmerger/poster/__init__.py`
  - `CAPTION_LIMIT = 1024`
  - `build_caption(title: str | None, description: str | None) -> str`: HTML. `<b>{html.escape(title)}</b>`, then `"\n\n"` + description when both are present. Strips surrounding whitespace and returns `""` when both are empty.
  - `caption_length(caption: str) -> int`: UTF-16 length of the visible text from `telethon.extensions.html.parse(caption)[0]`
  - `check_caption(caption: str) -> None`: raises `PosterError` containing both numbers, e.g. `"Caption is 1100 characters; Telegram allows 1024. Shorten the description."`
  - `@dataclass(frozen=True) class ChatRef: username: str | None = None; chat_id: int | None = None`
  - `parse_chat_ref(ref: str) -> ChatRef`: raises `PosterError` for empty or unparseable input
  - `@dataclass(frozen=True) class ChatInfo: chat_id: int; title: str; kind: str; username: str | None` (`kind` is `"channel"` or `"group"`)
  - `post_link(chat: ChatInfo, message_id: int) -> str | None`

- [ ] **Step 1: Write the failing tests** in `tests/poster/test_text.py`

```python
def test_build_caption_title_and_description():
    assert build_caption("Ep 1 <final>", "Part one") == "<b>Ep 1 &lt;final&gt;</b>\n\nPart one"
    assert build_caption("T", None) == "<b>T</b>"
    assert build_caption(None, " desc ") == "desc"
    assert build_caption("  ", None) == ""

def test_caption_length_ignores_tags_and_keeps_literal_ampersand():
    cap = build_caption(None, "Ep 1 & 2 <3 <i>x</i>")
    text, _ = telethon.extensions.html.parse(cap)
    assert text == "Ep 1 & 2 <3 x"
    assert caption_length("<b>ab</b>") == 2

def test_caption_length_myanmar_and_limit():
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
```

Invite links (`t.me/+…`, `t.me/joinchat/…`) are rejected with a message saying to add the bot to the chat and use a post link or ID instead.

- [ ] **Step 2: Run** `.venv/bin/python -m pytest tests/poster/test_text.py -v`. Expected: FAIL (module missing).
- [ ] **Step 3: Implement** `text.py` and `__init__.py` to the interfaces above. Usernames match `^[A-Za-z][A-Za-z0-9_]{3,31}$`.
- [ ] **Step 4: Run** the same command. Expected: all PASS.
- [ ] **Step 5: Commit** `feat(poster): captions, chat references and post links`

---

### Task 2: Store

**Files:**
- Create: `tgmerger/poster/store.py`, `tests/poster/test_store.py`

**Interfaces:**
- Consumes: `ChatInfo` (Task 1)
- Produces:
  - `@dataclass class PostRow: chat_id: int; message_id: int; file_name: str; caption: str; created_at: float`
  - `class PosterStore(path: Path)` with:
    - `save_chat(name: str, info: ChatInfo) -> None`: upsert; the name is stored lowercased and trimmed
    - `get_chat(name: str) -> ChatInfo | None`: case-insensitive
    - `list_chats() -> list[tuple[str, ChatInfo]]`: ordered by name
    - `remove_chat(name: str) -> bool`
    - `add_post(chat_id, message_id, file_name, caption, now: float | None = None) -> None`
    - `update_caption(chat_id, message_id, caption) -> None`
    - `delete_post(chat_id, message_id) -> None`
    - `list_posts(chat_id: int | None, limit: int) -> list[PostRow]`: newest first
    - `close() -> None`
  - Tables: `chats(name TEXT PRIMARY KEY, chat_id INTEGER NOT NULL, title TEXT, kind TEXT, username TEXT)` and `posts(id INTEGER PRIMARY KEY AUTOINCREMENT, chat_id, message_id, file_name, caption, created_at, UNIQUE(chat_id, message_id))`. Use WAL like `tgmerger/db.py`.

- [ ] **Step 1: Write failing tests:**
  - `test_save_and_get_chat_case_insensitive`: save as `" Drama "`, `get_chat("DRAMA")` returns the same `ChatInfo`, and `list_chats()[0][0] == "drama"`
  - `test_save_chat_overwrites`
  - `test_remove_chat` returns True, then False
  - `test_posts_newest_first_and_filtered`: three posts across two chats with `now=1,2,3`; `list_posts(None, 10)` gives message ids `[3,2,1]`; filtering by chat gives only that chat's posts; `limit=1` gives one
  - `test_update_caption_and_delete_post`
  - `test_reopen_keeps_data`: close and reopen the same path
- [ ] **Step 2: Run** `.venv/bin/python -m pytest tests/poster/test_store.py -v`. Expected: FAIL.
- [ ] **Step 3: Implement** `store.py`.
- [ ] **Step 4: Run** again. Expected: PASS.
- [ ] **Step 5: Commit** `feat(poster): SQLite store for saved chats and post log`

---

### Task 3: PosterService

**Files:**
- Create: `tgmerger/poster/service.py`, `tests/poster/conftest.py` (the `FakeTelegram` fixture, reused in Task 5), `tests/poster/test_service.py`

**Interfaces:**
- Consumes: Task 1 and Task 2; `tgmerger.media.probe.probe(path) -> ProbeResult` (raises `ValueError` when the file isn't a video); `tgmerger.media.ffmpeg.thumbnail(src, dst, at) -> Path`
- Produces:
  - `UploadProgress = Callable[[int, int], Awaitable[None] | None]`
  - `class PosterTelegram(Protocol)`:
    - `async resolve(ref: ChatRef) -> ChatInfo`: raises `PosterError` if not found or not accessible
    - `async can_post(chat_id: int) -> bool`
    - `async send_video(chat_id: int, path: Path, caption: str, duration: float, width: int, height: int, thumb: Path | None, as_document: bool, silent: bool, progress: UploadProgress | None) -> int`: returns the message id
    - `async edit_caption(chat_id: int, message_id: int, caption: str) -> None`
    - `async delete(chat_id: int, message_id: int) -> None`
  - `class PosterService(store: PosterStore, tg: PosterTelegram, max_upload_mb: int, work_dir: Path)`. All methods return plain JSON-able dicts or lists:
    - `async add_chat(ref: str, name: str) -> dict`: `{"name", "chat_id", "title", "kind", "username", "can_post": True}`. Raises `PosterError` (and saves nothing) when `can_post` is false.
    - `list_chats() -> list[dict]`: the same keys without `can_post`
    - `remove_chat(name: str) -> dict`: `{"removed": name}`; raises when the name is unknown
    - `async post_video(chat: str, video_path: str, title: str | None = None, description: str | None = None, silent: bool = False, as_document: bool = False, progress: UploadProgress | None = None) -> dict`: `{"chat": title, "chat_id", "message_id", "link"}`
    - `async edit_post(chat: str, message_id: int, title: str | None, description: str | None) -> dict`: `{"chat_id", "message_id", "caption"}`
    - `async delete_post(chat: str, message_id: int) -> dict`: `{"deleted": True, "chat_id", "message_id"}`
    - `async list_posts(chat: str | None = None, limit: int = 20) -> list[dict]`: `created_at` as an ISO-8601 string
  - Private helper `async _chat(ref: str) -> ChatInfo`: saved name first (`store.get_chat`), otherwise `tg.resolve(parse_chat_ref(ref))`.

**`post_video` order (cheap checks first; nothing reaches Telegram until every local check passes):**
1. The path must be absolute, exist, and be a file. Otherwise `PosterError`, e.g. `"video_path must be an absolute path"`, `"No file at /x/y.mp4"`.
2. Size ≤ `max_upload_mb` MiB. Otherwise `PosterError` stating the size and the limit.
3. `caption = build_caption(...)`, then `check_caption(caption)`.
4. `probe(path)`. A `ValueError` becomes `PosterError(f"{name} is not a video ffprobe can read")`.
5. `info = await _chat(chat)`. If `not await tg.can_post(info.chat_id)`, raise `PosterError(f"The bot can't post in {info.title}. Add it as an admin with 'Post messages' (channel) or let it send media (group).")`.
6. Thumbnail at 10% of the duration into a `tempfile.TemporaryDirectory(dir=work_dir)`. If it fails, log and send without one.
7. `send_video`, then `store.add_post(info.chat_id, msg_id, path.name, caption)`, then return the dict with `post_link`.

`edit_post` checks the caption first, then calls `tg.edit_caption` and `store.update_caption`. `delete_post` calls `tg.delete`, then `store.delete_post`.

- [ ] **Step 1: Write failing tests** with a `FakeTelegram` fixture in `tests/poster/conftest.py` that records calls (`fake.calls`, `fake.sent`). Its `resolve` maps `ChatRef(username="pub")` to `ChatInfo(-1001, "Pub", "channel", "pub")` and `ChatRef(chat_id=-1002)` to `ChatInfo(-1002, "Secret", "channel", None)`, and raises `PosterError` otherwise. `can_post` returns `chat_id not in self.blocked`. `send_video` returns `500 + len(calls)` and calls `progress(1, 1)` if given. Use `make_clip` and `requires_ffmpeg` from `tests/conftest.py` for real clips.
  - `test_post_video_to_saved_name`: `add_chat("@pub", "Drama")`, then `post_video("drama", str(clip), title="Ep 1", description="Finale")`. The sent caption is `"<b>Ep 1</b>\n\nFinale"`, duration/width/height match the clip (320×240), and the thumb path was a real file at send time. The result link is `https://t.me/pub/<id>`, and `list_posts()` has one row with `file_name == clip.name`.
  - `test_post_video_private_link_ref`: `post_video("https://t.me/c/2/9", …)` posts to `-1002`, and the link starts `https://t.me/c/2/`
  - `test_saved_name_beats_username`: `add_chat("@pub", "secret")`, then `post_video("SECRET", …)` posts to `-1001`, so the saved name wins over treating `secret` as a username, which the fake can't resolve
  - `test_post_video_rejects_bad_paths` (parametrized: relative path, missing file, directory, a `.txt` file with text in it). Each raises `PosterError`, and `fake.sent == []`.
  - `test_post_video_rejects_too_big`: `max_upload_mb=0` with a real clip raises a `PosterError` mentioning `MB`, and nothing is sent
  - `test_post_video_rejects_long_caption_before_resolve`: description `"a" * 1100` raises, and `fake.calls` has no `resolve`
  - `test_post_video_bot_not_admin`: with `-1001` blocked, the error contains `"admin"`, nothing is sent, nothing is logged
  - `test_add_chat_refuses_when_cannot_post` saves nothing
  - `test_thumbnail_failure_still_posts` (monkeypatch `service.thumbnail` to raise), with `thumb is None`
  - `test_edit_and_delete_post_update_log`
  - `test_remove_unknown_chat_raises`
- [ ] **Step 2: Run** `.venv/bin/python -m pytest tests/poster/test_service.py -v`. Expected: FAIL.
- [ ] **Step 3: Implement** `service.py`.
- [ ] **Step 4: Run** again. Expected: PASS.
- [ ] **Step 5: Commit** `feat(poster): PosterService with validation before upload`

---

### Task 4: Telethon adapter

**Files:**
- Create: `tgmerger/poster/telegram.py`, `tests/poster/test_telegram.py`

**Interfaces:**
- Consumes: `PosterTelegram` protocol, `ChatRef`, `ChatInfo`, `PosterError`
- Produces: `class TelethonPoster(client: TelegramClient)` implementing `PosterTelegram`, plus a pure helper `chat_info(entity) -> ChatInfo`

**Behavior:**
- `resolve(ref)`:
  - A username uses `client.get_entity(username)`.
  - A chat_id uses `client.get_entity(chat_id)`. If that raises `ValueError` (not in this session's cache) and the id starts with `-100`, fall back to `client(functions.channels.GetChannelsRequest([types.InputChannel(channel_id, 0)]))` and take `.chats[0]`. Bots may use access_hash 0 for channels they belong to. This also fills Telethon's cache.
  - `types.User` raises `PosterError("… is a user, not a channel or group")`.
  - `UsernameNotOccupiedError`, `UsernameInvalidError`, `ChannelPrivateError`, `ChannelInvalidError` and a still-failing `ValueError` raise `PosterError("Can't find {ref}. Check the link, and make sure the bot was added to that chat.")`.
- `chat_info(entity)`:
  - `Channel` with `broadcast=True` gives `kind="channel"`. A megagroup `Channel` or a `Chat` gives `"group"`.
  - `chat_id = telethon.utils.get_peer_id(entity)`, `username = entity.username or None` (`Chat` has none).
- `can_post(chat_id)`: `perms = await client.get_permissions(chat_id, "me")`. For channels, return `perms.is_admin and perms.post_messages`. For groups, return `not perms.is_banned and perms.send_media`. Any `RPCError` returns `False`.
- `send_video`:
  - Use the same attributes as `TelethonPort.send_video` in `tgmerger/bot.py:98-106` (`DocumentAttributeVideo(…, supports_streaming=True)`), plus `parse_mode="html"`, `silent=silent`, and a `progress_callback`.
  - Retry once after `FloodWaitError` (copy `_retry` from `TelethonPort`).
  - `ChatWriteForbiddenError`, `ChatAdminRequiredError` and `ChatSendMediaForbiddenError` raise `PosterError` with the admin hint from Task 3.
  - Return `msg.id`.
- `edit_caption`: `client.edit_message(chat_id, message_id, caption, parse_mode="html")`. Ignore `MessageNotModifiedError`. `MessageIdInvalidError` and `MessageAuthorRequiredError` raise `PosterError("Message {id} not found in that chat, or it wasn't posted by the bot")`.
- `delete`: `client.delete_messages(chat_id, [message_id])`. Telegram reports how many messages it deleted (`AffectedMessages.pts_count`); when the total is 0, raise the same "not found" `PosterError`.

- [ ] **Step 1: Write failing tests** with `SimpleNamespace` / `AsyncMock` clients (no network). These follow the pattern in `tests/test_bot.py`:
  - `test_chat_info_kinds`: a broadcast `types.Channel(...)` gives `"channel"` with chat_id `-100…`, a megagroup gives `"group"`, and `types.Chat(...)` gives `"group"` with a small negative id and username None
  - `test_resolve_falls_back_to_get_channels`: `get_entity` raises `ValueError`, and the client call returns `.chats=[channel]`. The result is a `ChatInfo`, and the request is `GetChannelsRequest` with `access_hash == 0`.
  - `test_resolve_unknown_raises_poster_error`
  - `test_send_video_write_forbidden_becomes_poster_error` (raise `ChatWriteForbiddenError(request=None)`)
  - `test_can_post_channel_requires_post_messages`
  - `test_delete_missing_message_raises`
- [ ] **Step 2: Run** `.venv/bin/python -m pytest tests/poster/test_telegram.py -v`. Expected: FAIL.
- [ ] **Step 3: Implement** `telegram.py`.
- [ ] **Step 4: Run** again. Expected: PASS.
- [ ] **Step 5: Commit** `feat(poster): Telethon adapter with friendly errors`

---

### Task 5: MCP server, entry point, packaging, docs

**Files:**
- Create: `tgmerger/poster/server.py`, `tgmerger/poster/__main__.py`, `tests/poster/test_server.py`, `.mcp.json.example`
- Modify: `pyproject.toml` (add `mcp = ["mcp>=1.2"]` under optional-dependencies and add `"mcp>=1.2"` to `dev`), `README.md` (new `## Post videos with an AI agent (MCP)` section before `## Commands`, plus a short Myanmar line in `## မြန်မာ`)

**Interfaces:**
- Consumes: `PosterService` (Task 3), `TelethonPoster` (Task 4), `PosterStore` (Task 2), `tgmerger.config.load_config` and `check_binaries`
- Produces: `create_server(get_service: Callable[[], PosterService], lifespan=None) -> FastMCP`, with server name `"telegram-poster"`

**Tools** (FastMCP `@mcp.tool()`). Each tool:
- returns the service result;
- passes `PosterError` through unchanged, because FastMCP turns an exception into an `isError` result with its message;
- has a docstring written for an agent that says what the arguments accept.

| Tool | Args | Notes in the docstring |
|---|---|---|
| `add_chat` | `chat: str, name: str` | `chat` accepts @username, t.me link, numeric ID, or a post link from a private channel. The bot must already be an admin. |
| `list_chats` | none | |
| `remove_chat` | `name: str` | |
| `post_video` | `chat: str, video_path: str, title: str = "", description: str = "", silent: bool = False, as_document: bool = False, ctx: Context` | absolute path; description may use `<b> <i> <a href>`; caption ≤ 1024 visible characters; upload may take minutes |
| `edit_post` | `chat: str, message_id: int, title: str = "", description: str = ""` | replaces the whole caption |
| `delete_post` | `chat: str, message_id: int` | |
| `list_posts` | `chat: str = "", limit: int = 20` | only posts made through this server |

`post_video` passes `progress=` an async callback. It calls `await ctx.report_progress(sent, total)` at most once per 5 % step, which keeps long uploads from looking stalled. Empty strings become `None` before the call.

`__main__.py`:
- Run `argparse --env` (default `.env`), then `load_dotenv(env_path)`. Resolve a relative `DATA_DIR`/`DOWNLOAD_DIR` against `env_path.parent`, because the MCP client starts the process from an unknown working directory.
- Then `load_config` and `check_binaries`. On error, print to **stderr** and exit 2.
- Send logging to stderr at INFO, with telethon at WARNING.
- Build `TelegramClient(str(data_dir / "poster"), cfg.api_id, cfg.api_hash, receive_updates=False)`.
- In the lifespan, run `await client.start(bot_token=cfg.bot_token)` before serving and `await client.disconnect()` and `store.close()` on exit.
- Use `work_dir = download_dir / "poster"` (mkdir), then `create_server(...).run("stdio")`.

- [ ] **Step 1: Write failing tests** in `tests/poster/test_server.py`. Use `mcp.shared.memory.create_connected_server_and_client_session(server._mcp_server)` and a `PosterService` built over the `FakeTelegram` fixture from `tests/poster/conftest.py` (Task 3).
  - `test_tool_names`: `{t.name for t in (await client.list_tools()).tools} == {"add_chat", "list_chats", "remove_chat", "post_video", "edit_post", "delete_post", "list_posts"}`
  - `test_post_video_roundtrip` (`requires_ffmpeg`): call `add_chat`, then `post_video` with a clip. The result is not `isError`, and its text contains `"message_id"`. A `progress_callback` passed to `call_tool` was called at least once.
  - `test_poster_error_is_tool_error`: `post_video` with a relative path gives `result.isError` and text containing `"absolute"`
  - `test_main_bad_env_exits_2(tmp_path, capsys)`: `main(["--env", str(empty_env)])` returns 2, writes `"API_ID is required"` to stderr, and leaves stdout empty
- [ ] **Step 2: Install and run:** `uv pip install --python .venv/bin/python -e ".[dev,mcp]"`, then `.venv/bin/python -m pytest tests/poster/test_server.py -v`. Expected: FAIL (module missing).
- [ ] **Step 3: Implement** `server.py` and `__main__.py` (`main(argv: list[str] | None = None) -> int`), plus the pyproject change.
- [ ] **Step 4: Run** `.venv/bin/python -m pytest -q`. Expected: all tests pass, old and new.
- [ ] **Step 5: Write the README section and `.mcp.json.example`.** The README covers:
  1. Install: `pip install ".[mcp]"` (native, next to the Docker bot; the two don't conflict).
  2. Add the bot as an admin with "Post messages" to each channel, or as a member to each group.
  3. Register it with `claude mcp add telegram-poster -- /ABS/.venv/bin/python -m tgmerger.poster --env /ABS/.env`, or use the JSON example for other clients.
  4. Ask the agent: "save @mychannel as drama, then post /home/me/videos/ep1.mp4 to drama with title 'Ep 1'".
  5. Limits: 1024-character caption, `MAX_UPLOAD_MB`, no scheduling.
  
  `.mcp.json.example`:
  ```json
  {"mcpServers": {"telegram-poster": {"command": "/ABS/PATH/.venv/bin/python",
    "args": ["-m", "tgmerger.poster", "--env", "/ABS/PATH/.env"]}}}
  ```
- [ ] **Step 6: Commit** `feat(poster): MCP server exposing video posting tools`

---

### Task 6: Live check with the real bot (owner present)

No code. This confirms the parts no fake can confirm: the access_hash-0 fallback, the permission checks and the private links.

- [ ] **Step 1:** Add the bot as an admin to one test **private** channel and one **public** test group.
- [ ] **Step 2:** `claude mcp add telegram-poster -- "$PWD/.venv/bin/python" -m tgmerger.poster --env "$PWD/.env"`, then restart Claude Code. `/mcp` shows `telegram-poster` connected with 7 tools.
- [ ] **Step 3:** In Claude Code:
  - `add_chat` for the private channel using a copied post link. Expected: `can_post: true`.
  - `post_video` with a small clip, a title and a description containing `&`. Expected: the video plays in Telegram with the bold title, and the returned link opens it.
- [ ] **Step 4:** Repeat with the public group by `@username`. Then `edit_post`, `list_posts` and `delete_post`. Each shows the expected effect in Telegram.
- [ ] **Step 5:** Remove the bot's admin right in the private channel, then `post_video`. Expected: the "Add it as an admin…" error, with no upload.
- [ ] **Step 6:** Confirm the Docker bot still merges: forward two parts, then `/merge`. Both sessions coexist.
- [ ] **Step 7:** Fix anything found in the matching task's tests first, then commit.
