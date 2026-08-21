import { Suspense } from 'react';
import { Inter, Space_Grotesk } from 'next/font/google';
import '../styles/globals.css';

const inter = Inter({
  subsets: ['latin'],
  variable: '--font-body',
  display: 'swap',
});

const spaceGrotesk = Space_Grotesk({
  subsets: ['latin'],
  variable: '--font-display',
  display: 'swap',
});

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en" className={`${inter.variable} ${spaceGrotesk.variable}`}>
      <body className="min-h-screen flex flex-col font-sans">
        <div className="fixed inset-0 -z-10 overflow-hidden pointer-events-none" aria-hidden="true">
          <div className="orb w-[42rem] h-[42rem] -top-40 -left-40 bg-indigo-600/20" />
          <div className="orb w-[36rem] h-[36rem] top-1/3 -right-40 bg-violet-600/15" />
          <div className="orb w-[30rem] h-[30rem] bottom-0 left-1/4 bg-cyan-500/10" />
        </div>
        <main className="flex-1">
          <Suspense fallback={null}>{children}</Suspense>
        </main>
      </body>
    </html>
  );
}
