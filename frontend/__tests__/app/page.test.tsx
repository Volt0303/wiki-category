import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import ChatPage from '@/app/page';
import { useChat } from '@ai-sdk/react';

// useChatのモック
jest.mock('@ai-sdk/react', () => ({
  useChat: jest.fn(),
}));

// ai-elementsコンポーネントのモック
jest.mock('@/components/ai-elements/conversation', () => ({
  Conversation: ({ children, className }: any) => (
    <div data-testid="conversation" className={className}>
      {children}
    </div>
  ),
  ConversationContent: ({ children }: any) => (
    <div data-testid="conversation-content">{children}</div>
  ),
  ConversationScrollButton: () => <button data-testid="scroll-button">Scroll</button>,
}));

jest.mock('@/components/ai-elements/message', () => ({
  Message: ({ children, from }: any) => (
    <div data-testid={`message-${from}`}>{children}</div>
  ),
  MessageContent: ({ children, className }: any) => (
    <div data-testid="message-content" className={className}>
      {children}
    </div>
  ),
  MessageAvatar: ({ name }: any) => <div data-testid="avatar">{name}</div>,
}));

jest.mock('@/components/ai-elements/response', () => ({
  Response: ({ children }: any) => <div data-testid="response">{children}</div>,
}));

describe('ChatPage', () => {
  const mockSendMessage = jest.fn();
  const mockUseChat = {
    messages: [],
    sendMessage: mockSendMessage,
    status: 'idle' as const,
    error: undefined,
  };

  beforeEach(() => {
    mockSendMessage.mockClear();
    (useChat as jest.Mock).mockReturnValue(mockUseChat);
  });

  afterEach(() => {
    jest.clearAllMocks();
  });

  it('初期状態で空のメッセージ状態が表示される', () => {
    render(<ChatPage />);

    expect(screen.getByText('会話を始めましょう')).toBeInTheDocument();
    expect(screen.getByText('世界の歴史に関する質問をしてください')).toBeInTheDocument();
  });

  it('入力フォームとボタンが表示される', () => {
    render(<ChatPage />);

    const textarea = screen.getByPlaceholderText('メッセージを入力...');
    const button = screen.getByRole('button', { name: '' }); // Sendアイコンのみなのでnameは空

    expect(textarea).toBeInTheDocument();
    expect(button).toBeInTheDocument();
  });

  it('メッセージが正しく表示される', () => {
    (useChat as jest.Mock).mockReturnValue({
      ...mockUseChat,
      messages: [
        { id: '1', role: 'user', parts: [{ type: 'text', text: '織田信長について教えて' }] },
        { id: '2', role: 'assistant', parts: [{ type: 'text', text: '織田信長は戦国時代の武将です' }] },
      ],
    });

    render(<ChatPage />);

    expect(screen.getByText('織田信長について教えて')).toBeInTheDocument();
    expect(screen.getByText('織田信長は戦国時代の武将です')).toBeInTheDocument();
  });

  it('ユーザーメッセージとアシスタントメッセージが区別される', () => {
    (useChat as jest.Mock).mockReturnValue({
      ...mockUseChat,
      messages: [
        { id: '1', role: 'user', parts: [{ type: 'text', text: 'テスト質問' }] },
        { id: '2', role: 'assistant', parts: [{ type: 'text', text: 'テスト回答' }] },
      ],
    });

    render(<ChatPage />);

    const userMessages = screen.getAllByTestId('message-user');
    const assistantMessages = screen.getAllByTestId('message-assistant');

    expect(userMessages).toHaveLength(1);
    expect(assistantMessages).toHaveLength(1);
  });

  it('アシスタントメッセージはResponseコンポーネントで表示される', () => {
    (useChat as jest.Mock).mockReturnValue({
      ...mockUseChat,
      messages: [
        { id: '1', role: 'assistant', parts: [{ type: 'text', text: 'マークダウンテキスト' }] },
      ],
    });

    render(<ChatPage />);

    const response = screen.getByTestId('response');
    expect(response).toHaveTextContent('マークダウンテキスト');
  });

  it('入力が空の場合、送信ボタンが無効化される', () => {
    render(<ChatPage />);

    const textarea = screen.getByPlaceholderText('メッセージを入力...');
    const button = screen.getByRole('button', { name: '' });
    
    expect(textarea).toHaveValue('');
    expect(button).toBeDisabled();
  });

  it('入力がある場合、送信ボタンが有効化される', async () => {
    render(<ChatPage />);

    const textarea = screen.getByPlaceholderText('メッセージを入力...');
    const button = screen.getByRole('button', { name: '' });

    await userEvent.type(textarea, 'テスト入力');

    expect(button).not.toBeDisabled();
  });

  it('ローディング中は送信ボタンが無効化される', () => {
    (useChat as jest.Mock).mockReturnValue({
      ...mockUseChat,
      status: 'submitted',
    });

    render(<ChatPage />);

    const button = screen.getByRole('button', { name: '' });
    expect(button).toBeDisabled();
  });

  it('ローディング中は入力欄が無効化される', () => {
    (useChat as jest.Mock).mockReturnValue({
      ...mockUseChat,
      status: 'streaming',
    });

    render(<ChatPage />);

    const textarea = screen.getByPlaceholderText('メッセージを入力...');
    expect(textarea).toBeDisabled();
  });

  it('フォーム送信時にsendMessageが呼ばれる', async () => {
    render(<ChatPage />);

    const textarea = screen.getByPlaceholderText('メッセージを入力...');
    const button = screen.getByRole('button', { name: '' });

    await userEvent.type(textarea, 'テスト入力');
    await userEvent.click(button);

    expect(mockSendMessage).toHaveBeenCalledWith({ text: 'テスト入力' });
  });

  it('ヘッダーに正しいタイトルが表示される', () => {
    render(<ChatPage />);

    expect(screen.getByText('シンプルな世界史チャットボット')).toBeInTheDocument();
    expect(screen.getByText('世界史に関する質問をしてください')).toBeInTheDocument();
  });

  it('useChatがtransportで初期化される', () => {
    render(<ChatPage />);

    expect(useChat).toHaveBeenCalled();
    const callArg = (useChat as jest.Mock).mock.calls[0][0];
    expect(callArg).toHaveProperty('transport');
  });
});

