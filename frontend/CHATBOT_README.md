# 歴史チャットボット - 実装完了

## 📋 実装内容

### ✅ 完了した実装

1. **BFF 層 (`/app/api/chat/route.ts`)**

   - OpenAI 互換 API への接続処理
   - `messages` → `ChatRequest` 形式への変換
   - ストリーミングレスポンスの中継
   - エラーハンドリング

2. **UI 層 (`/app/page.tsx`)**

   - `useChat()` によるステート管理
   - `Conversation` + `Message` コンポーネントでメッセージ表示
   - `Response` コンポーネントでマークダウンのストリーミング表示
   - shadcn/ui の `Textarea` + `Button` で入力フォーム
   - Enter キー送信、Shift+Enter 改行対応

3. **レイアウト (`/app/layout.tsx`)**
   - `TooltipProvider` 追加
   - メタデータ設定

## 🚀 起動方法

### 1. 開発サーバー起動

```bash
npm run dev
```

ブラウザで http://localhost:3000 にアクセス

### 2. 外部 API の確認

以下のエンドポイントが稼働している必要があります:

- `http://host.docker.internal:8080/api/v1/chat/stream`

レスポンス形式（OpenAI 互換 SSE）:

```
data: {"choices":[{"delta":{"content":"テキスト"}}]}
data: [DONE]
```

## 📁 ファイル構成

```
/app
├── api/
│   └── chat/
│       └── route.ts          # BFF層（約65行）
├── page.tsx                   # チャット画面UI（約98行）
├── layout.tsx                 # レイアウト設定
└── globals.css               # グローバルスタイル

/components
├── ai-elements/              # AI Elements コンポーネント
│   ├── conversation.tsx
│   ├── message.tsx
│   └── response.tsx
└── ui/                       # shadcn/ui コンポーネント
    ├── textarea.tsx
    ├── button.tsx
    └── tooltip.tsx

/lib/api
├── historyChatbotAPI.schemas.ts  # 型定義（orval自動生成）
└── fetcher.ts
```

## 🔧 技術スタック

| 項目              | 技術                                   |
| ----------------- | -------------------------------------- |
| フレームワーク    | Next.js 15 (App Router)                |
| AI SDK            | @ai-sdk/react, @ai-sdk/openai          |
| UI コンポーネント | ai-elements + shadcn/ui                |
| マークダウン      | streamdown (Response 経由)             |
| 型定義            | orval 自動生成                         |
| スタイリング      | Tailwind CSS + @tailwindcss/typography |

## 🎯 主要機能

- ✅ リアルタイムストリーミング表示
- ✅ マークダウンレンダリング（見出し、リスト、太字等）
- ✅ 会話履歴の自動管理
- ✅ Enter キーで送信（Shift+Enter で改行）
- ✅ 送信中は入力無効化
- ✅ 空メッセージは送信不可
- ✅ 自動スクロール
- ✅ レスポンシブデザイン

## 📊 API リクエスト/レスポンス形式

### リクエスト（フロント → BFF）

```json
{
  "messages": [
    { "role": "user", "content": "織田信長について教えて" },
    { "role": "assistant", "content": "織田信長は..." },
    { "role": "user", "content": "彼の政治手法は？" }
  ]
}
```

### リクエスト（BFF → 外部 API）

```json
{
  "query": "彼の政治手法は？",
  "history": [
    { "role": "user", "content": "織田信長について教えて" },
    { "role": "assistant", "content": "織田信長は..." }
  ]
}
```

### レスポンス（外部 API → BFF）

```
data: {"choices":[{"delta":{"content":"織田"}}]}
data: {"choices":[{"delta":{"content":"信長"}}]}
data: {"choices":[{"delta":{},"finish_reason":"stop"}]}
data: [DONE]
```

## 🧪 テスト

テストファイルの雛形は以下のパスに作成可能:

```
__tests__/
├── api/chat/route.test.ts
└── app/page.test.tsx
```

実行:

```bash
npm test
```

## ⚠️ 注意事項

1. **外部 API エンドポイント**

   - 現在は `/api/v1/chat/stream` を使用
   - もし `?streaming=true` パラメータ形式の場合は `route.ts` の 36 行目を修正:

   ```typescript
   "http://host.docker.internal:8080/api/v1/chat?streaming=true";
   ```

2. **アバター画像**

   - 現在はフォールバック表示（イニシャル）
   - カスタム画像を使う場合は `/public` に配置して `page.tsx` の `src` 属性を更新

3. **エラーハンドリング**
   - 外部 API 障害時は 500 エラーを返す
   - ユーザーにはエラーメッセージが表示される（`useChat` の自動処理）

## 🔄 今後の拡張可能性

- 📎 ファイル添付機能（`PromptInput` 使用）
- 🎤 音声入力（`PromptInputSpeechButton` 使用）
- 🔖 会話の保存・読み込み（Zustand 使用）
- 📚 ソース情報の表示（`Sources` コンポーネント使用）
- 🌙 ダークモード切り替え

## ✨ 完成！

すべての実装が完了しました。`npm run dev` で起動してお試しください！
