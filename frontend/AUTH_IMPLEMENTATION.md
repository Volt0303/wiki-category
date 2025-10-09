# 認証機能実装ドキュメント

## 概要

このアプリケーションには、jose（JWT）を使用した簡易 Basic 認証が実装されています。
ポートフォリオを特定の人に見せるための一時的な認証機能として設計されています。

## 実装内容

### 認証方式

- **JWT（JSON Web Token）ベース認証**
- jose ライブラリを使用
- Cookie 経由でセッション管理
- ユーザー名 + パスワード方式

### 機能

1. ✅ ログイン機能（`/login`）
2. ✅ ログアウト機能（ヘッダーのボタン）
3. ✅ 未認証時の自動リダイレクト
4. ✅ 複数アカウントの環境変数管理
5. ✅ セッション有効期限（7 日間）

## セットアップ手順

### 1. 環境変数の設定

`.env.local` ファイルを作成し、以下の環境変数を設定してください：

```bash
# JWTトークンの署名に使用する秘密鍵（32文字以上を推奨）
AUTH_SECRET=your-super-secret-key-at-least-32-characters-long-please-change-this

# 認証アカウント（JSON配列形式）
AUTH_ACCOUNTS='[{"username":"admin","password":"password123"},{"username":"guest","password":"guestpass456"}]'
```

**注意事項:**

- `AUTH_SECRET` は必ず 32 文字以上のランダムな文字列を使用してください
- `AUTH_ACCOUNTS` は JSON 配列形式で複数のアカウントを設定できます
- パスワードは平文で保存されます（Basic 認証レベル）

### 2. アプリケーションの起動

```bash
npm run dev
```

### 3. アクセス

- アプリケーション: http://localhost:3000
- 初回アクセス時に自動的に `/login` にリダイレクトされます

## ファイル構成

```
/app
├── middleware.ts                      # 認証チェック・リダイレクト処理
├── lib/
│   ├── session.ts                    # JWT生成・検証ロジック
│   └── auth.ts                       # 認証ロジック（パスワード照合）
├── app/
│   ├── login/
│   │   └── page.tsx                  # ログインページUI
│   ├── api/
│   │   └── auth/
│   │       ├── login/
│   │       │   └── route.ts          # ログインAPI
│   │       └── logout/
│   │           └── route.ts          # ログアウトAPI
│   ├── layout.tsx                    # ルートレイアウト（ヘッダー追加）
│   └── page.tsx                      # チャットページ（既存）
├── components/
│   └── Header.tsx                    # ヘッダーコンポーネント（ログアウトボタン）
└── env.local.example                 # 環境変数の例
```

## 主要コンポーネントの説明

### lib/session.ts

JWT トークンの生成と検証を担当します。

- `createSession(username)`: ログイン成功時に JWT を生成して Cookie にセット
- `verifySession()`: Cookie からセッションを取得して検証（Server Component 用）
- `deleteSession()`: Cookie からセッションを削除
- `verifyToken(token)`: トークンを直接検証（Middleware 用）

### lib/auth.ts

認証ロジックを担当します。

- `getAuthAccounts()`: 環境変数からアカウント情報を読み込み
- `verifyCredentials(username, password)`: ユーザー名とパスワードを照合

### middleware.ts

全てのリクエストをインターセプトして認証チェックを行います。

- `/login` と `/api/auth/login` は認証不要
- それ以外のパスはセッション Cookie を検証
- 未認証の場合は `/login` にリダイレクト

### app/login/page.tsx

ログインページの UI。

- shadcn/ui コンポーネントを使用
- ユーザー名とパスワードの入力フォーム
- `/api/auth/login` に POST リクエスト
- 成功時に `/` にリダイレクト

### app/api/auth/login/route.ts

ログイン API エンドポイント。

- ユーザー名とパスワードを受け取る
- `verifyCredentials()` で認証
- 成功時に `createSession()` で JWT 生成

### app/api/auth/logout/route.ts

ログアウト API エンドポイント。

- セッション Cookie を削除
- 成功レスポンスを返す

### components/Header.tsx

ヘッダーコンポーネント。

- タイトルとログアウトボタンを表示
- `/login` ページでは非表示
- ログアウトボタンクリック時に `/api/auth/logout` を呼び出し

