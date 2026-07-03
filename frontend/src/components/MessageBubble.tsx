import ReactMarkdown from 'react-markdown';
import { Bot, User } from 'lucide-react';
import type { Message } from '../types';

interface Props {
  message: Message;
  agentColor: string;
  isStreaming?: boolean;
}

export function MessageBubble({ message, agentColor, isStreaming }: Props) {
  const isUser = message.role === 'user';
  const isSystem = message.role === 'system';

  if (isSystem) {
    return (
      <div className="flex justify-center">
        <div className="text-xs text-red-400 bg-red-400/10 px-4 py-1.5 rounded-full">
          {message.content}
        </div>
      </div>
    );
  }

  return (
    <div className={`flex gap-3 animate-fade-in ${isUser ? 'flex-row-reverse' : ''}`}>
      {/* 头像 */}
      <div
        className={`w-8 h-8 rounded-lg flex items-center justify-center flex-shrink-0 ${
          isUser ? 'bg-blue-500/20' : ''
        }`}
        style={!isUser ? { backgroundColor: agentColor + '20', color: agentColor } : {}}
      >
        {isUser ? (
          <User size={18} className="text-blue-400" />
        ) : (
          <Bot size={18} />
        )}
      </div>

      {/* 内容 */}
      <div className={`flex-1 min-w-0 ${isUser ? 'flex justify-end' : ''}`}>
        {/* Agent名称 */}
        {!isUser && message.agent_name && (
          <div className="flex items-center gap-2 mb-1">
            <span
              className="text-xs font-semibold px-1.5 py-0.5 rounded"
              style={{ backgroundColor: agentColor + '20', color: agentColor }}
            >
              {message.agent_name}
            </span>
            {isStreaming && (
              <span className="text-[10px] text-gray-500 animate-pulse">输入中...</span>
            )}
          </div>
        )}

        {/* 消息体 */}
        <div
          className={`rounded-xl px-4 py-3 text-sm leading-relaxed ${
            isUser
              ? 'bg-blue-600/20 border border-blue-500/30 max-w-[85%]'
              : 'bg-bg-secondary border border-bg-border'
          }`}
        >
          <div className={`markdown-body ${isStreaming ? 'cursor-blink' : ''}`}>
            <ReactMarkdown>{message.content || (isStreaming ? '' : '...')}</ReactMarkdown>
          </div>
        </div>
      </div>
    </div>
  );
}
