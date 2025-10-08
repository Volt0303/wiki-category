import { defineConfig } from 'orval';

export default defineConfig({
    chat: {
        input: "http://host.docker.internal:8080/openapi.json",   // 開発スキーマ
        output: {
            mode: "tags",
            target: "lib/api/",
            client: "react-query",
            httpClient: "fetch",
            baseUrl: "/api/chat", // BFF経由。
            override: {
                mutator: {
                    path: "lib/api/fetcher.ts",
                    name: "customFetcher",
                },
            },
        },
    },
});
