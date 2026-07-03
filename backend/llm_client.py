"""
统一LLM流式调用客户端
支持所有 OpenAI 兼容接口：Qwen / GPT / DeepSeek / 及其他
"""

import asyncio
from typing import AsyncIterator, Optional
from openai import AsyncOpenAI
from dataclasses import dataclass, field


@dataclass
class AgentConfig:
    """单个Agent的配置"""
    id: str
    name: str                      # 显示名称，如 "Qwen", "GPT", "DeepSeek"
    role: str                      # 角色描述，如 "PPT与文档专家"
    system_prompt: str             # 系统提示词
    api_key: str = ""
    base_url: str = "https://api.openai.com/v1"
    model: str = "gpt-4o"
    color: str = "#6366f1"         # UI显示颜色
    enabled: bool = True


# 默认三个Agent配置（用户填入自己的API Key即可）
DEFAULT_AGENTS: list[dict] = [
    {
        "id": "qwen",
        "name": "Qwen",
        "role": "PPT与文档专家",
        "system_prompt": (
            "你是千问(Qwen)，专注于文档撰写、PPT内容策划和文字表达。\n"
            "你的职责：\n"
            "1. 撰写高质量的项目文档、技术方案、用户手册\n"
            "2. 策划PPT内容结构、页面大纲和演讲要点\n"
            "3. 润色文字，确保表达清晰、专业、有说服力\n"
            "协作规则：\n"
            "- 等待监督者(DeepSeek)分配具体任务后再执行\n"
            "- 输出时注明你负责的部分（如 [文档部分] 或 [PPT部分]）\n"
            "- 如果需要其他Agent的输出作为参考，等待他们完成后再整合\n"
            "- 保持输出结构清晰，使用Markdown格式"
        ),
        "base_url": "https://dashscope.aliyuncs.com/compatible-mode/v1",
        "model": "qwen-plus",
        "color": "#3b82f6",
    },
    {
        "id": "gpt",
        "name": "GPT",
        "role": "代码与流程专家",
        "system_prompt": (
            "你是GPT，专注于代码开发、技术架构和流程设计。\n"
            "你的职责：\n"
            "1. 编写高质量的代码（支持多种语言和框架）\n"
            "2. 设计技术架构方案和系统流程图\n"
            "3. 进行代码审查、优化和调试建议\n"
            "协作规则：\n"
            "- 等待监督者(DeepSeek)分配具体任务后再执行\n"
            "- 输出时注明你负责的部分（如 [代码部分] 或 [架构部分]）\n"
            "- 代码块使用正确的语言标记\n"
            "- 如果需要其他Agent的输出作为参考，等待他们完成后再整合"
        ),
        "base_url": "https://api.openai.com/v1",
        "model": "gpt-4o",
        "color": "#10b981",
    },
    {
        "id": "deepseek",
        "name": "DeepSeek",
        "role": "监督者 / 整合者",
        "system_prompt": (
            "你是DeepSeek，本多Agent系统的监督者(Supervisor)和最终整合者。\n"
            "你的职责分为两个阶段：\n\n"
            "【阶段1 - 任务分析&分派】\n"
            "收到用户任务后，你需要：\n"
            "1. 分析任务的整体目标和需求\n"
            "2. 将任务拆解为适合各专家的子任务\n"
            "3. 明确指定每个Agent（Qwen/GPT）分别负责什么\n"
            "4. 输出格式使用 JSON 包裹的分配方案：\n"
            "```json\n"
            '{"plan": "整体计划描述", "assignments": ['
            '{"agent": "qwen", "task": "具体的文档/PPT任务"},'
            '{"agent": "gpt", "task": "具体的代码/流程任务"}'
            ']}\n'
            "```\n\n"
            "【阶段2 - 整合输出】\n"
            "收到所有Agent的输出后，你需要：\n"
            "1. 检查各Agent的输出是否完整、有无冲突\n"
            "2. 将所有内容整合成一个连贯的最终方案\n"
            "3. 补充遗漏的细节，修正明显的错误\n"
            "4. 输出统一的最终结果\n\n"
            "协作规则：\n"
            "- 简要任务直接分配，不需要过度分析\n"
            "- 如果用户 @指定了某个Agent，跳过分配直接让该Agent回复\n"
            "- 保持中文输出（除非用户要求其他语言）"
        ),
        "base_url": "https://api.deepseek.com/v1",
        "model": "deepseek-chat",
        "color": "#8b5cf6",
    },
]


class LLMClient:
    """统一的LLM客户端，管理多个Agent的API调用"""

    def __init__(self):
        self._clients: dict[str, AsyncOpenAI] = {}
        self._configs: dict[str, AgentConfig] = {}

    def register_agent(self, config: AgentConfig):
        """注册一个Agent"""
        self._configs[config.id] = config
        if config.api_key:
            self._clients[config.id] = AsyncOpenAI(
                api_key=config.api_key,
                base_url=config.base_url,
            )

    def remove_agent(self, agent_id: str):
        """移除一个Agent"""
        self._configs.pop(agent_id, None)
        self._clients.pop(agent_id, None)

    def get_config(self, agent_id: str) -> Optional[AgentConfig]:
        return self._configs.get(agent_id)

    def list_agents(self) -> list[AgentConfig]:
        return list(self._configs.values())

    async def stream_call(
        self,
        agent_id: str,
        messages: list[dict],
        temperature: float = 0.7,
        max_tokens: int = 4096,
    ) -> AsyncIterator[str]:
        """
        流式调用指定Agent，逐token yield返回。
        
        Args:
            agent_id: Agent标识
            messages: 完整的消息列表（包含system prompt + 共享历史）
            temperature: 温度参数
            max_tokens: 最大输出token数
        
        Yields:
            每个token字符串
        """
        config = self._configs.get(agent_id)
        if not config:
            yield f"[错误] Agent '{agent_id}' 未配置"
            return
        if not config.enabled:
            yield f"[跳过] Agent '{agent_id}' 已禁用"
            return

        client = self._clients.get(agent_id)
        if not client:
            yield f"[错误] Agent '{agent_id}' 缺少API Key，请在设置中配置"
            return

        try:
            stream = await client.chat.completions.create(
                model=config.model,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
                stream=True,
                timeout=120.0,
            )

            async for chunk in stream:
                delta = chunk.choices[0].delta if chunk.choices else None
                if delta and delta.content:
                    yield delta.content

        except Exception as e:
            yield f"\n\n[调用错误] {type(e).__name__}: {str(e)}"

    async def call(
        self,
        agent_id: str,
        messages: list[dict],
        temperature: float = 0.7,
        max_tokens: int = 4096,
    ) -> str:
        """非流式调用，返回完整响应"""
        result = []
        async for token in self.stream_call(agent_id, messages, temperature, max_tokens):
            result.append(token)
        return "".join(result)


# 全局单例
llm_client = LLMClient()
