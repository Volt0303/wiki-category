import { POST } from '@/app/api/chat/route';

// fetchのモック
const mockFetch = jest.fn();
global.fetch = mockFetch;

describe('POST /api/chat', () => {
  beforeEach(() => {
    mockFetch.mockClear();
  });
  it('空のmessagesで400エラーを返す', async () => {
    const request = new Request('http://localhost:3000/api/chat', {
      method: 'POST',
      body: JSON.stringify({ messages: [] }),
    });

    const response = await POST(request);

    expect(response.status).toBe(400);
    const text = await response.text();
    expect(text).toBe('No messages provided');
  });

  it('messagesがnullで400エラーを返す', async () => {
    const request = new Request('http://localhost:3000/api/chat', {
      method: 'POST',
      body: JSON.stringify({ messages: null }),
    });

    const response = await POST(request);

    expect(response.status).toBe(400);
  });

  it('messagesがundefinedで400エラーを返す', async () => {
    const request = new Request('http://localhost:3000/api/chat', {
      method: 'POST',
      body: JSON.stringify({}),
    });

    const response = await POST(request);

    expect(response.status).toBe(400);
  });

  describe('履歴制限機能', () => {
    beforeEach(() => {
      // 外部APIのモックレスポンス（ストリーミング）
      const mockStream = new ReadableStream({
        start(controller) {
          controller.enqueue(new TextEncoder().encode('data: {"id":"test","choices":[{"delta":{"content":"test"},"finish_reason":null}]}\n\n'));
          controller.enqueue(new TextEncoder().encode('data: [DONE]\n\n'));
          controller.close();
        },
      });

      mockFetch.mockResolvedValue({
        ok: true,
        body: mockStream,
      });
    });

    it('履歴が6件以下の場合、全ての履歴を送信する', async () => {
      const messages = [
        { role: 'user', parts: [{ type: 'text', text: '質問1' }] },
        { role: 'assistant', parts: [{ type: 'text', text: '回答1' }] },
        { role: 'user', parts: [{ type: 'text', text: '質問2' }] },
        { role: 'assistant', parts: [{ type: 'text', text: '回答2' }] },
        { role: 'user', parts: [{ type: 'text', text: '質問3' }] },
      ];

      const request = new Request('http://localhost:3000/api/chat', {
        method: 'POST',
        body: JSON.stringify({ messages }),
      });

      await POST(request);

      // fetchが呼ばれたことを確認
      expect(mockFetch).toHaveBeenCalledTimes(1);
      
      // fetchに渡された引数を確認
      const fetchCall = mockFetch.mock.calls[0];
      const fetchBody = JSON.parse(fetchCall[1].body);

      // 最後のメッセージがqueryになっている
      expect(fetchBody.query).toBe('質問3');
      
      // 残り4件が履歴になっている
      expect(fetchBody.history).toHaveLength(4);
      expect(fetchBody.history[0].content).toBe('質問1');
      expect(fetchBody.history[1].content).toBe('回答1');
      expect(fetchBody.history[2].content).toBe('質問2');
      expect(fetchBody.history[3].content).toBe('回答2');
    });

    it('履歴が6件を超える場合、直近6件のみを送信する（デフォルト）', async () => {
      const messages = [
        { role: 'user', parts: [{ type: 'text', text: '質問1' }] },
        { role: 'assistant', parts: [{ type: 'text', text: '回答1' }] },
        { role: 'user', parts: [{ type: 'text', text: '質問2' }] },
        { role: 'assistant', parts: [{ type: 'text', text: '回答2' }] },
        { role: 'user', parts: [{ type: 'text', text: '質問3' }] },
        { role: 'assistant', parts: [{ type: 'text', text: '回答3' }] },
        { role: 'user', parts: [{ type: 'text', text: '質問4' }] },
        { role: 'assistant', parts: [{ type: 'text', text: '回答4' }] },
        { role: 'user', parts: [{ type: 'text', text: '質問5' }] },
      ];

      const request = new Request('http://localhost:3000/api/chat', {
        method: 'POST',
        body: JSON.stringify({ messages }),
      });

      await POST(request);

      // fetchに渡された引数を確認
      const fetchCall = mockFetch.mock.calls[0];
      const fetchBody = JSON.parse(fetchCall[1].body);

      // 最後のメッセージがqueryになっている
      expect(fetchBody.query).toBe('質問5');
      
      // 直近6件のみが履歴になっている（質問1と回答1は除外される）
      expect(fetchBody.history).toHaveLength(6);
      expect(fetchBody.history[0].content).toBe('質問2');
      expect(fetchBody.history[1].content).toBe('回答2');
      expect(fetchBody.history[2].content).toBe('質問3');
      expect(fetchBody.history[3].content).toBe('回答3');
      expect(fetchBody.history[4].content).toBe('質問4');
      expect(fetchBody.history[5].content).toBe('回答4');
    });

    it('環境変数MAX_CHAT_HISTORYで履歴件数を制御できる', async () => {
      // 環境変数を一時的に設定
      const originalEnv = process.env.MAX_CHAT_HISTORY;
      process.env.MAX_CHAT_HISTORY = '2';

      const messages = [
        { role: 'user', parts: [{ type: 'text', text: '質問1' }] },
        { role: 'assistant', parts: [{ type: 'text', text: '回答1' }] },
        { role: 'user', parts: [{ type: 'text', text: '質問2' }] },
        { role: 'assistant', parts: [{ type: 'text', text: '回答2' }] },
        { role: 'user', parts: [{ type: 'text', text: '質問3' }] },
      ];

      const request = new Request('http://localhost:3000/api/chat', {
        method: 'POST',
        body: JSON.stringify({ messages }),
      });

      await POST(request);

      // fetchに渡された引数を確認
      const fetchCall = mockFetch.mock.calls[0];
      const fetchBody = JSON.parse(fetchCall[1].body);

      // 直近2件のみが履歴になっている
      expect(fetchBody.history).toHaveLength(2);
      expect(fetchBody.history[0].content).toBe('質問2');
      expect(fetchBody.history[1].content).toBe('回答2');

      // 環境変数を元に戻す
      if (originalEnv !== undefined) {
        process.env.MAX_CHAT_HISTORY = originalEnv;
      } else {
        delete process.env.MAX_CHAT_HISTORY;
      }
    });
  });
});

