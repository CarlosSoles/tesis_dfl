import { useState, type FormEvent } from "react";

import { ApiError, predictCash, type PredictionResponse } from "../api/client";
import { currentIsoWeek, formatSoles } from "../lib/format";

export default function PredictionCard({ onPredicted }: { onPredicted?: () => void }) {
  const [weekIso, setWeekIso] = useState(currentIsoWeek());
  const [result, setResult] = useState<PredictionResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  async function handleSubmit(event: FormEvent) {
    event.preventDefault();
    setLoading(true);
    setError(null);
    try {
      setResult(await predictCash(weekIso));
      onPredicted?.();
    } catch (cause) {
      setError(cause instanceof ApiError ? cause.message : "Error de predicción.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
      <h2 className="text-sm font-semibold uppercase tracking-wide text-slate-500">
        Predicción de caja
      </h2>
      <p className="mt-1 text-sm text-slate-600">
        La semana de features es la semana t. La caja proyectada corresponde a la semana t+2.
      </p>
      <form className="mt-3 space-y-3" onSubmit={handleSubmit}>
        <label className="block text-sm font-medium text-slate-700">
          Semana con variables cargadas
          <input
            className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2"
            value={weekIso}
            onChange={(event) => setWeekIso(event.target.value)}
            placeholder="2026-S10"
            required
          />
        </label>
        <button
          className="rounded-lg bg-slate-900 px-4 py-2 text-sm font-semibold text-white hover:bg-slate-700 disabled:opacity-60"
          type="submit"
          disabled={loading}
        >
          {loading ? "Calculando..." : "Predecir caja t+2"}
        </button>
      </form>
      {error ? (
        <p className="mt-3 rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-sm text-rose-700">
          {error}
        </p>
      ) : null}
      {result ? (
        <div className="mt-3 rounded-lg border border-slate-200 bg-slate-50 px-3 py-3 text-sm text-slate-700">
          <p className="font-semibold text-slate-900">
            {result.target_week_iso}: {formatSoles(result.cash_projection)}
          </p>
          <p className="mt-1 text-xs text-slate-500">
            Modelo {result.model_id}, versión {result.model_version}
          </p>
        </div>
      ) : null}
    </section>
  );
}
