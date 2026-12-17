import { useEffect, useState } from "react";

import { ApiError } from "../api/client";
import { getPlan, listPlans } from "../api/operations";
import type { PurchasePlan, PurchasePlanSummary } from "../api/types";
import { formatDateTime, formatSoles } from "../lib/format";
import { EmptyState, ErrorBanner, StatusBadge } from "./ui";

export default function PlanHistory({
  refreshKey,
  onSelect,
}: {
  refreshKey: number;
  onSelect: (plan: PurchasePlan) => void;
}) {
  const [plans, setPlans] = useState<PurchasePlanSummary[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    listPlans()
      .then(setPlans)
      .catch((cause) =>
        setError(
          cause instanceof ApiError ? cause.message : "No se pudo cargar el historial de planes.",
        ),
      );
  }, [refreshKey]);

  async function handleView(planId: string) {
    setError(null);
    try {
      onSelect(await getPlan(planId));
    } catch (cause) {
      setError(cause instanceof ApiError ? cause.message : "No se pudo abrir el plan.");
    }
  }

  return (
    <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
      <h2 className="text-sm font-semibold uppercase tracking-wide text-slate-500">
        Historial de planes
      </h2>
      <p className="mt-1 text-sm text-slate-600">
        Abre un plan anterior para revisar sus órdenes y su decisión.
      </p>
      <ErrorBanner message={error} />
      {plans.length === 0 ? (
        <div className="mt-4">
          <EmptyState
            title="Sin planes generados"
            description="Genera el primer plan semanal para verlo aquí."
          />
        </div>
      ) : (
        <div className="mt-4 max-h-96 overflow-auto rounded-lg border border-slate-200">
          <table className="min-w-full text-left text-sm">
            <thead className="bg-slate-100 text-xs uppercase text-slate-500">
              <tr>
                <th className="px-3 py-2">Objetivo</th>
                <th className="px-3 py-2">Costo</th>
                <th className="px-3 py-2">Estado</th>
                <th className="px-3 py-2">Creado</th>
                <th className="px-3 py-2" />
              </tr>
            </thead>
            <tbody>
              {plans.map((plan) => (
                <tr className="border-t border-slate-100" key={plan.id}>
                  <td className="px-3 py-2 font-medium text-slate-900">{plan.target_week_iso}</td>
                  <td className="px-3 py-2">{formatSoles(plan.costo_total_estimado)}</td>
                  <td className="px-3 py-2">
                    <StatusBadge value={plan.status} />
                  </td>
                  <td className="whitespace-nowrap px-3 py-2 text-slate-500">
                    {formatDateTime(plan.created_at)}
                  </td>
                  <td className="px-3 py-2 text-right">
                    <button
                      className="rounded-lg border border-slate-300 px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50"
                      type="button"
                      onClick={() => handleView(plan.id)}
                    >
                      Ver detalle
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}
