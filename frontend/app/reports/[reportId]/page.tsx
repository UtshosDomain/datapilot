'use client';

import { useEffect, useState } from 'react';
import { useParams } from 'next/navigation';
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
      <div className="min-h-screen bg-gray-50 p-8">
        <div className="max-w-5xl mx-auto text-center">
          <div className="inline-block animate-spin rounded-full h-8 w-8 border-b-2 border-blue-500" />
          <p className="mt-4 text-gray-600">Loading report...</p>
        </div>
      </div>
    );
  }

  if (error || !report) {
    return (
      <div className="min-h-screen bg-gray-50 p-8">
        <div className="max-w-5xl mx-auto">
          <div className="bg-red-50 border border-red-200 rounded-lg p-6">
            <h2 className="text-lg font-semibold text-red-900">Error</h2>
            <p className="text-red-700 mt-2">{error || 'Report not found'}</p>
            <Link href="/reports" className="inline-block mt-4 text-blue-600 hover:underline">
              ← Back to Reports
            </Link>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gray-50 p-8">
      <div className="max-w-5xl mx-auto">
        {/* Header */}
        <div className="mb-6 flex flex-col gap-2">
          <Link href="/reports" className="text-blue-600 hover:underline text-sm">
            ← Back to Reports
          </Link>
          <div className="flex flex-col sm:flex-row sm:items-start sm:justify-between gap-4">
            <div>
              <h1 className="text-3xl font-bold text-gray-900 break-words">{report.title}</h1>
              {report.description && (
                <p className="text-gray-600 mt-2 break-words">{report.description}</p>
              )}
              <p className="text-gray-500 text-sm mt-2">
                Created {new Date(report.created_at).toLocaleString()}
                {report.updated_at && ` · Updated ${new Date(report.updated_at).toLocaleString()}`}
              </p>
            </div>
            <button
              onClick={handleDownload}
              disabled={downloading}
              className="px-4 py-2 bg-green-600 text-white rounded-lg font-semibold hover:bg-green-700 disabled:opacity-50 shrink-0"
            >
              {downloading ? 'Preparing…' : 'Download PDF'}
            </button>
          </div>
          {downloadError && (
            <p className="text-sm text-red-600">{downloadError}</p>
          )}
        </div>

        {/* Report HTML preview */}
        <div className="bg-white rounded-lg shadow-md overflow-hidden">
          {report.html_content ? (
            <iframe
              title="Report preview"
              srcDoc={report.html_content}
              className="w-full"
              style={{ height: '70vh', border: 0 }}
            />
          ) : (
            <div className="p-12 text-center text-gray-500">
              No report content available.
            </div>
          )}
        </div>

        {/* Footer meta */}
        <div className="mt-6 text-sm text-gray-500">
          Report ID: <span className="font-mono">{report.id}</span>
          {' · '}
          Analysis ID:{' '}
          <Link href={`/analyses/${report.analysis_id}`} className="text-blue-600 hover:underline font-mono">
            {report.analysis_id}
          </Link>
        </div>
      </div>
    </div>
  );
}
