# BFF 認証セットアップガイド

## 完了した実装

Next.js BFF での認証機能が完了しました！

### 実装内容

1. ✅ **セッション認証**: `app/api/chat/route.ts` で `verifySession()` による認証チェック
2. ✅ **API Key 送信**: FastAPI への内部通信で `X-API-Key` ヘッダーを送信
3. ✅ **環境変数設定**: `INTERNAL_API_KEY` の追加

---

## セットアップ手順

### 1. 環境変数ファイルの作成

`.env.local` ファイルを作成し、以下の内容を設定してください：

```bash
# .env.local をコピーして作成
cp env.local.example .env.local
```

### 2. 環境変数の設定

`.env.local` を編集し、以下の値を設定してください：

```bash
# 送信に使う直近の会話履歴の数
MAX_CHAT_HISTORY=6

# ===== 認証設定 =====

# JWTトークンの署名に使用する秘密鍵（32文字以上を推奨）
# ⚠️ 必ず変更してください
AUTH_SECRET=your-super-secret-key-at-least-32-characters-long-please-change-this

# 認証アカウント（JSON配列形式）
# ⚠️ ユーザー名とパスワードを設定してください
AUTH_ACCOUNTS='[{"username":"admin","password":"password123"},{"username":"guest","password":"guestpass456"}]'

# ===== 内部API通信設定 =====

# Next.js → FastAPI 内部通信用API Key
# ⚠️ AUTH_SECRETとは別の値を設定してください
INTERNAL_API_KEY=nextjs-to-fastapi-internal-communication-key-please-change-this
```

### 3. セキュアなキーの生成

本番環境では、以下のコマンドでランダムなキーを生成することを推奨します：

```bash
# AUTH_SECRET用（32文字以上）
openssl rand -base64 32

# INTERNAL_API_KEY用
openssl rand -base64 24

# または
openssl rand -hex 16
```

生成したキーを `.env.local` に設定してください。

### 4. 開発サーバーの起動

```bash
npm run dev
```

### 5. 動作確認

1. ブラウザで http://localhost:3000 にアクセス
2. 自動的に `/login` にリダイレクトされることを確認
3. `.env.local` で設定したユーザー名とパスワードでログイン
4. チャット画面が表示されることを確認
5. ヘッダーにログアウトボタンが表示されることを確認

---

## セキュリティアーキテクチャ

```
┌─────────────┐
│ ブラウザ     │
└─────────────┘
      │ Cookie: session=<JWT>
      ↓
┌─────────────────────────────┐
│ 第1層: Middleware           │
│ (middleware.ts)             │
│ - セッション検証             │
│ - 未認証は /login へ         │
└─────────────────────────────┘
      │ 認証済み
      ↓
┌─────────────────────────────┐
│ 第2層: BFF                  │
│ (app/api/chat/route.ts)    │
│ - verifySession() 再確認    │
│ - 未認証は 401 エラー        │
│ - ユーザー情報をログ記録     │
└─────────────────────────────┘
      │ Header: X-API-Key: xxx
      │ Header: X-User: username
      ↓
┌─────────────────────────────┐
│ FastAPI                     │
│ - X-API-Key を検証          │
│ - 開発時は検証スキップ       │
│ - ビジネスロジック実行       │
└─────────────────────────────┘
```

---

## FastAPI 側の対応（別途必要）

FastAPI 側で以下の実装が必要です：

### 1. 環境変数の設定

```bash
# .env (FastAPI)

# 開発環境
ENABLE_AUTH=false

# 本番環境
# ENABLE_AUTH=true
# INTERNAL_API_KEY=<Next.jsと同じ値>
```

### 2. 認証コードの実装

```python
import os
from fastapi import FastAPI, HTTPException, Header, Request, Depends
from typing import Optional

app = FastAPI()

# 環境変数の読み込み
ENABLE_AUTH = os.getenv("ENABLE_AUTH", "false").lower() == "true"
INTERNAL_API_KEY = os.getenv("INTERNAL_API_KEY")

# 認証用のDependency
async def verify_internal_request(
    x_api_key: Optional[str] = Header(None, alias="X-API-Key")
):
    """
    内部API通信の認証
    開発環境: 認証スキップ
    本番環境: API Keyで検証
    """
    if ENABLE_AUTH:
        if not x_api_key:
            raise HTTPException(
                status_code=401,
                detail="API Key is required"
            )

        if x_api_key != INTERNAL_API_KEY:
            raise HTTPException(
                status_code=401,
                detail="Invalid API Key"
            )

    return True

# 既存のエンドポイントに認証を追加
@app.post("/api/v1/chat/stream")
async def chat_stream(
    request: Request,
    x_user: Optional[str] = Header(None, alias="X-User"),
    verified: bool = Depends(verify_internal_request)  # ← 追加
):
    """
    チャットストリームAPI
    - 開発環境: 認証なし（Swagger UIでテスト可能）
    - 本番環境: API Keyで保護
    """
    # ユーザー情報をログに記録（オプション）
    username = x_user or "unknown"
    print(f"Chat request from user: {username}")

    # ビジネスロジック...
    data = await request.json()
    # ...
```

