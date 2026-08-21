'use client';

interface SpinnerProps {
  label?: string;
}

export function Spinner({ label = 'Loading…' }: SpinnerProps) {
  return (
    <div className="text-center" role="status" aria-live="polite">
      <div className="inline-block animate-spin rounded-full h-8 w-8 border-b-2 border-blue-500" />
      <p className="mt-4 text-gray-600">{label}</p>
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
      className="bg-red-50 border border-red-200 rounded-lg p-6 mb-8"
      role="alert"
      aria-live="assertive"
    >
      <p className="text-red-700">{message}</p>
      {onRetry && (
        <button
          onClick={onRetry}
          className="mt-3 px-4 py-1.5 text-sm border border-red-400 text-red-700 rounded hover:bg-red-100 transition"
        >
          Try again
        </button>
      )}
    </div>
  );
}
