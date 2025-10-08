import { POST } from '@/app/api/chat/route';

describe('POST /api/chat', () => {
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
});

