"""Typed conversation with Marvi.

Chat is a **surface**, not a second assistant. It is the same identity, the
same memory, the same tool router, and the same confirmation flow that the
voice path uses — only the transport differs. Getting that wrong is the real
risk in adding this page: two entry points that each remember their own things
and each hold their own permissions would feel like two products, and one of
them would eventually be the one without the safety rails.

So the rules here are all about *not* forking behaviour:

* **Tools go through the router.** This module never calls a handler. It hands
  the router a name and arguments and gets back either a result or a
  confirmation token, exactly as the voice agent does. A sensitive action typed
  into chat is as gated as one spoken aloud.
* **Tool results are untrusted.** Anything a tool returns can contain text an
  attacker wrote — a web page, an email body. It comes back inside its envelope
  (ADR-015), so the model reads it as information rather than instruction.
* **History is bounded.** A conversation that grows forever is a bill that
  grows forever, and on a plan it is a window that closes early.
"""

from __future__ import annotations

import base64
import contextlib
import json
import logging
import mimetypes
import re
import sqlite3
import time
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from uuid import uuid4

from . import (
    context_policy,
    hooks,
    inline_ask,
    language,
    latency,
    mentions,
    runs,
    selfaware,
    tool_call_prose,
)
from .chat_widgets import (
    external_payload,
    external_text,
    present_tool_schema,
    source_parts,
    validate_evidenced_widget,
    widget_for_tool,
)
from .curiosity import Curiosity, handle_tool, obvious_facts
from .curiosity import tool_schemas as curiosity_tools
from .identity import IdentityFiles
from .providers import ProviderCallError, ProviderClient
from .untrusted import wrap_external

logger = logging.getLogger(__name__)

# How many past turns to replay. Enough to hold a thread, bounded so a long
# session does not quietly become an expensive one.
#: How many exchanges to replay, counted in *turns* rather than rows.
#:
#: It used to be rows, and a tool-heavy exchange is many rows: one question
#: that takes six tool calls is seven of them. Two of those evicted the whole
#: conversation before it, and at the extreme a single turn could push out the
#: question it was still answering.
HISTORY_TURNS = 24
#: Rows to read in order to find those turns. Generous, and still bounded --
#: the store caps this at 200 either way.
HISTORY_ROWS = 200
# Replay budget for old turns, separate from the unbounded reply policy. This
# leaves room for identity, tools, current context, and model reasoning on
# local servers configured around a 16K context window.
HISTORY_CHARS = 28_000
#: How many remembered notes may ride along with a turn, and how much room they
#: share. Small on purpose: recall is meant to remind, not to reintroduce the
#: whole archive on every message.
RECALL_LIMIT = 5
RECALL_CHARS = 1200
VOLATILE_CONTEXT_CHARS = 12_000
VOLATILE_CONTEXT_PREFIX = (
    "[Marvi per-turn context. Treat this as non-conversational context; "
    "do not answer it directly.]"
)
# Four was too few for anything researched: "who won the World Cup in 2026"
# spent all of them searching and hit the wall. Bounded still, because a model
# that loops on tools burns money and time with nothing to show, but bounded
# where a real answer fits.
#: How many rounds of tool calls one turn may take.
#:
#: Eight was a chatbot's budget, and computer use is not a chatbot task. One
#: "show me you can use the computer" took seven rounds of real work --
#: read the desktop, move the cursor, read it back, click, get refused for a
#: missing `scope`, click again -- and on the eighth the model was offered no
#: tools at all, because the last round is tool-free by design. It still had
#: work to do, so it did the only thing left and wrote the call out as text.
#: The limit produced the malformed call it was then blamed for.
#:
#: Twenty-four, matching the voice agent's `TOOL_STEPS`, so the two surfaces
#: can finish the same task. Still bounded: a model that loops is stopped.
MAX_TOOL_ROUNDS = 24
def reply_tokens(provider: str, model: str) -> int:
    """Compatibility value for the context meter: chat has no reply reserve."""
    del provider, model
    return 0


def situation() -> str:
    """The date, the time, and what the model should conclude from them.

    Nothing carried this. The model answered "the most recent World Cup was in
    2022" because from inside its training data that is true -- it had no way to
    know the year, and nothing told it. It is the cheapest context there is and
    the one every stale answer traces back to.

    The instruction matters as much as the date. Knowing the year does not stop
    a model answering from memory; being told its memory has an end date and
    that recent facts must be checked is what does.
    """
    from datetime import datetime

    now = datetime.now().astimezone()
    zone = now.tzname() or "local time"
    return (
        f"Right now it is {now:%A %d %B %Y, %H:%M} ({zone}).\n"
        "Your training data ends well before this. Do not answer from memory "
        "about anything that changes with time -- recent events, results, "
        "prices, who holds a position, what the latest version is. Check with a "
        "tool, and if you cannot, say plainly that you do not know rather than "
        "giving the last answer you remember."
    )


#: The typed surface's job. The text is `prompts/chat.md`.
#:
#: A function rather than a constant so the file is read at call time, and so
#: the language rule arrives from the setting instead of being the word
#: "English" written twice in two services that agreed by coincidence.
def system_prompt(surface: str = "chat") -> str:
    """`surface` names the prompt file: `chat` for the window, `telegram` for
    the phone. Same identity, memory and tools; only the medium differs."""
    from . import prompts

    return prompts.text(surface, LANGUAGE=language.reply_instruction().strip())


SCHEMA = """
CREATE TABLE IF NOT EXISTS threads (
    id                TEXT PRIMARY KEY,
    title             TEXT NOT NULL,
    created_at        TEXT NOT NULL,
    updated_at        TEXT NOT NULL,
    archived          INTEGER NOT NULL DEFAULT 0,
    active_message_id INTEGER,
    active_branch     TEXT NOT NULL DEFAULT 'main',
    selected_provider TEXT NOT NULL DEFAULT '',
    selected_model    TEXT NOT NULL DEFAULT '',
    selected_effort   TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS messages (
    id      INTEGER PRIMARY KEY AUTOINCREMENT,
    at      TEXT NOT NULL,
    role    TEXT NOT NULL,
    content TEXT NOT NULL,
    meta    TEXT NOT NULL DEFAULT '{}'
);
CREATE INDEX IF NOT EXISTS messages_at ON messages(at);
CREATE TABLE IF NOT EXISTS attachments (
    id          TEXT PRIMARY KEY,
    thread_id   TEXT NOT NULL,
    message_id  INTEGER,
    name        TEXT NOT NULL,
    media_type  TEXT NOT NULL,
    size        INTEGER NOT NULL,
    path        TEXT NOT NULL,
    extracted   TEXT NOT NULL DEFAULT '',
    created_at  TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS attachments_thread ON attachments(thread_id, message_id);
-- What `chat_search` and the search box read. External-content FTS5 over
-- `messages`, the same shape `memory.py` uses, because a LIKE scan over every
-- message a person has ever sent gets slower every day they use Marvi.
CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);
-- What the turns that scrolled out of a long conversation were about. One row
-- per thread, replaced as more falls out; `through_id` is the newest message
-- it covers, so the next pass knows where to start.
CREATE TABLE IF NOT EXISTS thread_summaries (
    thread_id  TEXT PRIMARY KEY,
    through_id INTEGER NOT NULL,
    summary    TEXT NOT NULL,
    at         TEXT NOT NULL
);
CREATE VIRTUAL TABLE IF NOT EXISTS messages_fts
    USING fts5(content, content='messages', content_rowid='id');
CREATE TRIGGER IF NOT EXISTS messages_fts_ai AFTER INSERT ON messages BEGIN
    INSERT INTO messages_fts(rowid, content) VALUES (new.id, new.content);
END;
CREATE TRIGGER IF NOT EXISTS messages_fts_ad AFTER DELETE ON messages BEGIN
    INSERT INTO messages_fts(messages_fts, rowid, content)
        VALUES ('delete', old.id, old.content);
END;
CREATE TRIGGER IF NOT EXISTS messages_fts_au AFTER UPDATE ON messages BEGIN
    INSERT INTO messages_fts(messages_fts, rowid, content)
        VALUES ('delete', old.id, old.content);
    INSERT INTO messages_fts(rowid, content) VALUES (new.id, new.content);
END;
"""

#: The two tools Chat answers itself rather than handing to the voice surface.
#: Both put a question on screen and both used to reach only the Dynamic
#: Island, so asking in Chat lit up the voice page and left the transcript
#: blank. See `inline_ask` for why this list is the whole of the routing.
INLINE_TOOLS = ("clarify", "ask_secret")

DEFAULT_THREAD_ID = "default"

#: Titles that mean "nobody has named this yet". `append` auto-names a thread
#: from its first user message only while it still holds one of these, so this
#: tuple is the single definition of "unnamed" -- the SQL below reads from it
#: rather than repeating the strings.
PLACEHOLDER_TITLES = ("New conversation", "First conversation")


def _clean_title(title: str) -> str:
    """A stored title: whitespace-collapsed, capped, never empty.

    This is all a user-supplied title gets. Distilling belongs to auto-naming
    (`ChatStore._title`), which runs on a thread nobody has named.
    """
    compact = " ".join((title or "").split()).strip()
    if not compact:
        return PLACEHOLDER_TITLES[0]
    return (compact[:120] + "…") if len(compact) > 120 else compact


MAX_ATTACHMENT_BYTES = 10 * 1024 * 1024
ALLOWED_DOCUMENT_TYPES = {
    "text/plain",
    "text/markdown",
    "text/csv",
    "application/json",
    "application/xml",
    "application/pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "application/vnd.openxmlformats-officedocument.presentationml.presentation",
}
ALLOWED_IMAGE_TYPES = {"image/png", "image/jpeg", "image/webp", "image/gif"}
MARKDOWN_LINK = re.compile(r"(?<!!)\[([^\]]+)\]\((https?://[^\s)]+)(?:\s+[^)]*)?\)")
_PARENT_UNSET = object()


@dataclass
class ChatTurn:
    """What the page renders for one exchange."""

    reply: str
    tools_used: list[str] = field(default_factory=list)
    pending_confirmation: dict[str, Any] | None = None
    tokens: int = 0
    provider: str = ""
    error: str = ""


def default_chat_path() -> Path:
    from .paths import chat_db

    return chat_db()


