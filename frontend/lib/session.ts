import { SignJWT, jwtVerify } from 'jose';
import { cookies } from 'next/headers';

const secretKey = process.env.AUTH_SECRET;
const encodedKey = new TextEncoder().encode(secretKey);

// セッションのペイロード型
export type SessionPayload = {
  username: string;
  expiresAt: Date;
};

// セッション有効期限（7日間）
const SESSION_DURATION = 7 * 24 * 60 * 60 * 1000; // 7 days in milliseconds

/**
 * JWTトークンを生成してCookieにセットする
 */
export async function createSession(username: string) {
  const expiresAt = new Date(Date.now() + SESSION_DURATION);

  const token = await new SignJWT({ username })
    .setProtectedHeader({ alg: 'HS256' })
    .setIssuedAt()
    .setExpirationTime(expiresAt)
    .sign(encodedKey);

  const cookieStore = await cookies();
  cookieStore.set('session', token, {
    httpOnly: true,
    secure: process.env.NODE_ENV === 'production',
    expires: expiresAt,
    sameSite: 'lax',
    path: '/',
  });

  return token;
}

/**
 * Cookieからセッションを取得して検証する
 */
export async function verifySession(): Promise<SessionPayload | null> {
  const cookieStore = await cookies();
  const token = cookieStore.get('session')?.value;

  if (!token) {
    return null;
  }

  try {
    const verified = await jwtVerify(token, encodedKey);
    const payload = verified.payload;

    return {
      username: payload.username as string,
      expiresAt: new Date((payload.exp as number) * 1000),
    };
  } catch (error) {
    console.error('Session verification failed:', error);
    return null;
  }
}

/**
 * Cookieからセッションを削除する
 */
export async function deleteSession() {
  const cookieStore = await cookies();
  cookieStore.delete('session');
}

/**
 * ミドルウェア用：トークンを直接検証する
 * （ミドルウェアでは cookies() が使えないため）
 */
export async function verifyToken(token: string): Promise<SessionPayload | null> {
  if (!token) {
    return null;
  }

  try {
    const verified = await jwtVerify(token, encodedKey);
    const payload = verified.payload;

    return {
      username: payload.username as string,
      expiresAt: new Date((payload.exp as number) * 1000),
    };
  } catch {
    return null;
  }
}

