'use client';

import { useState, ReactNode } from 'react';
import Link from 'next/link';
import Navbar from '@/components/Navbar';
import { LogoMark, ShieldIcon, SparkleIcon } from '@/components/icons';

export default function AuthShell({
  title,
  subtitle,
  children,
  footer,
}: {
  title: string;
  subtitle: string;
  children: ReactNode;
  footer: ReactNode;
}) {
  const [mounted] = useState(true);

  return (
    <div className="relative min-h-screen flex flex-col">
      <Navbar />

      {/* ambient */}
      <div className="absolute inset-0 -z-10 overflow-hidden pointer-events-none" aria-hidden="true">
        <div className="orb w-[36rem] h-[36rem] -top-32 -right-32 bg-violet-600/20" />
        <div className="orb w-[30rem] h-[30rem] bottom-0 -left-32 bg-indigo-600/20" />
        <div className="absolute inset-0 grid-bg opacity-70" />
      </div>

      <div className="flex-1 flex items-center justify-center px-4 pt-28 pb-16">
        <div className="w-full max-w-4xl grid lg:grid-cols-[1fr_1.05fr] gap-0 card overflow-hidden animate-fade-up">
          {/* Brand panel */}
          <div className="hidden lg:flex flex-col justify-between p-10 bg-gradient-to-br from-indigo-600/15 via-violet-600/10 to-transparent border-r border-white/[0.07]">
            <div>
              <LogoMark className="h-11 w-11 mb-8" />
              <h2 className="font-display text-3xl font-bold text-white leading-tight">
                Your data has
                <br />
                <span className="text-gradient">answers.</span>
              </h2>
              <p className="mt-4 text-sm text-slate-400 leading-relaxed max-w-xs">
                Join and turn spreadsheets into validated insight — SQL written
                for you, charts drawn for you, every number verified.
              </p>
            </div>

            <ul className="space-y-4 mt-10">
              <li className="flex items-start gap-3">
                <span className="mt-0.5 rounded-lg bg-white/[0.06] border border-white/10 p-1.5">
                  <SparkleIcon className="h-4 w-4 text-violet-300" />
                </span>
                <p className="text-sm text-slate-300">Natural-language questions → real SQL</p>
              </li>
              <li className="flex items-start gap-3">
                <span className="mt-0.5 rounded-lg bg-white/[0.06] border border-white/10 p-1.5">
                  <ShieldIcon className="h-4 w-4 text-emerald-300" />
                </span>
                <p className="text-sm text-slate-300">Every claim validated &amp; confidence-scored</p>
              </li>
            </ul>
          </div>

          {/* Form panel */}
          <div className={`p-8 sm:p-10 ${mounted ? 'animate-fade-up' : ''}`}>
            <div className="lg:hidden flex items-center gap-2 mb-6">
              <LogoMark className="h-8 w-8" />
              <span className="font-display font-bold text-white">DataPilot</span>
            </div>

            <h1 className="font-display text-2xl font-bold text-white">{title}</h1>
            <p className="mt-2 text-sm text-slate-400">{subtitle}</p>

            <div className="mt-7">{children}</div>

            <p className="text-center text-sm text-slate-400 mt-7">{footer}</p>

            <p className="text-center text-[11px] text-slate-600 mt-6 flex items-center justify-center gap-1.5">
              <ShieldIcon className="h-3.5 w-3.5" />
              Passwords are bcrypt-hashed · JWT sessions · TLS everywhere
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}
