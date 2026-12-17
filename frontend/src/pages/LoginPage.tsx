import { useState, type FormEvent } from "react";

import { ApiError } from "../api/client";
import { useAuth } from "../context/auth-context";

export default function LoginPage() {
  const { login } = useAuth();
  const [username, setUsername] = useState("admin");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  async function handleSubmit(event: FormEvent) {
    event.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      await login(username, password);
    } catch (cause) {
      setError(cause instanceof ApiError ? cause.message : "No se pudo iniciar sesión.");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <main className="flex min-h-screen items-center justify-center bg-slate-100 px-6 py-10">
      <div className="grid w-full max-w-4xl overflow-hidden rounded-3xl border border-slate-200 bg-white shadow-xl md:grid-cols-2">
        <section className="bg-slate-950 p-8 text-white">
          <p className="text-xs font-bold uppercase tracking-[0.2em] text-sky-300">Grupo Cimenta</p>
          <h1 className="mt-3 text-3xl font-bold leading-tight">
            Asignación de compras según caja
          </h1>
          <p className="mt-4 text-sm leading-6 text-slate-300">
            Predice la caja al inicio de la semana t+2 y propone qué pedidos pagar con caja propia,
            financiar o postergar.
          </p>
          <ul className="mt-6 space-y-2 text-sm text-slate-300">
            <li>1. Carga la semana.</li>
            <li>2. Revisa la caja proyectada.</li>
            <li>3. Decide el plan de compras.</li>
          </ul>
          <p className="mt-8 text-xs leading-5 text-slate-400">
            El sistema recomienda. La decisión final es del comprador.
          </p>
        </section>
        <section className="p-8">
          <p className="text-sm font-semibold uppercase tracking-wide text-slate-500">Acceso</p>
          <h2 className="mt-1 text-2xl font-bold text-slate-900">Iniciar sesión</h2>
          <p className="mt-2 text-sm text-slate-600">
            Ingresa con el usuario administrador del sistema.
          </p>

          <form className="mt-6 space-y-4" onSubmit={handleSubmit}>
            <label className="block text-sm font-medium text-slate-700">
              Usuario
              <input
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-slate-900 outline-none focus:border-slate-500"
                value={username}
                onChange={(event) => setUsername(event.target.value)}
                autoComplete="username"
                required
              />
            </label>
            <label className="block text-sm font-medium text-slate-700">
              Contraseña
              <input
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-slate-900 outline-none focus:border-slate-500"
                type="password"
                value={password}
                onChange={(event) => setPassword(event.target.value)}
                autoComplete="current-password"
                required
              />
            </label>
            {error ? (
              <p className="rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-sm text-rose-700">
                {error}
              </p>
            ) : null}
            <button
              className="w-full rounded-lg bg-slate-900 px-4 py-2 font-semibold text-white hover:bg-slate-700 disabled:opacity-60"
              type="submit"
              disabled={submitting}
            >
              {submitting ? "Ingresando..." : "Ingresar"}
            </button>
          </form>
        </section>
      </div>
    </main>
  );
}
