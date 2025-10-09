'use client';

import { useRouter, usePathname } from 'next/navigation';
import { useState } from 'react';
import { Button } from '@/components/ui/button';
import { LogOut } from 'lucide-react';

export function Header() {
  const router = useRouter();
  const pathname = usePathname();
  const [isLoggingOut, setIsLoggingOut] = useState(false);

  // ログインページでは表示しない
  if (pathname === '/login') {
    return null;
  }

  const handleLogout = async () => {
    setIsLoggingOut(true);

    try {
      const response = await fetch('/api/auth/logout', {
        method: 'POST',
      });

      if (response.ok) {
        // ログアウト成功 - ログインページにリダイレクト
        router.push('/login');
        router.refresh();
      } else {
        console.error('Logout failed');
        alert('ログアウトに失敗しました');
      }
    } catch (error) {
      console.error('Logout error:', error);
      alert('ログアウト処理中にエラーが発生しました');
    } finally {
      setIsLoggingOut(false);
    }
  };

  return (
    <header className="border-b bg-background">
      <div className="flex items-center justify-between px-4 py-4 max-w-4xl mx-auto">
        <div>
          <h1 className="text-xl font-semibold">シンプルな世界史チャットボット</h1>
          <p className="text-sm text-muted-foreground">世界史に関する質問をしてください</p>
        </div>
        <Button
          variant="outline"
          size="sm"
          onClick={handleLogout}
          disabled={isLoggingOut}
        >
          <LogOut className="mr-2 h-4 w-4" />
          {isLoggingOut ? 'ログアウト中...' : 'ログアウト'}
        </Button>
      </div>
    </header>
  );
}

