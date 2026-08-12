"use client";

import { useEffect, useState } from "react";
import apiClient from "@/lib/api";
import { Dataset } from "@/types";

export default function DatasetsPage() {
  const [datasets, setDatasets] = useState<Dataset[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const fetchDatasets = async () => {
      try {
        const response = await apiClient.get<{ datasets: Dataset[] }>("/api/v1/datasets");
        setDatasets(response.data.datasets);
      } catch (err: any) {
        setError(err.response?.data?.detail || "Unable to load datasets.");
      } finally {
        setIsLoading(false);
      }
    };

    fetchDatasets();
  }, []);

  return (
    <div className="max-w-5xl mx-auto py-12 px-4 sm:px-6 lg:px-8">
      <div className="flex items-center justify-between mb-8">
        <div>
          <h1 className="text-3xl font-semibold">My Datasets</h1>
          <p className="text-gray-600">Browse uploaded datasets and view profiling details.</p>
        </div>
        <a
          href="/datasets/upload"
          className="rounded-md bg-primary-600 px-4 py-2 text-sm font-semibold text-white hover:bg-primary-700"
        >
          Upload New Dataset
        </a>
      </div>

      {isLoading ? (
        <p>Loading datasets...</p>
      ) : error ? (
        <p className="text-red-600">{error}</p>
      ) : datasets.length === 0 ? (
        <p>No datasets uploaded yet.</p>
      ) : (
        <div className="space-y-6">
          {datasets.map((dataset) => (
            <div key={dataset.id} className="rounded-lg border border-gray-200 bg-white p-6 shadow-sm">
              <div className="flex items-start justify-between gap-4">
                <div>
                  <h2 className="text-xl font-semibold">{dataset.name}</h2>
                  <p className="text-sm text-gray-500">{dataset.file_format.toUpperCase()} · {dataset.row_count} rows · {dataset.column_count} columns</p>
                </div>
                <a
                  href={`/datasets/${dataset.id}`}
                  className="inline-flex items-center rounded-md border border-primary-600 bg-primary-50 px-3 py-2 text-sm font-semibold text-primary-700 hover:bg-primary-100"
                >
                  View details
                </a>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
