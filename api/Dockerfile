# ===== Stage 1: builder =====
FROM python:3.11-slim AS builder

WORKDIR /app

# psycopg2とpgvector用の依存関係をインストール
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# requirements.txt をコピーしてインストール
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# ===== Stage 2: runtime (for production) =====
FROM python:3.11-slim AS runtime

WORKDIR /app

# psycopg2が動くためのランタイム依存だけ残す
RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq5 \
    && rm -rf /var/lib/apt/lists/*

# builder から site-packages と実行環境をコピー
COPY --from=builder /usr/local /usr/local
COPY --from=builder /app /app

EXPOSE 8080

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8080"]

# ===== Stage 3: dev (for devcontainer) =====
FROM builder AS dev

# 開発用のツール追加
RUN apt-get update && apt-get install -y --no-install-recommends \
    git \
    curl \
    vim \
    less \
    postgresql-client \
    && rm -rf /var/lib/apt/lists/*

# 開発専用ライブラリを追加インストール
COPY requirements-dev.txt .
RUN pip install --no-cache-dir -r requirements-dev.txt

# devcontainer用にデフォルトで止まらないようにする
CMD ["sleep", "infinity"]
