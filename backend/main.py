"""
Multi-Agent Studio — FastAPI 主入口
WebSocket 实时流式 + REST API
"""

import json
import uuid
from contextlib import asynccontextmanager
from typing import Optional

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from llm_client import AgentConfig, DEFAULT_AGENTS, llm_client
from orchestrator import orchestrator
from store import (
    init_db,
    create_conversation,
    list_conversations,
    get_conversation,
    add_message,
    get_messages,
    save_agent_config,
    get_agent_configs,
)


# --- 请求/响应模型 ---
class SendMessageRequest(BaseModel):
    conversation_id: str
    content: str
    mode: str = "supervisor"  # supervisor | pipeline | direct


class AgentConfigRequest(BaseModel):
    id: str
    name: str
    role: str = ""
    api_key: str = ""
    base_url: str = ""
    model: str = ""
    color: str = "#6366f1"
    enabled: bool = True
    system_prompt: str = ""


class ConversationCreate(BaseModel):
    title: str = "新对话"
    mode: str = "supervisor"


# --- 应用生命周期 ---
@asynccontextmanager
async def lifespan(app: FastAPI):
    # 启动时
    await init_db()

    # 加载已保存的Agent配置
    saved_configs = await get_agent_configs()
    if saved_configs:
        for cfg in saved_configs:
            llm_client.register_agent(AgentConfig(
                id=cfg["id"],
                name=cfg["name"],
                role=cfg.get("role", ""),
                system_prompt=cfg.get("system_prompt", ""),
                api_key=cfg.get("api_key", ""),
                base_url=cfg.get("base_url", ""),
                model=cfg.get("model", ""),
                color=cfg.get("color", "#6366f1"),
                enabled=bool(cfg.get("enabled", 1)),
            ))
    else:
        # 首次启动：加载默认Agent（不含Key）
        for a in DEFAULT_AGENTS:
            llm_client.register_agent(AgentConfig(**a))

    yield
    # 关闭时（如有需要）


app = FastAPI(title="Multi-Agent Studio", version="1.0.0", lifespan=lifespan)

# CORS：允许前端跨域
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# =================== REST API ===================

@app.get("/api/agents")
async def api_list_agents():
    """获取所有Agent配置"""
    agents = llm_client.list_agents()
    return [
        {
            "id": a.id,
            "name": a.name,
            "role": a.role,
            "base_url": a.base_url,
            "model": a.model,
            "color": a.color,
            "enabled": a.enabled,
            "has_key": bool(a.api_key),
            # 不返回完整key，只返回是否已配置
            "api_key_preview": (a.api_key[:8] + "..." + a.api_key[-4:]) if len(a.api_key) > 12 else ("***" if a.api_key else ""),
        }
        for a in agents
    ]


@app.post("/api/agents")
async def api_save_agent(config: AgentConfigRequest):
    """保存Agent配置（含API Key）"""
    agent_config = AgentConfig(
        id=config.id,
        name=config.name,
        role=config.role,
        system_prompt=config.system_prompt,
        api_key=config.api_key,
        base_url=config.base_url,
        model=config.model,
        color=config.color,
        enabled=config.enabled,
    )
    llm_client.register_agent(agent_config)

    # 持久化
    await save_agent_config({
        "id": config.id,
        "name": config.name,
        "role": config.role,
        "api_key": config.api_key,
        "base_url": config.base_url,
        "model": config.model,
        "color": config.color,
        "enabled": config.enabled,
        "system_prompt": config.system_prompt,
    })

    return {"ok": True}


@app.get("/api/agents/defaults")
async def api_reset_agents():
    """重置为默认Agent配置（清空Key）"""
    llm_client._configs.clear()
    llm_client._clients.clear()
    for a in DEFAULT_AGENTS:
        llm_client.register_agent(AgentConfig(**a))
    return {"ok": True, "count": len(DEFAULT_AGENTS)}


