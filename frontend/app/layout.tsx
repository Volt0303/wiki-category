import type { Metadata } from 'next';
import { TooltipProvider } from '@/components/ui/tooltip';
import { Header } from '@/components/Header';
import './globals.css';

export const metadata: Metadata = {
  title: '歴史チャットボット',
  description: 'RAG-based History Chatbot using Japanese Wikipedia',
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="ja">
      <body className="antialiased">
        <TooltipProvider>
          <Header />
          {children}
        </TooltipProvider>
      </body>
    </html>
  );
}
