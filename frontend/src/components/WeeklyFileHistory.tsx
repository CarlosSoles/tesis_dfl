import { useEffect, useState } from "react";

import { ApiError, downloadWeeklyFile } from "../api/client";
import { listWeeklyFiles } from "../api/operations";
import type { WeeklyFileRead } from "../api/types";
import { formatDateTime } from "../lib/format";
import { EmptyState, ErrorBanner, StatusBadge } from "./ui";

export default function WeeklyFileHistory() {
  const [files, setFiles] = useState<WeeklyFileRead[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    listWeeklyFiles()
      .then(setFiles)
      .catch((cause) =>
        setError(cause instanceof ApiError ? cause.message : "No se pudo cargar el historial."),
      );
  }, []);

  async function handleDownload(file: WeeklyFileRead) {
    try {
      const blob = await downloadWeeklyFile(file.id);
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = file.original_filename;
      link.click();
      URL.revokeObjectURL(url);
    } catch {
      setError("No se pudo descargar el archivo.");
    }
  }

  return (
    <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
      <h2 className="text-sm font-semibold uppercase tracking-wide text-slate-500">
        Archivos cargados
      </h2>
      <p className="mt-1 text-sm text-slate-600">
        Cada carga guarda una versión. Si corriges una semana, se crea una nueva versión.
      </p>
      <ErrorBanner message={error} />
      {files.length === 0 ? (
        <div className="mt-4">
          <EmptyState
            title="Todavía no hay archivos"
            description="Sube la primera semana para comenzar el historial."
          />
        </div>
      ) : (
        <div className="mt-4 overflow-auto rounded-lg border border-slate-200">
          <table className="min-w-full text-left text-sm">
            <thead className="bg-slate-100 text-xs uppercase text-slate-500">
              <tr>
                <th className="px-3 py-2">Semana</th>
                <th className="px-3 py-2">Versión</th>
                <th className="px-3 py-2">Estado</th>
                <th className="px-3 py-2">Archivo</th>
                <th className="px-3 py-2">Cargado</th>
                <th className="px-3 py-2" />
              </tr>
            </thead>
            <tbody>
              {files.map((item) => (
                <tr className="border-t border-slate-100" key={item.id}>
                  <td className="px-3 py-2 font-medium text-slate-900">{item.week_iso}</td>
                  <td className="px-3 py-2">v{item.version}</td>
                  <td className="px-3 py-2">
                    <StatusBadge value={item.status} />
                  </td>
                  <td className="max-w-56 truncate px-3 py-2">{item.original_filename}</td>
                  <td className="whitespace-nowrap px-3 py-2 text-slate-500">
                    {formatDateTime(item.uploaded_at)}
                  </td>
                  <td className="px-3 py-2 text-right">
                    <button
                      className="rounded-lg border border-slate-300 px-2.5 py-1 text-xs font-semibold text-slate-700 hover:bg-slate-50"
                      type="button"
                      onClick={() => handleDownload(item)}
                    >
                      Descargar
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
