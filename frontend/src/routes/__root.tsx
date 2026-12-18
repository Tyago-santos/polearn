import { createRootRoute, Navigate, Outlet, useLocation } from "@tanstack/react-router";
import { useAuth } from "@/lib/auth";
import { useMe } from "@/hooks/useMe";
import { AppShell } from "@/features/shell/AppShell";
import { ErrorBox, Loading } from "@/components/ui-helpers";

const GUEST_ROUTES = ["/login", "/register", "/forgot-password", "/fogert"];
const OPEN_ROUTES = ["/onboarding"];

export const Route = createRootRoute({
  component: RootLayout,
});

function RootLayout() {
  const { user, loading } = useAuth();
  const location = useLocation();
  const pathname = location.pathname;
  const isGuest = GUEST_ROUTES.includes(pathname);
  const meQuery = useMe(Boolean(user) && !loading);

  if (loading) return <Loading label="Verificando sessão..." />;

  if (!user) {
    if (isGuest) return <Outlet />;
    return <Navigate to="/login" replace />;
  }

  if (isGuest) return <Navigate to="/" replace />;

  if (meQuery.isLoading) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-slate-50">
        <Loading label="Carregando seus dados..." />
      </div>
    );
  }

  if (meQuery.isError || !meQuery.data) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-slate-50 p-6">
        <div className="w-full max-w-md">
          <ErrorBox message="Não foi possível carregar seus dados." onRetry={() => meQuery.refetch()} />
        </div>
      </div>
    );
  }

  const me = meQuery.data;
  if (!me.onboardingCompleted && pathname !== "/onboarding") {
    return <Navigate to="/onboarding" replace />;
  }

  if (OPEN_ROUTES.includes(pathname)) return <Outlet />;
  return <AppShell />;
}
