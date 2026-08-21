'use client';

import { useEffect, useState } from 'react';
import Link from 'next/link';
import apiClient from '@/lib/api';
import { Dataset } from '@/types';
import Navbar from '@/components/Navbar';
import { ErrorBanner, Spinner } from '@/components/Feedback';
import { ArrowRightIcon, DatabaseIcon, UploadIcon } from '@/components/icons';

const FORMAT_TINT: Record<string, string> = {
  csv: 'from-emerald-500/25 to-emerald-500/0 text-emerald-300',
  xlsx: 'from-sky-500/25 to-sky-500/0 text-sky-300',
  parquet: 'from-amber-500/25 to-amber-500/0 text-amber-300',
};

export default function DatasetsPage() {
  const [datasets, setDatasets] = useState<Dataset[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const fetchDatasets = async () => {
      try {
        const response = await apiClient.get<{ datasets: Dataset[] }>('/api/v1/datasets');
        setDatasets(response.data.datasets);
      } catch (err: any) {
        setError(err.response?.data?.detail || 'Unable to load datasets.');
      } finally {
        setIsLoading(false);
      }
    };

    fetchDatasets();
  }, []);

  return (
    <>
      <Navbar />

      <div className="max-w-6xl mx-auto px-4 sm:px-6 pt-32 pb-8 w-full">
        <div className="flex flex-col sm:flex-row justify-between sm:items-center gap-4 mb-10">
          <div>
            <p className="badge-pill mb-3 !py-1">Library</p>
            <h1 className="font-display text-4xl font-bold text-white tracking-tight">My datasets</h1>
            <p className="text-slate-400 mt-2">Browse uploaded data and view profiling details.</p>
          </div>
          <Link href="/datasets/upload" className="btn-primary self-start sm:self-auto">
            <UploadIcon className="h-4 w-4" />
            Upload new dataset
          </Link>
        </div>

        {isLoading && (
          <div className="card p-16">
            <Spinner label="Loading datasets…" />
          </div>
        )}

        {!isLoading && error && <ErrorBanner message={error} />}

        {!isLoading && !error && datasets.length === 0 && (
          <div className="card p-14 text-center relative overflow-hidden">
            <div className="orb w-[22rem] h-[22rem] -top-24 left-1/2 -translate-x-1/2 bg-indigo-600/15" aria-hidden="true" />
            <div className="relative">
              <span className="inline-flex rounded-2xl bg-gradient-to-b from-indigo-500/25 to-transparent border border-white/10 p-4 mb-5">
                <DatabaseIcon className="h-7 w-7 text-indigo-300" />
              </span>
              <h2 className="font-display text-xl font-semibold text-white">No datasets yet</h2>
              <p className="text-slate-400 mt-2 max-w-sm mx-auto">
                Upload a CSV, Excel or Parquet file and start asking questions in minutes.
              </p>
              <Link href="/datasets/upload" className="btn-primary mt-6">
                Upload your first dataset
                <ArrowRightIcon className="h-4 w-4" />
              </Link>
            </div>
          </div>
        )}

        {!isLoading && !error && datasets.length > 0 && (
          <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-5">
            {datasets.map((dataset) => (
              <Link
                key={dataset.id}
                href={`/datasets/${dataset.id}`}
                className="card card-hover p-6 flex flex-col group"
              >
                <div
                  className={`mb-4 inline-flex self-start rounded-xl border border-white/10 bg-gradient-to-b ${
                    FORMAT_TINT[dataset.file_format.toLowerCase()] ?? FORMAT_TINT.csv
                  } p-2.5`}
                >
                  <DatabaseIcon className="h-5 w-5" />
                </div>
                <h2 className="font-display font-semibold text-white text-lg leading-snug break-words group-hover:text-primary-soft transition-colors">
                  {dataset.name}
                </h2>
                <p className="text-slate-500 text-xs uppercase tracking-wider font-mono mt-1.5">
                  {dataset.file_format.toUpperCase()}
                </p>
                <div className="mt-auto pt-5 flex items-center justify-between text-sm">
                  <span className="text-slate-400">
                    {dataset.row_count.toLocaleString()} rows · {dataset.column_count} cols
                  </span>
                  <ArrowRightIcon className="h-4 w-4 text-slate-500 group-hover:text-white group-hover:translate-x-0.5 transition-all" />
                </div>
              </Link>
            ))}
          </div>
        )}
      </div>
    </>
  );
}
