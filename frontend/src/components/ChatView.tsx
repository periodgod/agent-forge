import { useEffect, useRef } from 'react';
import ReactMarkdown from 'react-markdown';
import { useChatStore } from '../stores/chatStore';
import { MessageBubble } from './MessageBubble';
import { PipelineView } from './PipelineView';
import { Bot, User } from 'lucide-react';
import type { AgentStreamState } from '../types';

export function ChatView() {
  const { messages, streams, isRunning, agents } = useChatStore();
  const bottomRef = useRef<HTMLDivElement>(null);

  // 自动滚动到底部
  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, streams]);

  // 获取agent颜色
  const getAgentColor = (agentId?: string) => {
    if (!agentId) return '#6366f1';
    const agent = agents.find((a) => a.id === agentId);
    return agent?.color || '#6366f1';
  };

  // 构建混合显示列表：已保存消息 + 实时流式消息
  const streamEntries: AgentStreamState[] = Object.values(streams);

  return (
    <div className="flex-1 overflow-y-auto px-4 py-6">
      {messages.length === 0 && streamEntries.length === 0 && !isRunning && (
        <div className="flex flex-col items-center justify-center h-full text-gray-500">
          <Bot size={48} className="mb-4 opacity-30" />
          <p className="text-lg font-medium mb-2">Agent Forge 就绪</p>
          <p className="text-sm max-w-md text-center">
            输入任务描述，AI监督者将自动分析并分派给专家Agent协作完成。
            <br />
            支持 @Agent名 指定某个Agent直接回复。
          </p>
        </div>
      )}

      {/* 流水线可视化 */}
      {isRunning && streamEntries.length > 0 && (
        <PipelineView />
      )}

      {/* 消息列表 */}
      <div className="max-w-4xl mx-auto space-y-4">
        {messages.map((msg) => (
          <MessageBubble
            key={msg.id}
            message={msg}
            agentColor={getAgentColor(msg.agent_id)}
          />
        ))}

        {/* 实时流式消息 */}
        {streamEntries
          .filter((s) => !messages.some((m) => m.agent_id === s.agentId && m.content === s.content))
          .map((stream) => (
            <MessageBubble
              key={stream.agentId}
              message={{
                id: 'stream_' + stream.agentId,
                role: 'assistant',
                agent_id: stream.agentId,
                agent_name: stream.agentName,
                content: stream.content,
              }}
              agentColor={stream.color || getAgentColor(stream.agentId)}
              isStreaming={stream.isStreaming}
            />
          ))}
      </div>

      <div ref={bottomRef} />
    </div>
  );
}
