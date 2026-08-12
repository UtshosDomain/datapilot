"use client";

import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import Link from "next/link";
import apiClient from "@/lib/api";
import { Dataset } from "@/types";

export default function DatasetDetailPage() {
  const { datasetId } = useParams();
  const [dataset, setDataset] = useState<Dataset | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const fetchDataset = async () => {
      try {
        const response = await apiClient.get<Dataset>(`/api/v1/datasets/${datasetId}`);
        setDataset(response.data);
      } catch (err: any) {
        setError(err.response?.data?.detail || "Unable to load dataset.");
      } finally {
        setIsLoading(false);
      }
    };

    fetchDataset();
  }, [datasetId]);

  return (
    <div className="max-w-5xl mx-auto py-12 px-4 sm:px-6 lg:px-8">
      {isLoading ? (
        <p>Loading dataset...</p>
      ) : error ? (
        <p className="text-red-600">{error}</p>
      ) : dataset ? (
        <div className="space-y-6">
          <div className="rounded-lg border border-gray-200 bg-white p-6 shadow-sm">
            <h1 className="text-3xl font-semibold mb-2">{dataset.name}</h1>
            <p className="text-gray-600">{dataset.description || "No description provided."}</p>
            <div className="mt-4 grid gap-4 sm:grid-cols-2">
              <div className="rounded-lg bg-gray-50 p-4">
                <p className="text-sm text-gray-500">File name</p>
                <p className="font-medium">{dataset.file_name}</p>
              </div>
              <div className="rounded-lg bg-gray-50 p-4">
                <p className="text-sm text-gray-500">Uploaded</p>
                <p className="font-medium">{new Date(dataset.uploaded_at).toLocaleString()}</p>
              </div>
              <div className="rounded-lg bg-gray-50 p-4">
                <p className="text-sm text-gray-500">Rows</p>
                <p className="font-medium">{dataset.row_count}</p>
              </div>
              <div className="rounded-lg bg-gray-50 p-4">
                <p className="text-sm text-gray-500">Columns</p>
                <p className="font-medium">{dataset.column_count}</p>
              </div>
            </div>
            <div className="mt-6 flex gap-4">
              <Link
                href={`/datasets/${datasetId}/analyze`}
                className="inline-block px-6 py-2 bg-blue-600 text-white rounded-lg font-semibold hover:bg-blue-700 transition-colors"
              >
                Analyze Data
              </Link>
              <Link
                href="/datasets"
                className="inline-block px-6 py-2 bg-gray-200 text-gray-900 rounded-lg font-semibold hover:bg-gray-300 transition-colors"
              >
                Back to Datasets
              </Link>
            </div>
          </div>
        </div>
      ) : (
        <p>Dataset not found.</p>
      )}
    </div>
  );
}
