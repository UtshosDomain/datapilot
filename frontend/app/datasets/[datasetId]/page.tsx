'use client';

import { useEffect, useState } from 'react';
import { useParams } from 'next/navigation';
import Link from 'next/link';
import apiClient from '@/lib/api';
import { Dataset } from '@/types';
import Navbar from '@/components/Navbar';
import { ErrorBanner, Spinner } from '@/components/Feedback';
import { ArrowRightIcon, ChartIcon, DatabaseIcon, SparkleIcon } from '@/components/icons';

export default function DatasetDetailPage() {
  const { datasetId } = useParams();
  const [dataset, setDataset] = useState<Dataset | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const fetchDataset = async () => {
      try {
        const response = await apiClient.get<Dataset>(`/api/v1/datasets/${datasetId}`);
        setDataset(response.data);
      } catch (err: any) {
        setError(err.response?.data?.detail || 'Unable to load dataset.');
      } finally {
        setIsLoading(false);
      }
    };

    fetchDataset();
  }, [datasetId]);

  return (
    <>
      <Navbar />

      <div className="max-w-5xl mx-auto px-4 sm:px-6 pt-32 pb-8 w-full">
        <Link
          href="/datasets"
          className="text-sm text-slate-400 hover:text-white transition-colors inline-flex items-center gap-1.5 mb-6"
        >
          ← Back to datasets
        </Link>

        {isLoading ? (
          <div className="card p-16">
            <Spinner label="Loading dataset…" />
          </div>
        ) : error ? (
          <ErrorBanner message={error} />
        ) : dataset ? (
          <>
            {/* Header card */}
            <div className="card relative overflow-hidden p-8 sm:p-10 mb-6">
              <div className="orb w-[24rem] h-[24rem] -top-32 -right-24 bg-violet-600/15" aria-hidden="true" />
              <div className="relative">
                <span className="inline-flex rounded-xl bg-gradient-to-b from-indigo-500/25 to-transparent border border-white/10 p-3 mb-5">
                  <DatabaseIcon className="h-6 w-6 text-indigo-300" />
                </span>
                <h1 className="font-display text-3xl sm:text-4xl font-bold text-white tracking-tight break-words">
                  {dataset.name}
                </h1>
                <p className="text-slate-400 mt-3 max-w-2xl">
                  {dataset.description || 'No description provided.'}
                </p>

                <div className="mt-7 grid grid-cols-2 lg:grid-cols-4 gap-4">
                  {[
                    { label: 'Rows', value: dataset.row_count.toLocaleString() },
                    { label: 'Columns', value: String(dataset.column_count) },
                    { label: 'Format', value: dataset.file_format.toUpperCase() },
                    {
                      label: 'Uploaded',
                      value: new Date(dataset.uploaded_at).toLocaleDateString(undefined, {
                        year: 'numeric',
                        month: 'short',
                        day: 'numeric',
                      }),
                    },
                  ].map((s) => (
                    <div key={s.label} className="rounded-xl border border-white/[0.07] bg-night-800/60 px-4 py-3">
                      <p className="text-[11px] uppercase tracking-wider text-slate-500 font-semibold">{s.label}</p>
                      <p className="font-display font-semibold text-white mt-0.5 truncate">{s.value}</p>
                    </div>
                  ))}
                </div>

                <div className="mt-8 flex flex-wrap gap-3">
                  <Link href={`/datasets/${datasetId}/analyze`} className="btn-primary">
                    <SparkleIcon className="h-4 w-4" />
                    Ask a question
                  </Link>
                  <Link href="/datasets/upload" className="btn-secondary">
                    Replace file
                  </Link>
                </div>
              </div>
            </div>

            {/* Next steps */}
            <div className="grid md:grid-cols-2 gap-5">
              <Link href={`/datasets/${datasetId}/analyze`} className="card card-hover p-6 group">
                <span className="inline-flex rounded-xl bg-gradient-to-b from-violet-500/25 to-transparent border border-white/10 p-2.5 mb-4">
                  <ChartIcon className="h-5 w-5 text-violet-300" />
                </span>
                <h2 className="font-display font-semibold text-white">Start an analysis</h2>
                <p className="text-sm text-slate-400 mt-1.5">
                  Chat with this dataset — follow-up questions keep their context.
                </p>
                <span className="inline-flex items-center gap-1 text-sm text-primary-soft mt-4">
                  Open chat <ArrowRightIcon className="h-3.5 w-3.5 group-hover:translate-x-0.5 transition-transform" />
                </span>
              </Link>
              <Link href="/analyses" className="card card-hover p-6 group">
                <span className="inline-flex rounded-xl bg-gradient-to-b from-cyan-500/25 to-transparent border border-white/10 p-2.5 mb-4">
                  <SparkleIcon className="h-5 w-5 text-cyan-300" />
                </span>
                <h2 className="font-display font-semibold text-white">Past analyses</h2>
                <p className="text-sm text-slate-400 mt-1.5">
                  Revisit previous answers, SQL and validation reports.
                </p>
                <span className="inline-flex items-center gap-1 text-sm text-primary-soft mt-4">
                  View history <ArrowRightIcon className="h-3.5 w-3.5 group-hover:translate-x-0.5 transition-transform" />
                </span>
              </Link>
            </div>
          </>
        ) : (
          <div className="card p-14 text-center">
            <p className="text-slate-400">Dataset not found.</p>
          </div>
        )}
      </div>
    </>
  );
}
