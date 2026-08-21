'use client';

import { useEffect, useState } from 'react';
import { useParams, useRouter } from 'next/navigation';
import dynamic from 'next/dynamic';
import axios from 'axios';
import Link from 'next/link';

const PlotlyChart = dynamic(() => import('@/components/PlotlyChart'), { ssr: false });

interface StepLogEntry {
  step_number: number;
  description: string;
  tool: string;
  sql: string | null;
  columns: string[] | null;
  row_count: number | null;
  error: string | null;
}

interface PlanSummary {
  interpretation: string;
  primary_tool: string;
  expected_output_type: string;
  visualization_suggested: boolean;
  complexity_score: number;
  step_count: number;
}

interface ValidationSummary {
  validation_status: string;
  confidence_level: number;
  verified_claims: string[];
  questionable_claims: string[];
  concerns: string[];
  recommendations: string[];
}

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
  plan: PlanSummary | null;
  validation: ValidationSummary | null;
  summary_text: string | null;
  findings: string[];
  recommendations: string[];
  steps: StepLogEntry[];
  created_at: string;
  updated_at: string | null;
}

function ResultsTable({
  result,
}: {
  result: NonNullable<AnalysisResult['result_json']>;
}) {
  return (
    <div className="bg-white rounded-lg shadow-md p-6 mb-8">
      <h2 className="text-2xl font-bold text-gray-900 mb-4">Results Table</h2>
      {result.rows.length > 0 ? (
        <div className="overflow-x-auto">
          <table className="min-w-full border-collapse border border-gray-300">
            <thead className="bg-gray-100">
              <tr>
                {result.columns.map((col) => (
                  <th
                    key={col}
                    className="border border-gray-300 px-4 py-2 text-left font-semibold text-gray-900"
                  >
                    {col}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {result.rows.map((row, idx) => (
                <tr key={idx} className={idx % 2 === 0 ? 'bg-white' : 'bg-gray-50'}>
                  {result.columns.map((col) => (
                    <td
                      key={col}
                      className="border border-gray-300 px-4 py-2 text-gray-700"
                    >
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
      <p className="text-gray-500 text-sm mt-4">{result.rows.length} rows</p>
    </div>
  );
}

export default function AnalysisResultPage() {
  const params = useParams();
  const router = useRouter();
  const analysisId = params.analysisId as string;

  const [analysis, setAnalysis] = useState<AnalysisResult | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [showCode, setShowCode] = useState(false);
  const [showSteps, setShowSteps] = useState(true);
  const [generating, setGenerating] = useState(false);
  const [generateError, setGenerateError] = useState<string | null>(null);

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

  const handleGenerateReport = async () => {
    if (!analysis) return;
    try {
      setGenerating(true);
      setGenerateError(null);
      const token = localStorage.getItem('access_token');
      const defaultTitle = analysis.question.length > 80
        ? `${analysis.question.slice(0, 77)}...`
        : analysis.question;
      const response = await axios.post(
        '/api/v1/reports/',
        { analysis_id: analysis.id, title: defaultTitle },
        { headers: { Authorization: `Bearer ${token}` } },
      );
      router.push(`/reports/${response.data.id}`);
    } catch (err: any) {
      setGenerateError(err.response?.data?.detail || 'Failed to generate report');
    } finally {
      setGenerating(false);
    }
  };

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
        <div className="mb-8 flex flex-wrap items-center gap-3">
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

          {analysis.validation && (
            <ValidationBadge validation={analysis.validation} />
          )}

          {analysis.status === 'completed' && (
            <button
              onClick={handleGenerateReport}
              disabled={generating}
              className="px-4 py-1 bg-blue-600 text-white rounded-full text-sm font-semibold hover:bg-blue-700 disabled:opacity-50"
            >
              {generating ? 'Generating…' : 'Generate Report'}
            </button>
          )}
          {generateError && (
            <span className="text-sm text-red-600">{generateError}</span>
          )}
        </div>

        {/* Phase 6: Summary narrative */}
        {analysis.summary_text && (
          <div className="bg-white rounded-lg shadow-md p-6 mb-8">
            <h2 className="text-2xl font-bold text-gray-900 mb-4">Summary</h2>
            <p className="text-gray-800 leading-relaxed">{analysis.summary_text}</p>
          </div>
        )}

        {/* Phase 6: Findings */}
        {analysis.findings && analysis.findings.length > 0 && (
          <div className="bg-white rounded-lg shadow-md p-6 mb-8">
            <h2 className="text-2xl font-bold text-gray-900 mb-4">Key Findings</h2>
            <ul className="space-y-2">
              {analysis.findings.map((finding, i) => (
                <li key={i} className="flex items-start gap-3">
                  <span className="mt-1.5 inline-block w-2 h-2 bg-blue-600 rounded-full flex-shrink-0" />
                  <span className="text-gray-800">{finding}</span>
                </li>
              ))}
            </ul>
          </div>
        )}

        {/* Phase 6: Plan interpretation */}
        {analysis.plan && (
          <div className="bg-blue-50 border border-blue-200 rounded-lg p-6 mb-8">
            <div className="flex items-start justify-between gap-4 mb-2">
              <h2 className="text-lg font-semibold text-blue-900">Plan</h2>
              <span className="text-xs uppercase tracking-wide text-blue-700 font-semibold">
                {analysis.plan.primary_tool} · {analysis.plan.expected_output_type}
              </span>
            </div>
            <p className="text-blue-900">{analysis.plan.interpretation}</p>
            <p className="text-xs text-blue-700 mt-2">
              Complexity {(analysis.plan.complexity_score * 100).toFixed(0)}% ·
              {' '}{analysis.plan.step_count} step{analysis.plan.step_count === 1 ? '' : 's'} planned
            </p>
          </div>
        )}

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

        {/* Phase 6: Multi-step execution log */}
        {analysis.steps && analysis.steps.length > 0 && (
          <div className="bg-white rounded-lg shadow-md p-6 mb-8">
            <button
              onClick={() => setShowSteps(!showSteps)}
              className="flex items-center justify-between w-full text-lg font-semibold text-gray-900"
            >
              <span>Execution Steps ({analysis.steps.length})</span>
              <span className="text-gray-500">{showSteps ? '▼' : '▶'}</span>
            </button>
            {showSteps && (
              <div className="mt-4 space-y-3">
                {analysis.steps.map((step) => (
                  <div key={step.step_number} className="border border-gray-200 rounded p-3">
                    <div className="flex items-center justify-between mb-1">
                      <span className="text-sm font-semibold text-gray-900">
                        Step {step.step_number}: {step.description}
                      </span>
                      <span
                        className={`text-xs px-2 py-0.5 rounded-full font-semibold ${
                          step.error
                            ? 'bg-red-100 text-red-700'
                            : 'bg-green-100 text-green-700'
                        }`}
                      >
                        {step.error ? 'Failed' : `${step.row_count ?? 0} rows`}
                      </span>
                    </div>
                    {step.error && (
                      <p className="text-sm text-red-700 mt-1">{step.error}</p>
                    )}
                    {step.columns && (
                      <p className="text-xs text-gray-600 mt-1">
                        Columns: {step.columns.join(', ')}
                      </p>
                    )}
                  </div>
                ))}
              </div>
            )}
          </div>
        )}

        {/* Results Section */}
        {analysis.result_json && (
          <ResultsTable result={analysis.result_json} />
        )}

        {/* Phase 6: Recommendations */}
        {analysis.recommendations && analysis.recommendations.length > 0 && (
          <div className="bg-white rounded-lg shadow-md p-6 mb-8">
            <h2 className="text-2xl font-bold text-gray-900 mb-4">Recommended Follow-ups</h2>
            <ul className="space-y-2">
              {analysis.recommendations.map((rec, i) => (
                <li key={i} className="flex items-start gap-3">
                  <span className="mt-1.5 inline-block w-2 h-2 bg-purple-600 rounded-full flex-shrink-0" />
                  <span className="text-gray-800">{rec}</span>
                </li>
              ))}
            </ul>
          </div>
        )}

        {/* Phase 6: Validation */}
        {analysis.validation && (
          <div className="bg-white rounded-lg shadow-md p-6 mb-8">
            <h2 className="text-2xl font-bold text-gray-900 mb-4">Validation</h2>
            <p className="text-sm text-gray-600 mb-3">
              Confidence: {(analysis.validation.confidence_level * 100).toFixed(0)}%
            </p>
            {analysis.validation.verified_claims.length > 0 && (
              <div className="mb-3">
                <h3 className="text-sm font-semibold text-green-700 mb-1">Verified claims</h3>
                <ul className="text-sm text-gray-700 list-disc list-inside">
                  {analysis.validation.verified_claims.map((c, i) => (
                    <li key={i}>{c}</li>
                  ))}
                </ul>
              </div>
            )}
            {analysis.validation.questionable_claims.length > 0 && (
              <div className="mb-3">
                <h3 className="text-sm font-semibold text-amber-700 mb-1">Questionable claims</h3>
                <ul className="text-sm text-gray-700 list-disc list-inside">
                  {analysis.validation.questionable_claims.map((c, i) => (
                    <li key={i}>{c}</li>
                  ))}
                </ul>
              </div>
            )}
            {analysis.validation.concerns.length > 0 && (
              <div>
                <h3 className="text-sm font-semibold text-red-700 mb-1">Concerns</h3>
                <ul className="text-sm text-gray-700 list-disc list-inside">
                  {analysis.validation.concerns.map((c, i) => (
                    <li key={i}>{c}</li>
                  ))}
                </ul>
              </div>
            )}
          </div>
        )}

        {/* Metadata */}
        <div className="mt-8 pt-6 border-t border-gray-200 text-sm text-gray-600">
          <p>Created: {new Date(analysis.created_at).toLocaleString()}</p>
          {analysis.updated_at && (
            <p>Updated: {new Date(analysis.updated_at).toLocaleString()}</p>
          )}
        </div>
      </div>
    </div>
  );
}

function ValidationBadge({ validation }: { validation: ValidationSummary }) {
  const map = {
    valid: { bg: 'bg-green-100', text: 'text-green-800', icon: '✓' },
    needs_revision: { bg: 'bg-amber-100', text: 'text-amber-800', icon: '⚠' },
    uncertain: { bg: 'bg-gray-100', text: 'text-gray-800', icon: '?' },
  } as const;
  const style = map[validation.validation_status as keyof typeof map] ?? map.uncertain;
  return (
    <span
      className={`inline-block ${style.bg} ${style.text} px-3 py-1 rounded-full text-sm font-semibold`}
    >
      {style.icon} Validation: {validation.validation_status} (
      {(validation.confidence_level * 100).toFixed(0)}%)
    </span>
  );
}
