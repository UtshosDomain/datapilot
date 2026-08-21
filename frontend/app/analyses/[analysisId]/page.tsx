'use client';

import { useEffect, useState } from 'react';
import { useParams, useRouter } from 'next/navigation';
import dynamic from 'next/dynamic';
import axios from 'axios';
import Link from 'next/link';
import Navbar from '@/components/Navbar';
import { ErrorBanner, Spinner } from '@/components/Feedback';
import { ArrowRightIcon, DocIcon, ShieldIcon } from '@/components/icons';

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

function SectionCard({
  title,
  children,
  className = '',
}: {
  title: string;
  children: React.ReactNode;
  className?: string;
}) {
  return (
    <div className={`card p-6 sm:p-7 mb-6 ${className}`}>
      <h2 className="font-display text-lg font-semibold text-white mb-4">{title}</h2>
      {children}
    </div>
  );
}

function ResultsTable({
  result,
}: {
  result: NonNullable<AnalysisResult['result_json']>;
}) {
  return (
    <SectionCard title="Results table">
      {result.rows.length > 0 ? (
        <div className="overflow-x-auto rounded-xl border border-white/[0.07]">
          <table className="min-w-full border-collapse">
            <thead>
              <tr className="bg-white/[0.04]">
                {result.columns.map((col) => (
                  <th
                    key={col}
                    className="border-b border-white/[0.07] px-4 py-2.5 text-left font-semibold text-slate-300 text-xs uppercase tracking-wider whitespace-nowrap"
                  >
                    {col}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {result.rows.map((row, idx) => (
                <tr key={idx} className={idx % 2 === 0 ? 'bg-transparent' : 'bg-white/[0.02]'}>
                  {result.columns.map((col) => (
                    <td
                      key={col}
                      className="px-4 py-2.5 text-slate-300 text-sm whitespace-nowrap"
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
        <p className="text-slate-400">No results found</p>
      )}
      <p className="text-slate-500 text-xs mt-3">{result.rows.length} rows</p>
    </SectionCard>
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
      <>
        <Navbar />
        <div className="max-w-5xl mx-auto pt-40 px-4">
          <Spinner label="Loading analysis results…" />
        </div>
      </>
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
      <>
        <Navbar />
        <div className="max-w-3xl mx-auto px-4 pt-32">
          <ErrorBanner message={error} />
          <Link href="/datasets" className="btn-secondary !py-2 text-sm">
            Back to datasets
          </Link>
        </div>
      </>
    );
  }

  if (!analysis) {
    return (
      <>
        <Navbar />
        <div className="max-w-3xl mx-auto px-4 pt-40 text-center text-slate-400">
          No analysis found.
        </div>
      </>
    );
  }

  return (
    <>
      <Navbar />

      <div className="max-w-5xl mx-auto px-4 sm:px-6 pt-32 pb-8 w-full">
        {/* Header */}
        <Link href="/analyses" className="text-sm text-slate-400 hover:text-white transition-colors inline-flex items-center gap-1.5 mb-6">
          ← Back to analyses
        </Link>
        <p className="badge-pill mb-3 !py-1">Analysis result</p>
        <h1 className="font-display text-2xl sm:text-4xl font-bold text-white tracking-tight leading-tight break-words">
          “{analysis.question}”
        </h1>

        {/* Status + actions */}
        <div className="mt-6 flex flex-wrap items-center gap-3">
          {analysis.status === 'completed' && (
            <span className="inline-flex items-center gap-1.5 border border-emerald-400/30 bg-emerald-400/10 text-emerald-300 px-3 py-1 rounded-full text-sm font-semibold">
              ✓ Completed
            </span>
          )}
          {analysis.status === 'failed' && (
            <span className="inline-flex items-center gap-1.5 border border-rose-400/30 bg-rose-400/10 text-rose-300 px-3 py-1 rounded-full text-sm font-semibold">
              ✗ Failed
            </span>
          )}
          {analysis.status === 'pending' && (
            <span className="inline-flex items-center gap-1.5 border border-amber-400/30 bg-amber-400/10 text-amber-300 px-3 py-1 rounded-full text-sm font-semibold">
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
              className="btn-primary !py-2 !px-4 text-sm"
            >
              {generating ? (
                <span className="h-3.5 w-3.5 border-2 border-white/40 border-t-white rounded-full animate-spin" />
              ) : (
                <DocIcon className="h-4 w-4" />
              )}
              Generate report
            </button>
          )}
          {generateError && (
            <span className="text-sm text-rose-400">{generateError}</span>
          )}
        </div>

        {/* Summary narrative */}
        {analysis.summary_text && (
          <div className="card relative overflow-hidden p-6 sm:p-8 mt-8 mb-6">
            <div className="orb w-[20rem] h-[20rem] -top-24 -right-24 bg-indigo-600/15" aria-hidden="true" />
            <div className="relative">
              <h2 className="font-display text-lg font-semibold text-gradient mb-3">Executive summary</h2>
              <p className="text-slate-200 leading-relaxed whitespace-pre-wrap">{analysis.summary_text}</p>
            </div>
          </div>
        )}

        {/* Findings */}
        {analysis.findings && analysis.findings.length > 0 && (
          <SectionCard title="Key findings">
            <ul className="space-y-2.5">
              {analysis.findings.map((finding, i) => (
                <li key={i} className="flex items-start gap-3">
                  <span className="mt-[7px] inline-block h-1.5 w-1.5 rounded-full bg-gradient-to-r from-indigo-400 to-violet-400 shrink-0 shadow-glow" />
                  <span className="text-sm text-slate-200 leading-relaxed">{finding}</span>
                </li>
              ))}
            </ul>
          </SectionCard>
        )}

        {/* Plan interpretation */}
        {analysis.plan && (
          <div className="rounded-2xl border border-indigo-400/25 bg-indigo-500/[0.08] p-6 sm:p-7 mb-6">
            <div className="flex items-start justify-between gap-4 mb-2">
              <h2 className="font-display text-lg font-semibold text-indigo-200">Plan</h2>
              <span className="text-[11px] uppercase tracking-wider text-indigo-300/80 font-mono shrink-0">
                {analysis.plan.primary_tool} · {analysis.plan.expected_output_type}
              </span>
            </div>
            <p className="text-indigo-100/90 text-sm leading-relaxed">{analysis.plan.interpretation}</p>
            <p className="text-xs text-indigo-300/70 mt-3">
              Complexity {(analysis.plan.complexity_score * 100).toFixed(0)}% ·{' '}
              {analysis.plan.step_count} step{analysis.plan.step_count === 1 ? '' : 's'} planned
            </p>
          </div>
        )}

        {/* Chart Visualization */}
        {analysis.chart_json && (
          <SectionCard title="Visualization">
            <PlotlyChart spec={analysis.chart_json} />
          </SectionCard>
        )}

        {/* SQL Code */}
        {analysis.sql_query && (
          <SectionCard title="Generated SQL">
            <button
              onClick={() => setShowCode(!showCode)}
              className="flex items-center justify-between w-full text-sm font-medium text-slate-300 hover:text-white"
              aria-expanded={showCode}
            >
              <span>{showCode ? 'Hide query' : 'Show query'}</span>
              <span className="text-slate-500">{showCode ? '▼' : '▶'}</span>
            </button>
            {showCode && (
              <div className="mt-4 rounded-xl bg-night-950 border border-white/[0.07] p-4 overflow-x-auto">
                <pre className="font-mono text-xs text-emerald-300/90 leading-relaxed">{analysis.sql_query}</pre>
              </div>
            )}
          </SectionCard>
        )}

        {/* Execution log */}
        {analysis.steps && analysis.steps.length > 0 && (
          <SectionCard title={`Execution steps (${analysis.steps.length})`}>
            <button
              onClick={() => setShowSteps(!showSteps)}
              className="flex items-center justify-between w-full text-sm font-medium text-slate-300 hover:text-white"
              aria-expanded={showSteps}
            >
              <span>{showSteps ? 'Collapse' : 'Expand'}</span>
              <span className="text-slate-500">{showSteps ? '▼' : '▶'}</span>
            </button>
            {showSteps && (
              <div className="mt-4 space-y-3">
                {analysis.steps.map((step) => (
                  <div key={step.step_number} className="rounded-xl border border-white/[0.07] bg-night-800/60 p-4">
                    <div className="flex items-center justify-between gap-3 mb-1.5">
                      <span className="text-sm font-medium text-white">
                        <span className="text-primary-soft font-mono mr-2">{step.step_number}</span>
                        {step.description}
                      </span>
                      <span
                        className={`text-[11px] px-2 py-0.5 rounded-full font-semibold shrink-0 ${
                          step.error
                            ? 'border border-rose-400/30 bg-rose-400/10 text-rose-300'
                            : 'border border-emerald-400/30 bg-emerald-400/10 text-emerald-300'
                        }`}
                      >
                        {step.error ? 'Failed' : `${step.row_count ?? 0} rows`}
                      </span>
                    </div>
                    {step.error && (
                      <p className="text-xs text-rose-300 mt-1">{step.error}</p>
                    )}
                    {step.columns && (
                      <p className="text-xs text-slate-500 mt-1.5 font-mono">
                        Columns: {step.columns.join(', ')}
                      </p>
                    )}
                  </div>
                ))}
              </div>
            )}
          </SectionCard>
        )}

        {/* Results */}
        {analysis.result_json && (
          <ResultsTable result={analysis.result_json} />
        )}

        {/* Recommendations */}
        {analysis.recommendations && analysis.recommendations.length > 0 && (
          <SectionCard title="Recommended follow-ups">
            <ul className="space-y-2.5">
              {analysis.recommendations.map((rec, i) => (
                <li key={i} className="flex items-start gap-3">
                  <span className="mt-[7px] inline-block h-1.5 w-1.5 rounded-full bg-fuchsia-400 shrink-0" />
                  <span className="text-sm text-slate-200 leading-relaxed">{rec}</span>
                </li>
              ))}
            </ul>
          </SectionCard>
        )}

        {/* Validation */}
        {analysis.validation && (
          <div className="rounded-2xl border border-emerald-400/20 bg-emerald-500/[0.05] p-6 sm:p-7 mb-6">
            <div className="flex items-center gap-2.5 mb-4">
              <ShieldIcon className="h-5 w-5 text-emerald-300" />
              <h2 className="font-display text-lg font-semibold text-white">Validation report</h2>
            </div>
            <div className="flex items-center gap-3 mb-5">
              <div className="flex-1 h-2 rounded-full bg-white/[0.06] overflow-hidden">
                <div
                  className="h-full rounded-full bg-gradient-to-r from-emerald-400 to-cyan-400"
                  style={{ width: `${Math.round(analysis.validation.confidence_level * 100)}%` }}
                />
              </div>
              <span className="font-display font-bold text-emerald-300 text-sm shrink-0">
                {(analysis.validation.confidence_level * 100).toFixed(0)}% confidence
              </span>
            </div>
            {analysis.validation.verified_claims.length > 0 && (
              <div className="mb-4">
                <h3 className="text-xs font-semibold uppercase tracking-wider text-emerald-400 mb-1.5">Verified claims</h3>
                <ul className="text-sm text-slate-300 list-disc list-inside space-y-1">
                  {analysis.validation.verified_claims.map((c, i) => (
                    <li key={i}>{c}</li>
                  ))}
                </ul>
              </div>
            )}
            {analysis.validation.questionable_claims.length > 0 && (
              <div className="mb-4">
                <h3 className="text-xs font-semibold uppercase tracking-wider text-amber-400 mb-1.5">Questionable claims</h3>
                <ul className="text-sm text-slate-300 list-disc list-inside space-y-1">
                  {analysis.validation.questionable_claims.map((c, i) => (
                    <li key={i}>{c}</li>
                  ))}
                </ul>
              </div>
            )}
            {analysis.validation.concerns.length > 0 && (
              <div>
                <h3 className="text-xs font-semibold uppercase tracking-wider text-rose-400 mb-1.5">Concerns</h3>
                <ul className="text-sm text-slate-300 list-disc list-inside space-y-1">
                  {analysis.validation.concerns.map((c, i) => (
                    <li key={i}>{c}</li>
                  ))}
                </ul>
              </div>
            )}
          </div>
        )}

        {/* Metadata */}
        <div className="mt-10 pt-6 border-t border-white/[0.06] text-xs text-slate-500 flex flex-wrap gap-x-6 gap-y-1">
          <span>Created: {new Date(analysis.created_at).toLocaleString()}</span>
          {analysis.updated_at && (
            <span>Updated: {new Date(analysis.updated_at).toLocaleString()}</span>
          )}
          <Link href={`/datasets/${analysis.dataset_id}`} className="inline-flex items-center gap-1 hover:text-white transition-colors">
            View dataset <ArrowRightIcon className="h-3 w-3" />
          </Link>
        </div>
      </div>
    </>
  );
}

function ValidationBadge({ validation }: { validation: ValidationSummary }) {
  const map = {
    valid: { classes: 'border-emerald-400/30 bg-emerald-400/10 text-emerald-300', icon: '✓' },
    needs_revision: { classes: 'border-amber-400/30 bg-amber-400/10 text-amber-300', icon: '⚠' },
    uncertain: { classes: 'border-white/15 bg-white/5 text-slate-300', icon: '?' },
  } as const;
  const style = map[validation.validation_status as keyof typeof map] ?? map.uncertain;
  return (
    <span
      className={`inline-flex items-center gap-1.5 border ${style.classes} px-3 py-1 rounded-full text-sm font-semibold`}
    >
      {style.icon} Validation: {validation.validation_status} (
      {(validation.confidence_level * 100).toFixed(0)}%)
    </span>
  );
}
