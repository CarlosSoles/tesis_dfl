import ModelStatus from "./ModelStatus";
import { SectionHeader } from "./ui";

const steps = [
  {
    number: "1",
    title: "Carga la semana",
    description:
      "Sube los pedidos y la caja diaria. El sistema valida el archivo y calcula los 18 predictores.",
  },
  {
    number: "2",
    title: "Predice la caja",
    description: "El modelo DFL estima cuánta caja habrá al inicio de la semana t+2.",
  },
  {
    number: "3",
    title: "Revisa el plan",
    description:
      "El optimizador propone qué comprar, financiar o postergar. Tú apruebas, ajustas o rechazas.",
  },
];

export default function OverviewSection({
  onNavigate,
  allowedSections,
}: {
  onNavigate: (section: string) => void;
  allowedSections: string[];
}) {
  return (
    <div>
      <SectionHeader
        eyebrow="Inicio"
        title="Asignación de compras según disponibilidad de caja"
        description="Este sistema te ayuda a decidir qué pedidos atender con caja propia, cuáles financiar y cuáles postergar. No compra de forma automática: recomienda y deja la decisión final en manos del comprador."
      />

      <div className="grid gap-5 lg:grid-cols-3">
        <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm lg:col-span-2">
          <h2 className="text-lg font-semibold text-slate-950">¿Cómo funciona?</h2>
          <p className="mt-1 text-sm text-slate-600">
            El flujo tiene tres pasos. Cada paso guarda evidencia para que luego puedas revisar qué
            pasó y por qué.
          </p>
          <ol className="mt-5 space-y-4">
            {steps.map((step) => (
              <li className="flex gap-4" key={step.number}>
                <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-sky-700 text-sm font-bold text-white">
                  {step.number}
                </span>
                <div>
                  <p className="font-semibold text-slate-900">{step.title}</p>
                  <p className="mt-1 text-sm leading-6 text-slate-600">{step.description}</p>
                </div>
              </li>
            ))}
          </ol>
          <div className="mt-6 flex flex-wrap gap-2">
            {allowedSections.includes("cargar") ? (
              <button
                className="rounded-lg bg-slate-900 px-4 py-2 text-sm font-semibold text-white hover:bg-slate-700"
                type="button"
                onClick={() => onNavigate("cargar")}
              >
                Cargar una semana
              </button>
            ) : null}
            {allowedSections.includes("predecir") ? (
              <button
                className="rounded-lg border border-slate-300 px-4 py-2 text-sm font-semibold text-slate-700 hover:bg-slate-50"
                type="button"
                onClick={() => onNavigate("predecir")}
              >
                Predecir caja
              </button>
            ) : null}
            {allowedSections.includes("planes") ? (
              <button
                className="rounded-lg border border-slate-300 px-4 py-2 text-sm font-semibold text-slate-700 hover:bg-slate-50"
                type="button"
                onClick={() => onNavigate("planes")}
              >
                Revisar planes
              </button>
            ) : null}
          </div>
        </section>
        <ModelStatus />
      </div>

      <div className="mt-5 grid gap-5 md:grid-cols-3">
        <article className="rounded-xl border border-sky-200 bg-sky-50 p-5">
          <h3 className="font-semibold text-sky-950">Caja proyectada</h3>
          <p className="mt-2 text-sm leading-6 text-sky-900">
            La predicción corresponde al inicio de la semana t+2, no a la semana que se está
            cargando.
          </p>
        </article>
        <article className="rounded-xl border border-amber-200 bg-amber-50 p-5">
          <h3 className="font-semibold text-amber-950">Costo de la decisión</h3>
          <p className="mt-2 text-sm leading-6 text-amber-900">
            El sistema compara el costo de financiar, postergar y perder margen. No maximiza solo el
            margen.
          </p>
        </article>
        <article className="rounded-xl border border-slate-200 bg-white p-5">
          <h3 className="font-semibold text-slate-950">Decisión humana</h3>
          <p className="mt-2 text-sm leading-6 text-slate-600">
            El comprador puede aprobar, ajustar órdenes o rechazar el plan. Todo queda registrado
            para auditoría.
          </p>
        </article>
      </div>
    </div>
  );
}
