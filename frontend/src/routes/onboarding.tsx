import { useState } from "react";
import { useNavigate , createFileRoute } from "@tanstack/react-router";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Check, ClipboardCheck, Globe2, Target } from "lucide-react";
import { apiGet, apiPatch, apiPost, errorMessage } from "@/services/api";
import { Loading, ErrorBox } from "@/components/ui-helpers";
import { useMe } from "@/hooks/useMe";
import { LEVELS } from "@/lib/format";

type Language = { id: string; name: string; nativeName?: string; flag?: string; description?: string };
type PlacementQuestion = { id: string; question: string; options: string[] };
type PlacementData = { available: boolean; questions: PlacementQuestion[] };

const GOALS = [
  { value: 20, label: "Leve", hint: "20 XP por dia" },
  { value: 50, label: "Constante", hint: "50 XP por dia" },
  { value: 80, label: "Focado", hint: "80 XP por dia" },
  { value: 100, label: "Intenso", hint: "100 XP por dia" },
];

function OnboardingPage() {
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const meQuery = useMe();
  const languagesQuery = useQuery({ queryKey: ["languages"], queryFn: () => apiGet<{ languages: Language[] }>("/languages") });
  const [step, setStep] = useState(1);
  const [languageId, setLanguageId] = useState("");
  const [level, setLevel] = useState("A1");
  const [goal, setGoal] = useState<number | null>(null);
  const effectiveGoal = goal ?? meQuery.data?.dailyGoalXP ?? 50;
  const [placement, setPlacement] = useState<PlacementData | null>(null);
  const [placementAnswers, setPlacementAnswers] = useState<Record<string, string>>({});
  const [placementResult, setPlacementResult] = useState<{ recommendedLevel: string; score: number; total: number } | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);
  const [showPlacement, setShowPlacement] = useState(false);

  if (languagesQuery.isLoading) return <div className="flex min-h-screen items-center justify-center"><Loading /></div>;
  if (languagesQuery.isError) return <div className="p-8"><ErrorBox message={errorMessage(languagesQuery.error)} onRetry={() => languagesQuery.refetch()} /></div>;

  const languages = languagesQuery.data?.languages || [];
  const selected = languages.find((l) => l.id === languageId);

  async function loadPlacement() {
    setError(null);
    setShowPlacement(true);
    try {
      const data = await apiGet<PlacementData>(`/placement/${languageId}`);
      if (!data.available || data.questions.length === 0) {
        setPlacement(null);
        setError("Ainda não há teste de nivelamento para este idioma. Escolha seu nível manualmente.");
        setShowPlacement(false);
        return;
      }
      setPlacement(data);
    } catch (err) {
      setError(errorMessage(err));
    }
  }

  async function submitPlacement() {
    setError(null);
    try {
      const data = await apiPost<{ recommendedLevel: string; score: number; total: number }>(`/placement/${languageId}`, { answers: placementAnswers });
      setPlacementResult(data);
      setLevel(data.recommendedLevel);
    } catch (err) {
      setError(errorMessage(err));
    }
  }

  async function finish() {
    setError(null);
    setSaving(true);
    try {
      await apiPost("/me/languages", { languageId, level });
      if (goal !== null) await apiPatch("/me", { dailyGoalXP: effectiveGoal });
      await queryClient.invalidateQueries();
      navigate({ to: "/" });
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setSaving(false);
    }
  }

  return (
    <div className="min-h-screen bg-slate-50 px-4 py-8">
      <div className="mx-auto max-w-3xl">
        <div className="mb-6 text-center">
          <p className="text-sm font-bold uppercase tracking-widest text-primary">PoLearn</p>
          <h1 className="mt-1 text-3xl font-extrabold text-slate-900">Vamos personalizar seu aprendizado</h1>
          <p className="mt-2 text-sm text-slate-500">Passo {step} de 3</p>
          <div className="mx-auto mt-3 flex max-w-xs gap-2">
            {[1, 2, 3].map((n) => (
              <div key={n} className={`h-2 flex-1 rounded-full ${n <= step ? "bg-primary" : "bg-slate-200"}`} />
            ))}
          </div>
        </div>

        <div className="rounded-3xl border bg-white p-6 shadow-sm sm:p-8">
          {step === 1 && (
            <>
              <h2 className="flex items-center gap-2 text-xl font-bold text-slate-900"><Globe2 className="h-5 w-5 text-primary" /> Qual idioma você quer aprender?</h2>
              <div className="mt-5 grid gap-3 sm:grid-cols-2">
                {languages.map((lang) => (
                  <button
                    key={lang.id}
                    onClick={() => { setLanguageId(lang.id); setPlacement(null); setPlacementResult(null); setShowPlacement(false); setError(null); }}
                    className={`flex items-center gap-3 rounded-2xl border p-4 text-left transition ${languageId === lang.id ? "border-primary bg-primary/5 shadow-sm" : "hover:border-primary/40"}`}
                  >
                    <span className="text-3xl">{lang.flag || "🌐"}</span>
                    <div className="flex-1">
                      <p className="font-bold text-slate-900">{lang.name}</p>
                      {lang.nativeName && <p className="text-xs text-slate-500">{lang.nativeName}</p>}
                    </div>
                    {languageId === lang.id && <Check className="h-5 w-5 text-primary" />}
                  </button>
                ))}
              </div>
              {error && <p className="mt-4 rounded-lg bg-rose-50 p-3 text-sm text-rose-700">{error}</p>}
              <div className="mt-6 flex justify-end">
                <button disabled={!languageId} onClick={() => setStep(2)} className="rounded-xl bg-primary px-6 py-2.5 font-bold text-white disabled:opacity-40">Continuar</button>
              </div>
            </>
          )}

          {step === 2 && (
            <>
              <h2 className="text-xl font-bold text-slate-900">Qual é o seu nível em {selected?.name}?</h2>
              <p className="mt-1 text-sm text-slate-500">Você pode ajustar isso depois no perfil.</p>
              <button
                onClick={loadPlacement}
                className="mt-4 flex w-full items-center justify-center gap-2 rounded-xl border-2 border-dashed border-primary/40 bg-primary/5 px-4 py-3 text-sm font-bold text-primary hover:bg-primary/10"
              >
                <ClipboardCheck className="h-4 w-4" /> Fazer teste de nivelamento
              </button>
              {showPlacement && placement && (
                <div className="mt-4 space-y-4 rounded-2xl bg-slate-50 p-4">
                  {placement.questions.map((q, index) => (
                    <div key={q.id}>
                      <p className="text-sm font-semibold text-slate-800">{index + 1}. {q.question}</p>
                      <div className="mt-2 flex flex-wrap gap-2">
                        {q.options.map((option) => (
                          <button
                            key={option}
                            onClick={() => setPlacementAnswers((prev) => ({ ...prev, [q.id]: option }))}
                            className={`rounded-lg border px-3 py-1.5 text-sm ${placementAnswers[q.id] === option ? "border-primary bg-primary text-white" : "bg-white hover:border-primary/40"}`}
                          >
                            {option}
                          </button>
                        ))}
                      </div>
                    </div>
                  ))}
                  <button onClick={submitPlacement} className="rounded-xl bg-slate-900 px-5 py-2 text-sm font-bold text-white">Ver resultado</button>
                  {placementResult && (
                    <div className="rounded-xl bg-emerald-50 p-3 text-sm text-emerald-800">
                      Resultado: {placementResult.score}/{placementResult.total} · Nível recomendado: <strong>{placementResult.recommendedLevel}</strong>
                    </div>
                  )}
                </div>
              )}
              <div className="mt-5 grid grid-cols-2 gap-3 sm:grid-cols-3">
                {LEVELS.map((lv) => (
                  <button
                    key={lv}
                    onClick={() => setLevel(lv)}
                    className={`rounded-2xl border p-4 text-left ${level === lv ? "border-primary bg-primary/5" : "hover:border-primary/40"}`}
                  >
                    <p className="text-lg font-extrabold text-slate-900">{lv}</p>
                    <p className="text-xs text-slate-500">
                      {{ A1: "Iniciante", A2: "Básico", B1: "Intermediário", B2: "Intermediário avançado", C1: "Avançado", C2: "Proficiente" }[lv]}
                    </p>
                  </button>
                ))}
              </div>
              {error && <p className="mt-4 rounded-lg bg-rose-50 p-3 text-sm text-rose-700">{error}</p>}
              <div className="mt-6 flex justify-between">
                <button onClick={() => setStep(1)} className="rounded-xl border px-5 py-2.5 font-semibold text-slate-600">Voltar</button>
                <button onClick={() => setStep(3)} className="rounded-xl bg-primary px-6 py-2.5 font-bold text-white">Continuar</button>
              </div>
            </>
          )}

          {step === 3 && (
            <>
              <h2 className="flex items-center gap-2 text-xl font-bold text-slate-900"><Target className="h-5 w-5 text-primary" /> Qual é a sua meta diária?</h2>
              <p className="mt-1 text-sm text-slate-500">Uma meta realista ajuda a manter a sequência. Você pode mudar depois.</p>
              <div className="mt-5 grid gap-3 sm:grid-cols-2">
                {GOALS.map((item) => (
                  <button
                    key={item.value}
                    onClick={() => setGoal(item.value)}
                    className={`rounded-2xl border p-4 text-left ${effectiveGoal === item.value ? "border-primary bg-primary/5" : "hover:border-primary/40"}`}
                  >
                    <p className="font-bold text-slate-900">{item.label}</p>
                    <p className="text-sm text-slate-500">{item.hint}</p>
                  </button>
                ))}
              </div>
              <div className="mt-5 rounded-2xl bg-slate-50 p-4 text-sm text-slate-600">
                <strong>{selected?.flag} {selected?.name}</strong> · Nível {level} · Meta {effectiveGoal} XP/dia
              </div>
              {error && <p className="mt-4 rounded-lg bg-rose-50 p-3 text-sm text-rose-700">{error}</p>}
              <div className="mt-6 flex justify-between">
                <button onClick={() => setStep(2)} className="rounded-xl border px-5 py-2.5 font-semibold text-slate-600">Voltar</button>
                <button onClick={finish} disabled={saving} className="rounded-xl bg-emerald-600 px-6 py-2.5 font-bold text-white disabled:opacity-50">
                  {saving ? "Salvando..." : "Começar a aprender"}
                </button>
              </div>
            </>
          )}
        </div>
      </div>
    </div>
  );
}

export const Route = createFileRoute("/onboarding")({ component: OnboardingPage });
