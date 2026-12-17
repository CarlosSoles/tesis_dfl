import { useEffect, useState, type FormEvent } from "react";

import { ApiError, generatePlan } from "../api/client";
import { getPlanningContext } from "../api/operations";
import type { PlanningContext, PurchasePlan } from "../api/types";
import { currentIsoWeek } from "../lib/format";
import { ErrorBanner } from "./ui";

export default function PlanGenerator({
  onGenerated,
}: {
  onGenerated: (plan: PurchasePlan) => void;
}) {
  const [weekIso, setWeekIso] = useState(currentIsoWeek());
  const [context, setContext] = useState<PlanningContext | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (!/^\d{4}-S\d{2}$/.test(weekIso)) {
      setContext(null);
      return;
    }
    getPlanningContext(weekIso)
      .then((response) => {
        setContext(response);
        setError(null);
      })
      .catch((cause) =>
        setError(cause instanceof ApiError ? cause.message : "No se pudo verificar la semana."),
      );
  }, [weekIso]);

  async function handleSubmit(event: FormEvent) {
    event.preventDefault();
    setLoading(true);
    setError(null);
    try {
      const plan = await generatePlan(weekIso);
      onGenerated(plan);
    } catch (cause) {
      setError(cause instanceof ApiError ? cause.message : "Error al generar el plan.");
    } finally {
      setLoading(false);
    }
  }

  const target = context?.target_week_iso;
  const ready = context?.features_available && context?.target_file_available;

  return (
    <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
      <h2 className="text-sm font-semibold uppercase tracking-wide text-slate-500">Generar plan</h2>
      <p className="mt-1 text-sm leading-6 text-slate-600">
        El plan usa las variables de la semana t y las órdenes de la semana objetivo t+2. Antes de
        generarlo, verificamos que ambas semanas tengan datos.
      </p>
      <form className="mt-4 space-y-3" onSubmit={handleSubmit}>
        <label className="block text-sm font-medium text-slate-700">
          Semana de features (t)
          <input
            className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2"
            value={weekIso}
            onChange={(event) => setWeekIso(event.target.value)}
            placeholder="2026-S10"
            required
          />
        </label>
        {context ? (
          <div className="rounded-lg border border-slate-200 bg-slate-50 p-3 text-sm text-slate-700">
            <p>
              Semana objetivo: <strong>{target}</strong>
            </p>
            <p className="mt-1">
              Variables de t: {context.features_available ? "disponibles" : "faltantes"} · Órdenes
              de t+2:{" "}
              {context.target_file_available
                ? `${context.target_order_count} órdenes`
                : "faltantes"}
            </p>
            {context.model_id ? (
              <p className="mt-1 text-xs text-slate-500">
                Modelo {context.model_id}, versión {context.model_version}
              </p>
            ) : null}
          </div>
        ) : null}
        {context && !ready ? (
          <p className="rounded-lg border border-amber-200 bg-amber-50 px-3 py-2 text-sm text-amber-800">
            No se puede generar el plan todavía. Carga la semana de features y la semana objetivo
            t+2.
          </p>
        ) : null}
        <button
          className="rounded-lg bg-slate-900 px-4 py-2 text-sm font-semibold text-white hover:bg-slate-700 disabled:opacity-60"
          type="submit"
          disabled={loading || !ready}
        >
          {loading ? "Generando..." : "Generar plan"}
        </button>
      </form>
      <ErrorBanner message={error} />
    </section>
  );
}
