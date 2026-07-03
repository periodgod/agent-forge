import { useChatStore } from '../stores/chatStore';
import { CheckCircle2, Loader2, Circle } from 'lucide-react';

export function PipelineView() {
  const { streams, isRunning } = useChatStore();
  const entries = Object.values(streams);

  if (entries.length === 0) return null;

  // 按阶段分组
  const phases = new Map<string, typeof entries>();
  for (const entry of entries) {
    const phase = entry.phase || 'executing';
    if (!phases.has(phase)) phases.set(phase, []);
    phases.get(phase)!.push(entry);
  }

  const phaseLabels: Record<string, string> = {
    planning: '📋 任务规划',
    executing: '🔧 并行执行',
    integrating: '🔗 整合输出',
    direct: '💬 直接对话',
  };

  const phaseOrder = ['planning', 'executing', 'integrating'];

  return (
    <div className="max-w-4xl mx-auto mb-6">
      <div className="bg-bg-secondary border border-bg-border rounded-xl p-4">
        <div className="flex items-center gap-1">
          {phaseOrder.map((phase, i) => {
            const phaseEntries = phases.get(phase) || [];
            const hasStarted = phaseEntries.length > 0;
            const allDone = phaseEntries.every((e) => e.isDone);
            const hasStreaming = phaseEntries.some((e) => e.isStreaming);

            return (
              <div key={phase} className="flex items-center flex-1">
                {/* 连接线 */}
                {i > 0 && (
                  <div
                    className={`flex-1 h-0.5 mx-1 ${
                      hasStarted ? 'bg-purple-500' : 'bg-bg-border'
                    }`}
                  />
                )}

                {/* 阶段节点 */}
                <div className="flex flex-col items-center">
                  {allDone ? (
                    <CheckCircle2 size={16} className="text-green-400" />
                  ) : hasStreaming ? (
                    <Loader2 size={16} className="animate-spin text-purple-400" />
                  ) : hasStarted ? (
                    <CheckCircle2 size={16} className="text-green-400" />
                  ) : (
                    <Circle size={16} className="text-gray-600" />
                  )}
                  <span
                    className={`text-[10px] mt-1 whitespace-nowrap ${
                      hasStreaming
                        ? 'text-purple-400'
                        : allDone
                        ? 'text-green-400'
                        : 'text-gray-600'
                    }`}
                  >
                    {phaseLabels[phase] || phase}
                  </span>

                  {/* Agent标签 */}
                  <div className="flex gap-1 mt-1">
                    {phaseEntries.map((e) => (
                      <span
                        key={e.agentId}
                        className="text-[9px] px-1 py-0.5 rounded"
                        style={{
                          backgroundColor: e.color + '20',
                          color: e.color,
                        }}
                      >
                        {e.agentName}
                      </span>
                    ))}
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
}
