"""
SQLite 持久化存储
存储对话会话和消息历史
"""

import json
import aiosqlite
from datetime import datetime
from pathlib import Path
from typing import Optional

DB_PATH = Path(__file__).parent / "agent_forge.db"


async def init_db():
    """初始化数据库表"""
    async with aiosqlite.connect(str(DB_PATH)) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS conversations (
                id TEXT PRIMARY KEY,
                title TEXT DEFAULT '新对话',
                mode TEXT DEFAULT 'supervisor',
                created_at TEXT DEFAULT (datetime('now')),
                updated_at TEXT DEFAULT (datetime('now'))
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                conversation_id TEXT NOT NULL,
                role TEXT NOT NULL,
                agent_id TEXT,
                agent_name TEXT,
                content TEXT NOT NULL,
                created_at TEXT DEFAULT (datetime('now')),
                FOREIGN KEY (conversation_id) REFERENCES conversations(id)
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS agent_configs (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                role TEXT,
                api_key TEXT DEFAULT '',
                base_url TEXT DEFAULT '',
                model TEXT DEFAULT '',
                color TEXT DEFAULT '#6366f1',
                enabled INTEGER DEFAULT 1,
                system_prompt TEXT DEFAULT ''
            )
        """)
        await db.commit()


async def create_conversation(conv_id: str, title: str = "新对话", mode: str = "supervisor") -> dict:
    async with aiosqlite.connect(str(DB_PATH)) as db:
        await db.execute(
            "INSERT INTO conversations (id, title, mode) VALUES (?, ?, ?)",
            (conv_id, title, mode),
        )
        await db.commit()
    return {"id": conv_id, "title": title, "mode": mode}


async def list_conversations() -> list[dict]:
    async with aiosqlite.connect(str(DB_PATH)) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute(
            "SELECT * FROM conversations ORDER BY updated_at DESC"
        )
        rows = await cursor.fetchall()
    return [dict(r) for r in rows]


async def get_conversation(conv_id: str) -> Optional[dict]:
    async with aiosqlite.connect(str(DB_PATH)) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute(
            "SELECT * FROM conversations WHERE id = ?", (conv_id,)
        )
        row = await cursor.fetchone()
    return dict(row) if row else None


async def add_message(
    conv_id: str,
    role: str,
    content: str,
    agent_id: str = None,
    agent_name: str = None,
):
    """添加一条消息到数据库"""
    async with aiosqlite.connect(str(DB_PATH)) as db:
        await db.execute(
            "INSERT INTO messages (conversation_id, role, agent_id, agent_name, content) VALUES (?, ?, ?, ?, ?)",
            (conv_id, role, agent_id, agent_name, content),
        )
        await db.execute(
            "UPDATE conversations SET updated_at = datetime('now') WHERE id = ?",
            (conv_id,),
        )
        await db.commit()


async def get_messages(conv_id: str) -> list[dict]:
    """获取对话的所有消息"""
    async with aiosqlite.connect(str(DB_PATH)) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute(
            "SELECT * FROM messages WHERE conversation_id = ? ORDER BY id ASC",
            (conv_id,),
        )
        rows = await cursor.fetchall()
    return [dict(r) for r in rows]


async def save_agent_config(config: dict):
    """保存Agent配置"""
    async with aiosqlite.connect(str(DB_PATH)) as db:
        await db.execute(
            """INSERT OR REPLACE INTO agent_configs 
               (id, name, role, api_key, base_url, model, color, enabled, system_prompt)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                config["id"],
                config["name"],
                config.get("role", ""),
                config.get("api_key", ""),
                config.get("base_url", ""),
                config.get("model", ""),
                config.get("color", "#6366f1"),
                1 if config.get("enabled", True) else 0,
                config.get("system_prompt", ""),
            ),
        )
        await db.commit()


async def get_agent_configs() -> list[dict]:
    """获取所有Agent配置"""
    async with aiosqlite.connect(str(DB_PATH)) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute("SELECT * FROM agent_configs")
        rows = await cursor.fetchall()
    return [dict(r) for r in rows]
