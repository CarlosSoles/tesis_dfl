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
        <div className="mt-4 max-h-[560px] space-y-2 overflow-auto pr-1">
          {items.map((item) => (
            <article className="rounded-lg border border-slate-200 bg-slate-50 p-3" key={item.id}>
              <div className="flex items-start justify-between gap-2">
                <div>
                  <p className="font-semibold text-slate-900">
                    {item.feature_week_iso} → {item.target_week_iso}
                  </p>
                  <p className="mt-1 text-xs text-slate-500">
                    Modelo {item.model_id}, versión {item.model_version}
                  </p>
                </div>
                <div className="text-right">
                  <p className="font-semibold text-slate-900">
                    {formatSoles(item.cash_projection)}
                  </p>
                  <p className="mt-1 text-xs text-slate-500">{formatDateTime(item.created_at)}</p>
                </div>
              </div>
            </article>
          ))}
        </div>
      )}
    </section>
  );
}
