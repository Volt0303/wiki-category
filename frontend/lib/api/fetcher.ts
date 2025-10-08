export const customFetcher = async <T>(
    url: string,
    options?: RequestInit
  ) => {
    const res = await fetch(url, {
      ...options,
      headers: {
        ...(options?.headers || {}),
      },
      cache: "no-store",
    });
    
    // 304 (Not Modified) は正常レスポンス
    if (res.status === 304) {
      return { status: 304, data: null, headers: res.headers } as T;
    }
    
    // その他のエラーステータス
    if (!res.ok) {
      throw new Error(`API ${res.status}`);
    }
    
    return (await res.json()) as T;
  };
