"""
Persistent per-agent memory using SQLite.

Each agent maintains:
1. A rolling summary of past conversations (updated after each session)
2. Key facts learned about the user (portfolio, preferences, goals)
3. Recent raw message log (last N exchanges)

This survives bot restarts — agents remember context from previous sessions.
"""

import sqlite3
import json
import os
from datetime import datetime
from pathlib import Path

DB_PATH = Path(__file__).parent.parent / "memory" / "agents_memory.db"


def _get_conn():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Create tables if they don't exist."""
    with _get_conn() as conn:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS agent_summary (
                agent_name TEXT PRIMARY KEY,
                summary TEXT DEFAULT '',
                user_facts TEXT DEFAULT '{}',
                updated_at TEXT
            );
            CREATE TABLE IF NOT EXISTS message_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                agent_name TEXT,
                role TEXT,
                content TEXT,
                timestamp TEXT
            );
        """)


def get_memory(agent_name: str) -> dict:
    """
    Returns the agent's memory as a dict:
    {
        'summary': str,           # rolling summary of past convos
        'user_facts': dict,       # key facts about the user
        'recent_log': list[dict]  # last 20 messages
    }
    """
    init_db()
    with _get_conn() as conn:
        row = conn.execute(
            "SELECT summary, user_facts FROM agent_summary WHERE agent_name = ?",
            (agent_name,)
        ).fetchone()

        logs = conn.execute(
            """SELECT role, content FROM message_log
               WHERE agent_name = ?
               ORDER BY id DESC LIMIT 20""",
            (agent_name,)
        ).fetchall()

    summary = row["summary"] if row else ""
    user_facts = json.loads(row["user_facts"]) if row else {}
    recent_log = [{"role": r["role"], "content": r["content"]} for r in reversed(logs)]

    return {"summary": summary, "user_facts": user_facts, "recent_log": recent_log}


def log_message(agent_name: str, role: str, content: str):
    """Log a message to the agent's history."""
    init_db()
    with _get_conn() as conn:
        conn.execute(
            "INSERT INTO message_log (agent_name, role, content, timestamp) VALUES (?, ?, ?, ?)",
            (agent_name, role, content, datetime.now().isoformat())
        )
        # Keep only last 200 messages per agent
        conn.execute("""
            DELETE FROM message_log WHERE agent_name = ? AND id NOT IN (
                SELECT id FROM message_log WHERE agent_name = ? ORDER BY id DESC LIMIT 200
            )
        """, (agent_name, agent_name))


def update_summary(agent_name: str, new_summary: str, user_facts: dict):
    """Update the agent's rolling summary and user facts."""
    init_db()
    with _get_conn() as conn:
        conn.execute("""
            INSERT INTO agent_summary (agent_name, summary, user_facts, updated_at)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(agent_name) DO UPDATE SET
                summary = excluded.summary,
                user_facts = excluded.user_facts,
                updated_at = excluded.updated_at
        """, (agent_name, new_summary, json.dumps(user_facts), datetime.now().isoformat()))


def build_memory_prompt(agent_name: str) -> str:
    """
    Build a memory block to inject into the system prompt.
    Returns empty string if no memory exists yet.
    """
    mem = get_memory(agent_name)
    parts = []

    if mem["summary"]:
        parts.append(f"## Your memory from past sessions:\n{mem['summary']}")

    if mem["user_facts"]:
        facts_str = "\n".join(f"- {k}: {v}" for k, v in mem["user_facts"].items())
        parts.append(f"## Known facts about the user:\n{facts_str}")

    return "\n\n".join(parts)


async def maybe_update_memory(agent_name: str, nebius_client, model: str,
                               user_msg: str, bot_reply: str):
    """
    After every 5 exchanges, ask the LLM to update the rolling summary
    and extract any new user facts.
    """
    # Log the exchange
    log_message(agent_name, "user", user_msg)
    log_message(agent_name, "assistant", bot_reply)

    # Count messages — update summary every 5 exchanges (10 messages)
    mem = get_memory(agent_name)
    if len(mem["recent_log"]) % 10 != 0:
        return

    recent_text = "\n".join(
        f"{m['role'].upper()}: {m['content'][:300]}" for m in mem["recent_log"][-20:]
    )
    existing_summary = mem["summary"]
    existing_facts = mem["user_facts"]

    prompt = f"""
You are maintaining memory for an AI agent named {agent_name}.

Existing summary: {existing_summary or 'None yet'}
Existing user facts: {json.dumps(existing_facts) or 'None yet'}

Recent conversation:
{recent_text}

Please produce a JSON response with two fields:
1. "summary": A concise updated summary (max 200 words) of what has been discussed across all sessions. Merge old summary with new info.
2. "user_facts": A dict of key facts about the user (e.g. portfolio holdings, investment goals, risk tolerance, interests, name if mentioned). Keep existing facts, add/update new ones.

Respond ONLY with valid JSON, no other text.
"""

    try:
        response = await nebius_client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": prompt}],
            max_tokens=400,
            temperature=0.3,
        )
        raw = response.choices[0].message.content.strip()
        # Strip markdown code fences if present
        if raw.startswith("```"):
            raw = raw.split("\n", 1)[1].rsplit("```", 1)[0].strip()
        data = json.loads(raw)
        update_summary(agent_name, data.get("summary", ""), data.get("user_facts", {}))
        print(f"[{agent_name}] Memory updated.", flush=True)
    except Exception as e:
        print(f"[{agent_name}] Memory update failed: {e}", flush=True)
