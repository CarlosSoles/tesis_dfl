import { useState, type FormEvent } from "react";

import {
  ApiError,
  downloadTemplate,
  uploadWeeklyFile,
  type WeeklyUploadResponse,
} from "../api/client";
import { currentIsoWeek } from "../lib/format";

export default function WeeklyUploadCard({ onUploaded }: { onUploaded?: () => void }) {
  const [weekIso, setWeekIso] = useState(currentIsoWeek());
  const [file, setFile] = useState<File | null>(null);
  const [result, setResult] = useState<WeeklyUploadResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  async function handleSubmit(event: FormEvent) {
    event.preventDefault();
    if (!file) {
      setError("Selecciona un archivo .xlsx.");
      return;
    }
    setLoading(true);
    setError(null);
    setResult(null);
    try {
      setResult(await uploadWeeklyFile(weekIso, file));
      onUploaded?.();
    } catch (cause) {
      setError(cause instanceof ApiError ? cause.message : "Error de carga.");
    } finally {
      setLoading(false);
    }
  }

  async function handleTemplate() {
    try {
      const blob = await downloadTemplate();
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = "plantilla_carga_semanal.xlsx";
      link.click();
      URL.revokeObjectURL(url);
    } catch {
      setError("No se pudo descargar la plantilla.");
    }
  }

  return (
    <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
      <h2 className="text-sm font-semibold uppercase tracking-wide text-slate-500">
        Carga semanal
      </h2>
      <p className="mt-1 text-sm text-slate-600">
        Sube un Excel con las hojas PEDIDOS y CAJA. La hoja PEDIDOS debe tener una fila por línea de
        pedido.
      </p>
      <form className="mt-3 space-y-3" onSubmit={handleSubmit}>
        <label className="block text-sm font-medium text-slate-700">
          Semana ISO
          <input
            className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2"
            value={weekIso}
            onChange={(event) => setWeekIso(event.target.value)}
            placeholder="2026-S02"
            required
          />
        </label>
        <input
          className="block w-full text-sm text-slate-700"
          type="file"
          accept=".xlsx"
          onChange={(event) => setFile(event.target.files?.[0] ?? null)}
        />
        <div className="flex flex-wrap gap-2">
          <button
            className="rounded-lg bg-slate-900 px-4 py-2 text-sm font-semibold text-white hover:bg-slate-700 disabled:opacity-60"
            type="submit"
            disabled={loading}
          >
            {loading ? "Validando..." : "Cargar archivo"}
          </button>
          <button
            className="rounded-lg border border-slate-300 px-4 py-2 text-sm font-semibold text-slate-700 hover:bg-slate-50"
            type="button"
            onClick={handleTemplate}
          >
            Descargar plantilla
          </button>
        </div>
      </form>
      {error ? (
        <p className="mt-3 rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-sm text-rose-700">
          {error}
        </p>
      ) : null}
      {result ? (
        <p className="mt-3 rounded-lg border border-emerald-200 bg-emerald-50 px-3 py-2 text-sm text-emerald-800">
          Semana {result.weekly_file.week_iso} procesada: {result.line_count} líneas,{" "}
          {result.order_count} órdenes y {result.cash_days} días de caja.
        </p>
      ) : null}
    </section>
  );
}
