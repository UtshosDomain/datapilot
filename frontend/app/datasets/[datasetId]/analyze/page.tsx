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
      <div className="min-h-screen bg-gray-50 p-8">
        <div className="max-w-4xl mx-auto">
          <div className="text-center">
            <div className="inline-block animate-spin rounded-full h-8 w-8 border-b-2 border-blue-500" />
            <p className="mt-4 text-gray-600">Loading dataset...</p>
          </div>
        </div>
      </div>
    );
  }

  if (pageError) {
    return (
      <div className="min-h-screen bg-gray-50 p-8">
        <div className="max-w-4xl mx-auto">
          <div className="bg-red-50 border border-red-200 rounded-lg p-6">
            <h2 className="text-lg font-semibold text-red-900">Error</h2>
            <p className="text-red-700 mt-2">{pageError}</p>
            <Link
              href="/datasets"
              className="inline-block mt-4 text-blue-600 hover:underline"
            >
              Back to Datasets
            </Link>
          </div>
        </div>
      </div>
    );
  }

  if (!dataset) {
    return (
      <div className="min-h-screen bg-gray-50 p-8">
        <div className="max-w-4xl mx-auto">
          <p className="text-gray-600">Dataset not found</p>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gray-50 flex flex-col">
      {/* Header */}
      <div className="bg-white border-b border-gray-200 p-6 shadow-sm">
        <div className="max-w-4xl mx-auto">
          <Link
            href={`/datasets/${datasetId}`}
            className="text-blue-600 hover:underline text-sm mb-2 inline-block"
          >
            ← Back to Dataset
          </Link>
          <h1 className="text-2xl font-bold text-gray-900">{dataset.name}</h1>
          <p className="text-gray-600 text-sm mt-1">
            {dataset.row_count} rows • {dataset.column_count} columns
          </p>
        </div>
      </div>

      {/* Thread selector */}
      <div className="bg-white border-b border-gray-200 px-6 py-3">
        <div className="max-w-4xl mx-auto flex items-center gap-3">
          <label htmlFor="thread" className="text-sm text-gray-500 shrink-0">
            Conversation
          </label>
          <select
            id="thread"
            value={activeConversationId ?? ''}
            onChange={(e) => handleSelectConversation(e.target.value)}
            disabled={asking || conversations.length === 0}
            className="flex-1 max-w-md px-3 py-2 border border-gray-300 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-blue-500 disabled:bg-gray-100"
          >
            {conversations.length === 0 && <option value="">New conversation</option>}
            {conversations.map((c) => (
              <option key={c.id} value={c.id}>
                {c.title || `Conversation ${c.id.slice(0, 8)}`}
              </option>
            ))}
          </select>
          <button
            onClick={handleNewChat}
            disabled={asking}
            className="px-4 py-2 bg-gray-100 text-gray-800 rounded-lg text-sm font-medium hover:bg-gray-200 disabled:opacity-50 transition-colors"
          >
            + New chat
          </button>
        </div>
      </div>

      {/* Chat Area */}
      <div className="flex-1 flex flex-col overflow-hidden">
        <div className="flex-1 overflow-y-auto p-6">
          <div className="max-w-4xl mx-auto space-y-4">
            {entries.length === 0 ? (
              <div className="text-center py-12">
                <h2 className="text-2xl font-semibold text-gray-900 mb-4">
                  Ask a question about your data
                </h2>
                <p className="text-gray-600 max-w-md mx-auto">
                  Describe what you&apos;d like to know about {dataset.name}. Follow-up
                  questions remember the conversation context.
                </p>
                <div className="mt-8 grid grid-cols-1 md:grid-cols-2 gap-4 max-w-md mx-auto text-left">
                  <div className="p-3 bg-blue-50 rounded-lg">
                    <p className="font-semibold text-blue-900">Sample questions:</p>
                    <ul className="text-sm text-blue-700 mt-2 space-y-1">
                      <li>• What&apos;s the average value?</li>
                      <li>• Show me the top 10 items</li>
                      <li>• How many records by category?</li>
                    </ul>
                  </div>
                </div>
              </div>
            ) : (
              entries.map((entry) =>
                entry.role === 'user' ? (
                  <div key={entry.id} className="flex justify-end">
                    <div className="max-w-xl bg-blue-600 text-white rounded-lg px-4 py-3 shadow-sm whitespace-pre-wrap">
                      {entry.content}
                    </div>
                  </div>
                ) : (
                  <div key={entry.id} className="flex justify-start">
                    <div className="max-w-2xl w-full bg-white rounded-lg p-4 shadow-sm border border-gray-100">
                      {entry.status === 'pending' && (
                        <div className="flex items-center gap-2 text-gray-600">
                          <div className="animate-spin rounded-full h-4 w-4 border-b-2 border-blue-500" />
                          <span className="text-sm">Analyzing...</span>
                        </div>
                      )}
                      {entry.status === 'failed' && (
                        <div className="flex items-center gap-2 text-red-600">
                          <span className="text-sm">✗ Analysis failed</span>
                        </div>
                      )}
                      {entry.status === 'completed' && entry.content && (
                        <>
                          <p className="text-gray-900 whitespace-pre-wrap">
                            {entry.content}
                          </p>
                          {entry.analysisId && (
                            <Link
                              href={`/analyses/${entry.analysisId}`}
                              className="mt-3 inline-block text-sm text-blue-600 hover:underline"
                            >
                              View full analysis (SQL, chart, validation) →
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
              <div className="bg-red-50 border border-red-200 rounded-lg p-3 text-sm text-red-700">
                {threadError}
              </div>
            )}
            <div ref={bottomRef} />
          </div>
        </div>

        {/* Input Area */}
        <div className="bg-white border-t border-gray-200 p-6">
          <div className="max-w-4xl mx-auto">
            <form onSubmit={handleAsk} className="flex gap-3">
              <input
                type="text"
                value={question}
                onChange={(e) => setQuestion(e.target.value)}
                placeholder="Ask a question about your data..."
                disabled={asking}
                className="flex-1 px-4 py-3 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500 disabled:bg-gray-100 disabled:cursor-not-allowed"
              />
              <button
                type="submit"
                disabled={asking || !question.trim()}
                className="px-6 py-3 bg-blue-600 text-white rounded-lg font-semibold hover:bg-blue-700 disabled:bg-gray-400 disabled:cursor-not-allowed transition-colors"
              >
                {asking ? 'Analyzing...' : 'Send'}
              </button>
            </form>
          </div>
        </div>
      </div>
    </div>
  );
}
