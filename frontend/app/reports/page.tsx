'use client';

import { useEffect, useState } from 'react';
import Link from 'next/link';
import axios from 'axios';
import Navbar from '@/components/Navbar';
import { ErrorBanner, Spinner } from '@/components/Feedback';
import { ArrowRightIcon, DocIcon } from '@/components/icons';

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
      <>
        <Navbar />
        <div className="max-w-5xl mx-auto pt-40 px-4">
          <Spinner label="Loading reports…" />
        </div>
      </>
    );
  }

  return (
    <>
      <Navbar />

      <div className="max-w-5xl mx-auto px-4 sm:px-6 pt-32 pb-8 w-full">
        <div className="mb-10">
          <p className="badge-pill mb-3 !py-1">Documents</p>
          <h1 className="font-display text-4xl font-bold text-white tracking-tight">Reports</h1>
          <p className="text-slate-400 mt-2">Executive summaries generated from your analyses.</p>
        </div>

        {error && <ErrorBanner message={error} onRetry={fetchReports} />}

        {!loading && !error && reports.length === 0 && (
          <div className="card p-14 text-center relative overflow-hidden">
            <div className="orb w-[22rem] h-[22rem] -top-24 left-1/2 -translate-x-1/2 bg-cyan-500/10" aria-hidden="true" />
            <div className="relative">
              <span className="inline-flex rounded-2xl bg-gradient-to-b from-cyan-500/25 to-transparent border border-white/10 p-4 mb-5">
                <DocIcon className="h-7 w-7 text-cyan-300" />
              </span>
              <h2 className="font-display text-xl font-semibold text-white">No reports yet</h2>
              <p className="text-slate-400 mt-2 max-w-sm mx-auto">
                Generate a report from any completed analysis to see it here.
              </p>
              <Link href="/analyses" className="btn-primary mt-6">
                View analyses
                <ArrowRightIcon className="h-4 w-4" />
              </Link>
            </div>
          </div>
        )}

        {!loading && reports.length > 0 && (
          <div className="space-y-4">
            {reports.map((report) => (
              <div key={report.id} className="card card-hover p-6">
                <div className="flex flex-col sm:flex-row sm:items-start justify-between gap-4">
                  <div className="flex-1 min-w-0">
                    <Link
                      href={`/reports/${report.id}`}
                      className="font-display font-semibold text-white hover:text-primary-soft break-words transition-colors"
                    >
                      {report.title}
                    </Link>
                    {report.description && (
                      <p className="text-slate-400 text-sm mt-1.5 break-words leading-relaxed">
                        {report.description}
                      </p>
                    )}
                    <p className="text-slate-500 text-xs mt-2.5">
                      Created {formatDate(report.created_at)}
                      {report.updated_at && ` · Updated ${formatDate(report.updated_at)}`}
                    </p>
                  </div>
                  <div className="flex sm:flex-col gap-2 shrink-0">
                    <Link
                      href={`/reports/${report.id}`}
                      className="btn-secondary !py-1.5 !px-3.5 text-xs"
                    >
                      View
                    </Link>
                    <a
                      href={`/api/v1/reports/${report.id}/pdf`}
                      className="btn-secondary !py-1.5 !px-3.5 text-xs"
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
                      className="text-xs font-medium px-3.5 py-1.5 rounded-lg border border-rose-400/30 bg-rose-400/5 text-rose-300 hover:bg-rose-400/15 disabled:opacity-50 transition"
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
    </>
  );
}
