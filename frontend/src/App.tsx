import { AuthProvider } from "./context/AuthContext";
import { useAuth } from "./context/auth-context";
import DashboardPage from "./pages/DashboardPage";
import LoginPage from "./pages/LoginPage";

export default function App() {
  return (
    <AuthProvider>
      <AuthenticatedApp />
    </AuthProvider>
  );
}

function AuthenticatedApp() {
  const { user, loading } = useAuth();
  if (loading) {
    return (
      <main className="flex min-h-screen items-center justify-center text-slate-600">
        Cargando sesión...
      </main>
    );
  }
  return user ? <DashboardPage /> : <LoginPage />;
}
