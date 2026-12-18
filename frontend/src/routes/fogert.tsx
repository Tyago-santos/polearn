import { Navigate , createFileRoute } from "@tanstack/react-router";

function FogertRedirect() {
  return <Navigate to="/forgot-password" replace />;
}

export const Route = createFileRoute("/fogert")({ component: FogertRedirect });
