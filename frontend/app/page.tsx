export default function Home() {
  return (
    <div className="space-y-8">
      <section className="text-center py-12">
        <h1 className="text-5xl font-bold text-gray-900 mb-4">
          Welcome to <span className="text-primary">DataPilot</span>
        </h1>
        <p className="text-xl text-gray-600 mb-8">
          Your AI Data Analyst. Upload datasets and ask natural-language questions.
        </p>
        <div className="flex gap-4 justify-center">
          <a
            href="/auth/register"
            className="px-8 py-3 bg-primary text-white rounded-lg font-semibold hover:bg-secondary transition"
          >
            Get Started
          </a>
          <a
            href="/datasets/upload"
            className="px-8 py-3 border border-gray-300 rounded-lg font-semibold hover:bg-gray-50 transition"
          >
            Upload Dataset
          </a>
        </div>
      </section>

      <section className="grid md:grid-cols-3 gap-8 py-12">
        <div className="bg-gray-50 p-8 rounded-lg">
          <h3 className="text-xl font-semibold mb-3">📤 Upload</h3>
          <p className="text-gray-600">
            Upload your datasets in CSV, Excel, or Parquet format. Automatic profiling and
            schema detection.
          </p>
        </div>

        <div className="bg-gray-50 p-8 rounded-lg">
          <h3 className="text-xl font-semibold mb-3">💬 Ask</h3>
          <p className="text-gray-600">
            Ask natural-language questions about your data without writing SQL or Python.
          </p>
        </div>

        <div className="bg-gray-50 p-8 rounded-lg">
          <h3 className="text-xl font-semibold mb-3">📊 Analyze</h3>
          <p className="text-gray-600">
            Receive validated insights with automatic visualizations and business
            recommendations.
          </p>
        </div>
      </section>

      <section className="bg-primary text-white p-12 rounded-lg text-center">
        <h2 className="text-3xl font-bold mb-4">Ready to explore your data?</h2>
        <a
          href="/auth/register"
          className="inline-block px-8 py-3 bg-white text-primary rounded-lg font-semibold hover:bg-gray-100 transition"
        >
          Create Free Account
        </a>
      </section>
    </div>
  );
}
