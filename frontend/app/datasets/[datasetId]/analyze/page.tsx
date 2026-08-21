'use client';

import { useCallback, useEffect, useRef, useState } from 'react';
import { useParams } from 'next/navigation';
import Link from 'next/link';
import apiClient from '@/lib/api';
import {
  Conversation,
  ConversationListResponse,
  ConversationMessage,
  ConversationWithMessages,
  Dataset,
} from '@/types';

interface ChatEntry {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  analysisId?: string | null;
  status: 'pending' | 'completed' | 'failed';
}

function detailMessage(err: unknown): string {
  const anyErr = err as { response?: { data?: { detail?: unknown } } };
  const detail = anyErr?.response?.data?.detail;
  if (!detail) return 'Something went wrong.';
  return typeof detail === 'string' ? detail : JSON.stringify(detail);
}

export default function AnalyzePage() {
  const params = useParams();
  const datasetId = params.datasetId as string;

  const [dataset, setDataset] = useState<Dataset | null>(null);
  const [loading, setLoading] = useState(true);
  const [pageError, setPageError] = useState<string | null>(null);

  // Phase 7: persisted conversation threads.
  const [conversations, setConversations] = useState<Conversation[]>([]);
  const [activeConversationId, setActiveConversationId] = useState<string | null>(
    null
  );
  const [entries, setEntries] = useState<ChatEntry[]>([]);
  const [question, setQuestion] = useState('');
  const [asking, setAsking] = useState(false);
  const [threadError, setThreadError] = useState<string | null>(null);

  const bottomRef = useRef<HTMLDivElement>(null);

  const scrollToBottom = useCallback(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth', block: 'end' });
  }, []);

  useEffect(() => {
    scrollToBottom();
  }, [entries, scrollToBottom]);

  const loadMessages = useCallback(async (conversationId: string) => {
    const response = await apiClient.get<ConversationWithMessages>(
      `/api/v1/conversations/${conversationId}`
    );
    setEntries(
      response.data.messages.map((m: ConversationMessage) => ({
        id: m.id,
        role: m.role,
        content: m.content,
        analysisId: m.analysis_id ?? null,
        status: 'completed' as const,
      }))
    );
  }, []);

  const refreshConversations = useCallback(
    async (selectId?: string) => {
      const response = await apiClient.get<ConversationListResponse>(
        '/api/v1/conversations',
        { params: { dataset_id: datasetId } }
      );
      const rows = response.data.conversations;
      setConversations(rows);
      return rows;
    },
    [datasetId]
  );

  // Initial load: dataset + existing threads (most recent active by default).
  useEffect(() => {
    if (!datasetId) return;

    let cancelled = false;

    const bootstrap = async () => {
      try {
        setLoading(true);
        const [datasetRes] = await Promise.all([
          apiClient.get<Dataset>(`/api/v1/datasets/${datasetId}`),
        ]);
        if (cancelled) return;
        setDataset(datasetRes.data);

        const listRes = await apiClient.get<ConversationListResponse>(
          '/api/v1/conversations',
          { params: { dataset_id: datasetId } }
        );
        if (cancelled) return;
        const rows = listRes.data.conversations;
        setConversations(rows);

        if (rows.length > 0) {
          setActiveConversationId(rows[0].id);
          await loadMessages(rows[0].id);
        }
      } catch (err) {
        if (!cancelled) setPageError(detailMessage(err));
      } finally {
        if (!cancelled) setLoading(false);
      }
    };

    bootstrap();
    return () => {
      cancelled = true;
    };
  }, [datasetId, loadMessages]);

  const handleSelectConversation = async (conversationId: string) => {
    if (asking || conversationId === activeConversationId) return;
    setThreadError(null);
    setActiveConversationId(conversationId);
    setEntries([]);
    try {
      await loadMessages(conversationId);
    } catch (err) {
      setThreadError(detailMessage(err));
    }
  };

  const handleNewChat = () => {
    if (asking) return;
    setThreadError(null);
    // Lazy-created on the next question so empty threads don't pile up.
    setActiveConversationId(null);
    setEntries([]);
  };

  const handleAsk = async (e: React.FormEvent) => {
    e.preventDefault();
    const trimmed = question.trim();
    if (!trimmed || !dataset || asking) return;

    setQuestion('');
    setThreadError(null);
    setAsking(true);

    const tempUserId = `pending-user-${Date.now()}`;
    setEntries((prev) => [
      ...prev,
      { id: tempUserId, role: 'user', content: trimmed, status: 'completed' },
      {
        id: `pending-answer-${Date.now()}`,
        role: 'assistant',
        content: '',
        status: 'pending',
      },
    ]);

    try {
      // Resolve (or lazily create) the thread for this question.
      let conversationId = activeConversationId;
      if (!conversationId) {
        const created = await apiClient.post<Conversation>(
          '/api/v1/conversations',
          {
            dataset_id: datasetId,
            title: trimmed.slice(0, 60),
          }
        );
        conversationId = created.data.id;
        setActiveConversationId(conversationId);
      }

      await apiClient.post(`/api/v1/conversations/${conversationId}/ask`, {
        question: trimmed,
      });

      // Reload the canonical transcript (ids, analysis links).
      await loadMessages(conversationId);
      refreshConversations();
    } catch (err) {
      setThreadError(detailMessage(err));
      setEntries((prev) =>
        prev.map((entry) =>
          entry.status === 'pending'
            ? { ...entry, status: 'failed', content: '' }
            : entry
        )
      );
    } finally {
      setAsking(false);
    }
  };

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center p-8">
        <div className="text-center">
          <div className="inline-block animate-spin rounded-full h-10 w-10 border-2 border-white/20 border-t-indigo-400" />
          <p className="mt-4 text-slate-400">Loading dataset…</p>
        </div>
      </div>
    );
  }

  if (pageError) {
    return (
      <div className="max-w-3xl mx-auto px-4 pt-40">
        <div className="rounded-xl border border-rose-500/30 bg-rose-500/10 p-6">
          <h2 className="font-display font-semibold text-rose-300">Something went wrong</h2>
          <p className="text-rose-200/90 mt-1.5">{pageError}</p>
          <Link href="/datasets" className="btn-secondary mt-5 !py-2 text-sm">
            Back to datasets
          </Link>
        </div>
      </div>
    );
  }

  if (!dataset) {
    return (
      <div className="max-w-3xl mx-auto px-4 pt-40 text-center text-slate-400">
        Dataset not found.
      </div>
    );
  }

  return (
    <div className="flex flex-col h-screen">
      {/* Header */}
      <header className="glass border-b border-white/[0.06] px-4 sm:px-6 py-3 shrink-0 z-30">
        <div className="max-w-4xl mx-auto flex items-center gap-4">
          <Link
            href={`/datasets/${datasetId}`}
            className="text-sm text-slate-400 hover:text-white transition-colors shrink-0"
            aria-label="Back to dataset"
          >
            ←
          </Link>
          <div className="flex-1 min-w-0">
            <h1 className="font-display font-semibold text-white truncate">{dataset.name}</h1>
            <p className="text-xs text-slate-500">
              {dataset.row_count.toLocaleString()} rows · {dataset.column_count} columns
            </p>
          </div>

          {/* Thread controls */}
          <select
            value={activeConversationId ?? ''}
            onChange={(e) => handleSelectConversation(e.target.value)}
            disabled={asking || conversations.length === 0}
            aria-label="Select conversation"
            className="hidden sm:block max-w-[220px] rounded-lg border border-white/10 bg-night-800 px-3 py-2 text-xs text-slate-300 focus:outline-none focus:border-primary disabled:opacity-50"
          >
            {conversations.length === 0 && <option value="">New conversation</option>}
            {conversations.map((c) => (
              <option key={c.id} value={c.id}>
                {c.title || `Conversation ${c.id.slice(0, 8)}`}
              </option>
            ))}
          </select>
          <button onClick={handleNewChat} disabled={asking} className="btn-secondary !px-3.5 !py-2 text-xs shrink-0">
            + New
          </button>
        </div>
      </header>

      {/* Chat Area */}
      <div className="flex-1 overflow-y-auto relative">
        <div className="absolute inset-0 grid-bg opacity-40 pointer-events-none" aria-hidden="true" />
        <div className="relative max-w-4xl mx-auto px-4 py-8 space-y-4">
          {entries.length === 0 ? (
            <div className="text-center py-16 animate-fade-up">
              <span className="inline-flex rounded-2xl bg-gradient-to-b from-violet-500/25 to-transparent border border-white/10 p-4 mb-6 animate-float">
                <SparklesIcon />
              </span>
              <h2 className="font-display text-3xl font-bold text-white tracking-tight">
                Ask anything about your data
              </h2>
              <p className="text-slate-400 mt-3 max-w-md mx-auto">
                Plain English in — validated SQL-backed answers out. Follow-ups
                remember the conversation.
              </p>
              <div className="mt-8 grid sm:grid-cols-3 gap-3 max-w-xl mx-auto text-left">
                {[
                  "What's the average value?",
                  'Show me the top 10 items',
                  'How many records by category?',
                ].map((s) => (
                  <button
                    key={s}
                    onClick={() => setQuestion(s)}
                    className="card card-hover !p-4 text-left"
                  >
                    <p className="text-sm text-slate-300">{s}</p>
                  </button>
                ))}
              </div>
            </div>
          ) : (
            entries.map((entry) =>
              entry.role === 'user' ? (
                <div key={entry.id} className="flex justify-end animate-fade-up">
                  <div className="max-w-xl bg-gradient-to-br from-indigo-600 to-violet-700 text-white rounded-2xl rounded-tr-sm px-5 py-3 shadow-glow whitespace-pre-wrap text-sm leading-relaxed">
                    {entry.content}
                  </div>
                </div>
              ) : (
                <div key={entry.id} className="flex justify-start animate-fade-up">
                  <div className="max-w-2xl w-full glass rounded-2xl rounded-tl-sm p-5 shadow-card">
                    {entry.status === 'pending' && (
                      <div className="flex items-center gap-3 text-slate-400">
                        <span className="h-4 w-4 border-2 border-white/20 border-t-indigo-400 rounded-full animate-spin" />
                        <span className="text-sm">Planning · executing · validating…</span>
                      </div>
                    )}
                    {entry.status === 'failed' && (
                      <div className="flex items-center gap-2 text-rose-400">
                        <span className="text-sm">✗ Analysis failed</span>
                      </div>
                    )}
                    {entry.status === 'completed' && entry.content && (
                      <>
                        <p className="text-slate-100 whitespace-pre-wrap text-sm leading-relaxed">
                          {entry.content}
                        </p>
                        {entry.analysisId && (
                          <Link
                            href={`/analyses/${entry.analysisId}`}
                            className="mt-4 inline-flex items-center gap-1.5 text-sm font-medium text-primary-soft hover:text-white transition-colors"
                          >
                            View full analysis (SQL, chart, validation)
                            <span aria-hidden="true">→</span>
                          </Link>
                        )}
                      </>
                    )}
                  </div>
                </div>
              )
            )
          )}

          {threadError && (
            <div className="rounded-xl border border-rose-500/30 bg-rose-500/10 p-3 text-sm text-rose-300">
              {threadError}
            </div>
          )}
          <div ref={bottomRef} />
        </div>
      </div>

      {/* Input Area */}
      <div className="shrink-0 border-t border-white/[0.06] bg-night-950/80 backdrop-blur-xl p-4 sm:p-6">
        <form onSubmit={handleAsk} className="max-w-4xl mx-auto flex gap-3">
          <input
            type="text"
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            placeholder="Ask a question about your data…"
            disabled={asking}
            aria-label="Your question"
            className="input-field flex-1 !py-3.5"
          />
          <button
            type="submit"
            disabled={asking || !question.trim()}
            className="btn-primary !px-7 !py-3.5 disabled:!from-slate-700 disabled:!to-slate-800 disabled:!shadow-none"
          >
            {asking ? (
              <span className="h-4 w-4 border-2 border-white/40 border-t-white rounded-full animate-spin" />
            ) : (
              <>
                Ask
                <SendIcon />
              </>
            )}
          </button>
        </form>
      </div>
    </div>
  );
}

function SparklesIcon() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" className="h-7 w-7 text-violet-300">
      <path d="M12 3l1.9 5.1L19 10l-5.1 1.9L12 17l-1.9-5.1L5 10l5.1-1.9z" />
      <path d="M19 15l.9 2.1L22 18l-2.1.9L19 21l-.9-2.1L16 18l2.1-.9z" />
    </svg>
  );
}

function SendIcon() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className="h-4 w-4">
      <line x1="22" y1="2" x2="11" y2="13" />
      <polygon points="22 2 15 22 11 13 2 9 22 2" />
    </svg>
  );
}
