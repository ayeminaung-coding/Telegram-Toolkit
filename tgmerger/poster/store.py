"""SQLite storage for the poster: saved chats (short names), known forum topics and a log of
posts made."""

from __future__ import annotations

import sqlite3
import time
from dataclasses import dataclass
from pathlib import Path

from tgmerger.poster.text import ChatInfo

SCHEMA = """
CREATE TABLE IF NOT EXISTS chats (
    name TEXT PRIMARY KEY,
    chat_id INTEGER NOT NULL,
    title TEXT,
    kind TEXT,
    username TEXT
);
CREATE TABLE IF NOT EXISTS posts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    chat_id INTEGER NOT NULL,
    message_id INTEGER NOT NULL,
    file_name TEXT NOT NULL,
    caption TEXT NOT NULL,
    created_at REAL NOT NULL,
    UNIQUE(chat_id, message_id)
);
CREATE TABLE IF NOT EXISTS topics (
    chat_id INTEGER NOT NULL,
    topic_id INTEGER NOT NULL,
    title TEXT NOT NULL,
    PRIMARY KEY (chat_id, topic_id)
);
"""


@dataclass
class PostRow:
    chat_id: int
    message_id: int
    file_name: str
    caption: str
    created_at: float


def _key(name: str) -> str:
    return name.strip().lower()


class PosterStore:
    def __init__(self, path: Path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(str(path), isolation_level=None)
        self._conn.execute("PRAGMA journal_mode=WAL")
        self._conn.executescript(SCHEMA)

    def save_chat(self, name: str, info: ChatInfo) -> None:
        self._conn.execute(
            "INSERT OR REPLACE INTO chats (name, chat_id, title, kind, username) VALUES (?,?,?,?,?)",
            (_key(name), info.chat_id, info.title, info.kind, info.username))

    def get_chat(self, name: str) -> ChatInfo | None:
        row = self._conn.execute(
            "SELECT chat_id, title, kind, username FROM chats WHERE name = ?", (_key(name),)
        ).fetchone()
        return ChatInfo(*row) if row else None

    def list_chats(self) -> list[tuple[str, ChatInfo]]:
        rows = self._conn.execute(
            "SELECT name, chat_id, title, kind, username FROM chats ORDER BY name").fetchall()
        return [(r[0], ChatInfo(*r[1:])) for r in rows]

    def remove_chat(self, name: str) -> bool:
        cur = self._conn.execute("DELETE FROM chats WHERE name = ?", (_key(name),))
        return cur.rowcount > 0

    def add_post(self, chat_id: int, message_id: int, file_name: str, caption: str,
                 now: float | None = None) -> None:
        self._conn.execute(
            "INSERT OR REPLACE INTO posts (chat_id, message_id, file_name, caption, created_at) "
            "VALUES (?,?,?,?,?)",
            (chat_id, message_id, file_name, caption, time.time() if now is None else now))

    def update_caption(self, chat_id: int, message_id: int, caption: str) -> None:
        self._conn.execute("UPDATE posts SET caption = ? WHERE chat_id = ? AND message_id = ?",
                           (caption, chat_id, message_id))

    def delete_post(self, chat_id: int, message_id: int) -> None:
        self._conn.execute("DELETE FROM posts WHERE chat_id = ? AND message_id = ?",
                           (chat_id, message_id))

    def list_posts(self, chat_id: int | None, limit: int) -> list[PostRow]:
        sql = "SELECT chat_id, message_id, file_name, caption, created_at FROM posts"
        args: tuple = ()
        if chat_id is not None:
            sql += " WHERE chat_id = ?"
            args = (chat_id,)
        sql += " ORDER BY created_at DESC, id DESC LIMIT ?"
        return [PostRow(*r) for r in self._conn.execute(sql, (*args, limit)).fetchall()]

    def save_topic(self, chat_id: int, topic_id: int, title: str) -> None:
        self._conn.execute(
            "INSERT OR REPLACE INTO topics (chat_id, topic_id, title) VALUES (?,?,?)",
            (chat_id, topic_id, title))

    def list_topics(self, chat_id: int) -> list[tuple[int, str]]:
        return self._conn.execute(
            "SELECT topic_id, title FROM topics WHERE chat_id = ? ORDER BY topic_id",
            (chat_id,)).fetchall()

    def find_topic(self, chat_id: int, title: str) -> int | None:
        """The topic with this title (case ignored); the newest if several share it."""
        want = title.strip().casefold()
        found = [tid for tid, t in self.list_topics(chat_id) if t.strip().casefold() == want]
        return found[-1] if found else None

    def close(self) -> None:
        self._conn.close()
