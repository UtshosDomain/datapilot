'use client';

interface SpinnerProps {
  label?: string;
}

export function Spinner({ label = 'Loading…' }: SpinnerProps) {
  return (
    <div className="text-center" role="status" aria-live="polite">
      <div className="inline-block animate-spin rounded-full h-9 w-9 border-2 border-white/10 border-t-indigo-400" />
      <p className="mt-4 text-slate-400 text-sm">{label}</p>
    </div>
  );
}

interface ErrorBannerProps {
  message: string | null;
  onRetry?: () => void;
}

export function ErrorBanner({ message, onRetry }: ErrorBannerProps) {
  if (!message) return null;
  return (
    <div
      className="rounded-xl border border-rose-500/30 bg-rose-500/10 p-6 mb-8"
      role="alert"
      aria-live="assertive"
    >
      <p className="text-rose-300 text-sm">{message}</p>
      {onRetry && (
        <button
          onClick={onRetry}
          className="mt-4 px-4 py-1.5 text-sm font-medium border border-rose-400/40 text-rose-200 rounded-lg hover:bg-rose-500/20 transition"
        >
          Try again
        </button>
      )}
    </div>
  );
}
