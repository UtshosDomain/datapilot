'use client';

import { useCallback, useEffect, useState } from 'react';
import Link from 'next/link';
import { useRouter } from 'next/navigation';
import axios from 'axios';
import { useAuthStore } from '@/hooks/useAuth';
import { ErrorBanner, Spinner } from '@/components/Feedback';

interface Stats {
  datasets: number;
  analyses: number;
  reports: number;
}

interface StatCardProps {
  label: string;
  value: number | null;
  caption: string;
  href?: string;
  linkText?: string;
}

function StatCard({ label, value, caption, href, linkText }: StatCardProps) {
  return (
    <div className="bg-white p-6 rounded-lg border border-gray-200 shadow-sm flex flex-col">
      <h3 className="text-gray-600 text-sm font-semibold mb-2">{label}</h3>
      <p className="text-3xl font-bold text-gray-900">
        {value === null ? '–' : value}
      </p>
      <p className="text-gray-600 text-sm mt-1">{caption}</p>
      {href && linkText && (
        <Link
          href={href}
          className="text-sm text-blue-600 hover:underline mt-3 self-start"
        >
          {linkText} →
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
      <div className="max-w-6xl mx-auto py-12 px-4" aria-label="Dashboard loading">
        <Spinner label="Checking your session…" />
      </div>
    );
  }

  return (
    <div>
      <div className="flex justify-between items-center mb-8">
        <h1 className="text-4xl font-bold text-gray-900">Dashboard</h1>
        <button
          onClick={handleLogout}
          aria-label="Log out of DataPilot"
          className="px-4 py-2 bg-red-600 text-white rounded-lg hover:bg-red-700 transition"
        >
          Logout
        </button>
      </div>

      <p className="text-gray-600 -mt-6 mb-8">
        Welcome back{user?.full_name ? `, ${user.full_name}` : ''}. Here&apos;s an
        overview of your workspace.
      </p>

      {error && <ErrorBanner message={error} onRetry={fetchStats} />}
      {statsLoading && !stats && <Spinner label="Loading your stats…" />}

      <div className="grid md:grid-cols-2 lg:grid-cols-4 gap-6 mb-8">
        <StatCard
          label="Datasets"
          value={stats?.datasets ?? null}
          caption="Uploaded datasets"
          href="/datasets"
          linkText="Manage datasets"
        />
        <StatCard
          label="Analyses"
          value={stats?.analyses ?? null}
          caption="Questions answered"
          href="/analyses"
          linkText="View history"
        />
        <StatCard
          label="Reports"
          value={stats?.reports ?? null}
          caption="Generated reports"
          href="/reports"
          linkText="Open reports"
        />
        <StatCard
          label="Get started"
          value={null}
          caption="Upload a file to begin"
          href="/datasets/upload"
          linkText="Upload data"
        />
      </div>

      <section className="bg-blue-50 border border-blue-200 rounded-lg p-8">
        <h2 className="text-2xl font-bold text-gray-900 mb-4">Get Started</h2>
        <p className="text-gray-600 mb-6">
          Welcome to DataPilot! To begin your data analysis journey:
        </p>
        <ol className="space-y-3 mb-6">
          <li className="flex items-start gap-3">
            <span className="flex-shrink-0 w-6 h-6 bg-primary text-white rounded-full flex items-center justify-center text-sm font-semibold">
              1
            </span>
            <span className="text-gray-700">Upload a CSV, Excel, or Parquet file</span>
          </li>
          <li className="flex items-start gap-3">
            <span className="flex-shrink-0 w-6 h-6 bg-primary text-white rounded-full flex items-center justify-center text-sm font-semibold">
              2
            </span>
            <span className="text-gray-700">Explore your data with automatic profiling</span>
          </li>
          <li className="flex items-start gap-3">
            <span className="flex-shrink-0 w-6 h-6 bg-primary text-white rounded-full flex items-center justify-center text-sm font-semibold">
              3
            </span>
            <span className="text-gray-700">Ask natural-language questions about your data</span>
          </li>
          <li className="flex items-start gap-3">
            <span className="flex-shrink-0 w-6 h-6 bg-primary text-white rounded-full flex items-center justify-center text-sm font-semibold">
              4
            </span>
            <span className="text-gray-700">Receive AI-generated insights and visualizations</span>
          </li>
        </ol>
        <Link
          href="/datasets/upload"
          className="inline-block px-6 py-3 bg-primary text-white rounded-lg font-semibold hover:bg-secondary transition"
        >
          Upload Your First Dataset
        </Link>
      </section>
    </div>
  );
}
