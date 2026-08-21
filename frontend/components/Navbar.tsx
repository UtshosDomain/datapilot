'use client';

import { useEffect, useState } from 'react';
import Link from 'next/link';
import { useRouter } from 'next/navigation';
import { useAuthStore } from '@/hooks/useAuth';
import { LogoMark, ArrowRightIcon } from '@/components/icons';

export default function Navbar({ landing = false }: { landing?: boolean }) {
  const router = useRouter();
  const { isAuthenticated, checkAuth, logout } = useAuthStore();
  const [scrolled, setScrolled] = useState(false);
  const [menuOpen, setMenuOpen] = useState(false);

  useEffect(() => {
    checkAuth();
    const onScroll = () => setScrolled(window.scrollY > 12);
    window.addEventListener('scroll', onScroll);
    return () => window.removeEventListener('scroll', onScroll);
  }, [checkAuth]);

  const links = [
    { href: '/dashboard', label: 'Dashboard' },
    { href: '/datasets', label: 'Datasets' },
    { href: '/analyses', label: 'Analyses' },
    { href: '/reports', label: 'Reports' },
  ];

  const handleLogout = async () => {
    await logout();
    setMenuOpen(false);
    router.push('/');
  };

  return (
    <header
      className={`fixed top-0 inset-x-0 z-50 transition-all duration-300 ${
        scrolled ? 'glass shadow-card' : 'bg-transparent border-b border-transparent'
      }`}
    >
      <nav className="max-w-7xl mx-auto px-4 sm:px-6 h-16 flex items-center justify-between">
        <Link href="/" className="flex items-center gap-2.5 group">
          <LogoMark className="h-8 w-8 group-hover:scale-105 transition-transform" />
          <span className="font-display text-lg font-bold tracking-tight text-white">
            Data<span className="text-gradient">Pilot</span>
          </span>
        </Link>

        {/* Desktop */}
        <div className="hidden md:flex items-center gap-1">
          {links.map((l) => (
            <Link key={l.href} href={l.href} className="btn-ghost">
              {l.label}
            </Link>
          ))}
        </div>

        <div className="hidden md:flex items-center gap-3">
          {isAuthenticated ? (
            <>
              <Link href="/datasets/upload" className="btn-primary !px-5 !py-2 text-sm">
                Upload Data
              </Link>
              <button onClick={handleLogout} className="btn-ghost" aria-label="Log out">
                Logout
              </button>
            </>
          ) : (
            <>
              <Link href="/auth/login" className="btn-ghost">
                Sign in
              </Link>
              <Link
                href={landing ? '/auth/register' : '/auth/register'}
                className="btn-primary !px-5 !py-2 text-sm"
              >
                Get started
                <ArrowRightIcon className="h-3.5 w-3.5" />
              </Link>
            </>
          )}
        </div>

        {/* Mobile toggle */}
        <button
          className="md:hidden p-2 rounded-lg text-slate-300 hover:bg-white/5"
          onClick={() => setMenuOpen((o) => !o)}
          aria-label="Toggle navigation menu"
        >
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" className="h-6 w-6">
            {menuOpen ? (
              <path d="M18 6L6 18M6 6l12 12" strokeLinecap="round" />
            ) : (
              <path d="M4 7h16M4 12h16M4 17h16" strokeLinecap="round" />
            )}
          </svg>
        </button>
      </nav>

      {/* Mobile menu */}
      {menuOpen && (
        <div className="md:hidden glass border-t border-white/10 px-4 pt-2 pb-4 space-y-1">
          {links.map((l) => (
            <Link
              key={l.href}
              href={l.href}
              className="block rounded-lg px-3 py-2.5 text-slate-200 hover:bg-white/5"
              onClick={() => setMenuOpen(false)}
            >
              {l.label}
            </Link>
          ))}
          <div className="pt-2 flex flex-col gap-2">
            {isAuthenticated ? (
              <>
                <Link href="/datasets/upload" className="btn-primary w-full !py-2.5 text-sm" onClick={() => setMenuOpen(false)}>
                  Upload Data
                </Link>
                <button onClick={handleLogout} className="btn-secondary w-full !py-2.5 text-sm">
                  Logout
                </button>
              </>
            ) : (
              <>
                <Link href="/auth/login" className="btn-secondary w-full !py-2.5 text-sm" onClick={() => setMenuOpen(false)}>
                  Sign in
                </Link>
                <Link href="/auth/register" className="btn-primary w-full !py-2.5 text-sm" onClick={() => setMenuOpen(false)}>
                  Get started free
                </Link>
              </>
            )}
          </div>
        </div>
      )}
    </header>
  );
}
