import { useState } from "react";
import { Link, useNavigate , createFileRoute } from "@tanstack/react-router";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Check, Flame, Globe2, LogOut, Save, Settings2, Sparkles, Target, Trophy, UserRound } from "lucide-react";
import { apiGet, apiPatch, apiPost, errorMessage } from "@/services/api";
import { useMe } from "@/hooks/useMe";
import { logout } from "@/services/firebase";
import { Badge, ErrorBox, Loading, PageHeader, StatCard } from "@/components/ui-helpers";
import { LEVELS } from "@/lib/format";

type Language = { id: string; name: string; nativeName?: string; flag?: string };

function ProfilePage() {
  const meQuery = useMe();
  if (meQuery.isLoading) return <Loading label="Carregando perfil..." />;
  if (!meQuery.data) return <ErrorBox message="Perfil indisponível." onRetry={() => meQuery.refetch()} />;
  return <ProfileContent me={meQuery.data} />;
}

function ProfileContent({ me }: { me: NonNullable<ReturnType<typeof useMe>["data"]> }) {
  const queryClient = useQueryClient();
  const navigate = useNavigate();
  const languagesQuery = useQuery({ queryKey: ["languages"], queryFn: () => apiGet<{ languages: Language[] }>("/languages") });
  const [name, setName] = useState(me.name);
  const [goal, setGoal] = useState(me.dailyGoalXP);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);

  const languages = languagesQuery.data?.languages || [];
  const enrolledIds = new Set((me.languages || []).map((l) => l.languageId));

  async function refresh() {
    await queryClient.invalidateQueries();
  }

  async function saveProfile(e: React.FormEvent) {
    e.preventDefault(); setError(null); setMessage(null); setSaving(true);
    try {
      await apiPatch("/me", { name: name.trim(), dailyGoalXP: goal });
      setMessage("Perfil atualizado com sucesso.");
      await refresh();
    } catch (err) { setError(errorMessage(err)); } finally { setSaving(false); }
  }

  async function switchLanguage(languageId: string) {
    setError(null);
    try { await apiPost("/me/active-language", { languageId }); await refresh(); } catch (err) { setError(errorMessage(err)); }
  }

  async function changeLevel(languageId: string, level: string) {
    setError(null);
    try { await apiPatch(`/me/languages/${languageId}`, { level }); await refresh(); } catch (err) { setError(errorMessage(err)); }
  }

  async function handleLogout() {
    await logout();
    queryClient.clear();
    navigate({ to: "/login" });
  }

  return (
    <div>
      <PageHeader title="Meu perfil" subtitle="Gerencie seus dados, idiomas, níveis e meta diária." icon={<UserRound className="h-5 w-5" />} />

      <div className="mb-5 grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard label="XP total" value={me.totalXP} icon={<Trophy className="h-4 w-4" />} />
        <StatCard label="Nível" value={me.level.level} hint={`${me.level.xpInLevel ?? 0} XP no nível`} />
        <StatCard label="Sequência" value={`${me.currentStreak} dias`} hint={`Recorde: ${me.longestStreak ?? me.currentStreak} dias`} icon={<Flame className="h-4 w-4" />} />
        <StatCard label="Chamadas de IA hoje" value={me.ai?.remainingToday ?? "—"} hint={`Limite diário: ${me.ai?.dailyLimit ?? "—"}`} icon={<Sparkles className="h-4 w-4" />} />
      </div>

      {error && <div className="mb-4"><ErrorBox message={error} /></div>}
      {message && <div className="mb-4 rounded-xl bg-emerald-50 p-3 text-sm font-medium text-emerald-800">{message}</div>}

      <div className="grid gap-5 xl:grid-cols-2">
        <form onSubmit={saveProfile} className="rounded-2xl border bg-white p-5 shadow-sm">
          <h2 className="mb-4 flex items-center gap-2 font-bold text-slate-900"><Settings2 className="h-4 w-4 text-primary" /> Dados pessoais e meta</h2>
          <div className="space-y-4">
            <div>
              <label className="mb-1 block text-sm font-semibold text-slate-700">Nome</label>
              <input value={name} onChange={(e) => setName(e.target.value)} minLength={2} maxLength={60} required className="w-full rounded-xl border px-3 py-2.5 text-sm outline-none focus:border-primary" />
            </div>
            <div>
              <label className="mb-1 block text-sm font-semibold text-slate-700">E-mail</label>
              <input value={me.email || ""} disabled className="w-full rounded-xl border bg-slate-50 px-3 py-2.5 text-sm text-slate-500" />
              <p className="mt-1 text-xs text-slate-400">O e-mail é gerenciado pela autenticação.</p>
            </div>
            <div>
              <label className="mb-1 flex items-center gap-2 text-sm font-semibold text-slate-700"><Target className="h-4 w-4" /> Meta diária de XP</label>
              <div className="flex flex-wrap gap-2">
                {[20, 50, 80, 100].map((value) => (
                  <button type="button" key={value} onClick={() => setGoal(value)} className={`rounded-xl border px-4 py-2 text-sm font-bold ${goal === value ? "border-primary bg-primary text-white" : "bg-white text-slate-600"}`}>{value} XP</button>
                ))}
              </div>
              <input type="number" min={10} max={1000} value={goal} onChange={(e) => setGoal(Number(e.target.value))} className="mt-2 w-full rounded-xl border px-3 py-2 text-sm" />
            </div>
            <button disabled={saving} className="inline-flex items-center gap-2 rounded-xl bg-primary px-5 py-2.5 text-sm font-bold text-white disabled:opacity-50">
              <Save className="h-4 w-4" /> {saving ? "Salvando..." : "Salvar alterações"}
            </button>
          </div>
        </form>

        <div className="space-y-5">
          <div className="rounded-2xl border bg-white p-5 shadow-sm">
            <div className="mb-4 flex items-center justify-between gap-2">
              <h2 className="flex items-center gap-2 font-bold text-slate-900"><Globe2 className="h-4 w-4 text-primary" /> Meus idiomas</h2>
              <Link to="/onboarding" className="rounded-xl border px-3 py-1.5 text-xs font-bold text-primary">+ Adicionar idioma</Link>
            </div>
            {(me.languages || []).length === 0 ? <p className="text-sm text-slate-500">Nenhum idioma matriculado.</p> : (
              <div className="space-y-3">
                {(me.languages || []).map((lang) => (
                  <div key={lang.languageId} className="rounded-xl border p-3">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div className="flex items-center gap-2">
                        <span className="text-xl">{lang.flag || "🌐"}</span>
                        <div>
                          <p className="font-bold text-slate-900">{lang.languageName || lang.name || lang.languageId}</p>
                          <p className="text-xs text-slate-400">Nível atual {lang.currentLevel}{lang.targetLevel ? ` · meta ${lang.targetLevel}` : ""}</p>
                        </div>
                      </div>
                      <div className="flex items-center gap-2">
                        {me.activeLanguageId === lang.languageId ? <Badge className="bg-emerald-100 text-emerald-800"><Check className="h-3 w-3" /> Ativo</Badge> : (
                          <button onClick={() => switchLanguage(lang.languageId)} className="rounded-lg border px-3 py-1.5 text-xs font-semibold text-slate-600">Tornar ativo</button>
                        )}
                        <select value={lang.currentLevel} onChange={(e) => changeLevel(lang.languageId, e.target.value)} className="rounded-lg border bg-white px-2 py-1.5 text-xs font-bold" aria-label={`Nível de ${lang.name}`}>
                          {LEVELS.map((lv) => <option key={lv} value={lv}>{lv}</option>)}
                        </select>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>

          <div className="rounded-2xl border bg-white p-5 shadow-sm">
            <h2 className="mb-3 font-bold text-slate-900">Outros idiomas disponíveis</h2>
            <div className="flex flex-wrap gap-2">
              {languages.filter((l) => !enrolledIds.has(l.id)).map((lang) => (
                <span key={lang.id} className="rounded-xl bg-slate-50 px-3 py-2 text-sm text-slate-600">{lang.flag} {lang.name}</span>
              ))}
              {languages.every((l) => enrolledIds.has(l.id)) && <p className="text-sm text-slate-500">Você já estuda todos os idiomas disponíveis!</p>}
            </div>
          </div>

          <div className="rounded-2xl border bg-white p-5 shadow-sm">
            <h2 className="mb-3 font-bold text-slate-900">Estatísticas de aprendizado</h2>
            <div className="grid grid-cols-2 gap-2 text-sm">
              <div className="rounded-xl bg-slate-50 p-3"><p className="text-xs text-slate-400">Lições concluídas</p><p className="font-bold">{me.stats?.lessonsCompleted ?? 0}</p></div>
              <div className="rounded-xl bg-slate-50 p-3"><p className="text-xs text-slate-400">Exercícios respondidos</p><p className="font-bold">{me.stats?.exercisesAnswered ?? 0}</p></div>
              <div className="rounded-xl bg-slate-50 p-3"><p className="text-xs text-slate-400">Flashcards revisados</p><p className="font-bold">{me.stats?.flashcardsReviewed ?? 0}</p></div>
              <div className="rounded-xl bg-slate-50 p-3"><p className="text-xs text-slate-400">Conversas concluídas</p><p className="font-bold">{me.stats?.conversationsCompleted ?? 0}</p></div>
            </div>
          </div>

          <button onClick={handleLogout} className="flex w-full items-center justify-center gap-2 rounded-2xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm font-bold text-rose-700 hover:bg-rose-100">
            <LogOut className="h-4 w-4" /> Sair da conta
          </button>
        </div>
      </div>
    </div>
  );
}

export const Route = createFileRoute("/profile")({ component: ProfilePage });
