'use client';

import { useEffect } from 'react';
import { useRouter } from 'next/navigation';
import { useAuthStore } from '@/hooks/useAuth';

export default function DashboardPage() {
  const router = useRouter();
  const { isAuthenticated, user, logout, checkAuth } = useAuthStore();

  useEffect(() => {
    checkAuth();
    if (!isAuthenticated) {
      router.push('/auth/login');
    }
  }, [isAuthenticated, router, checkAuth]);

  const handleLogout = async () => {
    await logout();
    router.push('/');
  };

  if (!isAuthenticated) {
    return <div className="text-center py-12">Loading...</div>;
  }

  return (
    <div>
      <div className="flex justify-between items-center mb-8">
        <h1 className="text-4xl font-bold text-gray-900">Dashboard</h1>
        <button
          onClick={handleLogout}
          className="px-4 py-2 bg-red-600 text-white rounded-lg hover:bg-red-700 transition"
        >
          Logout
        </button>
      </div>

      <div className="grid md:grid-cols-2 lg:grid-cols-4 gap-6 mb-8">
        <div className="bg-white p-6 rounded-lg border border-gray-200 shadow-sm">
          <h3 className="text-gray-600 text-sm font-semibold mb-2">Datasets</h3>
          <p className="text-3xl font-bold text-gray-900">0</p>
          <p className="text-gray-600 text-sm mt-1">Uploaded datasets</p>
        </div>

        <div className="bg-white p-6 rounded-lg border border-gray-200 shadow-sm">
          <h3 className="text-gray-600 text-sm font-semibold mb-2">Analyses</h3>
          <p className="text-3xl font-bold text-gray-900">0</p>
          <p className="text-gray-600 text-sm mt-1">Completed analyses</p>
        </div>

        <div className="bg-white p-6 rounded-lg border border-gray-200 shadow-sm">
          <h3 className="text-gray-600 text-sm font-semibold mb-2">Reports</h3>
          <p className="text-3xl font-bold text-gray-900">0</p>
          <p className="text-gray-600 text-sm mt-1">Generated reports</p>
        </div>

        <div className="bg-white p-6 rounded-lg border border-gray-200 shadow-sm">
          <h3 className="text-gray-600 text-sm font-semibold mb-2">API Calls</h3>
          <p className="text-3xl font-bold text-gray-900">0</p>
          <p className="text-gray-600 text-sm mt-1">This month</p>
        </div>
      </div>

      <section className="bg-blue-50 border border-blue-200 rounded-lg p-8">
        <h2 className="text-2xl font-bold text-gray-900 mb-4">Get Started</h2>
        <p className="text-gray-600 mb-6">
          Welcome to DataPilot! To begin your data analysis journey:
        </p>
        <ol className="space-y-3 mb-6">
          <li className="flex items-start gap-3">
            <span className="flex-shrink-0 w-6 h-6 bg-primary text-white rounded-full flex items-center justify-center text-sm font-semibold">
              1
            </span>
            <span className="text-gray-700">Upload a CSV, Excel, or Parquet file</span>
          </li>
          <li className="flex items-start gap-3">
            <span className="flex-shrink-0 w-6 h-6 bg-primary text-white rounded-full flex items-center justify-center text-sm font-semibold">
              2
            </span>
            <span className="text-gray-700">Explore your data with automatic profiling</span>
          </li>
          <li className="flex items-start gap-3">
            <span className="flex-shrink-0 w-6 h-6 bg-primary text-white rounded-full flex items-center justify-center text-sm font-semibold">
              3
            </span>
            <span className="text-gray-700">Ask natural-language questions about your data</span>
          </li>
          <li className="flex items-start gap-3">
            <span className="flex-shrink-0 w-6 h-6 bg-primary text-white rounded-full flex items-center justify-center text-sm font-semibold">
              4
            </span>
            <span className="text-gray-700">Receive AI-generated insights and visualizations</span>
          </li>
        </ol>
        <button className="px-6 py-3 bg-primary text-white rounded-lg font-semibold hover:bg-secondary transition">
          Upload Your First Dataset
        </button>
      </section>
    </div>
  );
}
