import { useState, type FormEvent } from "react";

import {
  ApiError,
  decidePlan,
  generatePlan,
  type PurchasePlan,
} from "../api/client";
import { currentIsoWeek, formatSoles } from "../lib/format";

export default function PlanCard() {
  const [weekIso, setWeekIso] = useState(currentIsoWeek());
  const [plan, setPlan] = useState<PurchasePlan | null>(null);
  const [comment, setComment] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  async function handleGenerate(event: FormEvent) {
    event.preventDefault();
    setLoading(true);
    setError(null);
    try {
      setPlan(await generatePlan(weekIso));
    } catch (cause) {
      setError(cause instanceof ApiError ? cause.message : "Error al generar el plan.");
    } finally {
      setLoading(false);
    }
  }

  async function handleDecision(decision: "approved" | "adjusted" | "rejected") {
    if (!plan) {
      return;
    }
    setError(null);
    try {
      setPlan(await decidePlan(plan.id, decision, comment || undefined));
      setComment("");
    } catch (cause) {
      setError(cause instanceof ApiError ? cause.message : "Error al registrar la decisión.");
    }
  }

  return (
    <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm lg:col-span-2">
      <h2 className="text-sm font-semibold uppercase tracking-wide text-slate-500">
        Plan de compras
      </h2>
      <form className="mt-3 flex flex-wrap items-end gap-3" onSubmit={handleGenerate}>
        <label className="text-sm font-medium text-slate-700">
          Semana de features
          <input
            className="mt-1 block rounded-lg border border-slate-300 px-3 py-2"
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
          {loading ? "Generando..." : "Generar plan"}
        </button>
      </form>

      {error ? (
        <p className="mt-3 rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-sm text-rose-700">
          {error}
        </p>
      ) : null}

      {plan ? (
        <div className="mt-4 space-y-4">
          <div className="grid gap-2 rounded-lg bg-slate-50 p-3 text-sm text-slate-700 sm:grid-cols-4">
            <p>
              Semana objetivo: <strong>{plan.target_week_iso}</strong>
            </p>
            <p>
              Caja proyectada: <strong>{formatSoles(plan.cash_projection)}</strong>
            </p>
            <p>
              Costo total: <strong>{formatSoles(plan.costo_total_estimado)}</strong>
            </p>
            <p>
              Estado: <strong>{plan.status}</strong>
            </p>
          </div>
          <div className="max-h-72 overflow-auto rounded-lg border border-slate-200">
            <table className="min-w-full text-left text-sm">
              <thead className="bg-slate-100 text-xs uppercase text-slate-500">
                <tr>
                  <th className="px-3 py-2">OC</th>
                  <th className="px-3 py-2">Acción</th>
                  <th className="px-3 py-2">Costo</th>
                  <th className="px-3 py-2">Margen</th>
                </tr>
              </thead>
              <tbody>
                {plan.items.map((item) => (
                  <tr className="border-t border-slate-100" key={item.id}>
                    <td className="px-3 py-2">{item.external_order_id}</td>
                    <td className="px-3 py-2">{item.action}</td>
                    <td className="px-3 py-2">{formatSoles(item.cost)}</td>
                    <td className="px-3 py-2">{formatSoles(item.margin)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <div className="space-y-2">
            <textarea
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              placeholder="Comentario para ajuste o rechazo"
              value={comment}
              onChange={(event) => setComment(event.target.value)}
            />
            <div className="flex flex-wrap gap-2">
              <button
                className="rounded-lg bg-emerald-700 px-4 py-2 text-sm font-semibold text-white hover:bg-emerald-600"
                type="button"
                onClick={() => handleDecision("approved")}
              >
                Aprobar
              </button>
              <button
                className="rounded-lg bg-amber-600 px-4 py-2 text-sm font-semibold text-white hover:bg-amber-500"
                type="button"
                onClick={() => handleDecision("adjusted")}
              >
                Ajustar
              </button>
              <button
                className="rounded-lg bg-rose-700 px-4 py-2 text-sm font-semibold text-white hover:bg-rose-600"
                type="button"
                onClick={() => handleDecision("rejected")}
              >
                Rechazar
              </button>
            </div>
          </div>
        </div>
      ) : null}
    </section>
  );
}
