'use client';

import { useEffect, useState } from 'react';
import { useParams, useRouter } from 'next/navigation';
import dynamic from 'next/dynamic';
import axios from 'axios';
import Link from 'next/link';

const PlotlyChart = dynamic(() => import('@/components/PlotlyChart'), { ssr: false });

interface AnalysisResult {
  id: string;
  dataset_id: string;
  question: string;
  status: string;
  sql_query: string | null;
  result_json: {
    columns: string[];
    rows: Record<string, any>[];
  } | null;
  chart_json: Record<string, any> | null;
  created_at: string;
  updated_at: string | null;
}

export default function AnalysisResultPage() {
  const params = useParams();
  const router = useRouter();
  const analysisId = params.analysisId as string;

  const [analysis, setAnalysis] = useState<AnalysisResult | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [showCode, setShowCode] = useState(false);

  useEffect(() => {
    const fetchAnalysis = async () => {
      try {
        setLoading(true);
        const token = localStorage.getItem('access_token');
        const response = await axios.get(`/api/v1/analyses/${analysisId}`, {
          headers: { Authorization: `Bearer ${token}` },
        });
        setAnalysis(response.data);
      } catch (err: any) {
        setError(err.response?.data?.detail || 'Failed to load analysis');
      } finally {
        setLoading(false);
      }
    };

    if (analysisId) {
      fetchAnalysis();
    }
  }, [analysisId]);

  if (loading) {
    return (
      <div className="min-h-screen bg-gray-50 p-8">
        <div className="max-w-6xl mx-auto">
          <div className="text-center">
            <div className="inline-block animate-spin rounded-full h-8 w-8 border-b-2 border-blue-500" />
            <p className="mt-4 text-gray-600">Loading analysis results...</p>
          </div>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="min-h-screen bg-gray-50 p-8">
        <div className="max-w-6xl mx-auto">
          <div className="bg-red-50 border border-red-200 rounded-lg p-6">
            <h2 className="text-lg font-semibold text-red-900">Error</h2>
            <p className="text-red-700 mt-2">{error}</p>
            <Link href="/datasets" className="inline-block mt-4 text-blue-600 hover:underline">
              Back to Datasets
            </Link>
          </div>
        </div>
      </div>
    );
  }

  if (!analysis) {
    return (
      <div className="min-h-screen bg-gray-50 p-8">
        <div className="max-w-6xl mx-auto">
          <p className="text-gray-600">No analysis found</p>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gray-50 p-8">
      <div className="max-w-6xl mx-auto">
        {/* Header */}
        <div className="mb-8">
          <Link href="/datasets" className="text-blue-600 hover:underline text-sm mb-4 inline-block">
            ← Back to Datasets
          </Link>
          <h1 className="text-3xl font-bold text-gray-900 mb-2">Analysis Results</h1>
          <p className="text-gray-600">{analysis.question}</p>
        </div>

        {/* Status Badge */}
        <div className="mb-8">
          {analysis.status === 'completed' && (
            <span className="inline-block bg-green-100 text-green-800 px-3 py-1 rounded-full text-sm font-semibold">
              ✓ Completed
            </span>
          )}
          {analysis.status === 'failed' && (
            <span className="inline-block bg-red-100 text-red-800 px-3 py-1 rounded-full text-sm font-semibold">
              ✗ Failed
            </span>
          )}
          {analysis.status === 'pending' && (
            <span className="inline-block bg-yellow-100 text-yellow-800 px-3 py-1 rounded-full text-sm font-semibold">
              ⏳ Pending
            </span>
          )}
        </div>

        {/* Chart Visualization */}
        {analysis.chart_json && (
          <div className="bg-white rounded-lg shadow-md p-6 mb-8">
            <h2 className="text-2xl font-bold text-gray-900 mb-4">Visualization</h2>
            <PlotlyChart spec={analysis.chart_json} />
          </div>
        )}

        {/* SQL Code Section */}
        {analysis.sql_query && (
          <div className="bg-white rounded-lg shadow-md p-6 mb-8">
            <button
              onClick={() => setShowCode(!showCode)}
              className="flex items-center justify-between w-full text-lg font-semibold text-gray-900"
            >
              <span>Generated SQL</span>
              <span className="text-gray-500">{showCode ? '▼' : '▶'}</span>
            </button>
            {showCode && (
              <div className="mt-4 bg-gray-900 text-green-400 p-4 rounded font-mono text-sm overflow-x-auto">
                <pre>{analysis.sql_query}</pre>
              </div>
            )}
          </div>
        )}

        {/* Results Section */}
        {analysis.result_json && (
          <div className="bg-white rounded-lg shadow-md p-6">
            <h2 className="text-2xl font-bold text-gray-900 mb-4">Results Table</h2>
            {analysis.result_json.rows.length > 0 ? (
              <div className="overflow-x-auto">
                <table className="min-w-full border-collapse border border-gray-300">
                  <thead className="bg-gray-100">
                    <tr>
                      {analysis.result_json.columns.map((col) => (
                        <th key={col} className="border border-gray-300 px-4 py-2 text-left font-semibold text-gray-900">
                          {col}
                        </th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {analysis.result_json.rows.map((row, idx) => (
                      <tr key={idx} className={idx % 2 === 0 ? 'bg-white' : 'bg-gray-50'}>
                        {analysis.result_json.columns.map((col) => (
                          <td key={col} className="border border-gray-300 px-4 py-2 text-gray-700">
                            {row[col] !== null && row[col] !== undefined ? String(row[col]) : '—'}
                          </td>
                        ))}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              <p className="text-gray-600">No results found</p>
            )}
            <p className="text-gray-500 text-sm mt-4">{analysis.result_json.rows.length} rows</p>
          </div>
        )}

        {/* Metadata */}
        <div className="mt-8 pt-6 border-t border-gray-200 text-sm text-gray-600">
          <p>Created: {new Date(analysis.created_at).toLocaleString()}</p>
          {analysis.updated_at && <p>Updated: {new Date(analysis.updated_at).toLocaleString()}</p>}
        </div>
      </div>
    </div>
  );
}

          <p className="text-gray-600">{analysis.question}</p>
        </div>

        {/* Status Badge */}
        <div className="mb-8">
          {analysis.status === 'completed' && (
            <span className="inline-block bg-green-100 text-green-800 px-3 py-1 rounded-full text-sm font-semibold">
              ✓ Completed
            </span>
          )}
          {analysis.status === 'failed' && (
            <span className="inline-block bg-red-100 text-red-800 px-3 py-1 rounded-full text-sm font-semibold">
              ✗ Failed
            </span>
          )}
          {analysis.status === 'pending' && (
            <span className="inline-block bg-yellow-100 text-yellow-800 px-3 py-1 rounded-full text-sm font-semibold">
              ⏳ Pending
            </span>
          )}
        </div>

        {/* SQL Code Section */}
        {analysis.sql_query && (
          <div className="bg-white rounded-lg shadow-md p-6 mb-8">
            <button
              onClick={() => setShowCode(!showCode)}
              className="flex items-center justify-between w-full text-lg font-semibold text-gray-900"
            >
              <span>Generated SQL</span>
              <span className="text-gray-500">{showCode ? '▼' : '▶'}</span>
            </button>
            {showCode && (
              <div className="mt-4 bg-gray-900 text-green-400 p-4 rounded font-mono text-sm overflow-x-auto">
                <pre>{analysis.sql_query}</pre>
              </div>
            )}
          </div>
        )}

        {/* Results Section */}
        {analysis.result_json && (
          <div className="bg-white rounded-lg shadow-md p-6">
            <h2 className="text-2xl font-bold text-gray-900 mb-4">Results</h2>
            {analysis.result_json.rows.length > 0 ? (
              <div className="overflow-x-auto">
                <table className="min-w-full border-collapse border border-gray-300">
                  <thead className="bg-gray-100">
                    <tr>
                      {analysis.result_json.columns.map((col) => (
                        <th key={col} className="border border-gray-300 px-4 py-2 text-left font-semibold text-gray-900">
                          {col}
                        </th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {analysis.result_json.rows.map((row, idx) => (
                      <tr key={idx} className={idx % 2 === 0 ? 'bg-white' : 'bg-gray-50'}>
                        {analysis.result_json.columns.map((col) => (
                          <td key={col} className="border border-gray-300 px-4 py-2 text-gray-700">
                            {row[col] !== null && row[col] !== undefined ? String(row[col]) : '—'}
                          </td>
                        ))}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              <p className="text-gray-600">No results found</p>
            )}
            <p className="text-gray-500 text-sm mt-4">{analysis.result_json.rows.length} rows</p>
          </div>
        )}

        {/* Metadata */}
        <div className="mt-8 pt-6 border-t border-gray-200 text-sm text-gray-600">
          <p>Created: {new Date(analysis.created_at).toLocaleString()}</p>
          {analysis.updated_at && <p>Updated: {new Date(analysis.updated_at).toLocaleString()}</p>}
        </div>
      </div>
    </div>
  );
}