### app/api/chat/route.ts

チャット API エンドポイント（BFF）。

- **セッション確認**: リクエスト時に `verifySession()` で認証チェック
- **早期遮断**: 未認証リクエストは 401 エラーで即座にブロック
- **FastAPI へのプロキシ**: 認証済みリクエストのみ FastAPI に転送
- **ユーザー情報の伝達**: `X-User` ヘッダーでユーザー名を FastAPI に渡す

この実装により、FastAPI は認証を気にせずビジネスロジックに集中できます。

## セキュリティについて

### 多層防御アーキテクチャ

このアプリケーションは、以下の多層防御を実装しています：

**第 1 層: Middleware (`middleware.ts`)**

- 全リクエストをインターセプト
- 未認証ユーザーを `/login` にリダイレクト
- 静的ファイルと認証 API は除外

**第 2 層: BFF (`app/api/chat/route.ts`)**

- チャット API へのリクエストで再度セッション確認
- 未認証リクエストを FastAPI に送信しない
- ユーザー情報をログに記録

**第 3 層: FastAPI（オプション）**

- 開発環境では認証不要
- 本番環境では API Key などで内部通信を保護可能

### 実装されているセキュリティ対策

1. ✅ **JWT 署名**: トークンの改ざんを防止
2. ✅ **HttpOnly Cookie**: XSS 攻撃からトークンを保護
3. ✅ **Secure Cookie**: 本番環境では HTTPS 経由のみで送信
4. ✅ **SameSite 属性**: CSRF 攻撃を軽減
5. ✅ **有効期限**: 7 日間でトークンが自動失効

### 制限事項（ポートフォリオ用途として割り切っている部分）

- ⚠️ パスワードは環境変数に平文で保存
- ⚠️ パスワードのハッシュ化なし
- ⚠️ レート制限なし
- ⚠️ CSRF トークンなし（SameSite 属性で緩和）

**本番環境での商用利用には追加のセキュリティ対策が必要です。**

## 使用方法

### 新しいアカウントを追加する

`.env.local` ファイルの `AUTH_ACCOUNTS` に追加します：

```bash
AUTH_ACCOUNTS='[{"username":"admin","password":"pass123"},{"username":"user1","password":"pass456"},{"username":"user2","password":"pass789"}]'
```

### 一時的に認証を無効化する

`middleware.ts` をリネームまたは削除します：

```bash
mv middleware.ts middleware.ts.bak
```

### 認証を再度有効化する

```bash
mv middleware.ts.bak middleware.ts
```

## FastAPI との連携

この実装では、Next.js BFF が認証を担当し、FastAPI はビジネスロジックに集中します。

### アーキテクチャ

```
┌─────────────┐
│ ブラウザ     │
└─────────────┘
      │ Cookie: session=<JWT>
      ↓
┌─────────────────────────────┐
│ Next.js (middleware.ts)     │ ← 第1層: 認証チェック
│ - セッション検証             │
│ - 未認証は /login へ         │
└─────────────────────────────┘
      │
      ↓
┌─────────────────────────────┐
│ Next.js BFF                 │ ← 第2層: 再確認
│ (app/api/chat/route.ts)    │
│ - verifySession()           │
│ - ユーザー情報をログ記録     │
└─────────────────────────────┘
      │ Header: X-User: username
      ↓
┌─────────────────────────────┐
│ FastAPI                     │ ← 認証不要
│ - ビジネスロジック           │
│ - RAG処理、DB操作           │
└─────────────────────────────┘
```

### FastAPI 側での実装（推奨）

FastAPI は認証を実装せず、ユーザー情報を受け取るだけで OK です。

```python
from fastapi import FastAPI, Request, Header
from typing import Optional
import os

app = FastAPI()

# 開発環境フラグ（オプション）
ENABLE_AUTH = os.getenv("ENABLE_AUTH", "false") == "true"

@app.post("/api/v1/chat/stream")
async def chat_stream(
    request: Request,
    x_user: Optional[str] = Header(None, alias="X-User")
):
    """
    Next.js BFF から呼ばれるチャット API
    認証は Next.js 側で完了しているため、ここでは不要
    """
    # ユーザー情報をログに記録（オプション）
    username = x_user or "unknown"
    print(f"Chat request from user: {username}")

    # ビジネスロジックに集中
    data = await request.json()
    query = data.get("query")
    history = data.get("history", [])

    # RAG処理など
    response = await process_chat(query, history)

    return StreamingResponse(response, media_type="text/event-stream")
```

