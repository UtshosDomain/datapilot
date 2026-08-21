'use client';

import { useEffect, useState } from 'react';
import Link from 'next/link';
import axios from 'axios';
import Navbar from '@/components/Navbar';
import { ErrorBanner, Spinner } from '@/components/Feedback';
import { ArrowRightIcon, ChartIcon } from '@/components/icons';

interface Analysis {
  id: string;
  dataset_id: string;
  question: string;
  status: string;
  created_at: string;
  updated_at: string | null;
}

const STATUS_BADGE: Record<string, { label: string; dot: string; classes: string }> = {
  completed: { label: 'Completed', dot: 'bg-emerald-400', classes: 'text-emerald-300 border-emerald-400/30 bg-emerald-400/10' },
  failed: { label: 'Failed', dot: 'bg-rose-400', classes: 'text-rose-300 border-rose-400/30 bg-rose-400/10' },
  pending: { label: 'Pending', dot: 'bg-amber-400', classes: 'text-amber-300 border-amber-400/30 bg-amber-400/10' },
  running: { label: 'Running', dot: 'bg-indigo-400', classes: 'text-indigo-300 border-indigo-400/30 bg-indigo-400/10' },
};

export default function AnalysesPage() {
  const [analyses, setAnalyses] = useState<Analysis[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const fetchAnalyses = async () => {
      try {
        setLoading(true);
        const token = localStorage.getItem('access_token');
        const response = await axios.get('/api/v1/analyses/', {
          headers: { Authorization: `Bearer ${token}` },
        });
        setAnalyses(response.data || []);
      } catch (err: any) {
        setError(err.response?.data?.detail || 'Failed to load analyses');
      } finally {
        setLoading(false);
      }
    };

    fetchAnalyses();
  }, []);

  return (
    <>
      <Navbar />

      <div className="max-w-5xl mx-auto px-4 sm:px-6 pt-32 pb-8 w-full">
        <div className="mb-10">
          <p className="badge-pill mb-3 !py-1">History</p>
          <h1 className="font-display text-4xl font-bold text-white tracking-tight">Analyses</h1>
          <p className="text-slate-400 mt-2">Every question you&apos;ve asked, with validated answers.</p>
        </div>

        {loading && (
          <div className="card p-16">
            <Spinner label="Loading analyses…" />
          </div>
        )}

        {!loading && error && <ErrorBanner message={error} />}

        {!loading && !error && analyses.length === 0 && (
          <div className="card p-14 text-center relative overflow-hidden">
            <div className="orb w-[22rem] h-[22rem] -top-24 left-1/2 -translate-x-1/2 bg-violet-600/15" aria-hidden="true" />
            <div className="relative">
              <span className="inline-flex rounded-2xl bg-gradient-to-b from-violet-500/25 to-transparent border border-white/10 p-4 mb-5">
                <ChartIcon className="h-7 w-7 text-violet-300" />
              </span>
              <h2 className="font-display text-xl font-semibold text-white">No analyses yet</h2>
              <p className="text-slate-400 mt-2 max-w-sm mx-auto">
                Start by opening a dataset and asking your first question.
              </p>
              <Link href="/datasets" className="btn-primary mt-6">
                Go to datasets
                <ArrowRightIcon className="h-4 w-4" />
              </Link>
            </div>
          </div>
        )}

        {!loading && !error && analyses.length > 0 && (
          <div className="space-y-3">
            {analyses.map((analysis) => {
              const badge = STATUS_BADGE[analysis.status] || {
                label: analysis.status,
                dot: 'bg-slate-400',
                classes: 'text-slate-300 border-white/10 bg-white/5',
              };
              return (
                <Link
                  key={analysis.id}
                  href={`/analyses/${analysis.id}`}
                  className="card card-hover p-5 sm:p-6 flex items-start justify-between gap-4 group"
                >
                  <div className="flex-1 min-w-0">
                    <h3 className="font-medium text-white break-words leading-snug group-hover:text-primary-soft transition-colors">
                      {analysis.question}
                    </h3>
                    <p className="text-slate-500 text-xs mt-1.5">
                      {new Date(analysis.created_at).toLocaleString()}
                    </p>
                  </div>
                  <div className="flex items-center gap-3 shrink-0">
                    <span
                      className={`inline-flex items-center gap-1.5 border ${badge.classes} px-2.5 py-1 rounded-full text-xs font-semibold`}
                    >
                      <span className={`h-1.5 w-1.5 rounded-full ${badge.dot}`} />
                      {badge.label}
                    </span>
                    <ArrowRightIcon className="h-4 w-4 text-slate-500 group-hover:text-white group-hover:translate-x-0.5 transition-all" />
                  </div>
                </Link>
              );
            })}
          </div>
        )}
      </div>
    </>
  );
}
