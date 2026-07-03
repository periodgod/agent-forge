"""
共享上下文构建器
负责为每个Agent动态构建API调用的messages数组
"""

import json
from llm_client import AgentConfig


def build_agent_messages(
    agent_config: AgentConfig,
    shared_history: list[dict],
    current_user_message: str = "",
    extra_context: str = "",
) -> list[dict]:
    """
    为指定Agent构建完整的messages数组。
    
    结构：
    [0] system: Agent的角色提示 + 额外上下文
    [1..n-1] 共享对话历史（所有Agent和用户的已有消息）
    [n] user: 当前用户消息（如果有新输入）

    Args:
        agent_config: Agent配置
        shared_history: 共享对话历史列表
        current_user_message: 当前轮次的用户输入
        extra_context: 额外上下文（如其他Agent的输出摘要）
    
    Returns:
        OpenAI格式的messages数组
    """
    messages = []

    # 1. 系统提示词
    system_content = agent_config.system_prompt
    if extra_context:
        system_content += f"\n\n[额外上下文]\n{extra_context}"
    messages.append({"role": "system", "content": system_content})

    # 2. 共享对话历史（转换格式）
    for msg in shared_history:
        messages.append(format_history_message(msg))

    # 3. 当前用户消息
    if current_user_message:
        messages.append({"role": "user", "content": current_user_message})

    return messages


def format_history_message(msg: dict) -> dict:
    """
    格式化历史消息，保留agent来源信息。
    
    历史消息格式：
    {"role": "user", "content": "..."}
    {"role": "assistant", "agent_id": "gpt", "agent_name": "GPT", "content": "..."}
    
    转换为OpenAI格式时，在assistant消息中标注来源Agent。
    """
    role = msg.get("role", "user")
    content = msg.get("content", "")
    agent_name = msg.get("agent_name", "")

    if role == "assistant" and agent_name:
        # 在消息内容前添加Agent标注（帮助当前Agent理解谁说了什么）
        return {
            "role": "assistant",
            "content": f"[{agent_name}]: {content}",
        }
    return {"role": role, "content": content}


def parse_supervisor_plan(response_text: str) -> dict:
    """
    从监督者(DeepSeek)的回复中解析任务分配JSON。
    
    期望格式：
    ```json
    {"plan": "...", "assignments": [{"agent": "qwen", "task": "..."}, ...]}
    ```
    
    Returns:
        {"plan": str, "assignments": list} 或 None（解析失败时）
    """
    try:
        # 尝试提取JSON块
        if "```json" in response_text:
            start = response_text.index("```json") + 7
            end = response_text.index("```", start)
            json_str = response_text[start:end].strip()
        elif "```" in response_text:
            start = response_text.index("```") + 3
            end = response_text.index("```", start)
            json_str = response_text[start:end].strip()
        else:
            # 尝试直接解析
            json_str = response_text.strip()

        plan = json.loads(json_str)
        return plan
    except (json.JSONDecodeError, ValueError, KeyError):
        return None


def build_assignment_message(assignment: dict) -> str:
    """将任务分配转换为发送给Agent的消息"""
    agent = assignment.get("agent", "unknown")
    task = assignment.get("task", "")
    return f"[监督者分配的任务]\n你的任务是：{task}"
