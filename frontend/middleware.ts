import { NextRequest, NextResponse } from 'next/server';
import { verifyToken } from '@/lib/session';

export async function middleware(request: NextRequest) {
  const { pathname } = request.nextUrl;

  // 認証不要のパス
  const publicPaths = ['/login'];
  const isPublicPath = publicPaths.some((path) => pathname.startsWith(path));

  // ログインAPIは認証不要
  const isAuthAPI = pathname.startsWith('/api/auth/login');

  if (isPublicPath || isAuthAPI) {
    return NextResponse.next();
  }

  // セッショントークンを取得
  const token = request.cookies.get('session')?.value;

  // トークンがない場合はログインページにリダイレクト
  if (!token) {
    const loginUrl = new URL('/login', request.url);
    return NextResponse.redirect(loginUrl);
  }

  // トークンを検証
  const session = await verifyToken(token);

  // トークンが無効な場合はログインページにリダイレクト
  if (!session) {
    const loginUrl = new URL('/login', request.url);
    return NextResponse.redirect(loginUrl);
  }

  // 認証成功 - リクエストを通す
  return NextResponse.next();
}

// ミドルウェアを適用するパスを指定
// _next/static, _next/image, favicon.ico などの静的ファイルは除外
export const config = {
  matcher: [
    /*
     * Match all request paths except for the ones starting with:
     * - _next/static (static files)
     * - _next/image (image optimization files)
     * - favicon.ico (favicon file)
     */
    '/((?!_next/static|_next/image|favicon.ico).*)',
  ],
};