---

## トラブルシューティング

### ログインできない

**確認事項:**

1. `.env.local` ファイルが存在するか
2. `AUTH_SECRET` が設定されているか（32 文字以上）
3. `AUTH_ACCOUNTS` が正しい JSON 形式か
4. 開発サーバーを再起動したか（`npm run dev`）

### チャット機能が動作しない

**確認事項:**

1. FastAPI サーバーが起動しているか
2. FastAPI の開発環境では `ENABLE_AUTH=false` に設定
3. ブラウザのコンソールにエラーが出ていないか
4. Next.js のターミナルにエラーが出ていないか

### FastAPI が 401 エラーを返す

**原因:**

- FastAPI が `ENABLE_AUTH=true` で、API Key が一致していない

**対処:**

1. 開発環境: FastAPI の `.env` で `ENABLE_AUTH=false` に設定
2. 本番環境: Next.js と FastAPI の `INTERNAL_API_KEY` が同じ値か確認

---

## 環境別の推奨設定

### 開発環境

**Next.js (.env.local):**

```bash
AUTH_SECRET=dev-jwt-secret-key-for-local-development
AUTH_ACCOUNTS='[{"username":"admin","password":"admin"}]'
INTERNAL_API_KEY=dev-internal-key-123
MAX_CHAT_HISTORY=6
```

**FastAPI (.env):**

```bash
ENABLE_AUTH=false
```

**メリット:**

- FastAPI を Swagger UI で自由にテスト可能
- API Key 検証なしで開発できる

### 本番環境

**Next.js (.env.local):**

```bash
AUTH_SECRET=<32文字以上のランダムな文字列>
AUTH_ACCOUNTS='[{"username":"viewer","password":"<強力なパスワード>"}]'
INTERNAL_API_KEY=<24文字以上のランダムな文字列>
MAX_CHAT_HISTORY=6
```

**FastAPI (.env):**

```bash
ENABLE_AUTH=true
INTERNAL_API_KEY=<Next.jsと同じ値>
```

**重要:**

- `AUTH_SECRET` と `INTERNAL_API_KEY` は必ず異なる値にする
- パスワードは強力なものを使用
- キーは定期的にローテーション

---

## セキュリティベストプラクティス

### ✅ 実装済み

1. **JWT 署名**: トークンの改ざんを防止
2. **HttpOnly Cookie**: XSS 攻撃からトークンを保護
3. **多層防御**: Middleware + BFF の二重チェック
4. **API Key 分離**: ユーザー認証と内部通信で別のキーを使用
5. **早期遮断**: 未認証リクエストを FastAPI に送信しない

### ⚠️ 注意事項

1. **環境変数の管理**

   - `.env.local` は `.gitignore` に含まれています（コミット禁止）
   - 本番環境では環境変数を安全に管理してください

2. **パスワードの管理**

   - `AUTH_ACCOUNTS` のパスワードは平文です
   - ポートフォリオ用途としては問題ありませんが、商用では注意が必要

3. **HTTPS 必須**
   - 本番環境では必ず HTTPS を使用してください
   - HTTP 環境では Cookie が安全に送信されません

---

## まとめ

### 完了した実装（Next.js 側）

- ✅ ユーザー認証（JWT）
- ✅ ログイン/ログアウト機能
- ✅ Middleware による全体保護
- ✅ BFF でのセッション再確認
- ✅ FastAPI への API Key 送信
- ✅ ユーザー情報のログ記録

### 次のステップ（FastAPI 側）

- 🔲 環境変数の設定（`ENABLE_AUTH`, `INTERNAL_API_KEY`）
- 🔲 認証 Dependency の実装
- 🔲 エンドポイントへの認証適用
- 🔲 開発環境でのテスト
- 🔲 本番環境モードでのテスト

これで、Next.js 側の BFF 認証機能は完全に実装されました！
FastAPI 側の実装が完了すれば、内部通信も保護されます。
