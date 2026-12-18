import { Link, useNavigate , createFileRoute } from "@tanstack/react-router";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { useState } from "react";
import { UserPlus } from "lucide-react";
import { register as registerUser } from "@/services/firebase";
import { AuthLayout } from "@/features/auth/AuthLayout";

const schema = z
  .object({
    name: z.string().min(2, "Informe seu nome"),
    email: z.string().regex(/^[^\s@]+@[^\s@]+\.[^\s@]+$/, "Informe um e-mail válido"),
    password: z.string().min(6, "Use pelo menos 6 caracteres"),
    confirm: z.string(),
  })
  .refine((data) => data.password === data.confirm, { path: ["confirm"], message: "As senhas não coincidem" });
type FormData = z.infer<typeof schema>;

function RegisterPage() {
  const navigate = useNavigate();
  const [error, setError] = useState<string | null>(null);
  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<FormData>({ resolver: zodResolver(schema), defaultValues: { name: "", email: "", password: "", confirm: "" } });

  async function onSubmit(data: FormData) {
    setError(null);
    try {
      await registerUser(data.name, data.email, data.password);
      navigate({ to: "/onboarding" });
    } catch (err) {
      setError(err instanceof Error ? err.message : "Não foi possível criar a conta.");
    }
  }

  return (
    <AuthLayout title="Crie sua conta" subtitle="Comece sua jornada gamificada para aprender idiomas com IA.">
      <form onSubmit={handleSubmit(onSubmit)} className="space-y-3.5">
        {(["name", "email", "password", "confirm"] as const).map((field) => (
          <div key={field}>
            <label className="mb-1 block text-sm font-semibold text-slate-700">
              {{ name: "Nome", email: "E-mail", password: "Senha", confirm: "Confirme a senha" }[field]}
            </label>
            <input
              {...register(field)}
              type={field === "password" || field === "confirm" ? "password" : field === "email" ? "email" : "text"}
              placeholder={field === "name" ? "Seu nome" : field === "email" ? "voce@email.com" : "••••••"}
              className="w-full rounded-xl border px-4 py-2 outline-none focus:border-primary"
            />
            {errors[field] && <p className="mt-1 text-xs text-rose-600">{errors[field]?.message}</p>}
          </div>
        ))}
        {error && <p className="rounded-lg bg-rose-50 p-3 text-sm text-rose-700">{error}</p>}
        <button type="submit" disabled={isSubmitting} className="flex w-full items-center justify-center gap-2 rounded-xl bg-primary px-4 py-2.5 font-bold text-white disabled:opacity-50">
          <UserPlus className="h-4 w-4" /> {isSubmitting ? "Criando..." : "Criar conta"}
        </button>
      </form>
      <p className="mt-4 text-center text-sm text-slate-500">
        Já tem conta? <Link to="/login" className="font-bold text-primary hover:underline">Entrar</Link>
      </p>
    </AuthLayout>
  );
}

export const Route = createFileRoute("/register")({ component: RegisterPage });
