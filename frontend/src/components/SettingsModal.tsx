import { useState } from 'react';
import { useChatStore } from '../stores/chatStore';
import { X, Save, RotateCcw, Eye, EyeOff } from 'lucide-react';
import type { AgentConfig } from '../types';

export function SettingsModal() {
  const { settingsOpen, setSettingsOpen, agents, updateAgent } = useChatStore();
  const [editingAgent, setEditingAgent] = useState<string | null>(null);
  const [formData, setFormData] = useState<Record<string, string>>({});

  if (!settingsOpen) return null;

  const startEdit = (agent: AgentConfig) => {
    setEditingAgent(agent.id);
    setFormData({
      api_key: '',
      base_url: agent.base_url,
      model: agent.model,
    });
  };

  const cancelEdit = () => {
    setEditingAgent(null);
    setFormData({});
  };

  const saveAgent = async (agentId: string) => {
    const agent = agents.find((a) => a.id === agentId);
    if (!agent) return;

    const body = {
      id: agent.id,
      name: agent.name,
      role: agent.role,
      api_key: formData.api_key || '',
      base_url: formData.base_url || agent.base_url,
      model: formData.model || agent.model,
      color: agent.color,
      enabled: agent.enabled,
      system_prompt: agent.system_prompt || '',
    };

    await fetch('/api/agents', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    });

    updateAgent(agentId, { has_key: !!formData.api_key });
    setEditingAgent(null);
    setFormData({});
  };

  const resetDefaults = async () => {
    if (!confirm('确定重置为默认配置？所有API Key将被清除。')) return;
    await fetch('/api/agents/defaults');
    window.location.reload();
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm">
      <div className="bg-bg-secondary border border-bg-border rounded-2xl w-full max-w-lg max-h-[80vh] overflow-hidden shadow-2xl">
        {/* Header */}
        <div className="flex items-center justify-between px-6 py-4 border-b border-bg-border">
          <h2 className="text-lg font-semibold">⚙️ Agent 配置</h2>
          <button
            onClick={() => setSettingsOpen(false)}
            className="p-1 rounded hover:bg-bg-tertiary text-gray-400"
          >
            <X size={20} />
          </button>
        </div>

        {/* Content */}
        <div className="px-6 py-4 space-y-4 overflow-y-auto max-h-[60vh]">
          {agents.map((agent) => (
            <div
              key={agent.id}
              className="bg-bg-tertiary rounded-xl p-4 border border-bg-border"
            >
              <div className="flex items-center justify-between mb-3">
                <div className="flex items-center gap-3">
                  <div
                    className="w-10 h-10 rounded-lg flex items-center justify-center text-white font-bold"
                    style={{ backgroundColor: agent.color }}
                  >
                    {agent.name[0]}
                  </div>
                  <div>
                    <div className="font-medium text-sm">{agent.name}</div>
                    <div className="text-xs text-gray-500">{agent.role}</div>
                  </div>
                </div>
                <div className="flex items-center gap-2">
                  {agent.has_key && (
                    <span className="w-2 h-2 rounded-full bg-green-400" title="已配置API Key" />
                  )}
                  <button
                    onClick={() => updateAgent(agent.id, { enabled: !agent.enabled })}
                    className={`p-1 rounded ${
                      agent.enabled ? 'text-green-400' : 'text-gray-600'
                    }`}
                    title={agent.enabled ? '已启用' : '已禁用'}
                  >
                    {agent.enabled ? <Eye size={14} /> : <EyeOff size={14} />}
                  </button>
                </div>
              </div>

              {editingAgent === agent.id ? (
                <div className="space-y-3 animate-fade-in">
                  <input
                    type="password"
                    placeholder="API Key"
                    value={formData.api_key || ''}
                    onChange={(e) => setFormData({ ...formData, api_key: e.target.value })}
                    className="w-full bg-bg-primary border border-bg-border rounded-lg px-3 py-2 text-sm
                               text-gray-200 focus:outline-none focus:border-purple-500/50"
                  />
                  <input
                    placeholder="Base URL"
                    value={formData.base_url || ''}
                    onChange={(e) => setFormData({ ...formData, base_url: e.target.value })}
                    className="w-full bg-bg-primary border border-bg-border rounded-lg px-3 py-2 text-sm
                               text-gray-200 focus:outline-none focus:border-purple-500/50"
                  />
                  <input
                    placeholder="Model"
                    value={formData.model || ''}
                    onChange={(e) => setFormData({ ...formData, model: e.target.value })}
                    className="w-full bg-bg-primary border border-bg-border rounded-lg px-3 py-2 text-sm
                               text-gray-200 focus:outline-none focus:border-purple-500/50"
                  />
                  <div className="flex gap-2">
                    <button
                      onClick={() => saveAgent(agent.id)}
                      className="flex items-center gap-1 px-3 py-1.5 rounded-lg bg-purple-600 text-white text-xs
                                 hover:bg-purple-500 transition-colors"
                    >
                      <Save size={12} /> 保存
                    </button>
                    <button
                      onClick={cancelEdit}
                      className="px-3 py-1.5 rounded-lg bg-bg-primary text-gray-400 text-xs
                                 hover:text-white transition-colors"
                    >
                      取消
                    </button>
                  </div>
                </div>
              ) : (
                <div className="text-xs text-gray-500 space-y-1">
                  <div>API: {agent.has_key ? `已配置 (${agent.api_key_preview})` : '❌ 未配置'}</div>
                  <div className="truncate">URL: {agent.base_url}</div>
                  <div>模型: {agent.model}</div>
                  <button
                    onClick={() => startEdit(agent)}
                    className="mt-2 text-purple-400 hover:text-purple-300 transition-colors"
                  >
                    编辑配置 →
                  </button>
                </div>
              )}
            </div>
          ))}
        </div>

        {/* Footer */}
        <div className="px-6 py-3 border-t border-bg-border flex justify-between">
          <button
            onClick={resetDefaults}
            className="flex items-center gap-1 text-xs text-gray-500 hover:text-red-400 transition-colors"
          >
            <RotateCcw size={12} /> 重置默认
          </button>
          <button
            onClick={() => setSettingsOpen(false)}
            className="px-4 py-1.5 rounded-lg bg-bg-tertiary text-sm text-gray-300 hover:bg-bg-border transition-colors"
          >
            关闭
          </button>
        </div>
      </div>
    </div>
  );
}
