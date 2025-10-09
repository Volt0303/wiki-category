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

## セキュリティについて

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

この JWT 認証実装は、FastAPI との連携を想定して設計されています。

### FastAPI 側での実装例

```python
from jose import jwt
import os

SECRET_KEY = os.getenv("AUTH_SECRET")
ALGORITHM = "HS256"

def verify_token(token: str):
    payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
    return payload

@app.get("/api/protected")
def protected_route(authorization: str = Header(...)):
    token = authorization.replace("Bearer ", "")
    user = verify_token(token)
    return {"message": f"Hello {user['username']}"}
```

### Next.js 側から FastAPI へのリクエスト

```typescript
const token = cookies().get("session")?.value;

const response = await fetch("http://fastapi-server/api/protected", {
  headers: {
    Authorization: `Bearer ${token}`,
  },
});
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

- ✅ **シンプル**: 必要最小限の機能のみ
- ✅ **学習効果が高い**: JWT 認証の仕組みを理解できる
- ✅ **拡張可能**: FastAPI など他のバックエンドとも連携可能
- ✅ **適切なセキュリティ**: ポートフォリオ用途としては十分
- ✅ **環境変数で管理**: パスワード共有が簡単

ポートフォリオを特定の人に見せる用途として、理想的なバランスの実装になっています。