@app.post("/api/conversations")
async def api_create_conversation(body: ConversationCreate):
    """创建新对话"""
    conv_id = str(uuid.uuid4())[:8]
    conv = await create_conversation(conv_id, body.title, body.mode)
    return conv


@app.get("/api/conversations")
async def api_list_conversations():
    """获取对话列表"""
    return await list_conversations()


@app.get("/api/conversations/{conv_id}")
async def api_get_conversation(conv_id: str):
    """获取单个对话详情"""
    conv = await get_conversation(conv_id)
    if not conv:
        raise HTTPException(404, "对话不存在")
    messages = await get_messages(conv_id)
    conv["messages"] = messages
    return conv


@app.get("/api/conversations/{conv_id}/messages")
async def api_get_messages(conv_id: str):
    """获取对话消息列表"""
    return await get_messages(conv_id)


@app.delete("/api/conversations/{conv_id}")
async def api_delete_conversation(conv_id: str):
    """删除对话"""
    import aiosqlite
    from store import DB_PATH
    async with aiosqlite.connect(str(DB_PATH)) as db:
        await db.execute("DELETE FROM messages WHERE conversation_id = ?", (conv_id,))
        await db.execute("DELETE FROM conversations WHERE id = ?", (conv_id,))
        await db.commit()
    return {"ok": True}


# =================== WebSocket ===================

@app.websocket("/ws/{conversation_id}")
async def websocket_endpoint(ws: WebSocket, conversation_id: str):
    """
    WebSocket端点：接收用户消息，返回多Agent流式响应。
    
    客户端→服务端：
    {"type": "send", "content": "用户消息", "mode": "supervisor"}
    
    服务端→客户端（事件）：
    {"type": "agent_start", "agent_id": "...", "agent_name": "...", "phase": "..."}
    {"type": "stream_token", "agent_id": "...", "content": "token", "phase": "..."}
    {"type": "agent_done", "agent_id": "...", "full_content": "...", "phase": "..."}
    {"type": "final", "content": "..."}
    {"type": "error", "content": "..."}
    {"type": "done"}
    """
    await ws.accept()

    # 确保对话存在
    conv = await get_conversation(conversation_id)
    if not conv:
        conv = await create_conversation(conversation_id, "新对话", "supervisor")

    try:
        while True:
            data = await ws.receive_text()
            msg = json.loads(data)

            if msg.get("type") == "send":
                content = msg.get("content", "").strip()
                mode = msg.get("mode", "supervisor")

                if not content:
                    await ws.send_json({"type": "error", "content": "消息不能为空"})
                    continue

                # 保存用户消息
                await add_message(conversation_id, "user", content)

                # 获取共享历史
                shared_history = await get_messages(conversation_id)
                # 不包含刚存的这条（作为current_message传入）
                shared_history_for_context = [
                    m for m in shared_history
                    if not (m["role"] == "user" and m["content"] == content and m["id"] == shared_history[-1]["id"])
                ]

                # 获取已配置的Agent
                agents = llm_client.list_agents()

                # 执行编排
                agent_buffers: dict[str, str] = {}  # agent_id -> 累积文本
                try:
                    async for event in orchestrator.run(
                        mode=mode,
                        user_message=content,
                        agents=agents,
                        shared_history=shared_history_for_context,
                    ):
                        await ws.send_json(event)

                        # agent_done时保存消息
                        if event.get("type") == "agent_done":
                            aid = event.get("agent_id", "")
                            aname = event.get("agent_name", "")
                            ftext = event.get("full_content", "")
                            if ftext:
                                await add_message(
                                    conversation_id, "assistant", ftext,
                                    agent_id=aid, agent_name=aname,
                                )

                    await ws.send_json({"type": "done"})

                except Exception as e:
                    await ws.send_json({"type": "error", "content": str(e)})
                    await ws.send_json({"type": "done"})

    except WebSocketDisconnect:
        pass  # 客户端断开


# =================== 健康检查 ===================

@app.get("/api/health")
async def health():
    return {"status": "ok", "agents": len(llm_client.list_agents())}


# =================== 启动入口 ===================

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
