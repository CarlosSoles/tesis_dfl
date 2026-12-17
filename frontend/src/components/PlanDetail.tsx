import { useEffect, useState } from "react";

import { ApiError, decidePlan } from "../api/client";
import { adjustPlan } from "../api/operations";
import type { PlanAction, PurchasePlan } from "../api/types";
import { formatDateTime, formatSoles } from "../lib/format";
import { ErrorBanner, StatusBadge } from "./ui";

const actionLabels: Record<PlanAction, string> = {
  comprar: "Comprar con caja",
  financiar: "Financiar",
  postergar: "Postergar",
};

export default function PlanDetail({
  plan,
  onPlanChange,
}: {
  plan: PurchasePlan;
  onPlanChange: (plan: PurchasePlan) => void;
}) {
  const [actions, setActions] = useState<Record<string, PlanAction>>({});
  const [comment, setComment] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    setActions(Object.fromEntries(plan.items.map((item) => [item.id, item.action])));
  }, [plan]);

  useEffect(() => {
    setMessage(null);
    setError(null);
    setComment("");
  }, [plan.id]);

  const editable = plan.status === "draft" || plan.status === "adjusted";
  const dirty = plan.items.some((item) => actions[item.id] !== item.action);
  const counts = plan.items.reduce(
    (acc, item) => {
      const action = actions[item.id] ?? item.action;
      acc[action] += 1;
      return acc;
    },
    { comprar: 0, financiar: 0, postergar: 0 },
  );

  async function handleSave() {
    setSaving(true);
    setError(null);
    try {
      const updated = await adjustPlan(
        plan.id,
        plan.items.map((item) => ({
          item_id: item.id,
          action: actions[item.id] ?? item.action,
        })),
      );
      onPlanChange(updated);
      setMessage("Ajustes guardados. El plan se recalculó.");
    } catch (cause) {
      setError(cause instanceof ApiError ? cause.message : "No se pudieron guardar los ajustes.");
    } finally {
      setSaving(false);
    }
  }

  async function handleDecision(decision: "approved" | "rejected") {
    if (decision === "rejected" && !comment.trim()) {
      setError("Escribe un comentario para rechazar el plan.");
      return;
    }
    setSaving(true);
    setError(null);
    try {
      const updated = await decidePlan(plan.id, decision, comment || undefined);
      onPlanChange(updated);
      setComment("");
      setMessage(
        decision === "approved"
          ? "Plan aprobado. La decisión quedó registrada."
          : "Plan rechazado. La decisión quedó registrada.",
      );
    } catch (cause) {
      setError(cause instanceof ApiError ? cause.message : "No se pudo registrar la decisión.");
    } finally {
      setSaving(false);
    }
  }

  return (
    <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h2 className="text-lg font-semibold text-slate-950">
            Plan de la semana objetivo {plan.target_week_iso}
          </h2>
          <p className="mt-1 text-sm text-slate-600">
            Generado con la caja proyectada de la semana {plan.feature_week_iso}. Revisa las órdenes
            y ajusta si es necesario antes de decidir.
          </p>
        </div>
        <StatusBadge value={plan.status} />
      </div>

      <div className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
        <Metric label="Caja proyectada" value={formatSoles(plan.cash_projection)} />
        <Metric label="Costo total" value={formatSoles(plan.costo_total_estimado)} />
        <Metric label="Sobrecosto" value={formatSoles(plan.sobrecosto_estimado)} />
        <Metric
          label="Margen no realizado"
          value={formatSoles(plan.margen_no_realizado_estimado)}
        />
        <Metric
          label="Atención"
          value={
            plan.nivel_atencion === null
              ? "Sin dato"
              : `${(plan.nivel_atencion * 100).toFixed(1)} %`
          }
        />
      </div>

      {plan.original_costo_total_estimado !== null ? (
        <div className="mt-4 rounded-lg border border-amber-200 bg-amber-50 p-3 text-sm text-amber-900">
          <p className="font-semibold">Comparación con el plan original</p>
          <div className="mt-2 grid gap-2 sm:grid-cols-2">
            <p>
              Costo total: {formatSoles(plan.original_costo_total_estimado)} →{" "}
              {formatSoles(plan.costo_total_estimado)}
            </p>
            <p>
              Sobrecosto: {formatSoles(plan.original_sobrecosto_estimado)} →{" "}
              {formatSoles(plan.sobrecosto_estimado)}
            </p>
            <p>
              Margen no realizado: {formatSoles(plan.original_margen_no_realizado_estimado)} →{" "}
              {formatSoles(plan.margen_no_realizado_estimado)}
            </p>
            <p>
              Atención:{" "}
              {plan.original_nivel_atencion === null
                ? "Sin dato"
                : `${(plan.original_nivel_atencion * 100).toFixed(1)} %`}{" "}
              →{" "}
              {plan.nivel_atencion === null
                ? "Sin dato"
                : `${(plan.nivel_atencion * 100).toFixed(1)} %`}
            </p>
          </div>
          <p className="mt-2 font-medium">
            Diferencia de costo:{" "}
            {formatSoles(plan.costo_total_estimado - plan.original_costo_total_estimado)}
          </p>
          {plan.adjusted_at ? (
            <p className="mt-1 text-xs text-amber-800">
              Ajustado el {formatDateTime(plan.adjusted_at)}
            </p>
          ) : null}
        </div>
      ) : null}

      <div className="mt-4 flex flex-wrap gap-2 text-sm">
        <span className="rounded-full bg-emerald-50 px-3 py-1 text-emerald-800">
          {counts.comprar} con caja
        </span>
        <span className="rounded-full bg-sky-50 px-3 py-1 text-sky-800">
          {counts.financiar} financiadas
        </span>
        <span className="rounded-full bg-rose-50 px-3 py-1 text-rose-800">
          {counts.postergar} postergadas
        </span>
      </div>

      <div className="mt-4 max-h-96 overflow-auto rounded-lg border border-slate-200">
        <table className="min-w-full text-left text-sm">
          <thead className="bg-slate-100 text-xs uppercase text-slate-500">
            <tr>
              <th className="px-3 py-2">OC</th>
              <th className="px-3 py-2">Original</th>
              <th className="px-3 py-2">Acción</th>
              <th className="px-3 py-2">Costo</th>
              <th className="px-3 py-2">Margen</th>
              <th className="px-3 py-2">Motivo</th>
            </tr>
          </thead>
          <tbody>
            {plan.items.map((item) => (
              <tr className="border-t border-slate-100 align-top" key={item.id}>
                <td className="px-3 py-2 font-medium text-slate-900">{item.external_order_id}</td>
                <td className="px-3 py-2 text-slate-500">
                  {item.original_action ? actionLabels[item.original_action] : "Sin cambio"}
                </td>
                <td className="px-3 py-2">
                  <select
                    className="rounded-md border border-slate-300 bg-white px-2 py-1 text-sm"
                    disabled={!editable}
                    value={actions[item.id] ?? item.action}
                    onChange={(event) =>
                      setActions((current) => ({
                        ...current,
                        [item.id]: event.target.value as PlanAction,
                      }))
                    }
                  >
                    {Object.entries(actionLabels).map(([value, label]) => (
                      <option key={value} value={value}>
                        {label}
                      </option>
                    ))}
                  </select>
                </td>
                <td className="px-3 py-2">{formatSoles(item.cost)}</td>
                <td className="px-3 py-2">{formatSoles(item.margin)}</td>
                <td className="max-w-64 px-3 py-2 text-xs leading-5 text-slate-500">
                  {item.reason ?? "Sin observación"}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <ErrorBanner message={error} />
      {message ? (
        <p className="mt-3 rounded-lg border border-emerald-200 bg-emerald-50 px-3 py-2 text-sm text-emerald-800">
          {message}
        </p>
      ) : null}

      {editable ? (
        <div className="mt-4 space-y-3">
          <div className="flex flex-wrap gap-2">
            <button
              className="rounded-lg border border-slate-300 px-4 py-2 text-sm font-semibold text-slate-700 hover:bg-slate-50 disabled:opacity-50"
              type="button"
              disabled={!dirty || saving}
              onClick={handleSave}
            >
              {saving ? "Guardando..." : "Guardar ajustes"}
            </button>
          </div>
          <textarea
            className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            placeholder="Comentario para aprobar o rechazar el plan"
            value={comment}
            onChange={(event) => setComment(event.target.value)}
          />
          <div className="flex flex-wrap gap-2">
            <button
              className="rounded-lg bg-emerald-700 px-4 py-2 text-sm font-semibold text-white hover:bg-emerald-600 disabled:opacity-50"
              type="button"
              disabled={saving}
              onClick={() => handleDecision("approved")}
            >
              Aprobar plan
            </button>
            <button
              className="rounded-lg bg-rose-700 px-4 py-2 text-sm font-semibold text-white hover:bg-rose-600 disabled:opacity-50"
              type="button"
              disabled={saving}
              onClick={() => handleDecision("rejected")}
            >
              Rechazar plan
            </button>
          </div>
        </div>
      ) : (
        <p className="mt-4 text-sm text-slate-500">
          Este plan ya tiene una decisión final y no puede modificarse.
        </p>
      )}
    </section>
  );
}

function Metric({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded-lg border border-slate-200 bg-slate-50 p-3">
      <p className="text-xs font-medium uppercase tracking-wide text-slate-500">{label}</p>
      <p className="mt-1 font-semibold text-slate-900">{value}</p>
    </div>
  );
}
