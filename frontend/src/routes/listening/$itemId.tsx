import { useEffect, useState } from "react";
import { Link, useParams , createFileRoute } from "@tanstack/react-router";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { ArrowLeft, CheckCircle2, Eye, EyeOff, Headphones, Pause, Play, Square, Volume2, XCircle } from "lucide-react";
import { apiGet, apiPost, errorMessage } from "@/services/api";
import { XpResult } from "@/features/gamification/XpResult";
import { Badge, ErrorBox, Loading, PageHeader, ProgressBar } from "@/components/ui-helpers";
import { answerToText } from "@/lib/format";
import type { Correction, MasteryChange, XpBreakdown } from "@/lib/types";

type Item = { id: string; title: string; description?: string; languageId?: string; level: string; topic?: string; durationSeconds: number; accent?: string; hasAudio: boolean; audioUrl?: string | null; transcript: string };
type Question = { id: string; question: string; options: string[] };
type Detail = { item: Item; questions: Question[]; progress: { completed: boolean; bestScore?: number | null; attempts: number }; xp: { perCorrect: number; completionBonus: number } };
type SubmitResult = { itemId: string; title: string; total: number; correct: number; incorrect: number; scorePercent: number; corrections: Correction[]; xp: XpBreakdown; masteryChanges?: MasteryChange[]; progress: { completed: boolean; bestScore: number; attempts: number } };

const LANG_MAP: Record<string, string> = { en: "en-US", es: "es-ES", fr: "fr-FR", de: "de-DE", zh: "zh-CN", ja: "ja-JP", ar: "ar-SA" };

