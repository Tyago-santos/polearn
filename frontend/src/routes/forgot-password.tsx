import { Link , createFileRoute } from "@tanstack/react-router";
import { useState } from "react";
import { MailCheck } from "lucide-react";
import { resetPassword } from "@/services/firebase";
import { AuthLayout } from "@/features/auth/AuthLayout";

function ForgotPasswordPage() {
  const [email, setEmail] = useState("");
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setMessage(null);
    setLoading(true);
    try {
      await resetPassword(email.trim());
      setMessage("Enviamos as instruções de recuperação para o seu e-mail.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Não foi possível enviar o e-mail.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <AuthLayout title="Recuperar senha" subtitle="Informe seu e-mail para receber o link de redefinição.">
      <form onSubmit={submit} className="space-y-3.5">
        <div>
          <label className="mb-1 block text-sm font-semibold text-slate-700">E-mail</label>
          <input value={email} onChange={(e) => setEmail(e.target.value)} type="email" required placeholder="voce@email.com" className="w-full rounded-xl border px-4 py-2 outline-none focus:border-primary" />
        </div>
        {message && (
          <p className="flex items-start gap-2 rounded-lg bg-emerald-50 p-3 text-sm text-emerald-800">
            <MailCheck className="mt-0.5 h-4 w-4 shrink-0" /> {message}
          </p>
        )}
        {error && <p className="rounded-lg bg-rose-50 p-3 text-sm text-rose-700">{error}</p>}
        <button disabled={loading} className="w-full rounded-xl bg-primary px-4 py-2.5 font-bold text-white disabled:opacity-50">
          {loading ? "Enviando..." : "Enviar link"}
        </button>
      </form>
      <p className="mt-4 text-center text-sm">
        <Link to="/login" className="font-bold text-primary hover:underline">Voltar para o login</Link>
      </p>
    </AuthLayout>
  );
}

export const Route = createFileRoute("/forgot-password")({ component: ForgotPasswordPage });