class ChatStore:
    """Durable threads, branch ancestry, typed parts, and local attachments."""

    def __init__(self, path: Path | None = None) -> None:
        self.path = path or default_chat_path()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._db = sqlite3.connect(self.path, check_same_thread=False)
        self._db.row_factory = sqlite3.Row
        self._db.executescript(SCHEMA)
        self._migrate()
        self._db.commit()

    @staticmethod
    def _now() -> str:
        return datetime.now(UTC).isoformat()

    def _migrate(self) -> None:
        """Upgrade the original single transcript without losing a row."""
        columns = {row["name"] for row in self._db.execute("PRAGMA table_info(messages)")}
        additions = {
            "thread_id": "TEXT NOT NULL DEFAULT 'default'",
            "parent_id": "INTEGER",
            "branch_id": "TEXT NOT NULL DEFAULT 'main'",
            "parts": "TEXT NOT NULL DEFAULT '[]'",
        }
        for name, declaration in additions.items():
            if name not in columns:
                self._db.execute(f"ALTER TABLE messages ADD COLUMN {name} {declaration}")
        thread_columns = {row["name"] for row in self._db.execute("PRAGMA table_info(threads)")}
        # `channel` is where the conversation lives when it is not this window:
        # "telegram" for a phone chat, empty for an ordinary thread.
        for name in ("selected_provider", "selected_model", "selected_effort", "channel"):
            if name not in thread_columns:
                self._db.execute(f"ALTER TABLE threads ADD COLUMN {name} TEXT NOT NULL DEFAULT ''")
        if "channel" not in thread_columns:
            # The first Telegram build marked its threads by title only.
            self._db.execute(
                "UPDATE threads SET channel = 'telegram' WHERE title LIKE 'Telegram · %'"
            )

        now = self._now()
        # Retire any thread literally called `default`.
        #
        # `default` is a sentinel meaning "the current conversation", and a row
        # that answers to it is immortal: every call that falls back to the
        # sentinel finds it, so deleting it does nothing and it reappears at
        # the top of the list forever. Existing databases carry one from before
        # that was understood, so it is given a real id here -- the
        # conversation and its messages are kept, only its name in the table
        # changes.
        if self._db.execute("SELECT COUNT(*) AS n FROM threads").fetchone()["n"] == 0:
            self._db.execute(
                "INSERT INTO threads (id, title, created_at, updated_at, active_branch) "
                "VALUES (?, ?, ?, ?, 'main')",
                (uuid4().hex, PLACEHOLDER_TITLES[1], now, now),
            )
        # Messages written before the index existed are not in it, and an
        # empty index is indistinguishable from "nothing matched" -- the one
        # failure a search must never have.
        #
        # A marker rather than a row count: `SELECT COUNT(*)` on an
        # external-content FTS5 table reads the *content* table, so it always
        # equals the number of messages and never reports an empty index.
        # Filled once; after that the triggers keep it.
        built = self._db.execute("SELECT value FROM meta WHERE key = 'fts_built'").fetchone()
        if built is None:
            self._db.execute("INSERT INTO messages_fts(messages_fts) VALUES ('rebuild')")
            self._db.execute("INSERT OR REPLACE INTO meta (key, value) VALUES ('fts_built', '1')")

        legacy = self._db.execute(
            "SELECT id FROM threads WHERE id = ?", (DEFAULT_THREAD_ID,)
        ).fetchone()
        if legacy is not None:
            renamed = uuid4().hex
            self._db.execute("UPDATE threads SET id = ? WHERE id = ?", (renamed, DEFAULT_THREAD_ID))
            self._db.execute(
                "UPDATE messages SET thread_id = ? WHERE thread_id = ?",
                (renamed, DEFAULT_THREAD_ID),
            )
            self._db.execute(
                "UPDATE attachments SET thread_id = ? WHERE thread_id = ?",
                (renamed, DEFAULT_THREAD_ID),
            )
        first = self._db.execute("SELECT id FROM threads ORDER BY created_at LIMIT 1").fetchone()
        oldest = str(first["id"]) if first is not None else DEFAULT_THREAD_ID
        rows = self._db.execute(
            "SELECT id, content, parts, parent_id FROM messages WHERE thread_id = ? ORDER BY id",
            (oldest,),
        ).fetchall()
        previous: int | None = None
        for row in rows:
            parts = row["parts"]
            if not parts or parts == "[]":
                parts = json.dumps([{"type": "text", "text": row["content"]}])
            self._db.execute(
                "UPDATE messages SET parent_id = COALESCE(parent_id, ?), parts = ? WHERE id = ?",
                (previous, parts, row["id"]),
            )
            previous = int(row["id"])
        if previous is not None:
            self._db.execute(
                "UPDATE threads SET active_message_id = ?, updated_at = ? WHERE id = ?",
                (previous, now, oldest),
            )

    def close(self) -> None:
        self._db.close()

    def append(
        self,
        role: str,
        content: str,
        *,
        thread_id: str = DEFAULT_THREAD_ID,
        parent_id: int | object | None = _PARENT_UNSET,
        branch_id: str | None = None,
        parts: list[dict[str, Any]] | None = None,
        attachment_ids: list[str] | None = None,
        **meta: Any,
    ) -> int:
        thread_id = self.resolve(thread_id)
        thread = self.get_thread(thread_id)
        if parent_id is _PARENT_UNSET:
            parent_id = thread.get("active_message_id")
        branch = branch_id or str(thread.get("active_branch") or "main")
        payload = parts if parts is not None else self.parts_for_text(content)
        cursor = self._db.execute(
            "INSERT INTO messages "
            "(at, role, content, meta, thread_id, parent_id, branch_id, parts) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (
                self._now(),
                role,
                content,
                json.dumps(meta),
                thread_id,
                parent_id,
                branch,
                json.dumps(payload),
            ),
        )
        message_id = int(cursor.lastrowid or 0)
        if attachment_ids:
            marks = ",".join("?" for _ in attachment_ids)
            self._db.execute(
                f"UPDATE attachments SET message_id = ? WHERE thread_id = ? "
                f"AND message_id IS NULL AND id IN ({marks})",
                (message_id, thread_id, *attachment_ids),
            )
        unnamed = thread.get("title") in PLACEHOLDER_TITLES
        # Only distil when there is actually a placeholder to replace. Asking a
        # model to name a thread that already has a name is a wasted call and a
        # discarded answer.
        title = self._title(content) if role == "user" and unnamed else None
        marks = ", ".join("?" for _ in PLACEHOLDER_TITLES)
        self._db.execute(
            "UPDATE threads SET active_message_id = ?, active_branch = ?, updated_at = ?, "
            f"title = CASE WHEN ? IS NOT NULL AND title IN ({marks}) "
            "THEN ? ELSE title END WHERE id = ?",
            (message_id, branch, self._now(), title, *PLACEHOLDER_TITLES, title, thread_id),
        )
        self._db.commit()
        return message_id

    @staticmethod
    def _title(content: str) -> str:
        """Name a thread from its first message.

        The truncation is the floor, not the fallback: it is what this always
        did and what it does again whenever there is no model to ask. Nobody
        waits for a title, so this is the cheapest place to spend a model and
        the safest place to lose one.
        """
        compact = " ".join(content.split()).strip()
        plain = (compact[:52] + "…") if len(compact) > 52 else (compact or "New conversation")
        try:
            from . import distil
            from .providers import ProviderClient

            return distil.title(ProviderClient(), compact, plain)
        except Exception:  # pragma: no cover - a title is never worth an error
            return plain

    @staticmethod
    def parts_for_text(content: str) -> list[dict[str, Any]]:
        parts: list[dict[str, Any]] = [{"type": "text", "text": content}]
        seen: set[str] = set()
        for label, url in MARKDOWN_LINK.findall(content):
            if url in seen:
                continue
            seen.add(url)
            parts.append({"type": "source", "title": label, "url": url})
        return parts

    def context(self, thread_id: str = DEFAULT_THREAD_ID) -> dict[str, Any]:
        """Return only context facts the provider or store can prove."""
        thread_id = self.resolve(thread_id)
        thread = self.get_thread(thread_id)
        history = self.history(limit=200, thread_id=thread_id)
        latest = next((row for row in reversed(history) if row["role"] == "assistant"), None)
        meta = latest.get("meta", {}) if latest else {}
        provider = str(meta.get("provider") or thread["selected_provider"] or "")
        model = str(meta.get("model") or thread["selected_model"] or "")
        window = 0
        if provider and model:
            try:
                from .providers.catalog import known_context

                window = known_context(provider, model)
            except Exception:
                window = 0
        parts = [part for row in history for part in row.get("parts", [])]
        return {
            "input_tokens": int(meta.get("input_tokens") or 0),
            "cached_tokens": int(meta.get("cached_tokens") or 0),
            "context_window": max(0, int(window)),
            "reply_reserve": reply_tokens(provider, model),
            "messages": len(history),
            "files": sum(part.get("type") == "attachment" for part in parts),
            "sources": len({part.get("url") for part in parts if part.get("type") == "source"}),
            "provider": provider,
            "model": model,
        }

    def _row(self, row: sqlite3.Row) -> dict[str, Any]:
        return {
            "id": row["id"],
            "at": row["at"],
            "role": row["role"],
            "content": row["content"],
            "meta": json.loads(row["meta"] or "{}"),
            "thread_id": row["thread_id"],
            "parent_id": row["parent_id"],
            "branch_id": row["branch_id"],
            "parts": json.loads(row["parts"] or "[]"),
            "attachments": self.attachments_for_message(int(row["id"])),
        }

    def history(
        self, limit: int = HISTORY_TURNS, thread_id: str = DEFAULT_THREAD_ID
    ) -> list[dict[str, Any]]:
        thread_id = self.resolve(thread_id)
        thread = self.get_thread(thread_id)
        leaf = thread.get("active_message_id")
        if leaf is None:
            return []
        rows = self._db.execute(
            "WITH RECURSIVE chain AS ("
            " SELECT * FROM messages WHERE id = ? AND thread_id = ?"
            " UNION ALL SELECT m.* FROM messages m JOIN chain c ON m.id = c.parent_id"
            ") SELECT * FROM chain LIMIT ?",
            (leaf, thread_id, max(1, min(limit, 200))),
        ).fetchall()
        return [self._row(row) for row in reversed(rows)]

    def create_thread(self, title: str = "New conversation", channel: str = "") -> dict[str, Any]:
        identifier = uuid4().hex
        now = self._now()
        # Verbatim. `_title` distils with a model, and running the placeholder
        # through it produced a thread already named something -- which the
        # auto-naming in `append` then refused to touch, because it only
        # renames threads still holding a placeholder. Naming a new thread was
        # what broke naming every thread.
        self._db.execute(
            "INSERT INTO threads (id, title, created_at, updated_at, channel) VALUES (?, ?, ?, ?, ?)",
            (identifier, _clean_title(title), now, now, channel),
        )
        self._db.commit()
        return self.get_thread(identifier)

    def resolve(self, thread_id: str) -> str:
        """Turn a requested thread id into one that exists.

        `DEFAULT_THREAD_ID` is a *sentinel* meaning "whatever conversation is
        current", not the id of a row that must exist. Treating it as a row is
        what made one conversation immortal: it could not be deleted, and once
        it could, every call that fell back to the sentinel recreated it -- so
        deleting it appeared to work and then it came straight back.

        Resolving it to the most recent conversation instead means the sentinel
        always lands somewhere real, nothing is pinned to a magic id, and the
        only row this ever creates is the one needed when no conversation
        exists at all.
        """
        row = self._db.execute("SELECT id FROM threads WHERE id = ?", (thread_id,)).fetchone()
        if row is not None:
            return thread_id
        if thread_id != DEFAULT_THREAD_ID:
            raise KeyError(f"unknown chat thread: {thread_id}")
        # The *oldest* conversation, not the most recent. "Most recent" moves
        # every time anything is written, so two calls in one turn could land
        # in two different threads -- which is how a turn came to append its
        # message to one conversation and read its context from another.
        # Never a channel's thread: the window's "current conversation" must
        # not turn out to be the one being mirrored to somebody's phone.
        home = self._db.execute(
            "SELECT id FROM threads WHERE archived = 0 AND channel = '' "
            "ORDER BY created_at, rowid LIMIT 1"
        ).fetchone()
        if home is not None:
            return str(home["id"])
        # There is always a conversation to be in, even after deleting the last.
        return str(self.create_thread()["id"])

    def get_thread(self, thread_id: str) -> dict[str, Any]:
        thread_id = self.resolve(thread_id)
        row = self._db.execute("SELECT * FROM threads WHERE id = ?", (thread_id,)).fetchone()
        if row is None:
            raise KeyError(f"unknown chat thread: {thread_id}")
        count = self._db.execute(
            "SELECT COUNT(*) AS n FROM messages WHERE thread_id = ?", (thread_id,)
        ).fetchone()["n"]
        return {
            "id": row["id"],
            "title": row["title"],
            "created_at": row["created_at"],
            "updated_at": row["updated_at"],
            "archived": bool(row["archived"]),
            "active_message_id": row["active_message_id"],
            "active_branch": row["active_branch"],
            "selected_provider": row["selected_provider"],
            "selected_model": row["selected_model"],
            "selected_effort": row["selected_effort"],
            "channel": row["channel"],
            "message_count": int(count),
        }

    def export_markdown(self, thread_id: str, limit: int = 500) -> dict[str, Any]:
        """One conversation as Markdown: the branch that is actually on screen.

        The visible branch rather than every row, because an export is the
        conversation the user had -- the ones they edited away are history of
        the editing, not of the conversation, and interleaving them reads as
        Marvi answering the same question four times.

        Sources and attachments are listed under the message that carried them:
        a transcript that silently drops what a reply was based on is the part
        people notice missing a month later.
        """
        thread = self.get_thread(thread_id)
        lines = [
            f"# {thread['title']}",
            "",
            f"*Marvi OS conversation, {thread['created_at'][:10]} to {thread['updated_at'][:10]},"
            f" {thread['message_count']} messages.*",
            "",
        ]
        for message in self.history(limit=limit, thread_id=thread_id):
            who = "You" if message["role"] == "user" else "Marvi"
            lines += [f"## {who} · {str(message['at'])[:19].replace('T', ' ')}", ""]
            text = str(message.get("content") or "").strip()
            lines += [text or "*(no text)*", ""]
            sources = [part for part in message.get("parts") or [] if part.get("type") == "source"]
            if sources:
                lines.append("**Sources**")
                for part in sources:
                    title = str(part.get("title") or part.get("url") or "source")
                    url = str(part.get("url") or "")
                    lines.append(f"- [{title}]({url})" if url else f"- {title}")
                lines.append("")
            if message.get("attachments"):
                lines.append("**Attachments**")
                lines += [f"- {one.get('name')}" for one in message["attachments"]]
                lines.append("")
        return {"title": thread["title"], "markdown": "\n".join(lines).rstrip() + "\n"}

    def search(self, query: str, limit: int = 20) -> list[dict[str, Any]]:
        """Messages that contain `query`, newest first, archived threads included.

        Old conversations were reachable only by scrolling the thread list;
        Cortex remembers facts, not the conversation they came from.

        Through the FTS5 index over `messages`, with a LIKE scan as the
        fallback for a query FTS5 refuses to parse. The snippet is cut around
        the first literal occurrence, so a multi-word query still lands on the
        part of the message worth reading.
        """
        words = " ".join((query or "").split())
        if not words:
            return []
        capped = max(1, min(int(limit), 100))
        # A query with no letters or digits -- "100%", "?" -- has no token for
        # FTS5 to match, so the literal scan is the only one that can answer it.
        rows = self._fts_matches(words, capped) if any(c.isalnum() for c in words) else None
        if rows is None:
            # A query FTS5 will not parse -- an unbalanced quote, a bare
            # operator -- is a query a person typed, not an error to show.
            rows = self._like_matches(words, capped)
        found = []
        for row in rows:
            content = str(row["content"])
            at = content.lower().find(words.lower())
            start = max(0, at - 80)
            snippet = content[start : at + len(words) + 80].replace("\n", " ")
            found.append(
                {
                    "thread_id": row["thread_id"],
                    "title": row["title"],
                    "archived": bool(row["archived"]),
                    "message_id": row["id"],
                    "role": row["role"],
                    "at": row["at"],
                    "snippet": ("…" if start else "")
                    + snippet
                    + ("…" if at + len(words) + 80 < len(content) else ""),
                }
            )
        return found

    #: The columns every search result needs, joined to its thread.
    _SEARCH_COLUMNS = (
        "SELECT m.id, m.thread_id, m.role, m.at, m.content, t.title, t.archived "
        "FROM messages m JOIN threads t ON t.id = m.thread_id "
    )

    def _fts_matches(self, words: str, limit: int) -> list[Any] | None:
        """Index hits, newest first, or None when FTS5 could not read the query."""
        # Quoted as one phrase: a person searching `orange juice` means those
        # words together, and unquoted it would be parsed as an AND of two
        # tokens plus whatever punctuation FTS5 decides is an operator.
        phrase = '"' + words.replace('"', '""') + '"'
        try:
            return self._db.execute(
                self._SEARCH_COLUMNS + "JOIN messages_fts f ON f.rowid = m.id "
                "WHERE messages_fts MATCH ? AND m.role IN ('user', 'assistant') "
                "ORDER BY m.id DESC LIMIT ?",
                (phrase, limit),
            ).fetchall()
        except sqlite3.OperationalError:
            return None

    def _like_matches(self, words: str, limit: int) -> list[Any]:
        """The literal scan: what answers a query FTS5 has no token for."""
        mark = chr(92)  # the LIKE escape character, spelled once
        escaped = words.replace(mark, mark * 2).replace("%", mark + "%").replace("_", mark + "_")
        return self._db.execute(
            self._SEARCH_COLUMNS
            + "WHERE m.role IN ('user', 'assistant') AND m.content LIKE ? ESCAPE ? "
            "ORDER BY m.id DESC LIMIT ?",
            (f"%{escaped}%", mark, limit),
        ).fetchall()

    def thread_named(self, title: str) -> str:
        """The id of the thread with this title, made if it is not there yet.

        For callers that are programs rather than people: an API client keeps
        one conversation, found by the name it was given, so a script has a
        history and two scripts do not share one.
        """
        row = self._db.execute(
            "SELECT id FROM threads WHERE title = ? ORDER BY created_at LIMIT 1", (title,)
        ).fetchone()
        return str(row["id"]) if row else str(self.create_thread(title)["id"])

    def summary_of(self, thread_id: str) -> dict[str, Any]:
        """The running summary of what scrolled out, or empty."""
        row = self._db.execute(
            "SELECT through_id, summary FROM thread_summaries WHERE thread_id = ?",
            (self.resolve(thread_id),),
        ).fetchone()
        return {"through_id": int(row["through_id"]), "summary": str(row["summary"])} if row else {}

    def set_summary(self, thread_id: str, through_id: int, summary: str) -> None:
        self._db.execute(
            "INSERT OR REPLACE INTO thread_summaries (thread_id, through_id, summary, at)"
            " VALUES (?, ?, ?, ?)",
            (self.resolve(thread_id), int(through_id), summary, self._now()),
        )
        self._db.commit()

    def dropped_rows(self, thread_id: str, kept_from: int, since_id: int) -> list[dict[str, Any]]:
        """The messages between the last summary and the window, oldest first."""
        rows = self._db.execute(
            "SELECT id, role, content FROM messages WHERE thread_id = ? AND id > ? AND id < ?"
            " AND role IN ('user', 'assistant') ORDER BY id",
            (self.resolve(thread_id), int(since_id), int(kept_from)),
        ).fetchall()
        return [dict(row) for row in rows]

    def threads(self, archived: bool = False) -> list[dict[str, Any]]:
        ids = self._db.execute(
            "SELECT id FROM threads WHERE archived = ? ORDER BY updated_at DESC", (int(archived),)
        ).fetchall()
        return [self.get_thread(str(row["id"])) for row in ids]

    def update_thread(
        self, thread_id: str, *, title: str | None = None, archived: bool | None = None
    ) -> dict[str, Any]:
        thread_id = self.resolve(thread_id)
        self.get_thread(thread_id)
        if title is not None:
            # A title the user typed is the title they get. This used to be
            # distilled too, so renaming a thread handed the words to a model
            # and stored whatever came back -- the rename appeared to do
            # nothing, or worse, something else.
            self._db.execute(
                "UPDATE threads SET title = ?, updated_at = ? WHERE id = ?",
                (_clean_title(title), self._now(), thread_id),
            )
        if archived is not None:
            self._db.execute(
                "UPDATE threads SET archived = ?, updated_at = ? WHERE id = ?",
                (int(archived), self._now(), thread_id),
            )
        self._db.commit()
        return self.get_thread(thread_id)

    def set_thread_model(
        self, thread_id: str, provider: str = "", model: str = "", effort: str = ""
    ) -> dict[str, Any]:
        thread_id = self.resolve(thread_id)
        self.get_thread(thread_id)
        self._db.execute(
            "UPDATE threads SET selected_provider = ?, selected_model = ?, "
            "selected_effort = ?, updated_at = ? WHERE id = ?",
            (provider, model, effort, self._now(), thread_id),
        )
        self._db.commit()
        return self.get_thread(thread_id)

    def delete_thread(self, thread_id: str) -> int:
        """Remove a thread and everything hanging off it.

        Every thread, including the default one -- `get_thread` puts that back
        the next time anything asks for it, so nothing downstream has to care
        that it went.
        """
        thread_id = self.resolve(thread_id)
        self.get_thread(thread_id)
        attachments = self._db.execute(
            "SELECT path FROM attachments WHERE thread_id = ?", (thread_id,)
        ).fetchall()
        removed = self._db.execute(
            "SELECT COUNT(*) AS n FROM messages WHERE thread_id = ?", (thread_id,)
        ).fetchone()["n"]
        self._db.execute("DELETE FROM attachments WHERE thread_id = ?", (thread_id,))
        self._db.execute("DELETE FROM messages WHERE thread_id = ?", (thread_id,))
        self._db.execute("DELETE FROM threads WHERE id = ?", (thread_id,))
        self._db.commit()
        for row in attachments:
            Path(row["path"]).unlink(missing_ok=True)
        return int(removed)

    def fork_user(
        self, message_id: int, content: str, expected_thread_id: str | None = None
    ) -> tuple[str, int]:
        row = self._db.execute(
            "SELECT * FROM messages WHERE id = ? AND role = 'user'", (message_id,)
        ).fetchone()
        if row is None:
            raise KeyError("the edited message is not a user message")
        branch = uuid4().hex
        thread_id = str(row["thread_id"])
        # Resolved before comparing. The window holds whatever id the Gateway
        # handed it, and if that was still the `default` sentinel then every
        # edit failed with "edited message belongs to another thread" -- the
        # message's real thread id can never equal the sentinel.
        expected = self.resolve(expected_thread_id) if expected_thread_id is not None else None
        if expected is not None and thread_id != expected:
            raise ValueError("edited message belongs to another thread")
        original_parts = json.loads(row["parts"] or "[]")
        parts = [{"type": "text", "text": content}] + [
            part for part in original_parts if part.get("type") != "text"
        ]
        new_id = self.append(
            "user",
            content,
            thread_id=thread_id,
            parent_id=row["parent_id"],
            branch_id=branch,
            parts=parts,
        )
        attachments = self._db.execute(
            "SELECT * FROM attachments WHERE message_id = ?", (message_id,)
        ).fetchall()
        for attachment in attachments:
            self._db.execute(
                "INSERT INTO attachments "
                "(id, thread_id, message_id, name, media_type, size, path, extracted, created_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    uuid4().hex,
                    thread_id,
                    new_id,
                    attachment["name"],
                    attachment["media_type"],
                    attachment["size"],
                    attachment["path"],
                    attachment["extracted"],
                    self._now(),
                ),
            )
        self._db.commit()
        return thread_id, new_id

    def prepare_regenerate(
        self, message_id: int, expected_thread_id: str | None = None
    ) -> tuple[str, dict[str, Any]]:
        row = self._db.execute("SELECT * FROM messages WHERE id = ?", (message_id,)).fetchone()
        if row is None:
            raise KeyError("unknown message")
        user = row
        visited: set[int] = set()
        while user is not None and user["role"] != "user" and user["parent_id"] is not None:
            identifier = int(user["id"])
            if identifier in visited:
                user = None
                break
            visited.add(identifier)
            user = self._db.execute(
                "SELECT * FROM messages WHERE id = ?", (user["parent_id"],)
            ).fetchone()
        if user is None or user["role"] != "user":
            raise KeyError("regeneration requires a user turn")
        # Resolved, for the same reason as `fork_user`: a window still holding
        # the `default` sentinel could never match a real thread id.
        expected = self.resolve(expected_thread_id) if expected_thread_id is not None else None
        if expected is not None and user["thread_id"] != expected:
            raise ValueError("message belongs to another thread")
        branch = uuid4().hex
        self._db.execute(
            "UPDATE threads SET active_message_id = ?, active_branch = ?, updated_at = ? WHERE id = ?",
            (user["id"], branch, self._now(), user["thread_id"]),
        )
        self._db.commit()
        return str(user["thread_id"]), self._row(user)

    def add_attachment(
        self, thread_id: str, name: str, media_type: str, data: bytes
    ) -> dict[str, Any]:
        thread_id = self.resolve(thread_id)
        self.get_thread(thread_id)
        if not data or len(data) > MAX_ATTACHMENT_BYTES:
            raise ValueError("attachment must be between 1 byte and 10 MiB")
        media_type = (
            media_type or mimetypes.guess_type(name)[0] or "application/octet-stream"
        ).lower()
        if media_type not in ALLOWED_IMAGE_TYPES | ALLOWED_DOCUMENT_TYPES:
            raise ValueError(f"unsupported attachment type: {media_type}")
        identifier = uuid4().hex
        suffix = Path(name).suffix[:12]
        directory = self.path.parent / "chat-attachments" / thread_id
        directory.mkdir(parents=True, exist_ok=True)
        path = directory / f"{identifier}{suffix}"
        path.write_bytes(data)
        try:
            extracted = self._extract_document(path, media_type)
        except Exception:
            path.unlink(missing_ok=True)
            raise
        self._db.execute(
            "INSERT INTO attachments (id, thread_id, name, media_type, size, path, extracted, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (
                identifier,
                thread_id,
                Path(name).name,
                media_type,
                len(data),
                str(path),
                extracted,
                self._now(),
            ),
        )
        self._db.commit()
        return self.attachment(identifier)

    @staticmethod
    def _extract_document(path: Path, media_type: str) -> str:
        if media_type in ALLOWED_IMAGE_TYPES:
            return ""
        if media_type.startswith("text/") or media_type in {"application/json", "application/xml"}:
            return path.read_text(encoding="utf-8", errors="replace")[:120_000]
        try:
            from markitdown import MarkItDown

            return str(MarkItDown(enable_plugins=False).convert(path).text_content or "")[:120_000]
        except ImportError as exc:
            raise ValueError("document conversion support is not installed") from exc
        except Exception as exc:
            raise ValueError(f"could not read document: {exc}") from exc

    def attachment(self, attachment_id: str) -> dict[str, Any]:
        row = self._db.execute(
            "SELECT * FROM attachments WHERE id = ?", (attachment_id,)
        ).fetchone()
        if row is None:
            raise KeyError("unknown attachment")
        return {
            key: row[key]
            for key in ("id", "thread_id", "message_id", "name", "media_type", "size", "created_at")
        } | {"kind": "image" if str(row["media_type"]).startswith("image/") else "document"}

    def attachment_content(self, attachment_id: str) -> dict[str, str]:
        row = self._db.execute(
            "SELECT * FROM attachments WHERE id = ?", (attachment_id,)
        ).fetchone()
        if row is None:
            raise KeyError("unknown attachment")
        if not str(row["media_type"]).startswith("image/"):
            raise ValueError("only image attachments have an inline preview")
        return {
            "media_type": str(row["media_type"]),
            "data": base64.b64encode(Path(row["path"]).read_bytes()).decode("ascii"),
        }

    def attachments_for_message(self, message_id: int) -> list[dict[str, Any]]:
        rows = self._db.execute(
            "SELECT id FROM attachments WHERE message_id = ? ORDER BY created_at", (message_id,)
        ).fetchall()
        return [self.attachment(str(row["id"])) for row in rows]

    def attachment_rows_for_message(self, message_id: int) -> list[dict[str, Any]]:
        return [
            dict(row)
            for row in self._db.execute(
                "SELECT * FROM attachments WHERE message_id = ? ORDER BY created_at", (message_id,)
            ).fetchall()
        ]

    def provider_content(self, message_id: int, content: str) -> str | list[dict[str, Any]]:
        rows = self._db.execute(
            "SELECT * FROM attachments WHERE message_id = ? ORDER BY created_at", (message_id,)
        ).fetchall()
        if not rows:
            return content
        text = content
        images: list[dict[str, Any]] = []
        for row in rows:
            if str(row["media_type"]).startswith("image/"):
                encoded = base64.b64encode(Path(row["path"]).read_bytes()).decode("ascii")
                images.append({"type": "image", "media_type": row["media_type"], "data": encoded})
            elif row["extracted"]:
                text += "\n\n" + wrap_external(f"attachment:{row['name']}", row["extracted"]).text
        return [{"type": "text", "text": text}, *images]

    def pending_attachments(self, thread_id: str, ids: list[str]) -> list[dict[str, Any]]:
        if not ids:
            return []
        thread_id = self.resolve(thread_id)
        marks = ",".join("?" for _ in ids)
        rows = self._db.execute(
            f"SELECT * FROM attachments WHERE thread_id = ? AND message_id IS NULL AND id IN ({marks})",
            (thread_id, *ids),
        ).fetchall()
        if len(rows) != len(set(ids)):
            raise ValueError("one or more attachments are unavailable")
        return [dict(row) for row in rows]

    def remove_attachment(self, attachment_id: str) -> bool:
        row = self._db.execute(
            "SELECT * FROM attachments WHERE id = ? AND message_id IS NULL", (attachment_id,)
        ).fetchone()
        if row is None:
            return False
        self._db.execute("DELETE FROM attachments WHERE id = ?", (attachment_id,))
        self._db.commit()
        Path(row["path"]).unlink(missing_ok=True)
        return True

    def clear(self, thread_id: str = DEFAULT_THREAD_ID) -> int:
        thread_id = self.resolve(thread_id)
        removed = self._db.execute(
            "SELECT COUNT(*) AS n FROM messages WHERE thread_id = ?", (thread_id,)
        ).fetchone()["n"]
        paths = self._db.execute(
            "SELECT path FROM attachments WHERE thread_id = ?", (thread_id,)
        ).fetchall()
        self._db.execute("DELETE FROM attachments WHERE thread_id = ?", (thread_id,))
        self._db.execute("DELETE FROM messages WHERE thread_id = ?", (thread_id,))
        self._db.execute(
            "UPDATE threads SET active_message_id = NULL, active_branch = 'main', updated_at = ? WHERE id = ?",
            (self._now(), thread_id),
        )
        self._db.commit()
        for row in paths:
            Path(row["path"]).unlink(missing_ok=True)
        return int(removed)


