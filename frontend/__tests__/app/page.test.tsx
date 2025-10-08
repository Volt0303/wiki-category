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
  const mockUseChat = {
    messages: [],
    input: '',
    handleInputChange: jest.fn(),
    handleSubmit: jest.fn(),
    isLoading: false,
  };

  beforeEach(() => {
    (useChat as jest.Mock).mockReturnValue(mockUseChat);
  });

  afterEach(() => {
    jest.clearAllMocks();
  });

  it('初期状態で空のメッセージ状態が表示される', () => {
    render(<ChatPage />);

    expect(screen.getByText('会話を始めましょう')).toBeInTheDocument();
    expect(screen.getByText('日本の歴史に関する質問をしてください')).toBeInTheDocument();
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
        { id: '1', role: 'user', content: '織田信長について教えて' },
        { id: '2', role: 'assistant', content: '織田信長は戦国時代の武将です' },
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
        { id: '1', role: 'user', content: 'テスト質問' },
        { id: '2', role: 'assistant', content: 'テスト回答' },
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
        { id: '1', role: 'assistant', content: 'マークダウンテキスト' },
      ],
    });

    render(<ChatPage />);

    const response = screen.getByTestId('response');
    expect(response).toHaveTextContent('マークダウンテキスト');
  });

  it('入力が空の場合、送信ボタンが無効化される', () => {
    (useChat as jest.Mock).mockReturnValue({
      ...mockUseChat,
      input: '',
    });

    render(<ChatPage />);

    const button = screen.getByRole('button', { name: '' });
    expect(button).toBeDisabled();
  });

  it('入力がある場合、送信ボタンが有効化される', () => {
    (useChat as jest.Mock).mockReturnValue({
      ...mockUseChat,
      input: 'テスト入力',
    });

    render(<ChatPage />);

    const button = screen.getByRole('button', { name: '' });
    expect(button).not.toBeDisabled();
  });

  it('ローディング中は送信ボタンが無効化される', () => {
    (useChat as jest.Mock).mockReturnValue({
      ...mockUseChat,
      input: 'テスト',
      isLoading: true,
    });

    render(<ChatPage />);

    const button = screen.getByRole('button', { name: '' });
    expect(button).toBeDisabled();
  });

  it('ローディング中は入力欄が無効化される', () => {
    (useChat as jest.Mock).mockReturnValue({
      ...mockUseChat,
      isLoading: true,
    });

    render(<ChatPage />);

    const textarea = screen.getByPlaceholderText('メッセージを入力...');
    expect(textarea).toBeDisabled();
  });

  it('フォーム送信時にhandleSubmitが呼ばれる', async () => {
    const mockHandleSubmit = jest.fn((e) => e.preventDefault());
    
    (useChat as jest.Mock).mockReturnValue({
      ...mockUseChat,
      input: 'テスト入力',
      handleSubmit: mockHandleSubmit,
    });

    render(<ChatPage />);

    const button = screen.getByRole('button', { name: '' });
    await userEvent.click(button);

    expect(mockHandleSubmit).toHaveBeenCalled();
  });

  it('ヘッダーに正しいタイトルが表示される', () => {
    render(<ChatPage />);

    expect(screen.getByText('歴史チャットボット')).toBeInTheDocument();
    expect(screen.getByText('日本史について質問してください')).toBeInTheDocument();
  });

  it('useChatが正しいAPIエンドポイントで初期化される', () => {
    render(<ChatPage />);

    expect(useChat).toHaveBeenCalledWith({
      api: '/api/chat',
    });
  });
});

