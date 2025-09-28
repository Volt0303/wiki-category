FROM node:22

# 作業ディレクトリを作成
WORKDIR /app

# 必要なパッケージをイメージ内に永続化
RUN apt-get update && apt-get install -y git && rm -rf /var/lib/apt/lists/*

# package.json だけコピー（キャッシュ効率化）
COPY package*.json ./

# グローバルツールをインストール
RUN npm install -g vercel

# 必要なポートを開ける
EXPOSE 3000

# devcontainer対応
CMD ["sleep", "infinity"]
