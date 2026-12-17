import { useEffect, useState } from "react";

import { ApiError } from "../api/client";
import { getPredictionHistory } from "../api/operations";
import type { PredictionHistory as PredictionHistoryType } from "../api/types";
import { formatDateTime, formatSoles } from "../lib/format";
import { EmptyState, ErrorBanner } from "./ui";

export default function PredictionHistory() {
  const [items, setItems] = useState<PredictionHistoryType[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    getPredictionHistory()
      .then(setItems)
      .catch((cause) =>
        setError(
          cause instanceof ApiError
            ? cause.message
            : "No se pudo cargar el historial de predicciones.",
        ),
      );
  }, []);

  return (
    <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
      <h2 className="text-sm font-semibold uppercase tracking-wide text-slate-500">
        Historial de predicciones
      </h2>
      <p className="mt-1 text-sm text-slate-600">
        Cada predicción queda guardada con su semana, modelo y fecha.
      </p>
      <ErrorBanner message={error} />
      {items.length === 0 ? (
        <div className="mt-4">
          <EmptyState
            title="Aún no hay predicciones"
            description="Genera una predicción para verla en el historial."
          />
        </div>
      ) : (
        <div className="mt-4 overflow-auto rounded-lg border border-slate-200">
          <table className="min-w-full text-left text-sm">
            <thead className="bg-slate-100 text-xs uppercase text-slate-500">
              <tr>
                <th className="px-3 py-2">Semana</th>
                <th className="px-3 py-2">Objetivo</th>
                <th className="px-3 py-2">Caja proyectada</th>
                <th className="px-3 py-2">Modelo</th>
                <th className="px-3 py-2">Fecha</th>
              </tr>
            </thead>
            <tbody>
              {items.map((item) => (
                <tr className="border-t border-slate-100" key={item.id}>
                  <td className="px-3 py-2 font-medium text-slate-900">{item.feature_week_iso}</td>
                  <td className="px-3 py-2">{item.target_week_iso}</td>
                  <td className="px-3 py-2">{formatSoles(item.cash_projection)}</td>
                  <td className="px-3 py-2">v{item.model_version}</td>
                  <td className="whitespace-nowrap px-3 py-2 text-slate-500">
                    {formatDateTime(item.created_at)}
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