### 本番環境で内部通信を保護する場合（オプション）

Next.js と FastAPI 間の通信を保護したい場合：

**Next.js BFF 側:**

```typescript
// app/api/chat/route.ts
const response = await fetch("http://fastapi-server/api/v1/chat/stream", {
  headers: {
    "Content-Type": "application/json",
    "X-User": session.username,
    "X-API-Key": process.env.INTERNAL_API_KEY, // 追加
  },
  body: JSON.stringify(chatRequest),
});
```

**FastAPI 側:**

```python
from fastapi import HTTPException

INTERNAL_API_KEY = os.getenv("INTERNAL_API_KEY")

async def verify_internal_request(x_api_key: Optional[str] = Header(None, alias="X-API-Key")):
    if ENABLE_AUTH:
        if not x_api_key or x_api_key != INTERNAL_API_KEY:
            raise HTTPException(status_code=401, detail="Unauthorized")
    return True

@app.post("/api/v1/chat/stream")
async def chat_stream(
    request: Request,
    x_user: Optional[str] = Header(None, alias="X-User"),
    verified: bool = Depends(verify_internal_request)
):
    # ...
```

### 開発環境での推奨設定

開発時は FastAPI の認証を無効化して Swagger UI で自由にテストできます：

```python
# FastAPI: main.py
ENABLE_AUTH = os.getenv("ENABLE_AUTH", "false") == "true"

# 開発環境では Swagger UI を有効化
app = FastAPI(
    docs_url="/docs" if not ENABLE_AUTH else None,
)
```

```.env (FastAPI)
# 開発環境
ENABLE_AUTH=false

# 本番環境
ENABLE_AUTH=true
INTERNAL_API_KEY=your-secure-api-key-here
```

## トラブルシューティング

### ログインできない

1. `.env.local` ファイルが正しく設定されているか確認
2. `AUTH_SECRET` と `AUTH_ACCOUNTS` が設定されているか確認
3. `AUTH_ACCOUNTS` の JSON 形式が正しいか確認

### ログイン後すぐにリダイレクトされる

1. ブラウザの Cookie が有効か確認
2. `AUTH_SECRET` が変更されていないか確認（変更すると既存のトークンが無効化される）

### 環境変数が読み込まれない

1. `.env.local` ファイルがプロジェクトルートにあるか確認
2. 開発サーバーを再起動（`npm run dev`）

## まとめ

この認証実装は以下の特徴を持っています：

### 主な特徴

- ✅ **シンプル**: 必要最小限の機能のみ
- ✅ **学習効果が高い**: JWT 認証の仕組みを理解できる
- ✅ **多層防御**: Middleware + BFF の二重チェック
- ✅ **BFF パターン**: 認証を Next.js で完結、FastAPI はビジネスロジックに集中
- ✅ **拡張可能**: FastAPI など他のバックエンドとも連携可能
- ✅ **適切なセキュリティ**: ポートフォリオ用途としては十分
- ✅ **環境変数で管理**: パスワード共有が簡単

### セキュリティレベル

**第 1 層: Middleware**

- 未認証ユーザーを即座にブロック
- 静的ファイルは適切に除外

**第 2 層: BFF (app/api/chat/route.ts)**

- API リクエストで再度セッション確認
- 未認証リクエストを外部 API に送信しない
- ユーザー情報をログに記録

**第 3 層: FastAPI (オプション)**

- 開発環境では認証不要（Swagger UI でテスト可能）
- 本番環境では API Key で内部通信を保護可能

### ユースケース

この実装は以下の用途に最適です：

1. ✅ **ポートフォリオ**: 特定の人に見せる一時的な認証
2. ✅ **プロトタイプ**: 迅速な開発とイテレーション
3. ✅ **学習**: JWT 認証と BFF パターンの理解
4. ✅ **マイクロサービス**: フロントエンドとバックエンドの責任分離

ポートフォリオを特定の人に見せる用途として、理想的なバランスの実装になっています。
