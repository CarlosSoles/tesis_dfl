import { useEffect, useState } from "react";

import { ApiError, getActiveModel, type ModelInfo } from "../api/client";
import { formatSoles } from "../lib/format";

export default function ModelStatus() {
  const [model, setModel] = useState<ModelInfo | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    getActiveModel()
      .then(setModel)
      .catch((cause) =>
        setError(
          cause instanceof ApiError ? cause.message : "No se pudo leer el modelo.",
        ),
      );
  }, []);

  return (
    <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
      <h2 className="text-sm font-semibold uppercase tracking-wide text-slate-500">
        Modelo activo
      </h2>
      {model ? (
        <div className="mt-3 space-y-1 text-sm text-slate-700">
          <p className="font-medium text-slate-900">
            {model.model_id} · versión {model.version}
          </p>
          <p>Alpha: {model.alpha} · sesgo: {formatSoles(model.delta)}</p>
          <p>Entrenado hasta: {model.trained_until ?? "sin dato"}</p>
          <p>
            Costo total de validación:{" "}
            {formatSoles(model.validation_total_cost)}
          </p>
        </div>
      ) : error ? (
        <p className="mt-3 text-sm text-rose-700">{error}</p>
      ) : (
        <p className="mt-3 text-sm text-slate-500">Consultando...</p>
      )}
    </section>
  );
}
