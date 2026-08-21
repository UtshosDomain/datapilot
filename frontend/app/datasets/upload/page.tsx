'use client';

import { useState } from 'react';
import { useRouter } from 'next/navigation';
import apiClient from '@/lib/api';
import Navbar from '@/components/Navbar';
import { ErrorBanner } from '@/components/Feedback';
import { UploadIcon, DatabaseIcon } from '@/components/icons';

const FORMATS = [
  { ext: 'CSV', desc: 'Comma-separated values' },
  { ext: 'XLSX', desc: 'Excel workbooks' },
  { ext: 'PARQUET', desc: 'Columnar format' },
];

export default function DatasetUploadPage() {
  const router = useRouter();
  const [name, setName] = useState('');
  const [description, setDescription] = useState('');
  const [file, setFile] = useState<File | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [dragOver, setDragOver] = useState(false);

  const handleFile = (f: File | null | undefined) => {
    if (f && !name) setName(f.name.replace(/\.[^.]+$/, ''));
    setFile(f ?? null);
  };

  const handleSubmit = async (event: React.FormEvent) => {
    event.preventDefault();
    if (!file) {
      setError('Please select a dataset file.');
      return;
    }

    setIsLoading(true);
    setError(null);

    try {
      const formData = new FormData();
      formData.append('name', name);
      formData.append('description', description);
      formData.append('file', file);

      await apiClient.post('/api/v1/datasets/upload', formData, {
        headers: {
          'Content-Type': 'multipart/form-data',
        },
      });

      router.push('/datasets');
    } catch (uploadError: any) {
      setError(uploadError.response?.data?.detail || 'Upload failed.');
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <>
      <Navbar />

      <div className="max-w-2xl mx-auto px-4 sm:px-6 pt-32 pb-8 w-full">
        <p className="badge-pill mb-3 !py-1">Step 1 of 3</p>
        <h1 className="font-display text-4xl font-bold text-white tracking-tight">Upload dataset</h1>
        <p className="text-slate-400 mt-2">
          Drop in your file — we&apos;ll profile it automatically.
        </p>

        <form onSubmit={handleSubmit} className="mt-8 space-y-6">
          {/* Dropzone */}
          <label
            htmlFor="file-input"
            onDragOver={(e) => {
              e.preventDefault();
              setDragOver(true);
            }}
            onDragLeave={() => setDragOver(false)}
            onDrop={(e) => {
              e.preventDefault();
              setDragOver(false);
              handleFile(e.dataTransfer.files?.[0]);
            }}
            className={`block cursor-pointer rounded-2xl border-2 border-dashed p-10 text-center transition-all ${
              dragOver
                ? 'border-primary bg-primary/10 shadow-glow'
                : file
                  ? 'border-emerald-400/60 bg-emerald-500/5'
                  : 'border-white/15 bg-white/[0.03] hover:border-primary/50 hover:bg-white/[0.05]'
            }`}
          >
            <input
              id="file-input"
              type="file"
              accept=".csv,.xlsx,.parquet"
              onChange={(e) => handleFile(e.target.files?.[0])}
              className="sr-only"
            />
            <div className="pointer-events-none">
              {file ? (
                <>
                  <span className="inline-flex rounded-xl bg-emerald-500/15 border border-emerald-400/30 p-3 mb-4">
                    <DatabaseIcon className="h-6 w-6 text-emerald-300" />
                  </span>
                  <p className="font-medium text-white break-all">{file.name}</p>
                  <p className="text-sm text-slate-400 mt-1">
                    {(file.size / 1024 / 1024).toFixed(2)} MB · click to replace
                  </p>
                </>
              ) : (
                <>
                  <span className="inline-flex rounded-xl bg-gradient-to-b from-indigo-500/25 to-transparent border border-white/10 p-3 mb-4 animate-float">
                    <UploadIcon className="h-6 w-6 text-indigo-300" />
                  </span>
                  <p className="font-medium text-white">Drag &amp; drop your file here</p>
                  <p className="text-sm text-slate-400 mt-1">or click to browse</p>
                </>
              )}
            </div>
          </label>

          {/* Format chips */}
          <div className="grid grid-cols-3 gap-3">
            {FORMATS.map((f) => (
              <div key={f.ext} className="rounded-xl border border-white/[0.07] bg-night-800/60 px-4 py-3 text-center">
                <p className="font-display font-bold text-white text-sm">{f.ext}</p>
                <p className="text-[11px] text-slate-500 mt-0.5">{f.desc}</p>
              </div>
            ))}
          </div>

          <div>
            <label htmlFor="dataset-name" className="label">
              Dataset name
            </label>
            <input
              id="dataset-name"
              type="text"
              value={name}
              onChange={(e) => setName(e.target.value)}
              className="input-field"
              placeholder="Q3 sales data"
              required
            />
          </div>

          <div>
            <label htmlFor="dataset-description" className="label">
              Description <span className="text-slate-600">(optional)</span>
            </label>
            <textarea
              id="dataset-description"
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              rows={3}
              className="input-field resize-none"
              placeholder="What does this data contain? Any context the AI should know?"
            />
          </div>

          {error && <ErrorBanner message={error} />}

          <button type="submit" disabled={isLoading || !file} className="btn-primary w-full !py-4">
            {isLoading ? (
              <>
                <span className="h-4 w-4 border-2 border-white/40 border-t-white rounded-full animate-spin" />
                Uploading & profiling…
              </>
            ) : (
              <>
                <UploadIcon className="h-4 w-4" />
                Upload dataset
              </>
            )}
          </button>
        </form>
      </div>
    </>
  );
}