function ListeningDetailPage() {
  const { itemId } = useParams({ strict: false }) as { itemId: string };
  const queryClient = useQueryClient();
  const query = useQuery({ queryKey: ["listening", itemId], queryFn: () => apiGet<Detail>(`/listening/${itemId}`) });
  const [answers, setAnswers] = useState<Record<string, string>>({});
  const [result, setResult] = useState<SubmitResult | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [showTranscript, setShowTranscript] = useState(false);
  const [speaking, setSpeaking] = useState(false);

  useEffect(() => {
    return () => {
      if ("speechSynthesis" in window) window.speechSynthesis.cancel();
    };
  }, []);

  if (query.isLoading) return <Loading label="Carregando áudio..." />;
  if (query.isError) return <ErrorBox message={errorMessage(query.error)} onRetry={() => query.refetch()} />;
  const data = query.data!;
  const item = data.item;
  const ttsSupported = typeof window !== "undefined" && "speechSynthesis" in window;

  function speak(rate: number) {
    if (!ttsSupported) {
      setError("Seu navegador não suporta síntese de voz. Você pode ler a transcrição.");
      return;
    }
    window.speechSynthesis.cancel();
    const utterance = new SpeechSynthesisUtterance(item.transcript);
    utterance.lang = LANG_MAP[item.languageId || "en"] || "en-US";
    utterance.rate = rate;
    utterance.onend = () => setSpeaking(false);
    utterance.onerror = () => setSpeaking(false);
    setSpeaking(true);
    window.speechSynthesis.speak(utterance);
  }

  function stop() {
    if (ttsSupported) window.speechSynthesis.cancel();
    setSpeaking(false);
  }

  async function submit() {
    setError(null); setSubmitting(true);
    try {
      const res = await apiPost<SubmitResult>(`/listening/${itemId}/submit`, { answers });
      setResult(res);
      await queryClient.invalidateQueries({ queryKey: ["listening-list"] });
      await queryClient.invalidateQueries({ queryKey: ["listening", itemId] });
      await queryClient.invalidateQueries({ queryKey: ["me"] });
    } catch (err) { setError(errorMessage(err)); } finally { setSubmitting(false); }
  }

  const answeredCount = data.questions.filter((q) => answers[q.id]).length;

  return (
    <div>
      <Link to="/listening" className="mb-4 inline-flex items-center gap-1 text-sm font-semibold text-slate-500 hover:text-primary">
        <ArrowLeft className="h-4 w-4" /> Voltar para escuta
      </Link>
      <PageHeader
        title={item.title}
        subtitle={item.description}
        icon={<Headphones className="h-5 w-5" />}
        actions={<div className="flex flex-wrap gap-2"><Badge>{item.level}</Badge>{item.accent && <Badge>Sotaque {item.accent}</Badge>}{data.progress.completed && <Badge className="bg-emerald-100 text-emerald-800"><CheckCircle2 className="h-3 w-3" /> Concluído · {data.progress.bestScore}%</Badge>}</div>}
      />

      <div className="grid gap-6 xl:grid-cols-3">
        <div className="space-y-5 xl:col-span-2">
          <div className="rounded-2xl border bg-gradient-to-br from-sky-600 to-primary p-6 text-white shadow-sm">
            <p className="text-xs font-bold uppercase tracking-widest text-white/75">Player de áudio</p>
            <div className="mt-4 flex flex-wrap items-center gap-3">
              <button onClick={() => speak(0.85)} disabled={speaking} className="inline-flex items-center gap-2 rounded-xl bg-white px-5 py-2.5 text-sm font-bold text-primary disabled:opacity-60">
                <Play className="h-4 w-4" /> {speaking ? "Tocando..." : "Ouvir devagar"}
              </button>
              <button onClick={() => speak(1)} disabled={speaking} className="inline-flex items-center gap-2 rounded-xl bg-white/20 px-4 py-2.5 text-sm font-bold text-white disabled:opacity-60">
                <Pause className="h-4 w-4" /> Velocidade normal
              </button>
              <button onClick={stop} className="inline-flex items-center gap-2 rounded-xl bg-white/20 px-4 py-2.5 text-sm font-bold text-white">
                <Square className="h-4 w-4" /> Parar
              </button>
            </div>
            {item.audioUrl && (
              <audio controls src={item.audioUrl} className="mt-4 w-full">
                <track kind="captions" />
              </audio>
            )}
            {!ttsSupported && <p className="mt-3 text-xs text-white/80">Narração automática indisponível neste navegador. Leia a transcrição abaixo.</p>}
            <p className="mt-3 text-xs text-white/75">Duração estimada: {item.durationSeconds}s · Você pode ouvir quantas vezes quiser antes de responder.</p>
          </div>

          <div className="rounded-2xl border bg-white p-5 shadow-sm">
            <button onClick={() => setShowTranscript((v) => !v)} className="inline-flex items-center gap-2 text-sm font-bold text-primary">
              {showTranscript ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />} {showTranscript ? "Ocultar transcrição" : "Mostrar transcrição"}
            </button>
            {showTranscript && (
              <div className="mt-3 space-y-3 rounded-xl bg-slate-50 p-4 text-sm leading-relaxed text-slate-700">
                {item.transcript.split(/\n+/).map((line, i) => <p key={i}>{line}</p>)}
              </div>
            )}
          </div>

          <div className="rounded-2xl border bg-white p-5 shadow-sm">
            <h2 className="mb-3 text-lg font-bold text-slate-900">Perguntas de compreensão</h2>
            <div className="space-y-4">
              {data.questions.map((q, index) => {
                const correction = result?.corrections.find((c) => c.questionId === q.id);
                return (
                  <div key={q.id} className={`rounded-xl border p-4 ${correction ? (correction.isCorrect ? "border-emerald-200 bg-emerald-50/40" : "border-rose-200 bg-rose-50/40") : ""}`}>
                    <p className="font-semibold text-slate-800">{index + 1}. {q.question}</p>
                    <div className="mt-2 grid gap-2">
                      {q.options.map((option) => (
                        <label key={option} className={`flex cursor-pointer items-center gap-2 rounded-lg border bg-white px-3 py-2 text-sm ${answers[q.id] === option ? "border-primary bg-primary/5" : ""}`}>
                          <input type="radio" name={q.id} value={option} checked={answers[q.id] === option} disabled={Boolean(result)} onChange={() => setAnswers((prev) => ({ ...prev, [q.id]: option }))} />
                          {option}
                        </label>
                      ))}
                    </div>
                    {correction && (
                      <p className="mt-2 text-xs text-slate-600">
                        {correction.isCorrect ? <CheckCircle2 className="mr-1 inline h-4 w-4 text-emerald-600" /> : <XCircle className="mr-1 inline h-4 w-4 text-rose-600" />}
                        {!correction.isCorrect && <>Resposta correta: <strong>{answerToText(correction.correctAnswer)}</strong>. </>}
                        {correction.explanation}
                      </p>
                    )}
                  </div>
                );
              })}
            </div>
            {error && <div className="mt-3"><ErrorBox message={error} /></div>}
            {!result && (
              <button onClick={submit} disabled={submitting || answeredCount === 0} className="mt-4 rounded-xl bg-primary px-5 py-2.5 text-sm font-bold text-white disabled:opacity-40">
                {submitting ? "Corrigindo..." : `Enviar respostas (${answeredCount}/${data.questions.length})`}
              </button>
            )}
          </div>

          {result && (
            <div className="space-y-4">
              <div className="rounded-2xl border bg-white p-5 text-center shadow-sm">
                <p className="text-4xl font-extrabold text-slate-900">{result.scorePercent}%</p>
                <p className="text-sm text-slate-500">{result.correct} de {result.total} corretas</p>
                <div className="mx-auto mt-3 max-w-sm"><ProgressBar value={result.scorePercent} /></div>
              </div>
              <XpResult xp={result.xp} mastery={result.masteryChanges} />
            </div>
          )}
        </div>

        <aside className="space-y-5">
          <div className="rounded-2xl border bg-white p-5 text-sm text-slate-600 shadow-sm">
            <p className="flex items-center gap-2 font-bold text-slate-900"><Volume2 className="h-4 w-4 text-primary" /> Dica de escuta</p>
            <p className="mt-2">Ouça uma vez sem olhar a transcrição para captar a ideia geral. Depois ouça novamente com calma antes de responder.</p>
            <p className="mt-3">+{data.xp.perCorrect} XP por acerto · +{data.xp.completionBonus} XP ao concluir</p>
          </div>
        </aside>
      </div>
    </div>
  );
}

export const Route = createFileRoute("/listening/$itemId")({ component: ListeningDetailPage });
