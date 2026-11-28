import os
import sqlite3
import uuid
from pathlib import Path
from datetime import datetime, timezone


# Database file is created in the project directory.
BASE_DIR = Path(__file__).resolve().parent

# Use cloud persistent storage when DATABASE_PATH is configured.
# Otherwise, use the local project directory.
DB_PATH = Path(
    os.environ.get(
        "DATABASE_PATH",
        str(BASE_DIR / "chat_history.db")
    )
)


def get_connection():
    """Create and return a SQLite database connection."""
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def current_timestamp():
    """Return the current UTC timestamp."""
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def init_db():
    """Create the required database tables if they do not exist."""
    with get_connection() as connection:

        connection.execute("""
            CREATE TABLE IF NOT EXISTS conversations (
                id TEXT PRIMARY KEY,
                title TEXT NOT NULL DEFAULT 'New conversation',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
        """)

        connection.execute("""
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                conversation_id TEXT NOT NULL,
                role TEXT NOT NULL CHECK(role IN ('user', 'assistant')),
                content TEXT NOT NULL,
                created_at TEXT NOT NULL,

                FOREIGN KEY (conversation_id)
                    REFERENCES conversations(id)
                    ON DELETE CASCADE
            )
        """)

        connection.execute("""
            CREATE INDEX IF NOT EXISTS idx_messages_conversation
            ON messages(conversation_id)
        """)

        connection.execute("""
            CREATE INDEX IF NOT EXISTS idx_conversations_updated
            ON conversations(updated_at)
        """)


def create_conversation(title="New conversation"):
    """Create a new conversation and return its ID."""
    conversation_id = str(uuid.uuid4())
    timestamp = current_timestamp()

    with get_connection() as connection:
        connection.execute("""
            INSERT INTO conversations (id, title, created_at, updated_at)
            VALUES (?, ?, ?, ?)
        """, (conversation_id, title, timestamp, timestamp))

    return conversation_id


def add_message(conversation_id, role, content):
    """Save a message and update its conversation timestamp."""

    if role not in ("user", "assistant"):
        raise ValueError("Invalid message role.")

    content = content.strip()

    if not content:
        raise ValueError("Message content cannot be empty.")

    timestamp = current_timestamp()

    with get_connection() as connection:

        conversation = connection.execute("""
            SELECT id, title
            FROM conversations
            WHERE id = ?
        """, (conversation_id,)).fetchone()

        if conversation is None:
            raise ValueError("Conversation not found.")

        connection.execute("""
            INSERT INTO messages
            (conversation_id, role, content, created_at)
            VALUES (?, ?, ?, ?)
        """, (conversation_id, role, content, timestamp))

        # Automatically use the first user message as the chat title.
        if role == "user" and conversation["title"] == "New conversation":
            title = content[:45]

            if len(content) > 45:
                title += "..."

            connection.execute("""
                UPDATE conversations
                SET title = ?, updated_at = ?
                WHERE id = ?
            """, (title, timestamp, conversation_id))

        else:
            connection.execute("""
                UPDATE conversations
                SET updated_at = ?
                WHERE id = ?
            """, (timestamp, conversation_id))


def get_conversations(search=""):
    """Return conversations, optionally filtered by title or message content."""

    search = search.strip()

    with get_connection() as connection:

        if search:
            pattern = f"%{search}%"

            rows = connection.execute("""
                SELECT DISTINCT
                    c.id,
                    c.title,
                    c.created_at,
                    c.updated_at
                FROM conversations c
                LEFT JOIN messages m
                    ON c.id = m.conversation_id
                WHERE c.title LIKE ?
                   OR m.content LIKE ?
                ORDER BY c.updated_at DESC
            """, (pattern, pattern)).fetchall()

        else:
            rows = connection.execute("""
                SELECT id, title, created_at, updated_at
                FROM conversations
                ORDER BY updated_at DESC
            """).fetchall()

    return [dict(row) for row in rows]


def get_conversation(conversation_id):
    """Return one conversation with all its messages."""

    with get_connection() as connection:

        conversation = connection.execute("""
            SELECT id, title, created_at, updated_at
            FROM conversations
            WHERE id = ?
        """, (conversation_id,)).fetchone()

        if conversation is None:
            return None

        messages = connection.execute("""
            SELECT id, role, content, created_at
            FROM messages
            WHERE conversation_id = ?
            ORDER BY id ASC
        """, (conversation_id,)).fetchall()

    return {
        "conversation": dict(conversation),
        "messages": [dict(message) for message in messages]
    }


def rename_conversation(conversation_id, new_title):
    """Rename an existing conversation."""

    new_title = new_title.strip()

    if not new_title:
        raise ValueError("Conversation title cannot be empty.")

    if len(new_title) > 100:
        raise ValueError("Conversation title cannot exceed 100 characters.")

    with get_connection() as connection:
        cursor = connection.execute("""
            UPDATE conversations
            SET title = ?, updated_at = ?
            WHERE id = ?
        """, (new_title, current_timestamp(), conversation_id))

    return cursor.rowcount > 0


def delete_conversation(conversation_id):
    """Delete a conversation and its messages."""

    with get_connection() as connection:
        cursor = connection.execute("""
            DELETE FROM conversations
            WHERE id = ?
        """, (conversation_id,))

    return cursor.rowcount > 0
