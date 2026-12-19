import { useState } from "react";
import {
  ArrowRight,
  Activity,
  Gauge,
  ShieldCheck,
  AlertTriangle,
} from "lucide-react";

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
        {/* Header */}
        <header className="mb-8">
          <div className="flex items-center gap-2 text-blue-600 font-semibold text-sm uppercase tracking-wider mb-1">
            <Activity className="w-4 h-4" /> Computer Networks Observatory
          </div>
          <h1 className="text-3xl font-bold text-slate-900">NetLens</h1>
          <p className="text-slate-600 mt-1">
            Trace every network layer, diagnose slow sites, and check link safety before you click.
          </p>
        </header>

        {/* Search Input Bar */}
        <form onSubmit={handleTrace} className="flex gap-3 mb-8">
          <input
            type="text"
            value={url}
            onChange={(e) => setUrl(e.target.value)}
            placeholder="Enter a URL (e.g., github.com or http://neverssl.com)"
            className="flex-1 min-w-0 px-4 py-3 rounded-lg border border-slate-300 bg-white text-slate-900 shadow-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
          />
          <button
            type="submit"
            disabled={loading}
            className="shrink-0 px-6 py-3 bg-blue-600 hover:bg-blue-700 text-white font-medium rounded-lg shadow-sm flex items-center gap-2 disabled:opacity-50"
          >
            {loading ? "Tracing..." : "Trace Packet"}
            <ArrowRight className="w-4 h-4" />
          </button>
        </form>

        {/* Error Box */}
        {error && (
          <div className="p-4 mb-6 bg-red-50 border border-red-200 text-red-700 rounded-lg break-words">
            {error}
          </div>
        )}

        {/* Results */}
        {result && (
          <div className="space-y-4">
            {/* Summary Bar (fixed to wrap long URLs cleanly) */}
            <div className="flex flex-col sm:flex-row sm:items-start justify-between gap-3 bg-white p-4 rounded-lg border border-slate-200 shadow-sm overflow-hidden">
              <div className="min-w-0 flex-1 text-sm font-medium text-slate-700">
                <span className="mr-1">Target:</span>
                <strong className="text-slate-900 break-all">
                  {result.url}
                </strong>
              </div>
              <span className="shrink-0 self-start px-3 py-1 bg-emerald-50 text-emerald-700 font-semibold rounded-full text-sm">
                Total Time: {result.total_duration_ms} ms
              </span>
            </div>

            {/* Verdict Cards: Speed Doctor + Link Safety */}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {/* Everyday Speed Doctor */}
              <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-sm">
                <div className="flex items-center justify-between mb-2">
                  <div className="flex items-center gap-2 font-bold text-slate-900">
                    <Gauge className="w-5 h-5 text-blue-600" />
                    Speed Doctor
                  </div>
                  <span className="text-xs font-semibold px-2.5 py-1 rounded-full bg-blue-50 text-blue-700">
                    {result.speed_doctor?.status}
                  </span>
                </div>
                <p className="text-sm text-slate-600 leading-relaxed">
                  {result.speed_doctor?.verdict}
                </p>
              </div>

              {/* Link Safety Check */}
              <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-sm">
                <div className="flex items-center justify-between mb-2">
                  <div className="flex items-center gap-2 font-bold text-slate-900">
                    {result.link_safety?.level === "Looks Safe" ? (
                      <ShieldCheck className="w-5 h-5 text-emerald-600" />
                    ) : (
                      <AlertTriangle className="w-5 h-5 text-amber-500" />
                    )}
                    Link Safety Check
                  </div>
                  <span
                    className={`text-xs font-semibold px-2.5 py-1 rounded-full ${
                      result.link_safety?.level === "Looks Safe"
                        ? "bg-emerald-50 text-emerald-700"
                        : "bg-amber-50 text-amber-700"
                    }`}
                  >
                    {result.link_safety?.level}
                  </span>
                </div>
                <p className="text-sm text-slate-600 leading-relaxed">
                  {result.link_safety?.summary}
                </p>
                {result.link_safety?.warnings?.length > 0 && (
                  <ul className="mt-2 space-y-1 text-xs text-amber-700 list-disc list-inside break-words">
                    {result.link_safety.warnings.map((w, i) => (
                      <li key={i}>{w}</li>
                    ))}
                  </ul>
                )}
              </div>
            </div>

            {/* 5-Stage Network Layer Breakdown */}
            {result.stages.map((stage) => (
              <div
                key={stage.step}
                className="bg-white p-5 rounded-xl border border-slate-200 shadow-sm"
              >
                <div className="flex flex-wrap justify-between items-center gap-2 mb-3">
                  <div className="flex items-center gap-3">
                    <span className="w-7 h-7 rounded-full bg-blue-600 text-white text-sm font-bold flex items-center justify-center shrink-0">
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
                      className="flex justify-between gap-3 bg-slate-50 px-3 py-1.5 rounded min-w-0"
                    >
                      <span className="text-slate-500 capitalize shrink-0">
                        {key.replaceAll("_", " ")}:
                      </span>
                      <span className="font-mono font-medium text-slate-800 break-all text-right">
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