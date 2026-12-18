import type { ReactNode } from "react";

const statusStyles: Record<string, string> = {
  processed: "bg-emerald-100 text-emerald-800",
  approved: "bg-emerald-100 text-emerald-800",
  draft: "bg-sky-100 text-sky-800",
  uploaded: "bg-sky-100 text-sky-800",
  validated: "bg-teal-100 text-teal-800",
  adjusted: "bg-amber-100 text-amber-800",
  rejected: "bg-rose-100 text-rose-800",
};

const statusLabels: Record<string, string> = {
  processed: "Procesado",
  approved: "Aprobado",
  draft: "Borrador",
  uploaded: "Cargado",
  validated: "Validado",
  adjusted: "Ajustado",
  rejected: "Rechazado",
};

export function StatusBadge({ value }: { value: string }) {
  return (
    <span
      className={`inline-flex rounded-full px-2.5 py-1 text-xs font-semibold capitalize ${
        statusStyles[value] ?? "bg-slate-100 text-slate-700"
      }`}
    >
      {statusLabels[value] ?? value}
    </span>
  );
}

export function SectionHeader({
  eyebrow,
  title,
  description,
  action,
}: {
  eyebrow?: string;
  title: string;
  description?: string;
  action?: ReactNode;
}) {
  return (
    <div className="mb-6 flex flex-wrap items-start justify-between gap-4">
      <div className="max-w-2xl">
        {eyebrow ? (
          <p className="text-xs font-semibold uppercase tracking-widest text-sky-700">{eyebrow}</p>
        ) : null}
        <h1 className="mt-1 text-2xl font-bold tracking-tight text-slate-950">{title}</h1>
        {description ? (
          <p className="mt-2 text-sm leading-6 text-slate-600">{description}</p>
        ) : null}
      </div>
      {action}
    </div>
  );
}

export function ErrorBanner({ message }: { message: string | null }) {
  if (!message) {
    return null;
  }
  return (
    <p className="mt-3 rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-sm text-rose-700">
      {message}
    </p>
  );
}

export function EmptyState({ title, description }: { title: string; description: string }) {
  return (
    <div className="rounded-lg border border-dashed border-slate-300 bg-slate-50 px-4 py-6 text-center">
      <p className="font-medium text-slate-700">{title}</p>
      <p className="mt-1 text-sm text-slate-500">{description}</p>
    </div>
  );
}
