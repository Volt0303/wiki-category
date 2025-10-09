import { convertToModelMessages } from 'ai';
import { ChatRequest, ChatMessage } from '@/lib/api/historyChatbotAPI.schemas';

export const maxDuration = 30;

export async function POST(req: Request) {
  try {
    const { messages } = await req.json();
    
    // メッセージ配列のバリデーション
    if (!messages || !Array.isArray(messages) || messages.length === 0) {
      return new Response('No messages provided', { status: 400 });
    }

    // UIMessage → ModelMessage に変換
    const modelMessages = convertToModelMessages(messages);
    
    // content配列からテキストを抽出する関数
    const extractText = (content: string | Array<{ type: string; text?: string }>): string => {
      if (typeof content === 'string') return content;
      if (Array.isArray(content)) {
        const textPart = content.find((part: { type: string; text?: string }) => part.type === 'text');
        return textPart?.text || '';
      }
      return '';
    };

    // 履歴とクエリを分離
    const MAX_HISTORY_COUNT = parseInt(process.env.MAX_CHAT_HISTORY || '6', 10);
    const allHistory: ChatMessage[] = modelMessages.slice(0, -1).map((m) => ({
      role: m.role,
      content: extractText(m.content)
    }));
    
    // 直近N件のみに制限
    const history: ChatMessage[] = allHistory.length > MAX_HISTORY_COUNT 
      ? allHistory.slice(-MAX_HISTORY_COUNT) 
      : allHistory;
    
    const lastMessage = modelMessages[modelMessages.length - 1];
    const chatRequest: ChatRequest = {
      query: extractText(lastMessage.content),
      history: history.length > 0 ? history : [],
    };
    
    console.log('Sending to external API:', JSON.stringify(chatRequest, null, 2));
    
    // 外部APIにPOSTしてストリームを直接プロキシ
    const response = await fetch(
      'http://host.docker.internal:8080/api/v1/chat/stream',
      {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(chatRequest),
        cache: 'no-store',
      }
    );

    if (!response.ok) {
      throw new Error(`External API error: ${response.status}`);
    }

    // OpenAI互換のSSEストリームをそのまま返す
    return new Response(response.body, {
      headers: {
        'Content-Type': 'text/event-stream',
        'Cache-Control': 'no-cache',
        'Connection': 'keep-alive',
      },
    });
  } catch (error) {
    console.error('Chat API error:', error);
    return new Response(
      JSON.stringify({ error: 'Internal server error' }), 
      { status: 500, headers: { 'Content-Type': 'application/json' } }
    );
  }
}

