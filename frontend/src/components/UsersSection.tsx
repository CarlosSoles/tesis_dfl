import { useEffect, useState, type FormEvent } from "react";

import { ApiError } from "../api/client";
import { createUser, listUsers, resetUserPassword, updateUser } from "../api/operations";
import type { User } from "../api/types";
import { formatDateTime } from "../lib/format";
import { ErrorBanner, SectionHeader } from "./ui";

const initialForm = {
  username: "",
  email: "",
  full_name: "",
  password: "",
  role: "buyer",
  is_active: true,
};

export default function UsersSection() {
  const [users, setUsers] = useState<User[]>([]);
  const [form, setForm] = useState(initialForm);
  const [resetFor, setResetFor] = useState<string | null>(null);
  const [newPassword, setNewPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);

  useEffect(() => {
    listUsers()
      .then(setUsers)
      .catch((cause) =>
        setError(cause instanceof ApiError ? cause.message : "No se pudieron cargar los usuarios."),
      );
  }, []);

  function replaceUser(updated: User) {
    setUsers((current) => current.map((item) => (item.id === updated.id ? updated : item)));
  }

  async function handleCreate(event: FormEvent) {
    event.preventDefault();
    setError(null);
    setMessage(null);
    try {
      const user = await createUser(form);
      setUsers((current) => [...current, user]);
      setForm(initialForm);
      setMessage(`Usuario ${user.username} creado.`);
    } catch (cause) {
      setError(cause instanceof ApiError ? cause.message : "No se pudo crear el usuario.");
    }
  }

  async function handleToggle(user: User) {
    setError(null);
    try {
      replaceUser(await updateUser(user.id, { is_active: !user.is_active }));
    } catch (cause) {
      setError(cause instanceof ApiError ? cause.message : "No se pudo actualizar el usuario.");
    }
  }

  async function handleRole(user: User, role: string) {
    setError(null);
    try {
      replaceUser(await updateUser(user.id, { role }));
    } catch (cause) {
      setError(cause instanceof ApiError ? cause.message : "No se pudo cambiar el rol.");
    }
  }

  async function handleReset() {
    if (!resetFor || !newPassword) {
      return;
    }
    setError(null);
    setMessage(null);
    try {
      await resetUserPassword(resetFor, newPassword);
      setResetFor(null);
      setNewPassword("");
      setMessage("Contraseña actualizada.");
    } catch (cause) {
      setError(cause instanceof ApiError ? cause.message : "No se pudo cambiar la contraseña.");
    }
  }

  return (
    <div>
      <SectionHeader
        eyebrow="Administración"
        title="Usuarios y roles"
        description="Gestiona quién puede cargar semanas, generar planes y revisar la auditoría. Un comprador puede usar el flujo completo; un auditor solo consulta."
      />
      <div className="grid gap-5 lg:grid-cols-3">
        <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
          <h2 className="text-sm font-semibold uppercase tracking-wide text-slate-500">
            Crear usuario
          </h2>
          <form className="mt-4 space-y-3" onSubmit={handleCreate}>
            <input
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              placeholder="Usuario"
              value={form.username}
              onChange={(event) => setForm({ ...form, username: event.target.value })}
              required
            />
            <input
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              placeholder="Nombre completo"
              value={form.full_name}
              onChange={(event) => setForm({ ...form, full_name: event.target.value })}
              required
            />
            <input
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              type="email"
              placeholder="Correo"
              value={form.email}
              onChange={(event) => setForm({ ...form, email: event.target.value })}
              required
            />
            <input
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              type="password"
              placeholder="Contraseña inicial"
              value={form.password}
              onChange={(event) => setForm({ ...form, password: event.target.value })}
              required
            />
            <select
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              value={form.role}
              onChange={(event) => setForm({ ...form, role: event.target.value })}
            >
              <option value="buyer">Comprador</option>
              <option value="admin">Administrador</option>
              <option value="auditor">Auditor</option>
            </select>
            <button
              className="w-full rounded-lg bg-slate-900 px-4 py-2 text-sm font-semibold text-white hover:bg-slate-700"
              type="submit"
            >
              Crear usuario
            </button>
          </form>
        </section>

        <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm lg:col-span-2">
          <h2 className="text-sm font-semibold uppercase tracking-wide text-slate-500">
            Usuarios registrados
          </h2>
          <ErrorBanner message={error} />
          {message ? (
            <p className="mt-3 rounded-lg border border-emerald-200 bg-emerald-50 px-3 py-2 text-sm text-emerald-800">
              {message}
            </p>
          ) : null}
          <div className="mt-4 overflow-auto rounded-lg border border-slate-200">
            <table className="min-w-full text-left text-sm">
              <thead className="bg-slate-100 text-xs uppercase text-slate-500">
                <tr>
                  <th className="px-3 py-2">Usuario</th>
                  <th className="px-3 py-2">Nombre</th>
                  <th className="px-3 py-2">Rol</th>
                  <th className="px-3 py-2">Activo</th>
                  <th className="px-3 py-2">Creado</th>
                  <th className="px-3 py-2" />
                </tr>
              </thead>
              <tbody>
                {users.map((user) => (
                  <tr className="border-t border-slate-100 align-top" key={user.id}>
                    <td className="px-3 py-2 font-medium text-slate-900">
                      {user.username}
                      <p className="text-xs font-normal text-slate-500">{user.email}</p>
                    </td>
                    <td className="px-3 py-2">{user.full_name}</td>
                    <td className="px-3 py-2">
                      <select
                        className="rounded-md border border-slate-300 bg-white px-2 py-1 text-sm"
                        value={user.role}
                        onChange={(event) => handleRole(user, event.target.value)}
                      >
                        <option value="buyer">Comprador</option>
                        <option value="admin">Administrador</option>
                        <option value="auditor">Auditor</option>
                      </select>
                    </td>
                    <td className="px-3 py-2">
                      <button
                        className="rounded-full border border-slate-300 px-2.5 py-1 text-xs font-semibold"
                        type="button"
                        onClick={() => handleToggle(user)}
                      >
                        {user.is_active ? "Activo" : "Inactivo"}
                      </button>
                    </td>
                    <td className="whitespace-nowrap px-3 py-2 text-xs text-slate-500">
                      {formatDateTime(user.created_at)}
                    </td>
                    <td className="px-3 py-2 text-right">
                      <button
                        className="rounded-lg border border-slate-300 px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50"
                        type="button"
                        onClick={() => setResetFor(user.id)}
                      >
                        Cambiar contraseña
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          {resetFor ? (
            <div className="mt-3 flex flex-wrap items-end gap-2 rounded-lg border border-slate-200 bg-slate-50 p-3">
              <label className="text-sm text-slate-700">
                Nueva contraseña
                <input
                  className="mt-1 block rounded-lg border border-slate-300 px-3 py-2"
                  type="password"
                  value={newPassword}
                  onChange={(event) => setNewPassword(event.target.value)}
                />
              </label>
              <button
                className="rounded-lg bg-slate-900 px-4 py-2 text-sm font-semibold text-white"
                type="button"
                onClick={handleReset}
              >
                Guardar
              </button>
              <button
                className="rounded-lg border border-slate-300 px-4 py-2 text-sm text-slate-700"
                type="button"
                onClick={() => {
                  setResetFor(null);
                  setNewPassword("");
                }}
              >
                Cancelar
              </button>
            </div>
          ) : null}
        </section>
      </div>
    </div>
  );
}
