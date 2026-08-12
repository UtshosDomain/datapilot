'use client';

import { useEffect, useState } from 'react';
import { useParams, useRouter } from 'next/navigation';
import axios from 'axios';
import Link from 'next/link';

interface Dataset {
  id: string;
  name: string;
  description: string;
  file_name: string;
  file_format: string;
  row_count: number;
  column_count: number;
  uploaded_at: string;
}

interface Message {
  id: string;
  question: string;
  analysisId: string;
  timestamp: string;
  status: 'pending' | 'completed' | 'failed';
}

export default function AnalyzePage() {
  const params = useParams();
  const router = useRouter();
  const datasetId = params.datasetId as string;

  const [dataset, setDataset] = useState<Dataset | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [question, setQuestion] = useState('');
  const [messages, setMessages] = useState<Message[]>([]);
  const [analyzing, setAnalyzing] = useState(false);

  useEffect(() => {
    const fetchDataset = async () => {
      try {
        setLoading(true);
        const token = localStorage.getItem('access_token');
        const response = await axios.get(`/api/v1/datasets/${datasetId}`, {
          headers: { Authorization: `Bearer ${token}` },
        });
        setDataset(response.data);
      } catch (err: any) {
        setError(err.response?.data?.detail || 'Failed to load dataset');
      } finally {
        setLoading(false);
      }
    };

    if (datasetId) {
      fetchDataset();
    }
  }, [datasetId]);

  const handleAnalyze = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!question.trim() || !dataset) return;

    const newMessage: Message = {
      id: Math.random().toString(),
      question,
      analysisId: '',
      timestamp: new Date().toISOString(),
      status: 'pending',
    };

    setMessages((prev) => [...prev, newMessage]);
    setQuestion('');
    setAnalyzing(true);

    try {
      const token = localStorage.getItem('access_token');
      const response = await axios.post(
        '/api/v1/analyses/',
        {
          dataset_id: datasetId,
          question,
        },
        {
          headers: { Authorization: `Bearer ${token}` },
        }
      );

      const analysisId = response.data.id;
      setMessages((prev) =>
        prev.map((msg) =>
          msg.id === newMessage.id
            ? {
                ...msg,
                analysisId,
                status: 'completed',
              }
            : msg
        )
      );

      // Navigate to analysis results
      router.push(`/analyses/${analysisId}`);
    } catch (err: any) {
      const errorMsg = err.response?.data?.detail || 'Analysis failed';
      setMessages((prev) =>
        prev.map((msg) =>
          msg.id === newMessage.id
            ? {
                ...msg,
                status: 'failed',
              }
            : msg
        )
      );
      console.error('Analysis error:', errorMsg);
    } finally {
      setAnalyzing(false);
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

  if (error) {
    return (
      <div className="min-h-screen bg-gray-50 p-8">
        <div className="max-w-4xl mx-auto">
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
          <Link href="/datasets" className="text-blue-600 hover:underline text-sm mb-2 inline-block">
            ← Back to Datasets
          </Link>
          <h1 className="text-2xl font-bold text-gray-900">{dataset.name}</h1>
          <p className="text-gray-600 text-sm mt-1">
            {dataset.row_count} rows • {dataset.column_count} columns
          </p>
        </div>
      </div>

      {/* Chat Area */}
      <div className="flex-1 flex flex-col overflow-hidden">
        <div className="flex-1 overflow-y-auto p-6">
          <div className="max-w-4xl mx-auto">
            {messages.length === 0 ? (
              <div className="text-center py-12">
                <h2 className="text-2xl font-semibold text-gray-900 mb-4">Ask a question about your data</h2>
                <p className="text-gray-600 max-w-md mx-auto">
                  Describe what you'd like to know about {dataset.name}. AI will generate SQL and analyze the data.
                </p>
                <div className="mt-8 grid grid-cols-1 md:grid-cols-2 gap-4 max-w-md mx-auto text-left">
                  <div className="p-3 bg-blue-50 rounded-lg">
                    <p className="font-semibold text-blue-900">Sample questions:</p>
                    <ul className="text-sm text-blue-700 mt-2 space-y-1">
                      <li>• What's the average value?</li>
                      <li>• Show me the top 10 items</li>
                      <li>• How many records by category?</li>
                    </ul>
                  </div>
                </div>
              </div>
            ) : (
              <div className="space-y-4">
                {messages.map((msg) => (
                  <div key={msg.id} className="flex items-start gap-3">
                    <div className="flex-1 bg-white rounded-lg p-4 shadow-sm">
                      <p className="text-gray-900">{msg.question}</p>
                      <div className="mt-3 flex items-center gap-2">
                        {msg.status === 'pending' && (
                          <div className="flex items-center gap-2 text-gray-600">
                            <div className="animate-spin rounded-full h-4 w-4 border-b-2 border-blue-500" />
                            <span className="text-sm">Analyzing...</span>
                          </div>
                        )}
                        {msg.status === 'completed' && (
                          <div className="flex items-center gap-2 text-green-600">
                            <span className="text-sm">✓ Analysis complete</span>
                          </div>
                        )}
                        {msg.status === 'failed' && (
                          <div className="flex items-center gap-2 text-red-600">
                            <span className="text-sm">✗ Analysis failed</span>
                          </div>
                        )}
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>

        {/* Input Area */}
        <div className="bg-white border-t border-gray-200 p-6">
          <div className="max-w-4xl mx-auto">
            <form onSubmit={handleAnalyze} className="flex gap-3">
              <input
                type="text"
                value={question}
                onChange={(e) => setQuestion(e.target.value)}
                placeholder="Ask a question about your data..."
                disabled={analyzing}
                className="flex-1 px-4 py-3 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500 disabled:bg-gray-100 disabled:cursor-not-allowed"
              />
              <button
                type="submit"
                disabled={analyzing || !question.trim()}
                className="px-6 py-3 bg-blue-600 text-white rounded-lg font-semibold hover:bg-blue-700 disabled:bg-gray-400 disabled:cursor-not-allowed transition-colors"
              >
                {analyzing ? 'Analyzing...' : 'Analyze'}
              </button>
            </form>
          </div>
        </div>
      </div>
    </div>
  );
}
