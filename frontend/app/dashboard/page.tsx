'use client';

import { useCallback, useEffect, useState } from 'react';
import Link from 'next/link';
import { useRouter } from 'next/navigation';
import axios from 'axios';
import { useAuthStore } from '@/hooks/useAuth';
import { ErrorBanner, Spinner } from '@/components/Feedback';
import Navbar from '@/components/Navbar';
import {
  ArrowRightIcon,
  ChartIcon,
  DatabaseIcon,
  DocIcon,
  UploadIcon,
} from '@/components/icons';

interface Stats {
  datasets: number;
  analyses: number;
  reports: number;
}

interface StatCardProps {
  icon: React.ComponentType<{ className?: string }>;
  label: string;
  value: number | null;
  caption: string;
  href?: string;
  linkText?: string;
  tint: string;
}

function StatCard({ icon: Icon, label, value, caption, href, linkText, tint }: StatCardProps) {
  return (
    <div className="card card-hover p-6 flex flex-col relative overflow-hidden">
      <div className="absolute inset-x-0 top-0 h-px bg-gradient-to-r from-transparent via-white/20 to-transparent" />
      <div className={`mb-4 inline-flex self-start rounded-xl border border-white/10 bg-gradient-to-b ${tint} p-2.5`}>
        <Icon className="h-5 w-5" />
      </div>
      <h3 className="text-slate-400 text-xs font-semibold uppercase tracking-wider">{label}</h3>
      <p className="font-display text-4xl font-bold text-white mt-1.5">
        {value === null ? '–' : value}
      </p>
      <p className="text-slate-500 text-sm mt-1">{caption}</p>
      {href && linkText && (
        <Link
          href={href}
          className="inline-flex items-center gap-1 text-sm font-medium text-primary-soft hover:text-white mt-4"
        >
          {linkText}
          <ArrowRightIcon className="h-3.5 w-3.5" />
        </Link>
      )}
    </div>
  );
}