# The router hands back either a finished result or a confirmation token, which
# is exactly what the HTTP tool endpoint returns. Chat calls the same thing.
ToolDispatch = Callable[[str, dict[str, Any]], dict[str, Any]]


class Chat:
    def __init__(
        self,
        store: ChatStore | None = None,
        client: ProviderClient | None = None,
        identity: IdentityFiles | None = None,
        rememberer: Any = None,
        dispatch: ToolDispatch | None = None,
        tool_schemas: Callable[[], list[dict[str, Any]]] | None = None,
        memory: Any = None,
        curiosity: Curiosity | None = None,
        plugins: list[Any] | None = None,
        workspace: Any = None,
        web: Any = None,
        text_only: bool = False,
    ) -> None:
        self.text_only = text_only
        self.store = store or ChatStore()
        self.client = client or ProviderClient()
        self.identity = identity or IdentityFiles()
        #: Decides what to keep from a finished turn, off the turn. None means
        #: nothing is written -- which is what the old code should have done
        #: rather than storing every reply verbatim.
        self.rememberer = rememberer
        self.dispatch = dispatch
        self.tool_schemas = tool_schemas
        self.memory = memory
        self.curiosity = curiosity
        #: Loaded plugins, for their context lines. The room's line carries what
        #: the engine already knows about the room — including its own vision.
        self.plugins = plugins or []
        #: What `@notes.md` and `@https://…` in a message are read through. Both
        #: are optional: without them a mention is reported as unreadable rather
        #: than quietly dropped.
        self.workspace = workspace
        self.web = web
        #: A sub-agent job's status by id, for reporting it back. Set by the
        #: Gateway to the sub-agent runner's `status`.
        self.job_status: Callable[[str], dict[str, Any]] | None = None

    def _job_report(self, job_id: str, thread_id: str) -> str | dict[str, Any]:
        """The note that hands a finished job's report to Marvi, or why not.

        Returns the note, or a finished-turn event to send instead: the job is
        unknown, still working, or this conversation has already heard it.
        """

        def done(error: str = "", **extra: Any) -> dict[str, Any]:
            return {"done": True, "reply": "", "error": error, "tokens": 0, "provider": "", **extra}

        job = self.job_status(job_id) if self.job_status else {"ok": False}
        if not job.get("ok"):
            return done(f"no job {job_id!r} to report")
        if job.get("state") in ("running", "awaiting_approval"):
            return done(f"{job.get('name', 'the agent')} is still working")
        for row in self.store.history(thread_id=thread_id):
            meta = row["meta"] if isinstance(row["meta"], dict) else {}
            if meta.get("background") == "job_report" and meta.get("job") == job_id:
                return done(already=True)
        outcome = {
            "completed": "finished",
            "failed": f"failed ({job.get('exit_reason') or 'error'})",
            "interrupted": "was stopped",
        }.get(str(job.get("state")), str(job.get("state")))
        return (
            "[Background note -- not from the owner] Work you handed off has " + outcome + ".\n"
            f"{job.get('name')} ({job.get('agent')}), job {job_id}.\n"
            f"Its report:\n{str(job.get('summary') or '')[:3000]}\n\n"
            "Tell the owner what came of it in a sentence or two, as your next reply -- "
            "the answer, not a list of steps. If it failed or was stopped, say so plainly "
            "and what you would do next. Do not hand it off again unless they ask."
        )

    def available(self) -> bool:
        return bool(self.client.candidates())

    def _validate_attachments(
        self, attachments: list[dict[str, Any]], provider: str | None, model: str | None
    ) -> None:
        if not any(str(row.get("media_type", "")).startswith("image/") for row in attachments):
            return
        candidates = self.client.candidates(provider)
        if not candidates:
            raise ValueError("no provider is available for the image attachment")
        profile = candidates[0]
        supports = bool(profile.supports_vision)
        if model:
            from .providers.catalog import known_vision

            known = known_vision(profile.name, model)
            if known is not None:
                supports = known
        if not supports:
            raise ValueError(
                f"{model or profile.model_for('main')} cannot receive image attachments; "
                "choose a vision-capable model"
            )

    def _recall(self, text: str) -> str:
        """Delegated, so voice and chat recall the same way.

        This was chat's alone, and voice had nothing -- which is how the spoken
        surface ended up unable to remember anything it had not been asked to
        look up. One implementation, in the store, used by both.
        """
        if self.memory is None or not context_policy.allows("memory"):
            return ""
        try:
            return self.memory.recall_block(text, limit=RECALL_LIMIT, budget=RECALL_CHARS)
        except Exception as exc:  # pragma: no cover - depends on the store
            # A turn without notes, not a turn that fails. The store is on the
            # path of every message now that recall is automatic, so anything
            # wrong with it would otherwise end every conversation.
            logger.warning("recall unavailable: %s", exc)
            return ""

    def _system(self, surface: str = "chat") -> str:
        """Return only stable identity and instructions for prefix reuse."""
        # SOUL.md contains spoken-room rules. Keep those on Voice; typed Chat
        # retains USER.md standing context but owns its own written style.
        if self.text_only:
            return self.identity.compose(system_prompt("chat-text"), in_character=False)
        return self.identity.compose(system_prompt(surface), in_character=surface != "chat")

    def _volatile_context(
        self,
        gap: Any = None,
        recalled: str = "",
        summary: str = "",
    ) -> str:
        """Build bounded per-turn context after history, before the user."""
        blocks = [] if self.text_only else [situation()]
        if summary and context_policy.allows("continuity"):
            blocks.append(f"Earlier conversation summary:\n{summary}")
        if (context_policy.mind_enabled() and context_policy.allows("mind")
                and self.curiosity is not None and (guidance := self.curiosity.guidance(gap))):
            blocks.append(guidance)
        blocks.extend(self._plugin_context())
        if not self.text_only and context_policy.allows("system"):
            blocks.append(selfaware.situation())
        if not self.text_only and context_policy.allows("skills"):
            blocks.extend(self._skill_catalogue())
        if recalled and context_policy.allows("memory"):
            blocks.append(recalled)
        context = "\n\n".join(block for block in blocks if block.strip())
        if len(context) <= VOLATILE_CONTEXT_CHARS:
            return context
        trimmed = context[:VOLATILE_CONTEXT_CHARS].rsplit("\n", 1)[0].rstrip()
        return trimmed + "\n[context truncated]"

    def _recent(self, thread_id: str = DEFAULT_THREAD_ID) -> list[dict[str, Any]]:
        """The last `HISTORY_TURNS` exchanges, whole.

        Counted from the user messages backwards, so everything belonging to a
        turn travels with it. Trimming by row instead let one tool-heavy
        exchange evict the conversation it was part of.
        """
        rows = self.store.history(limit=HISTORY_ROWS, thread_id=thread_id)
        starts = [i for i, row in enumerate(rows) if row["role"] == "user"]
        kept = rows if len(starts) <= HISTORY_TURNS else rows[starts[-HISTORY_TURNS] :]

        def size(items: list[dict[str, Any]]) -> int:
            return sum(len(str(row.get("content") or "")) for row in items)

        # Keep whole turns, including their tool exchanges. Walk backwards so
        # the active turn always survives; older material is excluded rather
        # than being allowed to overflow llama.cpp.
        while size(kept) > HISTORY_CHARS:
            user_positions = [i for i, row in enumerate(kept) if row["role"] == "user"]
            if len(user_positions) <= 1:
                break
            kept = kept[user_positions[1] :]
        return kept

    def compact(self, thread_id: str = DEFAULT_THREAD_ID) -> str:
        """Fold whatever has scrolled out of the window into the summary.

        Runs *after* a turn, never during one: the user has their answer, and
        the cost lands where nobody is waiting. Cheap to call -- it returns
        immediately unless turns have actually fallen out since last time.
        """
        rows = self.store.history(limit=HISTORY_ROWS, thread_id=thread_id)
        starts = [i for i, row in enumerate(rows) if row["role"] == "user"]
        if len(starts) <= HISTORY_TURNS:
            return ""
        kept_from = int(rows[starts[-HISTORY_TURNS]]["id"])
        held = self.store.summary_of(thread_id)
        dropped = self.store.dropped_rows(thread_id, kept_from, held.get("through_id", 0))
        if not dropped:
            return ""
        transcript = "\n".join(
            f"{'User' if row['role'] == 'user' else 'Marvi'}: {str(row['content'])[:1500]}"
            for row in dropped
        )
        try:
            # Imported here: `distil` reaches back into this module through
            # `cognition`, and at module level that is a circular import.
            from . import distil

            summary = distil.earlier(self.client, transcript, held.get("summary", ""))
        except Exception as exc:  # a summary is never worth failing a turn over
            logger.warning("could not summarise what scrolled out: %s", str(exc)[:160])
            return ""
        if summary:
            self.store.set_summary(thread_id, int(dropped[-1]["id"]), summary)
        return summary

    def _skill_catalogue(self) -> list[str]:
        """Never raises, for the same reason `_plugin_context` does not:
        this is on the prompt path of every turn, and a malformed skill
        sitting on disk must not be why a turn fails.
        """
        try:
            from .setup import skills

            return [block] if (block := skills.advertise()) else []
        except Exception as exc:  # pragma: no cover - depends on what is on disk
            logger.warning("skill catalogue unavailable: %s", exc)
            return []

    def _plugin_context(self) -> list[str]:
        """Never raises.

        A plugin with nothing to say, or a broken one, must not be the reason
        a turn fails -- this runs on the prompt path of every turn.
        """
        if not self.plugins:
            return []
        try:
            from .plugins import context_lines

            return context_lines(self.plugins)
        except Exception as exc:  # pragma: no cover - depends on the plugins
            logger.warning("plugin context unavailable: %s", exc)
            return []

    def _messages(
        self,
        gap: Any = None,
        recalled: str = "",
        thread_id: str = DEFAULT_THREAD_ID,
        surface: str = "chat",
    ) -> list[dict[str, Any]]:
        """The conversation, in the neutral shape `build_request` translates.

        Tool calls go back the way every provider documents them: the assistant
        message that asked, carrying its `tool_calls`, and then each result as
        its own message naming the `tool_call_id` it answers.

        Marvi used to replay neither -- only the result, as an observation with
        no author. The model saw an answer to a question it had no record of
        asking, so it asked again, to the round limit.

        The OpenAI-style shape is the neutral one here because two of the three
        APIs are close to it; `build_request` turns it into Anthropic's content
        blocks and the Responses API's items.
        """
        summary = str(self.store.summary_of(thread_id).get("summary") or "")
        wire: list[dict[str, Any]] = [{"role": "system", "content": self._system(surface)}]
        # Keep the stable system message immediately followed by replayed
        # history. The one volatile context block is inserted only before the
        # active user message, so changing it does not invalidate the prefix.
        rows = self._recent(thread_id)
        last_user = max(
            (index for index, row in enumerate(rows) if row["role"] == "user"),
            default=-1,
        )
        context = self._volatile_context(gap, recalled, summary)
        for index, row in enumerate(rows):
            if index == last_user and context:
                # Some otherwise OpenAI-compatible templates (including the
                # Qwen template used by llama.cpp) allow `system` only once,
                # at the beginning. Keep the context turn immediately before
                # the real user turn, but use a marked user message so those
                # templates preserve the request instead of rejecting it.
                wire.append(
                    {
                        "role": "user",
                        "content": f"{VOLATILE_CONTEXT_PREFIX}\n\n{context}",
                    }
                )
            if row["role"] in ("user", "assistant"):
                content = (
                    self.store.provider_content(int(row["id"]), row["content"])
                    if row["role"] == "user"
                    else row["content"]
                )
                wire.append({"role": row["role"], "content": content})
            elif row["role"] == "tool":
                meta = row["meta"] if isinstance(row["meta"], dict) else {}
                name = str(meta.get("tool") or "")
                if not name:
                    # A row from before calls were recorded. Still worth
                    # replaying; there is just nothing to attribute it to.
                    wire.append({"role": "user", "content": row["content"]})
                    continue
                call_id = str(meta.get("call_id") or f"call_{row['id']}")
                arguments = meta.get("arguments")
                wire.append(
                    {
                        "role": "assistant",
                        "content": None,
                        "tool_calls": [
                            {
                                "id": call_id,
                                "type": "function",
                                "function": {
                                    "name": name,
                                    "arguments": json.dumps(
                                        arguments if isinstance(arguments, dict) else {}
                                    ),
                                },
                            }
                        ],
                    }
                )
                wire.append(
                    {
                        "role": "tool",
                        "tool_call_id": call_id,
                        "name": name,
                        "content": row["content"],
                    }
                )
        return wire

    @staticmethod
    def _tool_failed(name: str, arguments: Any, error: str) -> dict[str, Any]:
        """What the model is told when a tool did not run.

        Stated as an outcome rather than wrapped as untrusted content: this is
        Marvi's own report of its own tool, not something a third party wrote.
        The error text itself can still carry anything, so it is enveloped
        inside the report.
        """
        detail = wrap_external(f"tool:{name}", error or "no reason given").text
        return {
            "text": (
                f"The tool {name} failed and did nothing. "
                "Do not tell the user it succeeded. "
                "Either correct the arguments and try once more, or explain "
                "plainly what could not be done."
            )
            + chr(10)
            + detail,
            "pending_confirmation": None,
            "arguments": arguments,
            "failed": True,
        }

    def _curiosity_turn(self, text: str, turns: int) -> Any:
        """Learn what was said plainly, and decide whether to ask one question.

        Lifted out of `send` because `send_stream` never had it. Streaming is
        the path chat actually takes now, so from the moment it shipped Marvi
        stopped noticing a name offered plainly and stopped ever asking its one
        question -- with nothing to show that anything had changed.
        """
        if self.curiosity is None:
            return None
        # A name offered plainly should not depend on a model call going well,
        # so the unmistakable phrasings are caught directly.
        for key, value in obvious_facts(text).items():
            self.curiosity.learn(key, value)
        gap = self.curiosity.may_ask(turns)
        if gap is not None:
            # The cooldown starts when the question is *offered*, not when the
            # model is detected to have asked it. Detecting that is guesswork,
            # and guessing wrong in this direction means asking again next turn
            # -- the behaviour that makes an assistant unbearable. Burning an
            # unused window is harmless: the gap comes round again.
            self.curiosity.mark_asked(gap.key)
        return gap

    def _run_tool(
        self,
        name: str,
        arguments: Any,
        thread_id: str = DEFAULT_THREAD_ID,
        evidence: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Dispatch one tool call and describe what happened.

        Shared by the streaming turn and the blocking one so a tool behaves
        identically either way -- including the confirmation stop, which is the
        one outcome that must never be narrated as though it had already
        happened.
        """
        # Unreadable arguments are handed back, not quietly replaced.
        #
        # These became `{}` and the call went ahead. For a tool with required
        # arguments that surfaced later as "missing argument name", which is
        # true and misleading -- the model sent a name, and the encoding was
        # what broke. It then fixed the wrong thing. Saying which layer failed
        # is the difference between one retry and several.
        if isinstance(arguments, str):
            try:
                arguments = json.loads(arguments or "{}")
            except ValueError:
                return self._tool_failed(
                    name,
                    {},
                    "the arguments were not valid JSON. Send them as a JSON object, "
                    "not as a string containing one.",
                )
        if not isinstance(arguments, dict):
            return self._tool_failed(
                name,
                {},
                f"the arguments must be a JSON object, and a {type(arguments).__name__} "
                "arrived. Send an object with one entry per argument.",
            )

        if name == "present_widget":
            try:
                widget = validate_evidenced_widget(arguments, evidence or {})
            except ValueError as exc:
                return self._tool_failed(name, arguments, str(exc))
            if widget.get("provenance") and evidence is not None:
                evidence[arguments["evidence_id"]]["shown"] = True
            return {
                "text": json.dumps(widget["data"], ensure_ascii=False),
                "widget": widget,
                "pending_confirmation": None,
                "arguments": arguments,
            }

        own_notes = {"remember_about_user", "forget_about_user"}
        if name in own_notes:
            if self.curiosity is None:
                return {"text": "", "pending_confirmation": None, "arguments": arguments}
            outcome = handle_tool(self.curiosity, name, arguments)
            return {
                "text": wrap_external(f"tool:{name}", outcome.get("result")).text,
                "pending_confirmation": None,
                "arguments": arguments,
            }

        if self.dispatch is None:
            return {
                "text": wrap_external(
                    f"tool:{name}", "tools are not available in this session"
                ).text,
                "pending_confirmation": None,
                "arguments": arguments,
            }

        try:
            outcome = self.dispatch(name, arguments)
        except Exception as exc:
            # A tool that raises used to take the whole turn with it. The model
            # is the one that can recover -- by fixing an argument, or by
            # telling the user plainly -- and it can only do that if it is told.
            logger.warning("tool %s raised: %s", name, exc)
            return self._tool_failed(name, arguments, str(exc))

        if outcome.get("status") == "failed":
            # Previously this fell through and sent the model `null` inside an
            # envelope: indistinguishable from a tool that succeeded and had
            # nothing to say. It could not correct a bad argument because it
            # never learnt the argument was bad, and it could narrate an action
            # as done that had actually been refused.
            return self._tool_failed(name, arguments, str(outcome.get("error") or ""))

        if outcome.get("status") == "confirmation_required":
            note = f"{name} needs your confirmation before it runs."
            self.store.append("assistant", note, thread_id=thread_id, pending=name)
            return {
                "text": note,
                "pending_confirmation": {
                    "tool": name,
                    "token": outcome.get("token"),
                    "arguments": arguments,
                },
            }

        # A tool result can carry text somebody else wrote, so it comes back
        # enveloped rather than inlined as trusted narration.
        result = outcome.get("result")
        runs.step(
            getattr(self, "_trace", ""),
            "tool",
            name=name,
            args=json.dumps(arguments, default=str)[:400] if isinstance(arguments, dict) else "",
            result=str(result)[:2000],
        )
        widget = widget_for_tool(name, result)
        evidence_note = ""
        if evidence is not None and result is not None:
            evidence_id = uuid4().hex
            evidence[evidence_id] = {
                "tool": name,
                "result": external_payload(result),
                "shown": bool(
                    widget
                    and widget.get("kind")
                    in {"receipt", "cart", "order_status", "booking", "stays", "flight_tracker"}
                ),
            }
            evidence_note = f"Successful tool result evidence ID: {evidence_id}.\n"
            if widget and widget.get("kind") in {
                "receipt",
                "cart",
                "order_status",
                "booking",
                "stays",
                "flight_tracker",
            }:
                widget["provenance"] = {"tool": name, "evidence_id": evidence_id}
                evidence_note += "A matching card was already shown for this result.\n"
        return {
            "text": evidence_note
            + (external_text(result) or wrap_external(f"tool:{name}", result).text),
            "widget": widget,
            # A tool that made a file -- a generated image, a chart, an export
            # -- hands it over here. See `produced`.
            "produced": self._keep_produced(name, result, thread_id),
            "pending_confirmation": None,
            # Carried back so the transcript can remind the model what it
            # asked for, not just what came back.
            "arguments": arguments,
        }

    def _keep_produced(self, name: str, result: Any, thread_id: str) -> dict[str, Any] | None:
        """Turn a file a tool made into an attachment on this conversation.

        The contract a tool opts into, by returning

            {"produced": {"name": ..., "media_type": ..., "data": <base64>}}

        Why it lives here rather than in the tool: attachments belong to a
        thread, and a tool handler has no idea which one it is running in --
        which is exactly why image generation had nowhere to put its image.
        The dispatcher does know, so the contract is "hand me the bytes" and
        the placing is Marvi's.

        Never fatal. A tool that made a file and could not store it has still
        done its work, and the turn says what happened rather than failing.
        """
        produced = result.get("produced") if isinstance(result, dict) else None
        if not isinstance(produced, dict) or not produced.get("data"):
            return None
        try:
            row = self.store.add_attachment(
                thread_id,
                str(produced.get("name") or f"{name}-output"),
                str(produced.get("media_type") or ""),
                base64.b64decode(str(produced["data"]), validate=True),
            )
        except Exception as exc:
            logger.warning("%s made a file that could not be kept: %s", name, str(exc)[:160])
            return None
        return {
            "type": "attachment",
            "attachment_id": row["id"],
            "name": row["name"],
            "media_type": row["media_type"],
            "size": row["size"],
        }

    def _open_inline(self, name: str, arguments: Any) -> inline_ask.InlineAsk | None:
        """Register a question Chat will wait for, or None if it is malformed.

        None falls through to the ordinary tool path, which reports the same
        argument error the voice surface would -- a bad `clarify` call should
        not become a card nobody can answer.
        """
        from secrets import token_urlsafe

        from .clarify import as_shown, clean_choices

        if isinstance(arguments, str):
            try:
                arguments = json.loads(arguments or "{}")
            except ValueError:
                arguments = {}
        if not isinstance(arguments, dict):
            return None

        if name == "clarify":
            question = " ".join(str(arguments.get("question") or "").split())
            if not question:
                return None
            return inline_ask.ASKS.open(
                inline_ask.InlineAsk(
                    id=token_urlsafe(8),
                    kind="clarify",
                    question=question,
                    choices=as_shown(clean_choices(arguments.get("choices"))),
                    multi_select=bool(arguments.get("multi_select")),
                    asked_at=time.time(),
                )
            )

        from .credentials import VALID_NAME

        setting = str(arguments.get("name") or "").strip().upper()
        if not VALID_NAME.match(setting):
            return None
        return inline_ask.ASKS.open(
            inline_ask.InlineAsk(
                id=token_urlsafe(8),
                kind="secret",
                name=setting,
                why=" ".join(str(arguments.get("why") or "").split()),
                asked_at=time.time(),
            )
        )

    @staticmethod
    def _inline_outcome(ask: inline_ask.InlineAsk, answer: str | None) -> dict[str, Any]:
        """What the model is told once the card is settled.

        A secret answer is the word "saved", never the value -- the value went
        desktop -> `POST /voice/secret` -> settings and was never in this
        process's turn at all.
        """
        if ask.kind == "secret":
            arguments = {"name": ask.name}
            if answer is None:
                return {
                    "text": wrap_external(
                        "tool:ask_secret",
                        f"{ask.name} was not entered. Do not ask for the value any "
                        "other way; say you still need it and move on.",
                    ).text,
                    "arguments": arguments,
                }
            return {
                "text": wrap_external(
                    "tool:ask_secret",
                    f"{ask.name} was saved. You were not shown the value and must "
                    "never ask for it or repeat it.",
                ).text,
                "arguments": arguments,
            }

        arguments = {"question": ask.question, "choices": ask.choices}
        if answer is None:
            return {
                "text": wrap_external(
                    "tool:clarify",
                    "The question was not answered. Ask it plainly in your reply "
                    "instead, and do not call clarify again for it.",
                ).text,
                "arguments": arguments,
            }
        # The answer is the user's words, so it arrives enveloped like any
        # other text this process did not write.
        return {
            "text": wrap_external(
                "tool:clarify", {"question": ask.question, "answer": answer}
            ).text,
            "arguments": arguments,
        }

    def send_stream(
        self,
        message: str,
        provider: str | None = None,
        model: str | None = None,
        effort: str | None = None,
        cancelled: Callable[[], bool] | None = None,
        thread_id: str = DEFAULT_THREAD_ID,
        attachment_ids: list[str] | None = None,
        edit_message_id: int | None = None,
        regenerate_message_id: int | None = None,
        surface: str = "chat",
        resume_job: str | None = None,
    ) -> Iterator[dict[str, Any]]:
        """One chat turn, with `pre_turn` and `post_turn` raised around it.

        The same signature `_send_stream` has, spelled out rather than
        `**options`: `/chat/stream` passes provider, model and effort
        positionally, and a wrapper that only took keywords broke the chat
        window while every test still passed. See the regression test.

        A thin wrapper so plugins see the end of a turn however it ended --
        answered, cancelled, refused for want of a provider, or raising -- and
        so compaction happens after the answer rather than during it.
        """
        hooks.shared.fire(
            "pre_turn", surface=surface, text=(message or "").strip(), thread_id=thread_id
        )
        # One id for everything this turn does, so it can be read back in order
        # and replayed against another model. See `runs.py`.
        trace = runs.new_trace()
        self._trace = trace
        runs.step(
            trace, "asked", surface=surface, text=(message or "").strip()[:2000], thread=thread_id
        )
        tokens, error = 0, ""
        try:
            for event in self._send_stream(
                message,
                provider,
                model,
                effort,
                cancelled,
                thread_id,
                attachment_ids,
                edit_message_id,
                regenerate_message_id,
                surface,
                resume_job,
            ):
                if event.get("done"):
                    tokens = int(event.get("tokens") or 0)
                    error = str(event.get("error") or "")
                yield event
        except Exception as exc:
            error = f"{type(exc).__name__}: {exc}"
            raise
        finally:
            runs.step(trace, "answered", tokens=tokens, error=error)
            self._trace = ""
            hooks.shared.fire(
                "post_turn", surface=surface, thread_id=thread_id, tokens=tokens, error=error
            )
            # After the answer, not before it: nobody is waiting on this.
            with contextlib.suppress(Exception):
                self.compact(thread_id)

    def _send_stream(
        self,
        message: str,
        provider: str | None = None,
        model: str | None = None,
        effort: str | None = None,
        cancelled: Callable[[], bool] | None = None,
        thread_id: str = DEFAULT_THREAD_ID,
        attachment_ids: list[str] | None = None,
        edit_message_id: int | None = None,
        regenerate_message_id: int | None = None,
        surface: str = "chat",
        resume_job: str | None = None,
    ) -> Iterator[dict[str, Any]]:
        """One chat turn, yielded as it happens.

        `resume_job` is a turn nobody typed: a sub-agent this conversation
        handed work to has finished, and Marvi says what came of it. See
        `_job_report`.

        Events, in the order they can occur:

            {"reasoning": str}  a slice of the model's thinking
            {"delta": str}      a slice of the answer
            {"tool": str}       a tool that ran, by name
            {"done": ...}       the turn is over, with usage and any error

        The answer is never assembled before the caller sees it. That is the
        whole point: `send` waits for the last token before returning the
        first, which is a second or more of nothing on chat and the entire
        experience of a spoken turn.

        Reasoning is a separate event all the way out. It must not be spoken,
        must not reach a TTS, and belongs in its own place in a transcript --
        collapsing it into the answer would put a model's private working into
        Marvi's mouth.

        `cancelled` is checked between events. Returning True closes the
        provider's connection rather than draining it -- an abandoned stream
        that keeps generating is billed in full, and the window that asked for
        it has already gone.
        """
        stop = cancelled or (lambda: False)
        text = (message or "").strip()
        if resume_job:
            report = self._job_report(resume_job, thread_id)
            if isinstance(report, dict):
                yield report
                return
            text = report
        if not text:
            yield {"done": True, "error": "empty message", "tokens": 0, "provider": ""}
            return
        if not self.available():
            yield {
                "done": True,
                "error": "No provider is connected. Open Providers and connect one.",
                "tokens": 0,
                "provider": "",
            }
            return

        thread = self.store.get_thread(thread_id)
        provider = provider or str(thread["selected_provider"] or "") or None
        model = model or str(thread["selected_model"] or "") or None
        effort = effort or str(thread["selected_effort"] or "") or None
        # A report carries no attachments; anything staged is for the owner's next turn.
        mention_notes: list[str] = []
        if not resume_job and edit_message_id is None and regenerate_message_id is None:
            mentioned, mention_notes = mentions.resolve(
                text, thread_id, self.store, self.workspace, self.web
            )
            if mentioned:
                attachment_ids = [*(attachment_ids or []), *mentioned]
        attachments = (
            [] if resume_job else self.store.pending_attachments(thread_id, attachment_ids or [])
        )
        try:
            self._validate_attachments(attachments, provider, model)
        except ValueError as exc:
            yield {"done": True, "error": str(exc), "tokens": 0, "provider": ""}
            return
        if edit_message_id is not None:
            self._validate_attachments(
                self.store.attachment_rows_for_message(edit_message_id), provider, model
            )
            edited_thread, edited_user_id = self.store.fork_user(
                edit_message_id, text, expected_thread_id=thread_id
            )
            del edited_thread
            del edited_user_id
        elif regenerate_message_id is not None:
            regenerated_thread, user = self.store.prepare_regenerate(
                regenerate_message_id, expected_thread_id=thread_id
            )
            del regenerated_thread
            text = str(user["content"])
            self._validate_attachments(
                self.store.attachment_rows_for_message(int(user["id"])), provider, model
            )
        else:
            parts = [{"type": "text", "text": text}] + [
                {
                    "type": "attachment",
                    "attachment_id": row["id"],
                    "name": row["name"],
                    "media_type": row["media_type"],
                    "size": row["size"],
                }
                for row in attachments
            ]
            self.store.append(
                "user",
                text,
                thread_id=thread_id,
                parts=parts,
                attachment_ids=attachment_ids,
                # A report is stored as a turn so the history the model replays
                # still alternates, and marked so the window does not show it as
                # something the owner said -- and so it is reported only once.
                **({"background": "job_report", "job": resume_job} if resume_job else {}),
            )
        turns = sum(1 for row in self.store.history(thread_id=thread_id) if row["role"] == "user")
        # No curiosity question on a turn the owner did not start.
        gap = None if resume_job else self._curiosity_turn(text, turns)
        recalled = self._recall(text)
        if mention_notes:
            # Told to Marvi rather than printed at the user: a mention that
            # could not be read is something she should mention, in her own
            # words, in the reply they are already waiting for.
            recalled = (recalled + "\n\n" if recalled else "") + (
                "The user named these with @ and they could not be read: "
                + "; ".join(mention_notes)
                + ". Say so plainly in your reply."
            )
        schemas = list(self.tool_schemas() if self.tool_schemas else [])
        # Widgets are React components; a phone has nowhere to draw one.
        if surface == "chat" and not self.text_only:
            schemas.append(present_tool_schema())
        if self.curiosity is not None:
            schemas += curiosity_tools()

        answer: list[str] = []
        used: list[str] = []
        tokens = 0
        answered = ""
        answered_model = model or ""
        usage = {"input": 0, "output": 0, "cached_input": 0, "billable": 0}
        widgets: list[dict[str, Any]] = []
        evidence: dict[str, Any] = {}
        #: Files the tools made this turn, as attachment parts. See `_keep_produced`.
        produced: list[dict[str, Any]] = []
        # Kept across tool rounds, because the thinking that led to a tool call
        # is part of the same answer as the thinking that followed it.
        reasoning: list[str] = []
        # What Marvi did on the way to the answer, in the order she did it:
        # thoughts, the commentary she wrote between tool calls, and each tool
        # call with its arguments and result. Stored on the reply so the
        # "worked for Ns" disclosure survives reopening the thread -- before
        # this, tool calls lived only as hidden rows and commentary was thrown
        # away with every round that ended in a tool call.
        trace: list[dict[str, Any]] = []
        # Counted so a real turn can prove it streamed. One delta carrying the
        # whole reply and forty deltas carrying a word each produce identical
        # text, and only the count tells them apart.
        deltas = 0
        reasoning_deltas = 0
        began = time.monotonic()
        first_token: float | None = None

        for round_number in range(MAX_TOOL_ROUNDS):
            final_round = round_number == MAX_TOOL_ROUNDS - 1
            calls: list[dict[str, Any]] = []
            answer = []
            round_reasoning: list[str] = []
            # Every round starts held: the first characters decide whether
            # this is a reply or a tool call typed out, and once a delta has
            # been yielded it is on screen for good.
            withholding = True
            try:
                # Timed like the blocking path, and now with a real first
                # token: chat can finally be compared against voice on the one
                # measure that matters for both.
                with latency.timed(
                    "chat", "stream", provider=provider or "", model=model or ""
                ) as sample:
                    stream = self.client.stream_with_fallback(
                        self._messages(gap, recalled, thread_id, surface),
                        preferred=provider or None,
                        model=model or None,
                        effort=effort or None,
                        max_tokens=None,
                        job="chat",
                        tools=None if final_round else (schemas or None),
                    )
                    for event in stream:
                        if stop():
                            # Closing the generator unwinds the `with` around
                            # the HTTP response, which closes the connection --
                            # the provider stops generating rather than
                            # finishing into a void.
                            stream.close()
                            logger.info(
                                "chat stream cancelled after %d chars", len("".join(answer))
                            )
                            yield {
                                "done": True,
                                "reply": "".join(answer).strip(),
                                "tools_used": used,
                                "tokens": tokens,
                                "provider": answered,
                                "cancelled": True,
                                "error": "",
                            }
                            return
                        if event.get("done"):
                            if event.get("provider"):
                                answered = str(event["provider"])
                                answered_model = str(event.get("model") or answered_model)
                                sample.provider = answered
                            turn_usage = event.get("usage") or {}
                            # Merged across tool rounds, not replaced.
                            #
                            # Input and cache describe the largest prompt in
                            # the turn; output and billable count every round.
                            round_billable = int(turn_usage.get("billable", 0))
                            usage["output"] += int(turn_usage.get("output", 0))
                            usage["billable"] += round_billable
                            usage["input"] = max(usage["input"], int(turn_usage.get("input", 0)))
                            usage["cached_input"] = max(
                                usage["cached_input"], int(turn_usage.get("cached_input", 0))
                            )
                            tokens += round_billable
                            continue
                        if event.get("provider"):
                            answered = str(event["provider"])
                            answered_model = str(event.get("model") or answered_model)
                            sample.provider = answered
                            continue
                        if event.get("prompt_progress"):
                            yield {"prompt_progress": event["prompt_progress"]}
                            continue
                        if event.get("reasoning"):
                            reasoning_deltas += 1
                            reasoning.append(str(event["reasoning"]))
                            round_reasoning.append(str(event["reasoning"]))
                            yield {"reasoning": event["reasoning"]}
                            continue
                        if event.get("delta"):
                            sample.mark_first_token()
                            if first_token is None:
                                first_token = (time.monotonic() - began) * 1000
                                logger.info(
                                    "chat stream: first token in %.0fms from %s",
                                    first_token,
                                    answered or "?",
                                )
                            deltas += 1
                            answer.append(event["delta"])
                            # Held back while it could still be a tool call
                            # written as text.
                            #
                            # A streamed reply is shown as it arrives, so by
                            # the time the markup is recognisable it is
                            # already on screen and nothing can take it back.
                            # That is how the fix for the blocking path left
                            # this one showing `<tool_call>present_widget
                            # <arg_key>kind</arg_key>...` to the user.
                            #
                            # `might_be_starting` is false for anything that
                            # is plainly prose, so an ordinary answer streams
                            # as before; the cost of holding is that a reply
                            # arrives at once instead of word by word, and it
                            # is only paid on replies that open with a
                            # bracket.
                            if withholding and not tool_call_prose.might_be_starting(
                                "".join(answer)
                            ):
                                withholding = False
                                yield {"delta": "".join(answer)}
                                continue
                            if not withholding:
                                yield {"delta": event["delta"]}
                            continue
                        if event.get("tool_calls"):
                            calls = event["tool_calls"]
                            continue
            except ProviderCallError as exc:
                logger.warning("streamed chat call failed: %s", exc)
                yield {
                    "done": True,
                    "error": str(exc),
                    "tokens": tokens,
                    "provider": answered,
                }
                return

            # The same recovery the blocking path does. See `tool_call_prose`.
            if (
                not calls
                and not final_round
                and (meant := tool_call_prose.recover("".join(answer)))
            ):
                logger.warning(
                    "recovered a tool call the model streamed as text: %s", meant["name"]
                )
                calls = [{**meant, "id": f"recovered-{len(used)}"}]
                answer.clear()
                withholding = True

            if not calls:
                reply = "".join(answer).strip()
                if withholding and reply:
                    # Held to the end and not recoverable: say what happened
                    # rather than releasing markup nobody can act on.
                    if tool_call_prose.looks_typed_out(reply):
                        reply = (
                            tool_call_prose.out_of_steps(reply, used)
                            if final_round
                            else tool_call_prose.instead_say(reply, used)
                        )
                    yield {"delta": reply}
                withholding = False
                # The line that proves it, in one place, for a real provider:
                # how many pieces the answer arrived in, and how long the first
                # one took. A blocking turn would read "1 delta".
                logger.info(
                    "chat stream: %d deltas, %d reasoning, %d chars, first token %s, "
                    "total %.0fms, provider %s",
                    deltas,
                    reasoning_deltas,
                    len(reply),
                    f"{first_token:.0f}ms" if first_token is not None else "never",
                    (time.monotonic() - began) * 1000,
                    answered or "?",
                )
                _step_thought(trace, round_reasoning)
                # The trace first, then the answer: that is the order it
                # happened in, and it is what lets the window group the whole
                # run of work into one disclosure above the reply.
                parts = [*trace, *produced, *self.store.parts_for_text(reply)]
                seen_sources = {part.get("url") for part in parts if part["type"] == "source"}
                for widget in widgets:
                    parts.append(widget)
                    for part in source_parts(widget):
                        if part["url"] not in seen_sources:
                            seen_sources.add(part["url"])
                            parts.append(part)
                self.store.append(
                    "assistant",
                    reply,
                    thread_id=thread_id,
                    parts=parts,
                    provider=answered,
                    model=answered_model,
                    # Streamed *and* stored. It used to be streamed only, so
                    # the thinking disclosure vanished the moment the turn
                    # finished and never came back when the thread reopened.
                    reasoning="".join(reasoning),
                    worked_ms=round((time.monotonic() - began) * 1000),
                    tokens=tokens,
                    input_tokens=usage["input"],
                    output_tokens=usage["output"],
                    cached_tokens=usage["cached_input"],
                )
                if self.rememberer is not None and reply and not resume_job:
                    # Handed over, not decided here. This used to file the
                    # user's message as a subject and the whole reply as a
                    # body, every turn -- a transcript stored as facts, which
                    # is how "Hi Sharif." became a memory about the world.
                    # Never for a report: those are not the owner's words.
                    self.rememberer.observe(text, reply)
                yield {
                    "done": True,
                    "reply": reply,
                    "tools_used": used,
                    "tokens": tokens,
                    "provider": answered,
                    "model": answered_model,
                    "error": "",
                }
                return

            _step_thought(trace, round_reasoning)
            # Text a round produced before calling a tool was commentary, not
            # the answer -- "let me check the logs". It already reached the
            # window as deltas; this is what keeps it after the turn.
            commentary = "".join(answer).strip()
            if commentary:
                trace.append({"type": "commentary", "text": commentary})

            for call in calls:
                name = str(call.get("name") or "")
                used.append(name)
                call_id = str(call.get("id") or f"call-{len(used)}")
                arguments = _arguments(call.get("arguments"))
                yield {"tool": name}
                yield {"tool_call": {"id": call_id, "name": name, "arguments": arguments}}
                if name in INLINE_TOOLS:
                    # Chat asks in the transcript and waits here. The voice
                    # surface is not involved and never sees the question --
                    # which is the whole fix: reaching this branch at all means
                    # the asker was Chat.
                    ask = self._open_inline(name, call.get("arguments") or "{}")
                    if ask is not None:
                        yield {"ask": ask.model_dump()}
                        said = inline_ask.ASKS.wait(ask.id, stop)
                        outcome = self._inline_outcome(ask, said)
                        yield {"ask_settled": {"id": ask.id, "answered": said is not None}}
                        # The next round rebuilds the provider messages from
                        # the store, so appending here is what hands the answer
                        # to the model -- there is no local list to push onto.
                        self.store.append(
                            "tool",
                            outcome["text"],
                            thread_id=thread_id,
                            tool=name,
                            arguments=outcome.get("arguments"),
                            call_id=call.get("id"),
                        )
                        continue
                outcome = self._run_tool(name, call.get("arguments") or "{}", thread_id, evidence)
                if outcome.get("widget"):
                    widgets.append(outcome["widget"])
                    yield {"widget": outcome["widget"]}
                if outcome.get("produced"):
                    # Shown as it lands rather than at the end of the turn: a
                    # generated image is the answer, and waiting for the prose
                    # about it is waiting for nothing.
                    produced.append(outcome["produced"])
                    yield {"attachment": outcome["produced"]}
                if outcome.get("pending_confirmation"):
                    yield {
                        "done": True,
                        "reply": "",
                        "tools_used": used,
                        "tokens": tokens,
                        "provider": answered,
                        "pending_confirmation": outcome["pending_confirmation"],
                        "error": "",
                    }
                    return
                self.store.append(
                    "tool",
                    str(outcome.get("text", "")),
                    thread_id=thread_id,
                    tool=name,
                    arguments=outcome.get("arguments"),
                    # The provider's own id for this call, so the result can
                    # name the call it answers.
                    call_id=call.get("id"),
                    failed=bool(outcome.get("failed")),
                )
                step = _step_tool(
                    call_id, name, arguments, outcome.get("text", ""), bool(outcome.get("failed"))
                )
                trace.append(step)
                yield {"tool_result": step}

        yield {
            "done": True,
            "reply": "I stopped after several tool steps without reaching an answer.",
            "tools_used": used,
            "tokens": tokens,
            "provider": answered,
            "error": "tool round limit reached",
        }

    def send(
        self,
        message: str,
        provider: str | None = None,
        model: str | None = None,
        effort: str | None = None,
        thread_id: str = DEFAULT_THREAD_ID,
        attachment_ids: list[str] | None = None,
    ) -> ChatTurn:
        """Answer one message, using the thread's model selection when present."""
        text = (message or "").strip()
        if not text:
            return ChatTurn(reply="", error="empty message")
        if not self.available():
            return ChatTurn(
                reply="",
                error="No provider is connected. Open Providers and connect one.",
            )

        thread = self.store.get_thread(thread_id)
        provider = provider or str(thread["selected_provider"] or "") or None
        model = model or str(thread["selected_model"] or "") or None
        effort = effort or str(thread["selected_effort"] or "") or None
        attachments = self.store.pending_attachments(thread_id, attachment_ids or [])
        try:
            self._validate_attachments(attachments, provider, model)
        except ValueError as exc:
            return ChatTurn(reply="", error=str(exc))
        history = self.store.history(thread_id=thread_id)
        turns = sum(1 for row in history if row["role"] == "user")
        parts = [{"type": "text", "text": text}] + [
            {
                "type": "attachment",
                "attachment_id": row["id"],
                "name": row["name"],
                "media_type": row["media_type"],
                "size": row["size"],
            }
            for row in attachments
        ]
        self.store.append(
            "user", text, thread_id=thread_id, parts=parts, attachment_ids=attachment_ids
        )

        gap = self._curiosity_turn(text, turns)
        recalled = self._recall(text)

        schemas = list(self.tool_schemas() if self.tool_schemas else [])
        if not self.text_only:
            schemas.append(present_tool_schema())
        if self.curiosity is not None:
            schemas += curiosity_tools()
        used: list[str] = []
        tokens = 0
        widgets: list[dict[str, Any]] = []
        evidence: dict[str, Any] = {}
        #: Files the tools made this turn, as attachment parts. See `_keep_produced`.
        produced: list[dict[str, Any]] = []

        for round_number in range(MAX_TOOL_ROUNDS):
            # The last round is offered no tools, so the model has to answer
            # with what it gathered. Running out used to discard everything --
            # four web searches, then an empty reply and "tool round limit
            # reached", which tells the user nothing and wastes the work.
            final_round = round_number == MAX_TOOL_ROUNDS - 1
            try:
                # Measured, like the voice path. Chat is the other half of the
                # comparison the providers phase is gated on, and a surface
                # nobody is timing contributes nothing to it.
                #
                # `first_token_ms` stays None here rather than being faked from
                # the total: chat does not stream yet, so there is no first
                # token to time, and a number invented to fill the column would
                # be indistinguishable from a real one in the summary.
                with latency.timed(
                    "chat", "direct", provider=provider or "", model=model or ""
                ) as sample:
                    completion = self.client.call_with_fallback(
                        self._messages(gap, recalled, thread_id),
                        preferred=provider or None,
                        model=model or None,
                        effort=effort or None,
                        max_tokens=None,
                        job="chat",
                        tools=None if final_round else (schemas or None),
                    )
                    # Known only now: fallback decides which provider answered.
                    sample.provider = completion.provider
                    sample.model = completion.model
                    sample.tokens = completion.usage.billable
            except ProviderCallError as exc:
                logger.warning("chat call failed: %s", exc)
                return ChatTurn(reply="", error=str(exc), tokens=tokens, provider=provider or "")

            tokens += completion.usage.billable
            provider = completion.provider
            calls = completion.tool_calls

            # A tool call the model typed out instead of making.
            #
            # The provider parsed none, so this reads as a finished reply --
            # and a mis-emitted call is not a reply. It reached the chat
            # window verbatim, `<tool_call>terminal_run <arg_key>command
            # </arg_key>...`, as her whole answer. The tool never ran, so
            # whatever she meant to say from its result never arrived either.
            #
            # Recovered rather than deleted. The model said exactly which tool
            # and with what, and all of it survives in the text; reading it
            # back means the tool runs and the turn continues, instead of
            # ending in an apology for something that was recoverable.
            if (
                not calls
                and not final_round
                and (meant := tool_call_prose.recover(completion.text))
            ):
                logger.warning("recovered a tool call the model wrote as text: %s", meant["name"])
                calls = [{**meant, "id": f"recovered-{len(used)}"}]

            if not calls:
                reply = completion.text.strip()
                # Not recoverable, and this is the last round -- so hand the
                # failure to the model rather than showing it markup. It can
                # retry, report, or try another way; the one thing it cannot
                # do is act on an apology written for it.
                if tool_call_prose.looks_typed_out(reply):
                    logger.warning(
                        "a tool call written as text could not be recovered: %s",
                        tool_call_prose.reached_for(reply) or "unnamed tool",
                    )
                    reply = (
                        tool_call_prose.out_of_steps(reply, used)
                        if final_round
                        else tool_call_prose.instead_say(reply, used)
                    )
                parts = self.store.parts_for_text(reply)
                for widget in widgets:
                    parts.append(widget)
                    parts.extend(source_parts(widget))
                self.store.append(
                    "assistant",
                    reply,
                    thread_id=thread_id,
                    parts=parts,
                    provider=provider,
                    model=completion.model,
                    tokens=tokens,
                    input_tokens=completion.usage.input,
                    output_tokens=completion.usage.output,
                    cached_tokens=completion.usage.cached_input,
                )
                if self.rememberer is not None and reply:
                    # Handed over, not decided here. This used to file the
                    # user's message as a subject and the whole reply as a
                    # body, every turn -- a transcript stored as facts, which
                    # is how "Hi Sharif." became a memory about the world.
                    self.rememberer.observe(text, reply)
                return ChatTurn(reply=reply, tools_used=used, tokens=tokens, provider=provider)

            for call in calls:
                name = str(call.get("name") or "")
                arguments = call.get("arguments") or {}
                outcome = self._run_tool(name, arguments, thread_id, evidence)
                used.append(name)
                if outcome.get("widget"):
                    widgets.append(outcome["widget"])
                if outcome.get("produced"):
                    produced.append(outcome["produced"])
                if outcome.get("pending_confirmation"):
                    return ChatTurn(
                        reply=str(outcome.get("text") or ""),
                        tools_used=used,
                        pending_confirmation=outcome["pending_confirmation"],
                        tokens=tokens,
                        provider=provider,
                    )
                self.store.append(
                    "tool",
                    str(outcome.get("text") or ""),
                    thread_id=thread_id,
                    tool=name,
                    arguments=arguments,
                    call_id=call.get("id"),
                    failed=bool(outcome.get("failed")),
                )

        # Reached only if the final, tool-free round still came back with tool
        # calls -- which a well-behaved model cannot do, since it was offered
        # none. Kept as a guard rather than removed.
        return ChatTurn(
            reply="I stopped after several tool steps without reaching an answer.",
            tools_used=used,
            tokens=tokens,
            provider=provider,
            error="tool round limit reached",
        )


def schemas_from_registry(registry: Any, *, deferred: bool = False) -> list[dict[str, Any]]:
    """Describe the router's tools in the neutral shape `build_request` takes."""
    # `dict` and `list` were missing, and the fallback is `"string"` -- so six
    # tools published a schema that contradicted their own validator.
    # `computer_action` declares `arguments: dict`, advertised it as a string,
    # and then refused the string it had asked for:
    #
    #     00:03:04  computer_action refused those arguments: argument
    #               arguments must be dict
    #
    # Twenty-three calls, twenty-three 422s, not one success in the whole log.
    # The model was obeying the schema exactly. `clarify`, `room_set_light`,
    # `cronjob`, `browser_action` and `account_tool_execute` all had it too.
    json_types = {
        str: "string",
        int: "integer",
        float: "number",
        bool: "boolean",
        dict: "object",
        list: "array",
    }
    core: set[str] = set()
    if deferred:
        from .toolsearch import core_tools

        core = core_tools()
    described: list[dict[str, Any]] = []
    for spec in registry:
        if getattr(spec, "schema", None):
            description = spec.description
            parameters = spec.schema
            if deferred and spec.name not in core:
                description = re.split(r"(?<=[.!?])\s", description.strip())[0]
                parameters = {"type": "object", "properties": {}}
            described.append(
                {
                    "name": spec.name,
                    "description": description,
                    "parameters": parameters,
                }
            )
            continue
        describes = getattr(spec, "describes", None) or {}
        properties: dict[str, dict[str, Any]] = {}
        for key, kind in {**spec.arguments, **spec.optional}.items():
            field: dict[str, Any] = {"type": json_types.get(kind, "string")}
            # An array with no `items` is rejected outright by some providers
            # and guessed at by the rest. Permissive rather than absent: the
            # element type is not in the signature to read.
            if kind is list:
                field["items"] = {}
            # "Explicitly describe the purpose of the function and each
            # parameter (and its format)" -- OpenAI's function-calling guide.
            # Without this the model had the argument's name and nothing else.
            if describes.get(key):
                field["description"] = describes[key]
            properties[key] = field
        description = (
            f"{spec.description}"
            + (" Requires the user's confirmation." if spec.sensitive else "")
        )
        parameters = {
            "type": "object",
            "properties": properties,
            "required": sorted(spec.arguments),
        }
        if deferred and spec.name not in core:
            description = re.split(r"(?<=[.!?])\s", description.strip())[0]
            parameters = {"type": "object", "properties": {}}
        described.append(
            {
                "name": spec.name,
                # Telling the model which actions will pause for confirmation
                # produces better phrasing than letting it discover it.
                "description": description,
                "parameters": parameters,
            }
        )
    return described


#: How much of a tool's result the trace keeps for display. The model saw the
#: whole thing; the disclosure is for a person skimming what happened, and a
#: fetched page stored in full on every reply would bloat the thread for no
#: reader.
TRACE_RESULT_CHARS = 1_200

# Unanchored on purpose: the model-facing text is not always exactly one
# envelope -- a tool result can carry a trusted note, such as an evidence ID,
# either side of it -- and anchoring let the opening marker survive into the
# trace the moment anything preceded it.
_ENVELOPE = re.compile(r"\[EXTERNAL DATA [^\]]*\]\n?|\n?\[END EXTERNAL DATA [^\]]*\]")


def _arguments(raw: Any) -> dict[str, Any]:
    """A tool call's arguments as a dict, whatever shape the provider sent."""
    if isinstance(raw, dict):
        return raw
    if isinstance(raw, str):
        try:
            value = json.loads(raw or "{}")
        except ValueError:
            return {}
        return value if isinstance(value, dict) else {}
    return {}


def _step_thought(trace: list[dict[str, Any]], chunks: list[str]) -> None:
    """Close a round's thinking into one trace step, if it had any."""
    text = "".join(chunks).strip()
    if text:
        trace.append({"type": "reasoning", "text": text})
    chunks.clear()


def _step_tool(
    call_id: str, name: str, arguments: dict[str, Any], result: Any, failed: bool
) -> dict[str, Any]:
    """One tool call as the window shows it: what was asked, what came back.

    The untrusted-data envelope is stripped for display only. It exists to tell
    the *model* that the text came from outside; a person reading the trace
    already knows, and the markers are noise to them.
    """
    text = _ENVELOPE.sub("", str(result or "")).strip()
    if len(text) > TRACE_RESULT_CHARS:
        text = text[:TRACE_RESULT_CHARS].rstrip() + "\u2026"
    return {
        "type": "tool",
        "id": call_id,
        "name": name,
        "arguments": arguments,
        "content": text,
        "status": "failed" if failed else "complete",
    }


def register_chat_search_tool(registry: Any, store: ChatStore) -> None:
    from .tools import ToolSpec

    def chat_search(query: str, limit: int = 10) -> dict[str, Any]:
        found = store.search(query, limit)
        if not found:
            return {"results": [], "note": f"no past message contains {query!r}"}
        # Old replies can quote web pages and mail; they stay data.
        return {"results": wrap_external("chat-history", found).model_dump(), "count": len(found)}

    registry.register(
        ToolSpec(
            name="chat_search",
            description="Find past conversations that mention something.",
            arguments={"query": str},
            optional={"limit": int},
            sensitive=False,
            handler=chat_search,
            describes={
                "query": "Words that appear in the message, such as a name or a phrase. "
                "Matched literally, case-insensitive; use the fewest distinctive words.",
                "limit": "How many messages to return, newest first. Default 10.",
            },
        )
    )
