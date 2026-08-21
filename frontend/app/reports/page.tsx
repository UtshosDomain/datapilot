'use client';

import { useEffect, useState } from 'react';
import Link from 'next/link';
import axios from 'axios';

interface Report {
  id: string;
  analysis_id: string;
  title: string;
  description: string | null;
  html_content: string | null;
  created_at: string;
  updated_at: string | null;
}

const formatDate = (iso: string) => {
  try {
    return new Date(iso).toLocaleString();
  } catch {
    return iso;
  }
};

export default function ReportsPage() {
  const [reports, setReports] = useState<Report[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [deletingId, setDeletingId] = useState<string | null>(null);

  const fetchReports = async () => {
    try {
      setLoading(true);
      setError(null);
      const token = localStorage.getItem('access_token');
      const response = await axios.get('/api/v1/reports/', {
        headers: { Authorization: `Bearer ${token}` },
      });
      setReports(response.data);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to load reports');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchReports();
  }, []);

  const handleDelete = async (reportId: string) => {
    if (!confirm('Delete this report? This cannot be undone.')) return;
    try {
      setDeletingId(reportId);
      const token = localStorage.getItem('access_token');
      await axios.delete(`/api/v1/reports/${reportId}`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      await fetchReports();
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to delete report');
    } finally {
      setDeletingId(null);
    }
  };

  if (loading) {
    return (
      <div className="max-w-6xl mx-auto py-12 px-4">
        <div className="text-center">
          <div className="inline-block animate-spin rounded-full h-8 w-8 border-b-2 border-blue-500" />
          <p className="mt-4 text-gray-600">Loading reports...</p>
        </div>
      </div>
    );
  }

  return (
    <div className="max-w-6xl mx-auto py-12 px-4 sm:px-6 lg:px-8">
      <div className="mb-8">
        <h1 className="text-3xl font-bold text-gray-900 mb-2">Reports</h1>
        <p className="text-gray-600">Generated reports from your analyses</p>
      </div>

      {error && (
        <div className="bg-red-50 border border-red-200 rounded-lg p-6 mb-8">
          <p className="text-red-700">{error}</p>
        </div>
      )}

      {reports.length === 0 ? (
        <div className="bg-white rounded-lg shadow-sm border border-gray-200 p-12 text-center">
          <h2 className="text-xl font-semibold text-gray-900 mb-2">No reports yet</h2>
          <p className="text-gray-600 mb-6">
            Generate a report from any completed analysis to see it here.
          </p>
          <Link
            href="/analyses"
            className="inline-block px-6 py-2 bg-blue-600 text-white rounded-lg font-semibold hover:bg-blue-700"
          >
            View Analyses
          </Link>
        </div>
      ) : (
        <div className="grid gap-4">
          {reports.map((report) => (
            <div
              key={report.id}
              className="bg-white rounded-lg shadow-sm border border-gray-200 p-6 hover:shadow-md transition-shadow"
            >
              <div className="flex items-start justify-between gap-4">
                <div className="flex-1 min-w-0">
                  <Link
                    href={`/reports/${report.id}`}
                    className="text-lg font-semibold text-gray-900 hover:text-blue-600 break-words"
                  >
                    {report.title}
                  </Link>
                  {report.description && (
                    <p className="text-gray-600 text-sm mt-1 break-words">
                      {report.description}
                    </p>
                  )}
                  <p className="text-gray-500 text-xs mt-2">
                    Created {formatDate(report.created_at)}
                    {report.updated_at && ` · Updated ${formatDate(report.updated_at)}`}
                  </p>
                </div>
                <div className="flex flex-col gap-2 shrink-0">
                  <Link
                    href={`/reports/${report.id}`}
                    className="text-sm px-3 py-1 rounded border border-blue-600 text-blue-600 hover:bg-blue-50 text-center"
                  >
                    View
                  </Link>
                  <a
                    href={`/api/v1/reports/${report.id}/pdf`}
                    className="text-sm px-3 py-1 rounded border border-green-600 text-green-600 hover:bg-green-50 text-center"
                    onClick={(e) => {
                      // Use fetch+blob so the Authorization header is sent
                      e.preventDefault();
                      (async () => {
                        try {
                          const token = localStorage.getItem('access_token');
                          const res = await axios.get(
                            `/api/v1/reports/${report.id}/pdf`,
                            {
                              headers: { Authorization: `Bearer ${token}` },
                              responseType: 'blob',
                                            },
                          );
                          const url = window.URL.createObjectURL(new Blob([res.data]));
                          const link = document.createElement('a');
                          link.href = url;
                          const safeTitle = (report.title || 'report')
                            .replace(/[^a-z0-9-_ ]/gi, '')
                            .replace(/\s+/g, '_')
                            .slice(0, 80);
                          link.setAttribute('download', `${safeTitle || 'report'}.pdf`);
                          document.body.appendChild(link);
                          link.click();
                          link.remove();
                          window.URL.revokeObjectURL(url);
                        } catch (err: any) {
                          if (err.response?.status === 501) {
                            alert('PDF generation is not available on this server.');
                          } else {
                            alert('Failed to download PDF.');
                          }
                        }
                      })();
                    }}
                  >
                    Download PDF
                  </a>
                  <button
                    onClick={() => handleDelete(report.id)}
                    disabled={deletingId === report.id}
                    className="text-sm px-3 py-1 rounded border border-red-600 text-red-600 hover:bg-red-50 disabled:opacity-50"
                  >
                    {deletingId === report.id ? 'Deleting…' : 'Delete'}
                  </button>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