export default function DashboardPage() {
  const router = useRouter();
  const { isAuthenticated, user, logout, checkAuth } = useAuthStore();
  const [stats, setStats] = useState<Stats | null>(null);
  const [statsLoading, setStatsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    checkAuth();
    if (!isAuthenticated) {
      router.push('/auth/login');
    }
  }, [isAuthenticated, router, checkAuth]);

  const fetchStats = useCallback(async () => {
    setStatsLoading(true);
    setError(null);
    try {
      const token = localStorage.getItem('access_token');
      const headers = token ? { Authorization: `Bearer ${token}` } : undefined;
      const [datasets, analyses, reports] = await Promise.all([
        axios.get('/api/v1/datasets/', { headers }),
        axios.get('/api/v1/analyses/?limit=200', { headers }),
        axios.get('/api/v1/reports/', { headers }),
      ]);
      const datasetCount = Array.isArray(datasets.data?.datasets)
        ? datasets.data.datasets.length
        : 0;
      setStats({
        datasets: datasetCount,
        analyses: Array.isArray(analyses.data) ? analyses.data.length : 0,
        reports: Array.isArray(reports.data) ? reports.data.length : 0,
      });
    } catch (err: unknown) {
      const detail = (
        err as { response?: { data?: { detail?: string } } }
      )?.response?.data?.detail;
      setError(typeof detail === 'string' ? detail : 'Failed to load dashboard stats');
    } finally {
      setStatsLoading(false);
    }
  }, []);

  useEffect(() => {
    if (isAuthenticated) {
      fetchStats();
    }
  }, [isAuthenticated, fetchStats]);

  const handleLogout = async () => {
    await logout();
    router.push('/');
  };

  if (!isAuthenticated) {
    return (
      <>
        <Navbar />
        <div className="max-w-6xl mx-auto py-40 px-4" aria-label="Dashboard loading">
          <Spinner label="Checking your session…" />
        </div>
      </>
    );
  }

  return (
    <>
      <Navbar />

      <div className="max-w-7xl mx-auto px-4 sm:px-6 pt-32 pb-8 w-full">
        <div className="flex flex-col sm:flex-row justify-between sm:items-center gap-4 mb-10">
          <div>
            <p className="badge-pill mb-3 !py-1">Workspace</p>
            <h1 className="font-display text-4xl font-bold text-white tracking-tight">
              Welcome back{user?.full_name ? `, ${user.full_name.split(' ')[0]}` : ''}
            </h1>
            <p className="text-slate-400 mt-2">
              Here&apos;s what&apos;s happening across your data.
            </p>
          </div>
          <button onClick={handleLogout} aria-label="Log out of DataPilot" className="btn-secondary text-sm self-start sm:self-auto">
            Logout
          </button>
        </div>

        {error && <ErrorBanner message={error} onRetry={fetchStats} />}
        {statsLoading && !stats && <Spinner label="Loading your stats…" />}

        <div className="grid md:grid-cols-2 lg:grid-cols-4 gap-5 mb-12">
          <StatCard
            icon={DatabaseIcon}
            label="Datasets"
            value={stats?.datasets ?? null}
            caption="Uploaded data files"
            href="/datasets"
            linkText="Manage datasets"
            tint="from-indigo-500/25 to-indigo-500/0 text-indigo-300"
          />
          <StatCard
            icon={ChartIcon}
            label="Analyses"
            value={stats?.analyses ?? null}
            caption="Questions answered"
            href="/analyses"
            linkText="View history"
            tint="from-violet-500/25 to-violet-500/0 text-violet-300"
          />
          <StatCard
            icon={DocIcon}
            label="Reports"
            value={stats?.reports ?? null}
            caption="Business documents"
            href="/reports"
            linkText="Open reports"
            tint="from-cyan-500/25 to-cyan-500/0 text-cyan-300"
          />
          <StatCard
            icon={UploadIcon}
            label="Get started"
            value={null}
            caption="Upload a file to begin"
            href="/datasets/upload"
            linkText="Upload data"
            tint="from-emerald-500/25 to-emerald-500/0 text-emerald-300"
          />
        </div>

        <section className="card relative overflow-hidden">
          <div className="orb w-[24rem] h-[24rem] -top-32 -right-20 bg-indigo-600/15" aria-hidden="true" />
          <div className="p-8 sm:p-10 relative">
            <div className="flex items-center gap-3 mb-6">
              <span className="rounded-xl bg-gradient-to-b from-indigo-500/25 to-indigo-500/0 border border-white/10 p-2.5">
                <BoltIconSmall />
              </span>
              <h2 className="font-display text-2xl font-bold text-white">Get started</h2>
            </div>
            <div className="grid md:grid-cols-[auto_1fr_auto] gap-6 items-center">
              <ol className="space-y-3">
                {[
                  'Upload a CSV, Excel, or Parquet file',
                  'Explore your data with automatic profiling',
                  'Ask natural-language questions about your data',
                  'Receive validated insights and visualizations',
                ].map((step, i) => (
                  <li key={i} className="flex items-center gap-3">
                    <span className="flex-shrink-0 h-7 w-7 rounded-full bg-gradient-to-br from-indigo-500 to-violet-600 text-white flex items-center justify-center text-xs font-bold shadow-glow">
                      {i + 1}
                    </span>
                    <span className="text-sm text-slate-300">{step}</span>
                  </li>
                ))}
              </ol>
              <div className="hidden md:block h-16 w-px bg-white/[0.07]" />
              <Link href="/datasets/upload" className="btn-primary whitespace-nowrap">
                <UploadIcon className="h-4 w-4" />
                Upload your first dataset
              </Link>
            </div>
          </div>
        </section>
      </div>
    </>
  );
}

function BoltIconSmall() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" className="h-5 w-5 text-indigo-300">
      <polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2" />
    </svg>
  );
}
