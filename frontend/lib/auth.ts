/**
 * 認証アカウントの型定義
 */
export type AuthAccount = {
  username: string;
  password: string;
};

/**
 * 環境変数から認証アカウント情報を読み込む
 */
export function getAuthAccounts(): AuthAccount[] {
  const accountsJson = process.env.AUTH_ACCOUNTS;

  if (!accountsJson) {
    console.error('AUTH_ACCOUNTS environment variable is not set');
    return [];
  }

  try {
    const accounts = JSON.parse(accountsJson);
    
    if (!Array.isArray(accounts)) {
      console.error('AUTH_ACCOUNTS must be a JSON array');
      return [];
    }

    return accounts as AuthAccount[];
  } catch (error) {
    console.error('Failed to parse AUTH_ACCOUNTS:', error);
    return [];
  }
}

/**
 * ユーザー名とパスワードを検証する
 */
export function verifyCredentials(username: string, password: string): boolean {
  const accounts = getAuthAccounts();

  if (accounts.length === 0) {
    console.error('No auth accounts configured');
    return false;
  }

  const account = accounts.find(
    (acc) => acc.username === username && acc.password === password
  );

  return account !== undefined;
}


