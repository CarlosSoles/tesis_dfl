import { useState } from "react";

import AuditSection from "../components/AuditSection";
import ModelsSection from "../components/ModelsSection";
import OverviewSection from "../components/OverviewSection";
import PlansSection from "../components/PlansSection";
import PredictionSection from "../components/PredictionSection";
import UploadSection from "../components/UploadSection";
import UsersSection from "../components/UsersSection";
import { useAuth } from "../context/auth-context";

const navItems = [
  {
    id: "inicio",
    label: "Inicio",
    description: "Qué hace el sistema",
    roles: ["admin", "buyer", "auditor"],
  },
  {
    id: "cargar",
    label: "Cargar semana",
    description: "Pedidos y caja",
    roles: ["admin", "buyer"],
  },
  {
    id: "predecir",
    label: "Predecir caja",
    description: "Caja al inicio de t+2",
    roles: ["admin", "buyer"],
  },
  {
    id: "planes",
    label: "Planes",
    description: "Comprar, financiar o postergar",
    roles: ["admin", "buyer", "auditor"],
  },
  {
    id: "usuarios",
    label: "Usuarios",
    description: "Roles y accesos",
    roles: ["admin"],
  },
  {
    id: "modelos",
    label: "Modelos",
    description: "Versiones del modelo",
    roles: ["admin"],
  },
  {
    id: "auditoria",
    label: "Auditoría",
    description: "Registro de decisiones",
    roles: ["admin", "auditor"],
  },
];

export default function DashboardPage() {
  const { user, logout } = useAuth();
  const [section, setSection] = useState("inicio");
  const visibleItems = navItems.filter((item) => item.roles.includes(user?.role ?? ""));
  const current = visibleItems.find((item) => item.id === section) ?? visibleItems[0];

  return (
    <div className="min-h-screen bg-slate-100">
      <div className="mx-auto flex max-w-[1500px] flex-col lg:flex-row">
        <aside className="border-b border-slate-200 bg-white px-5 py-5 lg:sticky lg:top-0 lg:h-screen lg:w-72 lg:shrink-0 lg:border-b-0 lg:border-r">
          <div>
            <p className="text-xs font-bold uppercase tracking-[0.2em] text-sky-700">
              Grupo Cimenta
            </p>
            <h1 className="mt-1 text-xl font-bold tracking-tight text-slate-950">Sistema DFL</h1>
            <p className="mt-1 text-xs leading-5 text-slate-500">
              Asignación de compras según caja
            </p>
          </div>

          <nav className="mt-7 space-y-1">
            {visibleItems.map((item) => {
              const active = current?.id === item.id;
              return (
                <button
                  className={`w-full rounded-xl px-3 py-3 text-left transition ${
                    active ? "bg-sky-700 text-white shadow-sm" : "text-slate-700 hover:bg-slate-100"
                  }`}
                  key={item.id}
                  type="button"
                  onClick={() => setSection(item.id)}
                >
                  <span className="block text-sm font-semibold">{item.label}</span>
                  <span
                    className={`mt-0.5 block text-xs ${active ? "text-sky-100" : "text-slate-500"}`}
                  >
                    {item.description}
                  </span>
                </button>
              );
            })}
          </nav>

          <div className="mt-8 rounded-xl border border-slate-200 bg-slate-50 p-3">
            <p className="text-sm font-semibold text-slate-800">{user?.full_name}</p>
            <p className="text-xs capitalize text-slate-500">{user?.role}</p>
            <button
              className="mt-3 w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-100"
              type="button"
              onClick={logout}
            >
              Cerrar sesión
            </button>
          </div>
        </aside>

        <main className="min-w-0 flex-1 px-5 py-7 sm:px-8 lg:px-10">
          {current?.id === "inicio" ? (
            <OverviewSection
              allowedSections={visibleItems.map((item) => item.id)}
              onNavigate={setSection}
            />
          ) : null}
          {current?.id === "cargar" ? <UploadSection /> : null}
          {current?.id === "predecir" ? <PredictionSection /> : null}
          {current?.id === "planes" ? <PlansSection /> : null}
          {current?.id === "usuarios" ? <UsersSection /> : null}
          {current?.id === "modelos" ? <ModelsSection /> : null}
          {current?.id === "auditoria" ? <AuditSection /> : null}
        </main>
      </div>
    </div>
  );
}
