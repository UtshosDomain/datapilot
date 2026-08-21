'use client';

import { useEffect, useState } from 'react';
import Link from 'next/link';
import axios from 'axios';

interface Analysis {
  id: string;
  dataset_id: string;
  question: string;
  status: string;
  created_at: string;
  updated_at: string | null;
}

const STATUS_BADGE: Record<string, { label: string; classes: string }> = {
  completed: { label: 'Completed', classes: 'bg-green-100 text-green-800' },
  failed: { label: 'Failed', classes: 'bg-red-100 text-red-800' },
  pending: { label: 'Pending', classes: 'bg-yellow-100 text-yellow-800' },
  running: { label: 'Running', classes: 'bg-blue-100 text-blue-800' },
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

  if (loading) {
    return (
      <div className="max-w-6xl mx-auto py-12 px-4">
        <div className="text-center">
          <div className="inline-block animate-spin rounded-full h-8 w-8 border-b-2 border-blue-500" />
          <p className="mt-4 text-gray-600">Loading analyses...</p>
        </div>
      </div>
    );
  }

  return (
    <div className="max-w-6xl mx-auto py-12 px-4 sm:px-6 lg:px-8">
      <div className="mb-8">
        <h1 className="text-3xl font-bold text-gray-900 mb-2">Analysis History</h1>
        <p className="text-gray-600">View your past data analyses and results</p>
      </div>

      {error && (
        <div className="bg-red-50 border border-red-200 rounded-lg p-6 mb-8">
          <p className="text-red-700">{error}</p>
        </div>
      )}

      {analyses.length === 0 ? (
        <div className="bg-white rounded-lg shadow-sm border border-gray-200 p-12 text-center">
          <h2 className="text-xl font-semibold text-gray-900 mb-2">No analyses yet</h2>
          <p className="text-gray-600 mb-6">Start by uploading a dataset and asking questions</p>
          <Link
            href="/datasets"
            className="inline-block px-6 py-2 bg-blue-600 text-white rounded-lg font-semibold hover:bg-blue-700"
          >
            Go to Datasets
          </Link>
        </div>
      ) : (
        <div className="grid gap-6">
          {analyses.map((analysis) => {
            const badge = STATUS_BADGE[analysis.status] || {
              label: analysis.status,
              classes: 'bg-gray-100 text-gray-800',
            };
            return (
              <Link
                key={analysis.id}
                href={`/analyses/${analysis.id}`}
                className="bg-white rounded-lg shadow-sm border border-gray-200 p-6 hover:shadow-md transition-shadow"
              >
                <div className="flex items-start justify-between gap-4">
                  <div className="flex-1 min-w-0">
                    <h3 className="text-lg font-semibold text-gray-900 break-words">
                      {analysis.question}
                    </h3>
                    <p className="text-gray-600 text-sm mt-1">
                      {new Date(analysis.created_at).toLocaleString()}
                    </p>
                  </div>
                  <span
                    className={`inline-block ${badge.classes} px-3 py-1 rounded-full text-sm font-semibold shrink-0`}
                  >
                    {badge.label}
                  </span>
                </div>
              </Link>
            );
          })}
        </div>
      )}
    </div>
  );
}
