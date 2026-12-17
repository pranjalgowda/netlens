import { useState } from "react";
import { ArrowRight, Activity } from "lucide-react";

export default function App() {
  const [url, setUrl] = useState("https://example.com");
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");

  const handleTrace = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError("");
    setResult(null);

    try {
      const res = await fetch(
        `http://localhost:8000/api/trace?url=${encodeURIComponent(url)}`
      );
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Trace failed");
      setResult(data);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900 p-6 md:p-12">
      <div className="max-w-4xl mx-auto">
        <header className="mb-8">
          <div className="flex items-center gap-2 text-blue-600 font-semibold text-sm uppercase tracking-wider mb-1">
            <Activity className="w-4 h-4" /> Computer Networks Observatory
          </div>
          <h1 className="text-3xl font-bold text-slate-900">NetLens</h1>
          <p className="text-slate-600 mt-1">
            Trace every network layer from typing a URL to loading a webpage.
          </p>
        </header>

        <form onSubmit={handleTrace} className="flex gap-3 mb-8">
          <input
            type="text"
            value={url}
            onChange={(e) => setUrl(e.target.value)}
            placeholder="Enter a URL (e.g., github.com)"
            className="flex-1 px-4 py-3 rounded-lg border border-slate-300 bg-white text-slate-900 shadow-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
          />
          <button
            type="submit"
            disabled={loading}
            className="px-6 py-3 bg-blue-600 hover:bg-blue-700 text-white font-medium rounded-lg shadow-sm flex items-center gap-2 disabled:opacity-50"
          >
            {loading ? "Tracing..." : "Trace Packet"}
            <ArrowRight className="w-4 h-4" />
          </button>
        </form>

        {error && (
          <div className="p-4 mb-6 bg-red-50 border border-red-200 text-red-700 rounded-lg">
            {error}
          </div>
        )}

        {result && (
          <div className="space-y-4">
            <div className="flex justify-between items-center bg-white p-4 rounded-lg border border-slate-200 shadow-sm">
              <span className="font-medium text-slate-700">
                Target: <strong className="text-slate-900">{result.url}</strong>
              </span>
              <span className="px-3 py-1 bg-emerald-50 text-emerald-700 font-semibold rounded-full text-sm">
                Total Time: {result.total_duration_ms} ms
              </span>
            </div>

            {result.stages.map((stage) => (
              <div
                key={stage.step}
                className="bg-white p-5 rounded-xl border border-slate-200 shadow-sm"
              >
                <div className="flex flex-wrap justify-between items-center gap-2 mb-3">
                  <div className="flex items-center gap-3">
                    <span className="w-7 h-7 rounded-full bg-blue-600 text-white text-sm font-bold flex items-center justify-center">
                      {stage.step}
                    </span>
                    <div>
                      <h3 className="font-bold text-slate-900">{stage.name}</h3>
                      <span className="text-xs font-medium text-slate-500">
                        {stage.layer}
                      </span>
                    </div>
                  </div>
                  <span className="text-sm font-mono font-semibold text-blue-600 bg-blue-50 px-3 py-1 rounded-md">
                    {stage.duration_ms} ms
                  </span>
                </div>

                <div className="grid grid-cols-1 sm:grid-cols-2 gap-2 pt-3 border-t border-slate-100 text-sm">
                  {Object.entries(stage.details).map(([key, val]) => (
                    <div
                      key={key}
                      className="flex justify-between bg-slate-50 px-3 py-1.5 rounded"
                    >
                      <span className="text-slate-500 capitalize">
                        {key.replaceAll("_", " ")}:
                      </span>
                      <span className="font-mono font-medium text-slate-800">
                        {String(val)}
                      </span>
                    </div>
                  ))}
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}