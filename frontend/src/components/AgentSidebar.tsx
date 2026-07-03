import { MessageSquare, Plus, Trash2 } from 'lucide-react';
import type { Conversation } from '../types';

interface Props {
  conversations: Conversation[];
  currentConvId: string | null;
  onSelect: (id: string) => void;
  onNew: () => void;
}

export function AgentSidebar({ conversations, currentConvId, onSelect, onNew }: Props) {
  const handleDelete = async (e: React.MouseEvent, convId: string) => {
    e.stopPropagation();
    if (!confirm('确定删除此对话？')) return;
    await fetch(`/api/conversations/${convId}`, { method: 'DELETE' });
    window.location.reload();
  };

  return (
    <div className="flex-1 overflow-y-auto p-2">
      <button
        onClick={onNew}
        className="w-full flex items-center gap-2 px-3 py-2 rounded-lg border border-bg-border
                   text-sm text-gray-300 hover:bg-bg-tertiary transition-colors mb-2"
      >
        <Plus size={16} />
        新建对话
      </button>

      {conversations.map((conv) => (
        <div
          key={conv.id}
          onClick={() => onSelect(conv.id)}
          className={`group flex items-center gap-2 px-3 py-2 rounded-lg cursor-pointer
                      transition-colors text-sm ${
                        conv.id === currentConvId
                          ? 'bg-bg-tertiary text-white'
                          : 'text-gray-400 hover:bg-bg-tertiary/50 hover:text-gray-200'
                      }`}
        >
          <MessageSquare size={14} className="flex-shrink-0" />
          <span className="truncate flex-1">{conv.title}</span>
          <span className="text-[10px] text-gray-600 uppercase bg-bg-primary px-1.5 py-0.5 rounded">
            {conv.mode === 'supervisor' ? '监督' : conv.mode === 'pipeline' ? '流水线' : '直接'}
          </span>
          <button
            onClick={(e) => handleDelete(e, conv.id)}
            className="opacity-0 group-hover:opacity-100 p-0.5 hover:text-red-400 transition-all"
          >
            <Trash2 size={13} />
          </button>
        </div>
      ))}

      {conversations.length === 0 && (
        <p className="text-xs text-gray-600 text-center mt-8">暂无对话，点击上方按钮创建</p>
      )}
    </div>
  );
}
