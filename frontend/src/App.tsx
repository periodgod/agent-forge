import { useEffect, useRef } from 'react';
import { useChatStore } from './stores/chatStore';
import { useWebSocket } from './hooks/useWebSocket';
import { AgentSidebar } from './components/AgentSidebar';
import { ChatView } from './components/ChatView';
import { InputArea } from './components/InputArea';
import { SettingsModal } from './components/SettingsModal';
import { ModeSelector } from './components/ModeSelector';
import { Sparkles, Settings, PanelLeftClose, PanelLeft } from 'lucide-react';

export default function App() {
  const {
    currentConvId,
    conversations,
    setConversations,
    setCurrentConv,
    createConversation,
    setMessages,
    agents,
    setAgents,
    setSettingsOpen,
    sidebarCollapsed,
    setSidebarCollapsed,
  } = useChatStore();

  const { connect, sendMessage } = useWebSocket();
  const initialized = useRef(false);

  // 初始化：加载Agent和对话列表
  useEffect(() => {
    if (initialized.current) return;
    initialized.current = true;

    async function init() {
      try {
        // 加载Agent
        const agentRes = await fetch('/api/agents');
        const agentData = await agentRes.json();
        setAgents(agentData);

        // 加载对话列表
        const convRes = await fetch('/api/conversations');
        const convData = await convRes.json();

        if (convData.length > 0) {
          setConversations(convData);
          const lastConv = convData[0];
          setCurrentConv(lastConv.id);
          connect(lastConv.id);

          // 加载消息
          const msgRes = await fetch(`/api/conversations/${lastConv.id}/messages`);
          const msgData = await msgRes.json();
          setMessages(msgData);
        } else {
          // 创建默认对话
          const newConvRes = await fetch('/api/conversations', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ title: '新对话', mode: 'supervisor' }),
          });
          const newConv = await newConvRes.json();
          createConversation(newConv);
          connect(newConv.id);
        }
      } catch (err) {
        console.error('初始化失败:', err);
      }
    }
    init();
  }, []);

  // 切换对话
  const handleSelectConv = async (convId: string) => {
    setCurrentConv(convId);
    connect(convId);
    try {
      const res = await fetch(`/api/conversations/${convId}/messages`);
      const data = await res.json();
      setMessages(data);
    } catch (e) {
      console.error(e);
    }
  };

  // 新建对话
  const handleNewConv = async () => {
    const res = await fetch('/api/conversations', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ title: '新对话', mode: 'supervisor' }),
    });
    const conv = await res.json();
    createConversation(conv);
    setMessages([]);
    connect(conv.id);
  };

  return (
    <div className="h-screen flex bg-bg-primary">
      {/* 左侧边栏 */}
      <aside
        className={`${
          sidebarCollapsed ? 'w-0 overflow-hidden' : 'w-64'
        } transition-all duration-200 border-r border-bg-border bg-bg-secondary flex flex-col flex-shrink-0`}
      >
        <div className="p-4 border-b border-bg-border">
          <h1 className="text-lg font-bold flex items-center gap-2">
            <Sparkles size={20} className="text-purple-400" />
            Agent Forge
          </h1>
          <p className="text-xs text-gray-500 mt-1">多Agent协作工作室</p>
        </div>

        <AgentSidebar
          conversations={conversations}
          currentConvId={currentConvId}
          onSelect={handleSelectConv}
          onNew={handleNewConv}
        />

        <div className="p-3 border-t border-bg-border mt-auto">
          <ModeSelector />
        </div>
      </aside>

      {/* 主内容区 */}
      <main className="flex-1 flex flex-col min-w-0">
        {/* 顶部栏 */}
        <header className="h-12 border-b border-bg-border flex items-center justify-between px-4 bg-bg-secondary flex-shrink-0">
          <button
            onClick={() => setSidebarCollapsed(!sidebarCollapsed)}
            className="p-1.5 rounded hover:bg-bg-tertiary text-gray-400 transition-colors"
          >
            {sidebarCollapsed ? <PanelLeft size={18} /> : <PanelLeftClose size={18} />}
          </button>

          <div className="flex items-center gap-3">
            {/* Agent状态点 */}
            {agents.filter((a) => a.enabled && a.has_key).map((a) => (
              <div key={a.id} className="flex items-center gap-1.5 text-xs text-gray-400">
                <span
                  className="w-2 h-2 rounded-full"
                  style={{ backgroundColor: a.color }}
                />
                {a.name}
              </div>
            ))}
            <button
              onClick={() => setSettingsOpen(true)}
              className="p-1.5 rounded hover:bg-bg-tertiary text-gray-400 transition-colors"
              title="设置"
            >
              <Settings size={18} />
            </button>
          </div>
        </header>

        {/* 对话区 */}
        <ChatView />

        {/* 输入区 */}
        <InputArea onSend={sendMessage} />
      </main>

      {/* 设置弹窗 */}
      <SettingsModal />
    </div>
  );
}
