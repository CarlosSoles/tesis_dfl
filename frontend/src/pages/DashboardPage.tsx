import ModelStatus from "../components/ModelStatus";
import PlanCard from "../components/PlanCard";
import PredictionCard from "../components/PredictionCard";
import WeeklyUploadCard from "../components/WeeklyUploadCard";
import { useAuth } from "../context/auth-context";

export default function DashboardPage() {
  const { user, logout } = useAuth();
  const canManage = user?.role === "admin" || user?.role === "buyer";

  return (
    <main className="min-h-screen bg-slate-100">
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-6 py-4">
          <div>
            <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">
              Grupo Cimenta
            </p>
            <h1 className="text-lg font-bold text-slate-900">
              Asignación de compras según caja
            </h1>
          </div>
          <div className="flex items-center gap-3 text-sm text-slate-600">
            <span>
              {user?.full_name} ({user?.role})
            </span>
            <button
              className="rounded-lg border border-slate-300 px-3 py-1.5 font-medium hover:bg-slate-50"
              type="button"
              onClick={logout}
            >
              Salir
            </button>
          </div>
        </div>
      </header>

      <div className="mx-auto grid max-w-6xl gap-5 px-6 py-6 lg:grid-cols-2">
        <ModelStatus />
        {canManage ? <WeeklyUploadCard /> : null}
        {canManage ? <PredictionCard /> : null}
        {canManage ? <PlanCard /> : null}
      </div>
    </main>
  );
}
