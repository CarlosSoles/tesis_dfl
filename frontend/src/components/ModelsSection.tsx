import { useEffect, useState } from "react";

import { ApiError } from "../api/client";
import { activateModel, getModels } from "../api/operations";
import type { ModelVersion } from "../api/types";
import { formatDateTime, formatSoles } from "../lib/format";
import { ErrorBanner, SectionHeader } from "./ui";

export default function ModelsSection() {
  const [models, setModels] = useState<ModelVersion[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);

  function loadModels() {
    getModels()
      .then(setModels)
      .catch((cause) =>
        setError(cause instanceof ApiError ? cause.message : "No se pudieron cargar los modelos."),
      );
  }

  useEffect(loadModels, []);

  async function handleActivate(model: ModelVersion) {
    setError(null);
    setMessage(null);
    try {
      await activateModel(model.id);
      setMessage(`Versión ${model.version} activada.`);
      loadModels();
    } catch (cause) {
      setError(cause instanceof ApiError ? cause.message : "No se pudo activar la versión.");
    }
  }

  return (
    <div>
      <SectionHeader
        eyebrow="Administración"
        title="Versiones del modelo"
        description="Aquí se registra cada artefacto del modelo DFL. Solo una versión está activa y es la que usa el sistema para predecir la caja."
      />
      <div className="grid gap-5 lg:grid-cols-3">
        <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm lg:col-span-2">
          <ErrorBanner message={error} />
          {message ? (
            <p className="mb-3 rounded-lg border border-emerald-200 bg-emerald-50 px-3 py-2 text-sm text-emerald-800">
              {message}
            </p>
          ) : null}
          <div className="overflow-auto rounded-lg border border-slate-200">
            <table className="min-w-full text-left text-sm">
              <thead className="bg-slate-100 text-xs uppercase text-slate-500">
                <tr>
                  <th className="px-3 py-2">Modelo</th>
                  <th className="px-3 py-2">Versión</th>
                  <th className="px-3 py-2">Estado</th>
                  <th className="px-3 py-2">Sesgo</th>
                  <th className="px-3 py-2">Costo validación</th>
                  <th className="px-3 py-2">Registrado</th>
                  <th className="px-3 py-2" />
                </tr>
              </thead>
              <tbody>
                {models.map((model) => (
                  <tr className="border-t border-slate-100" key={model.id}>
                    <td className="px-3 py-2 font-medium text-slate-900">{model.model_id}</td>
                    <td className="px-3 py-2">v{model.version}</td>
                    <td className="px-3 py-2">
                      <span
                        className={`inline-flex rounded-full px-2.5 py-1 text-xs font-semibold ${
                          model.is_active
                            ? "bg-emerald-100 text-emerald-800"
                            : "bg-slate-100 text-slate-600"
                        }`}
                      >
                        {model.is_active ? "Activo" : "Inactivo"}
                      </span>
                    </td>
                    <td className="px-3 py-2">{formatSoles(model.delta)}</td>
                    <td className="px-3 py-2">{formatSoles(model.validation_total_cost)}</td>
                    <td className="whitespace-nowrap px-3 py-2 text-xs text-slate-500">
                      {formatDateTime(model.created_at)}
                    </td>
                    <td className="px-3 py-2 text-right">
                      {!model.is_active ? (
                        <button
                          className="rounded-lg border border-slate-300 px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50"
                          type="button"
                          onClick={() => handleActivate(model)}
                        >
                          Activar
                        </button>
                      ) : (
                        <span className="text-xs font-semibold text-emerald-700">En uso</span>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
        <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
          <h2 className="text-sm font-semibold uppercase tracking-wide text-slate-500">
            Reentrenamiento
          </h2>
          <p className="mt-2 text-sm leading-6 text-slate-600">
            El reentrenamiento se hace fuera de la API. Se exporta un artefacto y luego se registra
            como una nueva versión.
          </p>
          <pre className="mt-3 overflow-auto rounded-lg bg-slate-950 p-3 text-xs leading-5 text-slate-100">
            {`python scripts/export_model_artifact.py
cd backend
python -m app.cli.register_model --path models/caja_dfl_v1.json --activate`}
          </pre>
          <p className="mt-3 text-xs leading-5 text-slate-500">
            El sistema no reentrena dentro de una petición HTTP. La promoción se hace de forma
            explícita y queda registrada.
          </p>
        </section>
      </div>
    </div>
  );
}
