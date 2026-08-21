import { Suspense } from 'react';
import Link from 'next/link';

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <body>
        <div className="min-h-screen flex flex-col">
          <header className="bg-white border-b border-gray-200 shadow-sm">
            <nav className="max-w-7xl mx-auto px-4 py-4 flex justify-between items-center">
              <Link href="/" className="text-2xl font-bold text-primary">
                DataPilot
              </Link>
              <div className="flex gap-4">
                <Link href="/datasets" className="text-gray-600 hover:text-primary">
                  Datasets
                </Link>
                <Link href="/analyses" className="text-gray-600 hover:text-primary">
                  Analyses
                </Link>
                <Link href="/reports" className="text-gray-600 hover:text-primary">
                  Reports
                </Link>
                <Link href="/dashboard" className="text-gray-600 hover:text-primary">
                  Dashboard
                </Link>
              </div>
            </nav>
          </header>

          <main className="flex-1 max-w-7xl mx-auto w-full px-4 py-8">
            <Suspense fallback={<div>Loading...</div>}>
              {children}
            </Suspense>
          </main>

          <footer className="bg-gray-50 border-t border-gray-200 py-4">
            <div className="max-w-7xl mx-auto px-4 text-center text-gray-600 text-sm">
              <p>© 2026 DataPilot. Your AI Data Analyst.</p>
            </div>
          </footer>
        </div>
      </body>
    </html>
  );
}
