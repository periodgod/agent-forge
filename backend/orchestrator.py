"""
编排引擎 — 多Agent协作的核心

支持三种模式：
1. supervisor  — 监督者流水线（默认/推荐）：DeepSeek分析→分发→并行执行→整合
2. pipeline    — 固定流水线：Agent按预设顺序执行
3. direct      — 直接模式：用户@指定Agent，单个回复
"""

import asyncio
import json
import uuid
from typing import AsyncIterator

from llm_client import LLMClient, AgentConfig, llm_client
from context_builder import (
    build_agent_messages,
    parse_supervisor_plan,
    build_assignment_message,
)


class Orchestrator:
    """多Agent编排器"""

    def __init__(self, client: LLMClient = None):
        self.client = client or llm_client

    async def run(
        self,
        mode: str,
        user_message: str,
        agents: list[AgentConfig],
        shared_history: list[dict],
        supervisor_id: str = "deepseek",
    ) -> AsyncIterator[dict]:
        """
        根据模式执行多Agent协作。

        Yields 事件字典:
        {
            "type": "plan" | "stream_token" | "agent_start" | "agent_done" | "final" | "error",
            "agent_id": str,
            "agent_name": str,
            "content": str,        # token或完整内容
            "phase": str,          # "planning" | "executing" | "integrating"
            "full_content": str,   # agent_done时携带完整响应
        }
        """
        active_agents = [a for a in agents if a.enabled]
        if not active_agents:
            yield {"type": "error", "content": "没有可用的Agent，请在设置中启用至少一个Agent并填入API Key"}
            return

        if mode == "direct":
            async for event in self._run_direct(user_message, active_agents, shared_history):
                yield event
        elif mode == "pipeline":
            async for event in self._run_pipeline(user_message, active_agents, shared_history):
                yield event
        else:  # supervisor (默认/推荐)
            async for event in self._run_supervisor(
                user_message, active_agents, shared_history, supervisor_id
            ):
                yield event

    async def _run_supervisor(
        self,
        user_message: str,
        agents: list[AgentConfig],
        shared_history: list[dict],
        supervisor_id: str,
    ) -> AsyncIterator[dict]:
        """监督者流水线模式"""
        supervisor = next((a for a in agents if a.id == supervisor_id), None)
        workers = [a for a in agents if a.id != supervisor_id]

        if not supervisor:
            yield {"type": "error", "content": f"监督者 '{supervisor_id}' 未找到或未启用"}
            return

        # === 阶段1: 监督者分析任务并分派 ===
        yield {
            "type": "agent_start",
            "agent_id": supervisor.id,
            "agent_name": supervisor.name,
            "phase": "planning",
        }

        # 构建监督者的上下文（只包含用户消息和必要历史）
        plan_messages = build_agent_messages(
            supervisor,
            shared_history,
            current_user_message=(
                f"请分析以下用户任务，并将其分派给合适的专家Agent：\n\n"
                f"可用Agent：{', '.join(f'{w.name}({w.role})' for w in workers)}\n\n"
                f"用户任务：{user_message}\n\n"
                f"请用JSON格式输出分派方案。"
            ),
        )

        plan_text = ""
        async for token in self.client.stream_call(supervisor.id, plan_messages):
            plan_text += token
            yield {
                "type": "stream_token",
                "agent_id": supervisor.id,
                "agent_name": supervisor.name,
                "content": token,
                "phase": "planning",
            }

        yield {
            "type": "agent_done",
            "agent_id": supervisor.id,
            "agent_name": supervisor.name,
            "full_content": plan_text,
            "phase": "planning",
        }

        # 解析分配计划
        plan = parse_supervisor_plan(plan_text)

        # === 阶段2: 工人Agent并行执行 ===
        worker_tasks = []
        if plan and "assignments" in plan:
            # 有结构化分配
            for assignment in plan["assignments"]:
                target_id = assignment.get("agent", "")
                worker = next((a for a in workers if a.id == target_id), None)
                if worker:
                    worker_tasks.append((worker, assignment.get("task", "")))
        else:
            # 解析失败，给每个worker原始用户任务
            for w in workers:
                worker_tasks.append((w, user_message))

        yield {"type": "plan", "content": json.dumps(plan) if plan else "{}", "phase": "planning"}

        # 并行执行所有worker
        async def run_worker(worker: AgentConfig, task: str):
            """执行单个worker，返回事件列表"""
            events = []
            yield_event = lambda e: events.append(e)

            yield_event({
                "type": "agent_start",
                "agent_id": worker.id,
                "agent_name": worker.name,
                "phase": "executing",
            })

            context_msg = build_assignment_message({"agent": worker.id, "task": task})
            worker_messages = build_agent_messages(
                worker,
                shared_history,
                current_user_message=context_msg,
            )

            full_text = ""
            try:
                async for token in self.client.stream_call(worker.id, worker_messages):
                    full_text += token
                    yield_event({
                        "type": "stream_token",
                        "agent_id": worker.id,
                        "agent_name": worker.name,
                        "content": token,
                        "phase": "executing",
                    })
            except Exception as e:
                full_text = f"[错误] {e}"

            yield_event({
                "type": "agent_done",
                "agent_id": worker.id,
                "agent_name": worker.name,
                "full_content": full_text,
                "phase": "executing",
            })

            return events, (worker, full_text)

        # 并发执行
        results = await asyncio.gather(
            *[self._collect_worker_events(run_worker(w, t)) for w, t in worker_tasks]
        )

        # 按完成顺序推送事件
        worker_outputs = []
        for events, (worker, output) in results:
            for evt in events:
                yield evt
            worker_outputs.append((worker, output))

        # === 阶段3: 监督者整合 ===
        yield {
            "type": "agent_start",
            "agent_id": supervisor.id,
            "agent_name": supervisor.name,
            "phase": "integrating",
        }

        # 构建包含所有worker输出的整合上下文
        worker_summaries = "\n\n".join(
            f"【{w.name}的输出】\n{output}" for w, output in worker_outputs
        )

        integrate_prompt = (
            f"以下是各专家对用户任务的输出，请整合为一个完整的最终方案：\n\n"
            f"用户原始任务：{user_message}\n\n"
            f"{worker_summaries}\n\n"
            f"请整合以上内容，输出一个连贯、完整的最终结果。"
            f"确保各部分衔接自然，消除冲突和重复，补充遗漏。"
        )

        integrate_messages = build_agent_messages(
            supervisor,
            shared_history,
            current_user_message=integrate_prompt,
        )

        final_text = ""
        async for token in self.client.stream_call(supervisor.id, integrate_messages):
            final_text += token
            yield {
                "type": "stream_token",
                "agent_id": supervisor.id,
                "agent_name": supervisor.name,
                "content": token,
                "phase": "integrating",
            }

        yield {
            "type": "agent_done",
            "agent_id": supervisor.id,
            "agent_name": supervisor.name,
            "full_content": final_text,
            "phase": "integrating",
        }

        yield {"type": "final", "content": final_text}

    async def _run_pipeline(
        self,
        user_message: str,
        agents: list[AgentConfig],
        shared_history: list[dict],
    ) -> AsyncIterator[dict]:
        """固定流水线模式：Agent按顺序执行，后面能看到前面所有输出"""
        pipeline_history = list(shared_history)
        all_outputs = []

        for i, agent in enumerate(agents):
            yield {
                "type": "agent_start",
                "agent_id": agent.id,
                "agent_name": agent.name,
                "phase": f"step_{i+1}",
            }

            # 构建消息（包含前面Agent的输出）
            prev_context = ""
            if all_outputs:
                prev_context = "前面Agent的输出：\n" + "\n---\n".join(
                    f"[{name}]: {text}" for name, text in all_outputs
                )

            messages = build_agent_messages(
                agent,
                pipeline_history,
                current_user_message=user_message,
                extra_context=prev_context,
            )

            full_text = ""
            async for token in self.client.stream_call(agent.id, messages):
                full_text += token
                yield {
                    "type": "stream_token",
                    "agent_id": agent.id,
                    "agent_name": agent.name,
                    "content": token,
                    "phase": f"step_{i+1}",
                }

            yield {
                "type": "agent_done",
                "agent_id": agent.id,
                "agent_name": agent.name,
                "full_content": full_text,
                "phase": f"step_{i+1}",
            }

            # 加入流水线历史
            pipeline_history.append({
                "role": "assistant",
                "agent_id": agent.id,
                "agent_name": agent.name,
                "content": full_text,
            })
            all_outputs.append((agent.name, full_text))

        yield {"type": "final", "content": all_outputs[-1][1] if all_outputs else ""}

    async def _run_direct(
        self,
        user_message: str,
        agents: list[AgentConfig],
        shared_history: list[dict],
    ) -> AsyncIterator[dict]:
        """直接模式：@指定Agent，或默认第一个Agent"""
        # 检查是否@了某个Agent
        target_agent = agents[0]  # 默认第一个
        for agent in agents:
            if f"@{agent.name}" in user_message or f"@{agent.id}" in user_message:
                target_agent = agent
                # 去掉@mention
                user_message = user_message.replace(f"@{agent.name}", "").replace(f"@{agent.id}", "").strip()
                break

        yield {
            "type": "agent_start",
            "agent_id": target_agent.id,
            "agent_name": target_agent.name,
            "phase": "direct",
        }

        messages = build_agent_messages(target_agent, shared_history, current_user_message=user_message)

        full_text = ""
        async for token in self.client.stream_call(target_agent.id, messages):
            full_text += token
            yield {
                "type": "stream_token",
                "agent_id": target_agent.id,
                "agent_name": target_agent.name,
                "content": token,
                "phase": "direct",
            }

        yield {
            "type": "agent_done",
            "agent_id": target_agent.id,
            "agent_name": target_agent.name,
            "full_content": full_text,
            "phase": "direct",
        }
        yield {"type": "final", "content": full_text}

    async def _collect_worker_events(self, coro):
        """辅助：收集async generator中的所有事件"""
        events = []
        result = None
        async for item in coro:
            if isinstance(item, tuple):
                result = item
            else:
                events.append(item)
        return events, (result if result else (None, ""))


# 全局编排器实例
orchestrator = Orchestrator()
