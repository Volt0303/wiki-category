'use client';

import { useChat } from '@ai-sdk/react';
import type { ChatTransport, UIMessage, UIMessageChunk } from 'ai';
import { useState, useEffect } from 'react';
import { 
  Conversation, 
  ConversationContent,
  ConversationScrollButton 
} from '@/components/ai-elements/conversation';
import { 
  Message, 
  MessageContent, 
  MessageAvatar 
} from '@/components/ai-elements/message';
import { Response } from '@/components/ai-elements/response';
import { Loader } from '@/components/ai-elements/loader';
import { Textarea } from '@/components/ui/textarea';
import { Button } from '@/components/ui/button';
import { Send } from 'lucide-react';

// カスタムOpenAI SSE Transport
class OpenAISSETransport implements ChatTransport<UIMessage> {
  private api: string;
  private currentMessageId: string | null = null;

  constructor({ api }: { api: string }) {
    this.api = api;
  }

  async sendMessages({ messages }: { messages: UIMessage[] }): Promise<ReadableStream<UIMessageChunk>> {
    const response = await fetch(this.api, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ messages }),
    });

    if (!response.ok || !response.body) {
      throw new Error(`Failed to fetch: ${response.status}`);
    }

    const reader = response.body.getReader();
    const decoder = new TextDecoder();
    this.currentMessageId = null;
    
    return new ReadableStream<UIMessageChunk>({
      async start(controller) {
        let buffer = '';
        let isClosed = false;
        let messageId: string | null = null;

        const closeStream = () => {
          if (!isClosed) {
            isClosed = true;
            try {
              controller.close();
            } catch {
              // Already closed, ignore
            }
          }
        };

        const enqueueChunk = (chunk: UIMessageChunk) => {
          if (!isClosed) {
            try {
              controller.enqueue(chunk);
            } catch {
              // Stream already closed
              isClosed = true;
            }
          }
        };

        try {
          let hasStarted = false;
          
          while (true) {
            const { done, value } = await reader.read();
            if (done) break;

            buffer += decoder.decode(value, { stream: true });
            const lines = buffer.split('\n');
            buffer = lines.pop() || '';

            for (const line of lines) {
              if (isClosed) break;
              
              if (line.startsWith('data: ')) {
                const data = line.slice(6).trim();
                
                if (data === '[DONE]') {
                  closeStream();
                  return;
                }

                if (!data) continue;

                try {
                  const parsed = JSON.parse(data);
                  
                  // メッセージIDを取得（最初の1回だけ）
                  if (!messageId && parsed.id) {
                    messageId = parsed.id as string;
                    // 最初のチャンクで text-start を送信
                    if (!hasStarted) {
                      hasStarted = true;
                      console.log('Sending text-start for messageId:', messageId);
                      enqueueChunk({
                        type: 'text-start',
                        id: messageId,
                      });
                    }
                  }
                  
                  const finishReason = parsed.choices?.[0]?.finish_reason;
                  
                  // finish_reason が 'stop' の場合は text-end を送信して終了
                  if (finishReason === 'stop') {
                    if (messageId) {
                      console.log('Sending text-end for messageId:', messageId);
                      enqueueChunk({
                        type: 'text-end',
                        id: messageId,
                      });
                    }
                    closeStream();
                    return;
                  }
                  
                  // contentがある場合のみenqueue
                  const content = parsed.choices?.[0]?.delta?.content;
                  if (content && messageId) {
                    console.log('Enqueueing content:', content);
                    const chunk = {
                      type: 'text-delta' as const,
                      delta: content,
                      id: messageId,
                    };
                    console.log('Chunk to enqueue:', chunk);
                    enqueueChunk(chunk);
                  } else if (content && !messageId) {
                    console.error('Content exists but no messageId!', { content, parsed });
                  }
                } catch (e) {
                  console.error('Failed to parse SSE data:', data, e);
                }
              }
            }
          }
          closeStream();
        } catch (error) {
          console.error('Transport error:', error);
          if (!isClosed) {
            isClosed = true;
            try {
              controller.error(error);
            } catch {
              // Already closed
            }
          }
        }
      },
    });
  }

  async reconnectToStream(): Promise<ReadableStream<UIMessageChunk> | null> {
    return null;
  }
}

