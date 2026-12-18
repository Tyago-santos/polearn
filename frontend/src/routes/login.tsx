import { Link, useNavigate , createFileRoute } from "@tanstack/react-router";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { LogIn } from "lucide-react";
import { useState } from "react";
import { login } from "@/services/firebase";
import { AuthLayout } from "@/features/auth/AuthLayout";

const schema = z.object({
  email: z.string().regex(/^[^\s@]+@[^\s@]+\.[^\s@]+$/, "Informe um e-mail válido"),
  password: z.string().min(4, "A senha deve ter pelo menos 4 caracteres"),
});
type FormData = z.infer<typeof schema>;

function LoginPage() {
  const navigate = useNavigate();
  const [error, setError] = useState<string | null>(null);
  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<FormData>({ resolver: zodResolver(schema), defaultValues: { email: "", password: "" } });

  async function onSubmit(data: FormData) {
    setError(null);
    try {
      await login(data.email, data.password);
      navigate({ to: "/" });
    } catch (err) {
      setError(err instanceof Error ? err.message : "Não foi possível entrar.");
    }
  }

  return (
    <AuthLayout title="Bem-vindo de volta!" subtitle="Entre para continuar aprendendo com IA, gamificação e prática diária.">
      <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
        <div>
          <label className="mb-1 block text-sm font-semibold text-slate-700">E-mail</label>
          <input {...register("email")} type="email" placeholder="voce@email.com" className="w-full rounded-xl border px-4 py-2.5 outline-none focus:border-primary" />
          {errors.email && <p className="mt-1 text-xs text-rose-600">{errors.email.message}</p>}
        </div>
        <div>
          <label className="mb-1 block text-sm font-semibold text-slate-700">Senha</label>
          <input {...register("password")} type="password" placeholder="••••••" className="w-full rounded-xl border px-4 py-2.5 outline-none focus:border-primary" />
          {errors.password && <p className="mt-1 text-xs text-rose-600">{errors.password.message}</p>}
        </div>
        {error && <p className="rounded-lg bg-rose-50 p-3 text-sm text-rose-700">{error}</p>}
        <button type="submit" disabled={isSubmitting} className="flex w-full items-center justify-center gap-2 rounded-xl bg-primary px-4 py-2.5 font-bold text-white disabled:opacity-50">
          <LogIn className="h-4 w-4" /> {isSubmitting ? "Entrando..." : "Entrar"}
        </button>
      </form>
      <div className="mt-5 flex items-center justify-between text-sm">
        <Link to="/forgot-password" className="font-medium text-slate-500 hover:text-primary">Esqueci a senha</Link>
        <Link to="/register" className="font-bold text-primary hover:underline">Criar conta</Link>
      </div>
    </AuthLayout>
  );
}

export const Route = createFileRoute("/login")({ component: LoginPage });
