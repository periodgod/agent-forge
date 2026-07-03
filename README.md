# ⚡ Agent Forge — Multi-Agent Studio

**让多个AI Agent互相协作：千问写文档、GPT写代码、DeepSeek做整合——全部实时可见。**

---

## 🎯 核心理念

基于最新多Agent研究成果（StreamMA 2026、EAG COLING 2025、AWS GenAI）构建的**监督者流水线架构**：

```
用户输入 → DeepSeek(监督者)分析分派 → Qwen/GPT并行执行 → DeepSeek整合输出
```

每个Agent都能看到共享的对话历史，但不会互相污染上下文。

---

## 🏗️ 三种协作模式

| 模式 | 图标 | 流程 | 适用场景 |
|------|------|------|----------|
| **监督者** | 🤖 | DeepSeek分析任务→分派专家→收集整合 | 复杂多步骤任务（推荐） |
| **流水线** | 🔀 | Agent按序执行，后一个看到前一个的输出 | 有明确先后顺序的任务 |
| **直接** | 💬 | @Agent名 指定单个Agent回复 | 简单问答 |

---

## ✨ 功能特性

- 🔄 **实时流式输出** — 每个Agent的回复逐字显示，互不干扰
- 📋 **共享上下文** — 所有Agent看到完整对话历史，天然"知道"彼此输出
- 🎨 **Agent可视化** — 不同颜色/头像区分，一目了然
- ⚙️ **灵活配置** — 支持任意OpenAI兼容API（Qwen/GPT/DeepSeek/本地模型）
- 💾 **对话持久化** — SQLite存储，历史记录不丢失
- 🌐 **纯本地运行** — 数据完全在本地，不上传任何第三方

---

## 🚀 快速开始

### 1. 环境要求
- Python 3.10+
- Node.js 18+
- 至少一个LLM的API Key（Qwen / GPT / DeepSeek 均可）

### 2. 启动后端

```bash
cd backend
pip install -r requirements.txt
python main.py
# 后端运行在 http://localhost:8000
```

### 3. 启动前端

```bash
cd frontend
npm install
npm run dev
# 前端运行在 http://localhost:5173
```

### 4. 配置Agent

打开浏览器 → 右上角 ⚙️ 设置 → 为每个Agent填入 API Key、Base URL 和模型名。

**默认配置：**

| Agent | 默认Base URL | 默认模型 |
|-------|-------------|---------|
| Qwen（文档/PPT） | `https://dashscope.aliyuncs.com/compatible-mode/v1` | `qwen-plus` |
| GPT（代码/流程） | `https://api.openai.com/v1` | `gpt-4o` |
| DeepSeek（监督者） | `https://api.deepseek.com/v1` | `deepseek-chat` |

也支持自定义添加任何OpenAI兼容的Agent。

---

## 📁 项目结构

```
agent-forge/
├── backend/
│   ├── main.py              # FastAPI入口 + WebSocket端点
│   ├── orchestrator.py      # 监督者流水线编排引擎
│   ├── llm_client.py        # 统一LLM流式调用客户端
│   ├── context_builder.py   # 共享上下文构建器
│   └── store.py             # SQLite持久化存储
├── frontend/
│   ├── src/
│   │   ├── App.tsx              # 主布局
│   │   ├── components/
│   │   │   ├── ChatView.tsx     # 对话视图
│   │   │   ├── MessageBubble.tsx# 消息气泡（Markdown+流式）
│   │   │   ├── AgentSidebar.tsx # 对话列表
│   │   │   ├── InputArea.tsx    # 输入区
│   │   │   ├── SettingsModal.tsx# API配置
│   │   │   ├── ModeSelector.tsx # 模式选择
│   │   │   └── PipelineView.tsx # 流水线可视化
│   │   ├── stores/chatStore.ts  # Zustand状态管理
│   │   ├── hooks/useWebSocket.ts# WebSocket通信
│   │   └── types/index.ts       # TypeScript类型
│   └── ...config files
└── README.md
```

---

## 🔬 理论依据

本项目的"监督者流水线"架构基于以下最新研究：

1. **[StreamMA (2026)](https://arxiv.org/abs/2606.05158)** — Token级流式协作比先完成再传递准确率**+7.3pp**
2. **[EAG (COLING 2025)](https://aclanthology.org/2025.coling-main.475)** — 流水线模式在19/23个推理任务上**优于自由辩论，+8%**
3. **[AWS GenAI Multi-Agent (2024)](https://ar5iv.labs.arxiv.org/html/2412.05449v1)** — 监督者+专家架构比单Agent**成功率+70%**
4. **[Chain-of-Agents (NeurIPS 2024)](https://research.google/blog/chain-of-agents-large-language-models-collaborating-on-long-context-tasks/)** — Worker→Manager链式通信更高效
5. **[Staircase Streaming (2025)](https://ar5iv.labs.arxiv.org/html/2510.05059)** — 流式传输降低93%首Token延迟，质量不降

---

## 📝 License

MIT — 随意使用、修改、分发。

---

## 🤝 贡献

欢迎提Issue和PR！如果你添加了新的Agent适配或工具，请提交回来。