export default function ChatPage() {
  const [input, setInput] = useState('');
  const { messages, sendMessage, status, error } = useChat({
    transport: new OpenAISSETransport({
      api: '/api/chat',
    }),
  });

  const isLoading = status === 'submitted' || status === 'streaming';

  // デバッグログ
  useEffect(() => {
    console.log('Messages updated:', messages);
    console.log('Messages count:', messages.length);
    messages.forEach((msg, idx) => {
      console.log(`Message ${idx}:`, {
        role: msg.role,
        parts: msg.parts,
        id: msg.id
      });
    });
    console.log('Status:', status);
    if (error) {
      console.error('useChat error:', error);
    }
  }, [messages, status, error]);

  return (
    <div className="flex h-screen flex-col max-w-4xl mx-auto">
      {/* ヘッダー */}
      <div className="border-b p-4">
        <h1 className="text-xl font-semibold">シンプルな世界史チャットボット</h1>
        <p className="text-sm text-muted-foreground">世界史に関する質問をしてください</p>
      </div>

      {/* メッセージ表示エリア */}
      <Conversation className="flex-1">
        <ConversationContent>
          {messages.length === 0 ? (
            <div className="flex items-center justify-center h-full">
              <div className="text-center space-y-3">
                <div className="text-4xl">💬</div>
                <h2 className="text-lg font-medium">会話を始めましょう</h2>
                <p className="text-sm text-muted-foreground">
                  世界の歴史に関する質問をしてください
                </p>
              </div>
            </div>
          ) : (
            messages.map((message) => {
              // UIMessageのparts配列からテキストを抽出
              const parts = message.parts || [];
              const textParts = parts.filter(p => p && p.type === 'text');
              const textContent = textParts
                .map(p => {
                  const textPart = p as { type: string; text?: string };
                  return textPart.text || '';
                })
                .join('');

              // 空のメッセージはスキップ
              if (!textContent && message.role === 'assistant') {
                return null;
              }

              return (
                <Message key={message.id} from={message.role}>
                  <MessageContent className="prose prose-sm dark:prose-invert max-w-none">
                    {message.role === 'assistant' ? (
                      <Response>{textContent}</Response>
                    ) : (
                      <div className="whitespace-pre-wrap">{textContent}</div>
                    )}
                  </MessageContent>
                  <MessageAvatar 
                    src=""
                    name={message.role === 'user' ? 'You' : 'AI'}
                  />
                </Message>
              );
            })
          )}

          {/* APIリクエスト中（ストリーミング開始前）のローダー */}
          {status === 'submitted' && (
            <Message from="assistant">
              <MessageContent>
                <Loader />
              </MessageContent>
              <MessageAvatar src="" name="AI" />
            </Message>
          )}
        </ConversationContent>
        <ConversationScrollButton />
      </Conversation>
      
      {/* 入力フォーム */}
      <form 
        onSubmit={(e) => {
          e.preventDefault();
          if (input.trim()) {
            sendMessage({ text: input });
            setInput('');
          }
        }} 
        className="p-4 border-t bg-background"
      >
        <div className="flex gap-2">
          <Textarea
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="メッセージを入力..."
            disabled={isLoading}
            className="flex-1 min-h-[60px] max-h-[200px]"
            rows={2}
            onKeyDown={(e) => {
              if (e.key === 'Enter' && !e.shiftKey) {
                e.preventDefault();
                if (input.trim()) {
                  sendMessage({ text: input });
                  setInput('');
                }
              }
            }}
          />
          <Button 
            type="submit" 
            disabled={isLoading || !input.trim()}
            size="icon"
            className="self-end"
          >
            <Send className="h-4 w-4" />
          </Button>
        </div>
        <p className="text-xs text-muted-foreground mt-2">
          Enterで送信、Shift+Enterで改行。リロードすると履歴は消えます。
        </p>
      </form>
    </div>
  );
}