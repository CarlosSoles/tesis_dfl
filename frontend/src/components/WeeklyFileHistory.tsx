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
        <div className="mt-4 max-h-[560px] space-y-2 overflow-auto pr-1">
          {files.map((item) => (
            <article className="rounded-lg border border-slate-200 bg-slate-50 p-3" key={item.id}>
              <div className="flex items-start justify-between gap-3">
                <div className="min-w-0">
                  <p className="font-semibold text-slate-900">
                    {item.week_iso}{" "}
                    <span className="text-xs font-normal text-slate-500">
                      versión {item.version}
                    </span>
                  </p>
                  <p className="mt-1 truncate text-xs text-slate-500">{item.original_filename}</p>
                </div>
                <StatusBadge value={item.status} />
              </div>
              <div className="mt-2 flex flex-wrap items-center justify-between gap-2">
                <p className="text-xs text-slate-500">{formatDateTime(item.uploaded_at)}</p>
                <button
                  className="rounded-lg border border-slate-300 bg-white px-2.5 py-1 text-xs font-semibold text-slate-700 hover:bg-slate-50"
                  type="button"
                  onClick={() => handleDownload(item)}
                >
                  Descargar
                </button>
              </div>
            </article>
          ))}
        </div>
      )}
    </section>
  );
}
