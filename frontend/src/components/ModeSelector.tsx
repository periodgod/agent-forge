import { useChatStore } from '../stores/chatStore';
import type { RunMode } from '../types';
import { Bot, GitBranch, MessageCircle } from 'lucide-react';

const modes: { id: RunMode; label: string; desc: string; icon: typeof Bot }[] = [
  { id: 'supervisor', label: '监督者', desc: 'AI监督分派+整合', icon: Bot },
  { id: 'pipeline', label: '流水线', desc: 'Agent按序执行', icon: GitBranch },
  { id: 'direct', label: '直接', desc: '@指定单个Agent', icon: MessageCircle },
];

export function ModeSelector() {
  const { mode, setMode, isRunning } = useChatStore();

  return (
    <div className="space-y-1">
      <p className="text-[11px] text-gray-500 uppercase tracking-wider mb-2 px-1">协作模式</p>
      {modes.map((m) => {
        const Icon = m.icon;
        const active = mode === m.id;
        return (
          <button
            key={m.id}
            onClick={() => setMode(m.id)}
            disabled={isRunning}
            className={`w-full flex items-center gap-2 px-3 py-2 rounded-lg text-sm transition-all ${
              active
                ? 'bg-purple-600/20 border border-purple-500/30 text-purple-300'
                : 'text-gray-400 hover:bg-bg-tertiary/50 border border-transparent'
            } disabled:opacity-50`}
          >
            <Icon size={15} />
            <div className="text-left">
              <div className="font-medium text-xs">{m.label}</div>
              <div className="text-[10px] opacity-60">{m.desc}</div>
            </div>
          </button>
        );
      })}
    </div>
  );
}
