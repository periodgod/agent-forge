import { create } from 'zustand';
import type {
  AgentConfig,
  Message,
  Conversation,
  RunMode,
  AgentStreamState,
  WSEvent,
} from '../types';

/* ====== Chat Store ====== */

interface AgentStreamMap {
  [agentId: string]: AgentStreamState;
}

interface ChatState {
  // Agent配置
  agents: AgentConfig[];
  setAgents: (agents: AgentConfig[]) => void;
  updateAgent: (id: string, updates: Partial<AgentConfig>) => void;

  // 对话
  conversations: Conversation[];
  currentConvId: string | null;
  setConversations: (convs: Conversation[]) => void;
  setCurrentConv: (id: string) => void;
  createConversation: (conv: Conversation) => void;

  // 消息
  messages: Message[];
  setMessages: (msgs: Message[]) => void;
  addMessage: (msg: Message) => void;

  // 运行状态
  isRunning: boolean;
  mode: RunMode;
  setMode: (mode: RunMode) => void;
  setIsRunning: (v: boolean) => void;

  // 流式状态
  streams: AgentStreamMap;
  initStream: (agentId: string, name: string, color: string, phase: string) => void;
  appendToken: (agentId: string, token: string) => void;
  finishStream: (agentId: string) => void;
  clearStreams: () => void;

  // UI状态
  settingsOpen: boolean;
  setSettingsOpen: (v: boolean) => void;
  sidebarCollapsed: boolean;
  setSidebarCollapsed: (v: boolean) => void;
}

export const useChatStore = create<ChatState>((set, get) => ({
  agents: [],
  setAgents: (agents) => set({ agents }),
  updateAgent: (id, updates) =>
    set((s) => ({
      agents: s.agents.map((a) => (a.id === id ? { ...a, ...updates } : a)),
    })),

  conversations: [],
  currentConvId: null,
  setConversations: (convs) => set({ conversations: convs }),
  setCurrentConv: (id) => set({ currentConvId: id }),
  createConversation: (conv) =>
    set((s) => ({
      conversations: [conv, ...s.conversations],
      currentConvId: conv.id,
    })),

  messages: [],
  setMessages: (msgs) => set({ messages: msgs }),
  addMessage: (msg) =>
    set((s) => ({ messages: [...s.messages, msg] })),

  isRunning: false,
  mode: 'supervisor',
  setMode: (mode) => set({ mode }),
  setIsRunning: (v) => set({ isRunning: v }),

  streams: {},
  initStream: (agentId, name, color, phase) =>
    set((s) => ({
      streams: {
        ...s.streams,
        [agentId]: {
          agentId,
          agentName: name,
          color,
          phase: phase as any,
          content: '',
          isStreaming: true,
          isDone: false,
        },
      },
    })),
  appendToken: (agentId, token) =>
    set((s) => {
      const existing = s.streams[agentId];
      if (!existing) return s;
      return {
        streams: {
          ...s.streams,
          [agentId]: {
            ...existing,
            content: existing.content + token,
          },
        },
      };
    }),
  finishStream: (agentId) =>
    set((s) => {
      const existing = s.streams[agentId];
      if (!existing) return s;
      return {
        streams: {
          ...s.streams,
          [agentId]: {
            ...existing,
            isStreaming: false,
            isDone: true,
          },
        },
      };
    }),
  clearStreams: () => set({ streams: {} }),

  settingsOpen: false,
  setSettingsOpen: (v) => set({ settingsOpen: v }),

  sidebarCollapsed: false,
  setSidebarCollapsed: (v) => set({ sidebarCollapsed: v }),
}));
