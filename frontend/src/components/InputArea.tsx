import { useState, useRef, useEffect } from 'react';
import { useChatStore } from '../stores/chatStore';
import { Send, Loader2 } from 'lucide-react';
import type { RunMode } from '../types';

interface Props {
  onSend: (content: string, mode: string) => void;
}

export function InputArea({ onSend }: Props) {
  const [input, setInput] = useState('');
  const textareaRef = useRef<HTMLTextAreaElement>(null);
  const { isRunning, mode } = useChatStore();

  // 自动调整高度
  useEffect(() => {
    const el = textareaRef.current;
    if (el) {
      el.style.height = 'auto';
      el.style.height = Math.min(el.scrollHeight, 200) + 'px';
    }
  }, [input]);

  const handleSend = () => {
    const trimmed = input.trim();
    if (!trimmed || isRunning) return;
    onSend(trimmed, mode);
    setInput('');
    if (textareaRef.current) {
      textareaRef.current.style.height = 'auto';
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  return (
    <div className="border-t border-bg-border bg-bg-secondary px-4 py-3">
      <div className="max-w-4xl mx-auto flex gap-3 items-end">
        <textarea
          ref={textareaRef}
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={handleKeyDown}
          placeholder={
            isRunning
              ? 'Agent正在协作中...'
              : '输入任务描述，例如："写一份AI产品发布会的PPT大纲和前端演示代码"'
          }
          rows={1}
          disabled={isRunning}
          className="flex-1 bg-bg-tertiary border border-bg-border rounded-xl px-4 py-2.5
                     text-sm text-gray-200 placeholder-gray-600 resize-none
                     focus:outline-none focus:border-purple-500/50 focus:ring-1 focus:ring-purple-500/30
                     disabled:opacity-50 transition-all"
        />
        <button
          onClick={handleSend}
          disabled={isRunning || !input.trim()}
          className="p-2.5 rounded-xl bg-purple-600 hover:bg-purple-500 text-white
                     disabled:opacity-40 disabled:cursor-not-allowed transition-all
                     flex-shrink-0"
        >
          {isRunning ? (
            <Loader2 size={18} className="animate-spin" />
          ) : (
            <Send size={18} />
          )}
        </button>
      </div>
      <p className="text-[11px] text-gray-600 text-center mt-2">
        Enter 发送 · Shift+Enter 换行 · @Agent名 指定回复
      </p>
    </div>
  );
}
