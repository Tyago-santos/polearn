import { useEffect, useRef, useState } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { useSearch , createFileRoute } from "@tanstack/react-router";
import { Brain, Sparkles, Wand2 } from "lucide-react";
import { apiPost, errorMessage } from "@/services/api";
import { ExercisePlayer } from "@/features/learning/ExercisePlayer";
import { Badge, ErrorBox, PageHeader } from "@/components/ui-helpers";
import { LEVELS } from "@/lib/format";
import type { Exercise } from "@/lib/types";

type PracticeSession = {
  sessionId: string;
  title: string;
  topic: string;
  level: string;
  source: "ai" | "bank";
  aiError?: string | null;
  exercises: Exercise[];
  totalQuestions: number;
};

const TYPES = [
  { id: "multiple_choice", label: "Múltipla escolha" },
  { id: "fill_blank", label: "Completar" },
  { id: "translate", label: "Tradução" },
  { id: "order_words", label: "Ordenar palavras" },
  { id: "identify_error", label: "Identificar erro" },
  { id: "matching", label: "Relacionar" },
  { id: "drag_drop", label: "Arrastar" },
];

function PracticePage() {
  const search = useSearch({ strict: false }) as { topic?: string };
  const queryClient = useQueryClient();
  const [topic, setTopic] = useState(search.topic || "");
  const [level, setLevel] = useState("A1");
  const [count, setCount] = useState(5);
  const [types, setTypes] = useState<string[]>([]);
  const [session, setSession] = useState<PracticeSession | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const practiceRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    if (session && window.matchMedia("(max-width: 1279px)").matches) {
      practiceRef.current?.scrollIntoView({ behavior: "smooth", block: "start" });
    }
  }, [session]);

  function toggleType(id: string) {
    setTypes((prev) => (prev.includes(id) ? prev.filter((t) => t !== id) : [...prev, id]));
  }

  async function generate() {
    setError(null);
    setLoading(true);
    try {
      const data = await apiPost<PracticeSession>("/practice/generate", {
        topic: topic.trim() || undefined,
        level,
        count,
        types: types.length > 0 ? types : undefined,
      });
      setSession(data);
      await queryClient.invalidateQueries({ queryKey: ["me"] });
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setLoading(false);
    }
  }

  return (
    <div>
      <PageHeader
        title="Prática personalizada"
        subtitle="Gere exercícios com IA adaptados ao seu nível, tópicos fracos e erros recorrentes."
        icon={<Brain className="h-5 w-5" />}
      />

      <div className="grid gap-6 xl:grid-cols-3">
        <div className="space-y-4 rounded-2xl border bg-white p-5 shadow-sm">
          <div>
            <label className="mb-1 block text-sm font-semibold text-slate-700">Tópico (opcional)</label>
            <input value={topic} onChange={(e) => setTopic(e.target.value)} placeholder="Ex.: Simple Past, vocabulário de viagem..." className="w-full rounded-xl border px-3 py-2.5 text-sm outline-none focus:border-primary" />
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="mb-1 block text-sm font-semibold text-slate-700">Nível</label>
              <select value={level} onChange={(e) => setLevel(e.target.value)} className="w-full rounded-xl border bg-white px-3 py-2.5 text-sm">
                {LEVELS.map((lv) => <option key={lv} value={lv}>{lv}</option>)}
              </select>
            </div>
            <div>
              <label className="mb-1 block text-sm font-semibold text-slate-700">Quantidade</label>
              <select value={count} onChange={(e) => setCount(Number(e.target.value))} className="w-full rounded-xl border bg-white px-3 py-2.5 text-sm">
                {[3, 5, 7, 10].map((n) => <option key={n} value={n}>{n} exercícios</option>)}
              </select>
            </div>
          </div>
          <div>
            <label className="mb-2 block text-sm font-semibold text-slate-700">Tipos de exercício</label>
            <div className="flex flex-wrap gap-2">
              {TYPES.map((type) => (
                <button
                  key={type.id}
                  onClick={() => toggleType(type.id)}
                  className={`rounded-lg border px-2.5 py-1.5 text-xs font-semibold ${types.includes(type.id) ? "border-primary bg-primary text-white" : "bg-white text-slate-600"}`}
                >
                  {type.label}
                </button>
              ))}
            </div>
            <p className="mt-1.5 text-xs text-slate-400">Sem seleção, misturamos todos os tipos.</p>
          </div>
          <button onClick={generate} disabled={loading} className="flex w-full items-center justify-center gap-2 rounded-xl bg-primary px-4 py-2.5 font-bold text-white disabled:opacity-50">
            <Wand2 className="h-4 w-4" /> {loading ? "Gerando..." : "Gerar prática"}
          </button>
          {error && <ErrorBox message={error} />}
          <div className="rounded-xl bg-slate-50 p-3 text-xs text-slate-500">
            <Sparkles className="mb-1 h-4 w-4 text-primary" />
            Quando a IA não está configurada (modo demonstração), usamos automaticamente o banco de exercícios do PoLearn.
          </div>
        </div>

        <div ref={practiceRef} className="scroll-mt-20 xl:col-span-2">
          {session ? (
            <div className="space-y-4">
              <div className="flex flex-wrap items-center gap-2">
                <h2 className="text-lg font-bold text-slate-900">{session.title}</h2>
                <Badge className={session.source === "ai" ? "bg-violet-100 text-violet-800" : "bg-sky-100 text-sky-800"}>
                  {session.source === "ai" ? "Gerado por IA" : "Banco de exercícios"}
                </Badge>
                <Badge>{session.level}</Badge>
              </div>
              {session.aiError && (
                <p className="rounded-xl bg-amber-50 p-3 text-xs text-amber-800">IA indisponível no momento ({session.aiError}). Usamos exercícios do banco como alternativa.</p>
              )}
              <ExercisePlayer
                key={session.sessionId}
                sessionId={session.sessionId}
                exercises={session.exercises}
                title={session.title}
                onRestart={generate}
              />
            </div>
          ) : (
            <div className="flex h-full min-h-64 flex-col items-center justify-center rounded-2xl border border-dashed bg-white p-8 text-center">
              <Brain className="mb-3 h-10 w-10 text-primary/60" />
              <p className="font-bold text-slate-800">Configure sua prática ao lado</p>
              <p className="mt-1 max-w-sm text-sm text-slate-500">A IA considera seu nível, tópicos com baixo domínio e erros recentes para montar os exercícios.</p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

export const Route = createFileRoute("/practice")({ component: PracticePage });
