import { useEffect, useState } from "react";

import { ApiError } from "../api/client";
import { listAuditLogs } from "../api/operations";
import type { AuditLog } from "../api/types";
import { formatDateTime } from "../lib/format";
import { EmptyState, ErrorBanner, SectionHeader } from "./ui";

const actionLabels: Record<string, string> = {
  plan_created: "Plan generado",
  plan_adjusted: "Plan ajustado",
  plan_decision: "Decisión registrada",
  user_created: "Usuario creado",
  user_updated: "Usuario actualizado",
  user_password_reset: "Contraseña restablecida",
  model_activated: "Versión de modelo activada",
};

export default function AuditSection() {
  const [logs, setLogs] = useState<AuditLog[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    listAuditLogs()
      .then(setLogs)
      .catch((cause) =>
        setError(cause instanceof ApiError ? cause.message : "No se pudo cargar la auditoría."),
      );
  }, []);

  return (
    <div>
      <SectionHeader
        eyebrow="Control"
        title="Auditoría"
        description="Aquí quedan los eventos importantes: planes generados, ajustes, decisiones y cambios de usuarios."
      />
      <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
        <ErrorBanner message={error} />
        {logs.length === 0 ? (
          <EmptyState
            title="Sin eventos registrados"
            description="Genera un plan o crea un usuario para ver actividad."
          />
        ) : (
          <div className="overflow-auto rounded-lg border border-slate-200">
            <table className="min-w-full text-left text-sm">
              <thead className="bg-slate-100 text-xs uppercase text-slate-500">
                <tr>
                  <th className="px-3 py-2">Fecha</th>
                  <th className="px-3 py-2">Acción</th>
                  <th className="px-3 py-2">Entidad</th>
                  <th className="px-3 py-2">Detalle</th>
                </tr>
              </thead>
              <tbody>
                {logs.map((log) => (
                  <tr className="border-t border-slate-100 align-top" key={log.id}>
                    <td className="whitespace-nowrap px-3 py-2 text-xs text-slate-500">
                      {formatDateTime(log.created_at)}
                    </td>
                    <td className="px-3 py-2 font-medium text-slate-900">
                      {actionLabels[log.action] ?? log.action}
                    </td>
                    <td className="px-3 py-2 text-slate-600">
                      {log.entity_type}
                      <p className="text-xs text-slate-400">{log.entity_id.slice(0, 8)}</p>
                    </td>
                    <td className="px-3 py-2 text-xs leading-5 text-slate-600">
                      {log.details ? JSON.stringify(log.details) : "Sin detalle"}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </div>
  );
}
