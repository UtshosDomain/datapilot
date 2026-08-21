'use client';

import { useEffect, useState } from 'react';
import { useParams } from 'next/navigation';
import Link from 'next/link';
import axios from 'axios';
import Navbar from '@/components/Navbar';
import { ErrorBanner, Spinner } from '@/components/Feedback';
import { DocIcon } from '@/components/icons';

interface Report {
  id: string;
  analysis_id: string;
  title: string;
  description: string | null;
  html_content: string | null;
  created_at: string;
  updated_at: string | null;
}

export default function ReportDetailPage() {
  const params = useParams();
  const reportId = params.reportId as string;

  const [report, setReport] = useState<Report | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [downloading, setDownloading] = useState(false);
  const [downloadError, setDownloadError] = useState<string | null>(null);

  useEffect(() => {
    const fetchReport = async () => {
      try {
        setLoading(true);
        const token = localStorage.getItem('access_token');
        const response = await axios.get(`/api/v1/reports/${reportId}`, {
          headers: { Authorization: `Bearer ${token}` },
        });
        setReport(response.data);
      } catch (err: any) {
        setError(err.response?.data?.detail || 'Failed to load report');
      } finally {
        setLoading(false);
      }
    };

    if (reportId) {
      fetchReport();
    }
  }, [reportId]);

  const handleDownload = async () => {
    if (!report) return;
    try {
      setDownloading(true);
      setDownloadError(null);
      const token = localStorage.getItem('access_token');
      const res = await axios.get(`/api/v1/reports/${report.id}/pdf`, {
        headers: { Authorization: `Bearer ${token}` },
        responseType: 'blob',
      });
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
        setDownloadError('PDF generation is not available on this server.');
      } else {
        setDownloadError('Failed to download PDF.');
      }
    } finally {
      setDownloading(false);
    }
  };

  if (loading) {
    return (
      <>
        <Navbar />
        <div className="max-w-5xl mx-auto pt-40 px-4">
          <Spinner label="Loading report…" />
        </div>
      </>
    );
  }

  if (error || !report) {
    return (
      <>
        <Navbar />
        <div className="max-w-3xl mx-auto px-4 pt-32">
          <ErrorBanner message={error || 'Report not found'} />
          <Link href="/reports" className="btn-secondary !py-2 text-sm">
            ← Back to reports
          </Link>
        </div>
      </>
    );
  }

  return (
    <>
      <Navbar />

      <div className="max-w-5xl mx-auto px-4 sm:px-6 pt-32 pb-8 w-full">
        {/* Header */}
        <Link href="/reports" className="text-sm text-slate-400 hover:text-white transition-colors inline-flex items-center gap-1.5 mb-6">
          ← Back to reports
        </Link>

        <div className="card relative overflow-hidden p-6 sm:p-8 mb-6">
          <div className="orb w-[22rem] h-[22rem] -top-28 -right-24 bg-cyan-500/10" aria-hidden="true" />
          <div className="relative flex flex-col lg:flex-row lg:items-start justify-between gap-5">
            <div className="min-w-0">
              <span className="inline-flex rounded-xl bg-gradient-to-b from-cyan-500/25 to-transparent border border-white/10 p-2.5 mb-4">
                <DocIcon className="h-5 w-5 text-cyan-300" />
              </span>
              <h1 className="font-display text-2xl sm:text-3xl font-bold text-white tracking-tight break-words">
                {report.title}
              </h1>
              {report.description && (
                <p className="text-slate-400 mt-2 break-words">{report.description}</p>
              )}
              <p className="text-slate-500 text-xs mt-3">
                Created {new Date(report.created_at).toLocaleString()}
                {report.updated_at && ` · Updated ${new Date(report.updated_at).toLocaleString()}`}
              </p>
            </div>
            <button
              onClick={handleDownload}
              disabled={downloading}
              className="btn-primary shrink-0 self-start"
            >
              {downloading ? (
                <span className="h-4 w-4 border-2 border-white/40 border-t-white rounded-full animate-spin" />
              ) : (
                <DocIcon className="h-4 w-4" />
              )}
              Download PDF
            </button>
          </div>
          {downloadError && (
            <p className="text-sm text-rose-400 mt-4">{downloadError}</p>
          )}
        </div>

        {/* Report HTML preview */}
        <div className="rounded-2xl border border-white/[0.07] bg-night-900 overflow-hidden shadow-card">
          {report.html_content ? (
            <iframe
              title="Report preview"
              srcDoc={report.html_content}
              className="w-full"
              style={{ height: '70vh', border: 0 }}
            />
          ) : (
            <div className="p-14 text-center text-slate-500">No report content available.</div>
          )}
        </div>

        {/* Footer meta */}
        <div className="mt-6 text-xs text-slate-500 flex flex-wrap items-center gap-x-2 gap-y-1">
          <span>Report ID: <span className="font-mono">{report.id}</span></span>
          <span aria-hidden="true">·</span>
          <span>Analysis:</span>
          <Link href={`/analyses/${report.analysis_id}`} className="text-primary-soft hover:text-white transition-colors font-mono break-all">
            {report.analysis_id}
          </Link>
        </div>
      </div>
    </>
  );
}
