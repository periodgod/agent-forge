/* ====== 核心类型定义 ====== */

export interface AgentConfig {
  id: string;
  name: string;
  role: string;
  base_url: string;
  model: string;
  color: string;
  enabled: boolean;
  has_key: boolean;
  api_key_preview: string;
  system_prompt?: string;
}

export interface Message {
  id: number | string;
  role: 'user' | 'assistant' | 'system';
  agent_id?: string;
  agent_name?: string;
  content: string;
  created_at?: string;
}

export interface Conversation {
  id: string;
  title: string;
  mode: 'supervisor' | 'pipeline' | 'direct';
  created_at?: string;
  updated_at?: string;
  messages?: Message[];
}

export type RunMode = 'supervisor' | 'pipeline' | 'direct';

export type RunPhase = 'planning' | 'executing' | 'integrating' | 'direct' | '';

/* ====== WebSocket 事件类型 ====== */

export type WSEventType =
  | 'agent_start'
  | 'stream_token'
  | 'agent_done'
  | 'plan'
  | 'final'
  | 'error'
  | 'done';

export interface WSEvent {
  type: WSEventType;
  agent_id?: string;
  agent_name?: string;
  content?: string;
  full_content?: string;
  phase?: RunPhase;
}

/* ====== 流式状态（前端渲染用） ====== */

export interface AgentStreamState {
  agentId: string;
  agentName: string;
  color: string;
  phase: RunPhase;
  content: string;      // 当前累积文本
  isStreaming: boolean; // 是否还在接收token
  isDone: boolean;      // 是否已完成
}
