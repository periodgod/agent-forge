import { useEffect, useRef, useCallback } from 'react';
import { useChatStore } from '../stores/chatStore';
import type { WSEvent, Message } from '../types';

const WS_BASE = `ws://${window.location.hostname}:8000/ws`;

export function useWebSocket() {
  const wsRef = useRef<WebSocket | null>(null);
  const reconnectTimerRef = useRef<number | null>(null);

  const {
    currentConvId,
    addMessage,
    setIsRunning,
    initStream,
    appendToken,
    finishStream,
    clearStreams,
  } = useChatStore();

  const connect = useCallback(
    (convId: string) => {
      if (wsRef.current?.readyState === WebSocket.OPEN) {
        wsRef.current.close();
      }

      const ws = new WebSocket(`${WS_BASE}/${convId}`);
      wsRef.current = ws;

      ws.onopen = () => {
        console.log('[WS] Connected:', convId);
      };

      ws.onmessage = (evt) => {
        const event: WSEvent = JSON.parse(evt.data);
        handleEvent(event);
      };

      ws.onclose = () => {
        console.log('[WS] Disconnected');
        // 自动重连
        reconnectTimerRef.current = window.setTimeout(() => {
          if (currentConvId) connect(currentConvId);
        }, 3000);
      };

      ws.onerror = (err) => {
        console.error('[WS] Error:', err);
      };
    },
    [currentConvId]
  );

  const handleEvent = useCallback((event: WSEvent) => {
    switch (event.type) {
      case 'agent_start':
        initStream(
          event.agent_id!,
          event.agent_name!,
          // 从agents中取颜色（fallback）
          '#6366f1',
          event.phase || 'executing'
        );
        setIsRunning(true);
        break;

      case 'stream_token':
        if (event.agent_id && event.content) {
          appendToken(event.agent_id, event.content);
        }
        break;

      case 'agent_done':
        if (event.agent_id) {
          finishStream(event.agent_id);
          // 保存为正式消息
          if (event.full_content) {
            addMessage({
              id: Date.now().toString() + '_' + event.agent_id,
              role: 'assistant',
              agent_id: event.agent_id,
              agent_name: event.agent_name,
              content: event.full_content,
            });
          }
        }
        break;

      case 'error':
        console.error('[WS Error]', event.content);
        addMessage({
          id: Date.now().toString(),
          role: 'system',
          content: `❌ ${event.content}`,
        });
        break;

      case 'done':
        setIsRunning(false);
        clearStreams();
        break;
    }
  }, []);

  const sendMessage = useCallback(
    (content: string, mode: string) => {
      if (!wsRef.current || wsRef.current.readyState !== WebSocket.OPEN) {
        // 重连后发送
        if (currentConvId) {
          connect(currentConvId);
          setTimeout(() => sendMessage(content, mode), 500);
        }
        return;
      }
      // 添加用户消息到本地
      addMessage({
        id: Date.now().toString(),
        role: 'user',
        content,
      });
      wsRef.current.send(JSON.stringify({ type: 'send', content, mode }));
    },
    [currentConvId]
  );

  const disconnect = useCallback(() => {
    if (reconnectTimerRef.current) {
      clearTimeout(reconnectTimerRef.current);
    }
    wsRef.current?.close();
    wsRef.current = null;
  }, []);

  useEffect(() => {
    return () => disconnect();
  }, []);

  return { connect, disconnect, sendMessage };
}
